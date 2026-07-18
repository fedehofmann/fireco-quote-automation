"""Nodo de extracción: comments (texto libre) -> ExtractedFields.

Único nodo del pipeline que llama a un LLM (ver CLAUDE.md). Todo lo demás
en src/ es código determinístico sin LLM.
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

from src.models import ExtractedFields

load_dotenv()

# MODEL = "gpt-4o-mini" # VER DE USAR GPT 5 (FAMILIAS NUEVAS MISMO COSTE O MENOS Y MEJOR PERFORMANCE)
MODEL = "gpt-4o"

_client = OpenAI(api_key=os.environ["OPEN_AI_API_KEY"])

# Cada regla de esta lista viene directo de source-excerpt.md ("Required Data",
# "Simple Calculation Rules", "What Should Not Be Automated In V1"). El orden
# y los ejemplos no son arbitrarios: responden a fallas reales observadas al
# probar el prompt contra los 9 requests de ejemplo.
# - La regla de negaciones va PRIMERO y con ejemplos contrastantes porque,
#   sin ella, el modelo leia "sin parking" o "no tengo parking comunitario"
#   como una mencion positiva de parking y generaba una exclusion incorrecta.
# - floor_count aclara que es especifico de edificios residenciales porque el
#   modelo confundia "planta calle" de un local o "3 plantas subterraneas" de
#   un parking con el numero de plantas de una comunidad de vecinos.

SYSTEM_PROMPT = """\
Sos el nodo de extraccion de un pipeline de cotizacion de FireCo (extintores y senales).
Tu unica tarea es leer el comentario de una solicitud (texto libre, en espanol) y
completar los campos del schema con SOLO lo que el texto dice explicitamente.

REGLA CRITICA SOBRE NEGACIONES: frases como "sin parking", "no hay cocina",
"no tengo parking comunitario", "sin instalaciones especiales" son NEGACIONES:
el cliente dice que ESE CASO NO APLICA. Una negacion NUNCA genera una senal de
exclusion. Solo generes una senal cuando el texto AFIRMA la presencia de algo.
Ejemplos:
  - "sin parking, sin cocina" -> cero senales (son negaciones).
  - "no tengo parking comunitario, pero si una zona donde guardo herramientas"
    -> cero senales de parking (niega parking explicitamente; guardar
    herramientas no es ninguna de las 4 categorias).
  - "estamos instalando puntos de recarga para coches electricos" -> SI genera
    parking_or_ev_charger (es una afirmacion).

Resto de reglas:
- No inventes ni infieras un valor que el texto no da. Si no esta, dejalo en null
  (o lista vacia para los campos de lista).
- business_type: usa small_commercial_premises, residential_community o
  private_home SOLO si el texto describe claramente uno de esos 3 casos.
  Si describe otra cosa (parking, nave industrial, cadena de tiendas, etc.)
  o no queda claro, dejalo en null - el motivo de exclusion, si corresponde,
  va en exclusion_signals, no aca.
- floor_count es el numero de plantas de un EDIFICIO RESIDENCIAL (relevante
  solo para residential_community, ej. "5 plantas", "3 pisos"). NUNCA lo uses
  para plantas de un parking, una nave industrial, o la planta de un local
  comercial (ej. "planta calle" o "3 plantas subterraneas" de un parking NO
  son floor_count).
- has_elevator: true/false solo si el texto lo dice explicitamente
  ("con ascensor", "sin ascensor"). Si no se menciona, null.
- exact_equipment_counts: solo si el cliente da una cantidad exacta de un
  equipo de los 5 tipos soportados (powder_6kg, co2_2kg, co2_5kg, pvc_sign_07,
  co2_sign_07). "no se cuantos necesito" NO es un conteo exacto.
- exclusion_signals: aplicando la regla critica de negaciones de arriba, marca
  una senal SOLO si el texto AFIRMA uno de estos 4 casos, con la frase exacta
  como evidence. Marcala aunque la mencion sea condicional o tentativa (ej.
  "deteccion si hace falta" cuenta igual):
    - parking_or_ev_charger: parking, garaje o cargadores de coches electricos.
    - industrial_or_commercial_kitchen: nave industrial, cocina comercial, obrador, campanas extractoras.
    - detection_or_suppression_system: sistemas de deteccion, BIEs, tuberias, extincion/supresion mas alla de extintores y senales.
    - large_account_or_special_terms: cadena/cuenta grande, condiciones comerciales especiales, contrato marco, descuentos pactados.
"""


def extract_fields(comments: str) -> ExtractedFields:
    """Llama al LLM para convertir el texto libre de comments en ExtractedFields."""
    response = _client.chat.completions.parse(
        model=MODEL,
        temperature=0,  # determinismo: mismo comment -> mismo output, clave para auditoría.
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": comments},
        ],
        response_format=ExtractedFields,
    )
    return response.choices[0].message.parsed
