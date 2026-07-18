# FireCo Quote Automation — Contexto Del Proyecto

## Qué es esto

Ejercicio de candidato a Forward Deployed AI Engineer para Fluency Labs. Automatizar la primera etapa de cotización de FireCo (extintores/señales) preservando aprobación comercial.

## Arquitectura: WORKFLOW, no agente

* El control flow es fijo y determinístico, definido en src/pipeline.py.

* NO usar frameworks de agentes (LangGraph, CrewAI, etc.) ni loops ReAct.

* El LLM se usa SOLO en el nodo de extracción (src/step01_extract.py).

* Todo lo demás (clasificación, reglas de cálculo, pricing) es código determinístico sin LLM. Esta es una decisión de diseño deliberada por auditabilidad, no una limitación técnica.

## Estructura del repo

- `README.md` — mi entregable, la propuesta (wedge + roadmap) que se manda a Fluency Labs.
- `CLAUDE.md` — este archivo es contexto de trabajo para vos (Claude Code).
- `NOTES.md` — notas propias para la presentación final (por qué cada decisión de diseño, tradeoffs). Quiero usarla como guía a la hora de presentarle el ejercicio a Fluency.
- `consigna/` — todo lo que mandó Fluency Labs, sin tocar:
  - `README_ORG.md` — enunciado original del ejercicio.
  - `source-excerpt.md` — notas de discovery con TODAS las reglas de negocio (categorías de exclusión, datos mínimos, fórmulas de cálculo por tipo de negocio). Esta es la fuente de verdad para reglas, citala siempre que definas una regla de negocio, no la inventes.
  - `transcript-excerpt.md` — transcript de la conversación de discovery. Complementa source-excerpt.md con contexto conversacional y matices (ej. qué preocupa al equipo de FireCo sobre confiar en la IA).
- `requirements.txt` — dependencias Python.
- `.env` — API key del LLM provider (no versionado, ya está en .gitignore).
- `data/crm_requests/` — 9 requests de ejemplo en JSON, formato real de input del pipeline. El campo `request.comments` es la fuente de verdad del negocio dentro de cada request; los demás campos son contexto.
- `data/pricing_table.csv` — precios por región y código de material. Columnas: region, item_code, item_name, unit_price_eur.
- `src/` — código del pipeline (ver grafo de nodos abajo).
  - `models.py` y `pipeline.py` sin prefijo numérico a propósito. No son instancias del grafo, son infraestructura (contrato de datos que todos importan, y el orquestador que llama a los nodos en orden). Numerarlos como si fueran pasos del flujo sería engañoso.
  - Los 5 nodos que sí son pasos del grafo llevan prefijo `stepNN_` para ordenar ascendente en el explorador de archivos según el orden de ejecución (NN empieza con letra a propósito porque un nombre de módulo no puede arrancar con un número, así que `01_extract.py` rompería los imports de Python).
- `src/models.py` — schemas Pydantic (BaseModel) que definen el contrato de datos entre nodos --> ExtractedFields (salida del nodo 1), QuoteLine y QuotePreview (salida del nodo 4), y cualquier otro modelo intermedio necesario. No contiene lógica de negocio, solo estructura y validación de tipos. Todos los demás módulos de src/ importan de acá.
- `demo.ipynb` — notebook que importa src/ y corre los 9 requests mostrando el output de cada nodo. Es la capa de demo, no tiene lógica de negocio adentro.

## Grafo de nodos
(Todos los nodos importan sus tipos de entrada/salida desde src/models.py)
1. step01_extract.py — LLM + structured output: comments -> ExtractedFields
2. step02_classify.py — reglas de exclusión (parking, industrial, large_account...)
3. step03_completeness.py — ¿faltan datos mínimos según cada caso?
4. step04_quote.py — cálculo de líneas usando pricing_table.csv
5. step05_package_output.py — decide la ruta y arma el artefacto final

`pipeline.py` es el orquestador y encadena estos 5 nodos en orden. No es un nodo del grafo, es lo que define la secuencia.

## Cómo quiero trabajar
- Yo tomo las decisiones de diseño y de reglas de negocio ambiguas. Si encontrás una ambigüedad de negocio, PARÁ y preguntame, nunca la resuelvas en silencio.
- Vamos archivo por archivo. No generes el pipeline completo de un tirón.
- Priorizá código legible y explicable por sobre elegante/abstracto, tengo que poder explicar cada línea en una entrevista en vivo.
- No agregues frameworks ni dependencias sin preguntarme primero.