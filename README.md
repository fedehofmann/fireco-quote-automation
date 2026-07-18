# FireCo Quote Automation

Este documento primero explica cómo está armado el repositorio, y más abajo, en su propia sección, está el entregable textual que pidió Fluency Labs para este ejercicio.

## Estructura del repositorio

```
fireco-quote-automation/
├── CLAUDE.md
├── NOTES.md
├── README.md
├── requirements.txt
├── consigna/
│   ├── README_ORG.md
│   ├── source-excerpt.md
│   └── transcript-excerpt.md
├── data/
│   ├── crm_requests/
│   │   ├── request_001.json
│   │   ├── ...
│   │   └── request_009.json
│   └── pricing_table.csv
├── demo.ipynb
├── frontend/
│   └── console.html
└── src/
    ├── models.py
    ├── pipeline.py
    ├── step01_extract.py
    ├── step02_classify.py
    ├── step03_completeness.py
    ├── step04_quote.py
    └── step05_package_output.py
```

- **consigna/**: todo el material que mandó Fluency Labs para este ejercicio, sin modificar. `README_ORG.md` es el enunciado original, `source-excerpt.md` tiene las notas de discovery con las reglas de negocio que definió el equipo de FireCo, y `transcript-excerpt.md` es el transcript de la conversación donde se conversaron esas reglas. Cualquier regla que aparece en el código se puede rastrear hasta alguno de estos tres archivos.

- **data/**: los datos de entrada del pipeline. `crm_requests/` tiene los 9 casos de ejemplo en formato JSON, tal como llegarían desde el CRM de FireCo. `pricing_table.csv` es la tabla de precios por región usada para calcular las cotizaciones.

- **src/**: el código del pipeline, armado como una secuencia fija de pasos y no como un agente que decide su propio camino en cada corrida. `models.py` y `pipeline.py` no llevan número porque no son pasos del flujo sino infraestructura que usan todos los demás archivos. `models.py` define con Pydantic la forma exacta que tiene que tener cada dato que viaja de un paso al siguiente, y `pipeline.py` llama a los cinco pasos en el orden correcto y le pasa a cada uno el resultado del anterior. Los cinco pasos numerados son:
  - `step01_extract.py`: único lugar del proyecto donde se usa un modelo de lenguaje. Lee el comentario en texto libre del CRM y lo convierte en campos estructurados (tipo de negocio, metros cuadrados, plantas, ascensor, señales de exclusión).
  - `step02_classify.py`: aplica las reglas de exclusión de FireCo (parkings, cocinas industriales, sistemas de detección, cuentas grandes) y decide si el caso va directo a un comercial.
  - `step03_completeness.py`: revisa si falta algún dato mínimo para cotizar, y si falta algo devuelve exactamente qué hay que pedirle al cliente.
  - `step04_quote.py`: calcula la cotización final usando la tabla de precios por región.
  - `step05_package_output.py`: junta todo lo anterior y arma la respuesta final, ya sea un presupuesto para aprobación comercial, un mensaje pidiendo información faltante, o una nota de revisión manual.

- **demo.ipynb**: notebook que corre los 9 casos de ejemplo y muestra la salida de cada paso del pipeline. Pensado para entender la lógica interna en detalle.

- **frontend/console.html**: versión visual de los mismos 9 casos, pensada para mostrarle a alguien del equipo comercial cómo queda cada caso resuelto (decisión, motivos y mensaje correspondiente). Es un solo archivo autocontenido que se abre directo con el navegador, sin instalar nada.

- **requirements.txt**: dependencias de Python necesarias para correr el proyecto.

- **NOTES.md**: notas propias, pensadas como guía para presentar el ejercicio a Fluency, con el porqué de cada decisión de diseño y los tradeoffs considerados en el camino.

- **CLAUDE.md**: contexto de trabajo usado durante el desarrollo con Claude Code (reglas del proyecto, cómo se quería trabajar archivo por archivo, etc).

Para correr el pipeline hace falta un archivo `.env` en la raíz con una API key de OpenAI (no está versionado por seguridad).

--------------------------------------------------------------------------------

## Entregable

* El sistema propuesto en este entregable automatiza el armado (o no) de las cotizaciones para solicitudes recibidas en el CRM de FireCo, sujeto a diversas condiciones explícitas en la discovery call con el cliente. Cada request puede tener tres outputs diferentes, según corresponda:

   1 - Manual Review --> El comentario en el request habla de garages/parkings o cargadores de autos eléctricos, instalaciones de cocinas industriales, sistemas de detección/supresión o una cuenta grande con condiciones particulares/específicas.

   2 - Needs Info --> El cliente hace mención a ciertos campos/datos que deben necesariamente estar completos para poder realizar la cotización automaticamente. Algunos de ellos son cross a todas las solicitudes, otros son específicos dependiendo el business type en que nos encontremos. Si el cliente en cuestión es un local comercial (relativamente chico), necesitamos conocer la superficie en metros cuadrados para hacer el cálculo. Si el cliente en cuestión es una comunidad residencial, necesitamos saber la cantidad de pisos que tiene o en su defecto que el cliente nos diga explícitamente cuantos equipos necesita. Si el cliente en cuestión es una casa particular, necesitamos saber exactamente cuantos equipos necesita.

   3 - Automatable --> Si el request no se ve afectado por los filtros de exclusión (business type) y tiene toda la información necesaria para armar la cotización, procedemos. Los requests automatizados pueden contener (o no) cálculos estimados según la lógica propuesta en el enunciado. Si ese fuera el caso, el output de ese request va a contener un flag que le de aviso a FireCo para que sean auditados por un profesional y garantizarnos que sean correctos.

* Además, el sistema se limita a armar la cotización y devolverla en un objeto Python. Alguien tiene que leer ese objeto y decidir qué hacer con él, y ese "alguien" es el comercial que aprueba en la demo. A los fines prácticos de este ejercicio nos alcanza con el QuoteResult devuelto en el último nodo del pipeline.

* Por último, planteo la secuencia de fases del proyecto exigida en el enunciado:

   1 - Implementación actual.

   2 - Integración real al CRM de FireCo para que el comercial decida y ejecute la acción a realizar. Incluso podemos incorporar una automatización para que, en caso de requerir datos necesarios para armar la cotización, se le envíe un mail al cliente automáticamente. También podemos agregar un file tipo Google Sheets dinámico en donde el cliente pueda actualizar los precios (sujetos a inflación) o incluso agregar productos nuevos (previo aviso para tenerlo en cuenta en la lógica de cálculo y sumarlo a la clase EquipmentType en src/models.py). Esto que tengo armado es el "corazón" de la solución, pero está lejos de ser un sistema productivo. Necesita estar integrados a un flujo real, con triggers que disparen la categorización y el armado de la cotización automáticamente. Además, me gustaría tener un módulo de testing (determinístico con tests unitarios vs probabilístico con un golden dataset que me sirva de ancla para entender si un cambio en el prompt o en los campos de extracción rompen categorizaciones viejas que tenía bien hechas).

   3 - Para esta fase tres empezaría a pensar en variables que dejamos excluídas dentro del scope inicial. Porqué no automatizamos las cotizaciones de garages/parkings o cargadores de autos eléctricos? Misma pregunta para el resto de las categorías excluídas. Hay alguna manera de automatizar este proceso, o aunque sea de facilitarle al equipo comercial un documento borrador o algo que les ayude a ser más eficientes en términos de tiempo? No es lo mismo tener que elaborar la cotización from scratch que a partir de un documento encaminado. Estas categorías requieren criterio técnico y comercial que excede reglas simples, en Fase 3 evaluaríamos si un asistente de IA puede pre-analizar el caso y entregarle al especialista un borrador estructurado, reduciendo su tiempo de elaboración sin sacarle el control. En este caso hipotético podríamos estar hablando de un agente más que un workflow porque la toma de decisiones sobre como armar la cotización final puede depender de muchas variables y el espacio de búsqueda es mucho más amplio y difícil de definir a priori.

* Herramientas de IA utilizadas: Claude Code + Claude (consola). Personalmente me gusta usar una combinación de ambos. Code para acelerar en el armado del código y la consola para ir entendiendo el step by step, aprendiendo en el camino, y a la vez pensar en variantes, conclusiones, etc. La consola me sirve para el entendimiento general del sistema mientras que Code acelera la implementación.
