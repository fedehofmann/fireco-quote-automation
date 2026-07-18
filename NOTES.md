### Notas (Presentación Final)

-- 1. LLM Workflow y NO agente → esto parece, a priori, medio obvio, pero vale la pena aclararlo de todas formas. La diferencia entre un workflow y un agente es que en el primero el control del flujo lo determinamos nosotros, mientras que en el segundo lo determina el LLM dinámicamente en runtime. Como FireCo nos especificó el proceso en el discovery (categorías de exclusión - cotizadas manualmente -, lógica de cálculo, datos de precio, etc.) podemos representar las distintas instancias en nodos que, conectados y en secuencia, permitan automatizar las cotizaciones. Además, el cliente hace especial hincapié en que quiere que el sistema sea auditable, y es mucho más sencillo entender y debuggear un workflow que un agente improvisando su propio camino.

-- 2. Porqué necesitamos un LLM → la idea es priorizar software 1.0 por sobre software 3.0 (código determinístico por sobre uso de LLMs). Sin embargo, hay instancias del flujo que requieren interpretación semántica. Esto lo estoy escribiendo antes de arrancar con la solución por lo que no estoy del todo seguro si voy a necesitar un LLM en algún otro nodo, pero puedo garantizar y anticipar que va a ser necesario en la extracción de campos desde el comentario que dejan en la solicitud del CRM.

-- 3. Workflow propuesto:

Nodo 1: Extracción
        │
        ▼
Nodo 2: Gate de exclusión/escalado
   │                        │
   │ excluido                │ candidato
   ▼                        ▼
Nodo 2b: Empaquetar        Nodo 3: Completitud
razones para comercial        │              │
   │                          │ falta info    │ completo
   ▼                       ▼              ▼
manual_review           Nodo 3b: Redactar   Nodo 4: Cálculo
(reason_codes            mensaje al cliente   de cotización
+ evidencia)             (qué falta pedir)         │
   │                          │                    ▼
   │                          ▼              Nodo 4b: Empaquetar
   │                      needs_info          quote para revisión
   │                      (reason_codes +      comercial
   │                       mensaje draft)           │
   │                          │                     ▼
   └──────────────────────────┴───────────────► quote_preview
                                                (status: pending_review)

NOTA IMPORTANTE: la secuencia de ejecución tiene que ser extract → classify porque la clasificación depende de los campos extraídos y no podemos decidir si es manual_review por parking si antes no leímos el texto libre.

-- 4. Armado de models.py

1. Alcance del LLM → solo lo que el CRM no tiene
El LLM extrae únicamente los hechos de negocio que viven en el texto libre de comments y que el CRM no tiene estructurados: tipo de negocio, m², plantas, ascensor, conteos exactos de equipo, y señales de exclusión. Los datos administrativos (email, nombre, región, tipo de cliente) ya vienen estructurados en el JSON y el nodo de completitud los lee directamente sin pasar por el LLM. Un dato, una fuente de verdad.

2. exclusion_signals como lista de objetos, no booleans
Cada señal tiene dos campos: category (a cuál de las 4 categorías de exclusión de FireCo pertenece) y evidence (el fragmento exacto del comment que la disparó). Elegimos esto sobre 4 booleans simples por dos razones: un mismo caso puede disparar múltiples señales simultáneas (request_007 tiene parking + EV + detección), y el campo evidence le da al comercial trazabilidad directa (no tiene que leer todo el comment para entender por qué el sistema derivó el caso).

3. business_type solo con los 3 tipos cotizables
El enum solo incluye small_commercial_premises, residential_community, private_home. Si el texto describe algo fuera de esos 3, el LLM devuelve None, el motivo ya quedó capturado en exclusion_signals. No incluimos parking_garage o industrial_site en el enum porque son preguntas distintas: "¿qué tipo es para cotizar?" y "¿por qué no se puede cotizar?" no deben vivir en el mismo campo. Si vivieran ahí, step02_classify.py tendría que mirar dos campos para tomar una sola decisión, y si alguna vez difieren, el bug es difícil de rastrear.

4. exact_equipment_counts solo con los 5 tipos del catálogo
EquipmentItem solo acepta los 5 tipos que tienen precio en pricing_table.csv. Si el cliente menciona algo fuera del catálogo (BIEs, detección, supresión), no va a exact_equipment_counts — va a exclusion_signals con su categoría y evidence correspondiente. La razón es que step04_quote.py solo puede cotizar lo que tiene precio en la tabla. Un item sin precio en el lookup es complejidad sin valor para un caso que de todas formas termina en manual_review.

-- 5. Armado de step01_extract.py

El nodo de extracción lee el campo comments de cada solicitud del CRM (texto libre, desordenado) y lo convierte en campos estructurados. Usamos un LLM para esto porque es el único paso del pipeline que requiere comprensión semántica (código determinístico no puede inferir que "estamos instalando puntos de recarga para coches eléctricos" es una señal de exclusión de tipo parking_or_ev_charger).

El output del LLM está forzado a calzar en la clase ExtractedFields de models.py (structured output). Esto significa que el modelo no puede inventar campos ni categorías nuevas, solo puede devolver los valores que el schema permite.

El system prompt le indica al LLM exactamente qué extraer y cómo interpretar cada campo. Una regla especialmente importante es la de negaciones. Durante el desarrollo, gpt-4o-mini interpretaba frases como "sin parking" o "no tengo parking comunitario" como señales positivas de exclusión. Lo resolvimos de dos formas. La primera fue poniendo la regla de negaciones primero en el prompt (por primacía) con algunos shots (ejemplos contrastantes explícitos), y la segunda fue cambiando a gpt-4o, que maneja negaciones en español de forma más confiable. Usamos temperature = 0 para garantizar determinismo (mismo input, mismo output).

-- 6. Armado de step02_classify.py

Es el nodo que determina si un request debe ser excluido del proceso automático y escalado a revisión comercial. Esto se decide en función de las 4 categorías de exclusión que FireCo definió en el discovery (parking/EV, industrial/cocina, detección/BIEs, cuenta grande).

La decisión combina dos fuentes: las señales que el LLM detectó en el texto libre del comment (via ExtractedFields.exclusion_signals), y los campos estructurados del CRM (large_account, business_type crudo). Si cualquiera de las dos fuentes marca una señal, el caso va a manual_review. Esta unión de fuentes es deliberada. Preferimos ser conservadores y mandar a revisión manual un caso que podría haberse cotizado, antes que cotizar automáticamente algo riesgoso, que es exactamente la preocupación que expresó Elena en el discovery.

-- 7. Armado de step03_completeness.py

Verifica que cada request tenga los datos mínimos necesarios para poder calcular la cotización. Hay dos capas de validación: campos base que aplican a cualquier tipo de negocio (email válido, nombre del cliente, región, tipo de negocio) y campos específicos según el tipo de instalación. Para un comercio pequeño se necesita superficie en m² o conteos exactos de equipos; para una comunidad residencial se necesita número de plantas o conteos exactos; para una casa particular solo se aceptan conteos exactos, no se estima por m² ni plantas en V1.

Si faltan campos, devuelve needs_info con la lista exacta de qué falta, eso es lo que después se usa para armar el mensaje al cliente pidiendo los datos que faltan. Si está completo, el caso pasa al nodo de cálculo como automatable.

-- 8. Armado de step04_quote.py

Arma la cotización final para los casos que pasaron los nodos anteriores como automatable. Devuelve un QuotePreview con una línea por cada item (código, nombre, cantidad, precio unitario, subtotal, y el basis que explica cómo se calculó esa línea), más el total en euros.

La lógica central tiene dos caminos. Si el LLM extrajo conteos exactos del comment (exact_equipment_counts no vacío), los usa directamente sin aplicar ninguna fórmula, el cliente ya sabe qué quiere. Si no hay conteos exactos, estima según el tipo de negocio. Para un comercio pequeño usa surface_area_m2 (1 extintor de polvo por cada 50m²), para una comunidad residencial usa floor_count (1 extintor por planta, más CO2 5kg si hay ascensor). En ambos casos agrega automáticamente las señales correspondientes a cada extintor.

Cuando se estima, el QuotePreview sale con estimated=True y un disclaimer obligatorio indicando que el presupuesto está sujeto a revisión técnica — requisito explícito del discovery. Los precios se consultan desde pricing_table.csv por región, garantizando que cada región use sus propios códigos y precios.

-- 9. Armado de step05_package_output.py

Es el último nodo del pipeline. Toma los resultados de los nodos anteriores y arma el artefacto final según la ruta que tomó el request.

Primero decide la ruta con la función decide: si hay señales de exclusión → manual_review; si faltan datos → needs_info; si está todo completo → automatable. El orden importa: la exclusión se chequea antes que la completitud porque un caso excluido no se arregla con más datos.

Según la ruta, genera tres artefactos distintos:

   - manual_review → un mensaje para el equipo comercial explicando por qué se derivó el caso, con las señales de exclusión y su evidencia textual
   - needs_info → un mensaje para el cliente pidiendo exactamente los campos que faltan
   - automatable → el QuotePreview listo para aprobación comercial, con status pending_review

En los tres casos devuelve también reason_codes — etiquetas legibles que explican la decisión, que es lo que Elena pidió explícitamente en el discovery para que el equipo de ventas pueda confiar en el sistema.

-- 10. Armado de pipeline.py

Es intencionalmente chico. Wiring puro, cero lógica de negocio, fácil de explicar línea por línea en la entrevista: llama a los 5 nodos en orden, y solo invoca step04_quote.py cuando decide() dio automatable.

-- 11. TRADEOFFS

   * ¿Porqué gpt-4o?

   Esto surgió a raíz de una limitación empírica del gpt-4o-mini en donde le costaba muchisimo distinguir negaciones de afirmaciones.. interpretaba texto del tipo "sin parking garage" como si en realidad si lo tuviera, omitía el "SIN". Opté por un modelo con mayor capacidad, y el impacto fue inmediato. Mismo system prompt, evitando hacer sobreingeniería, no más alucinaciones de ese estilo. En un contexto real probablemente haya que hacer un test de incrementalidad, es decir, en un lapso de X días, entender el impacto económico y en latencia que tiene saltar de un modelo a otro.

   * ¿Qué pasa si el LLM alucina en la extracción?

   Depende de que campo alucine y hacia donde se dirija en los nodos del workflow. Pero en términos generales, este sistema en v1 pretende aprobación humana final. Un agente humano va a leer este output y va a confirmar si realmente tiene sentido el Quote final en función de los campos completados.

   * ¿Porqué unión y no intersección? En relación a flags que vengan desde el CRM estructurados vs lo que interpreta el LLM

   Con unión, si cualquiera de las dos fuentes marca algo, el caso se excluye. Más conservador, pero el costo de un falso positivo (mandar a revisión manual algo que podría haberse cotizado) es mucho menor que el costo de un falso negativo (cotizar automáticamente una cuenta grande con descuentos pactados que no se respetaron). Prefiero, ante la duda, mandar a manual review antes que cotizar mal porque puede significar mucha mas $$.

   * ¿Porqué hay reason codes duplicados?

   La repetición dentro de lo que extrajo el LLM es completamente válida. El request_007 tiene "parking con 3 plantas subterráneas" Y "puntos de recarga para coches eléctricos" y son dos evidencias distintas de la misma categoría, y amerita que el asesor comercial tenga en cuenta ambas.

   Lo que me hace ruido de esta implementación es tener mezcladas señales que provienen del LLM y del json estructurado del CRM al mismo tiempo. En cuyo caso se debería agrupar por categoría.