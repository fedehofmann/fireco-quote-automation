"""Nodo de completitud (nodo 3 del pipeline, ver CLAUDE.md).

Decide si faltan datos mínimos para cotizar (source-excerpt.md, "Required
Data" y la regla de private_home en "Simple Calculation Rules"):

- Campos base, para cualquier tipo de negocio: email válido, nombre de
  cliente, región, y business_type (ya extraído en el nodo 1).
- Por tipo de negocio, o bien un dato para estimar o bien conteos exactos:
    - small_commercial_premises: surface_area_m2 O exact_equipment_counts.
    - residential_community: floor_count O exact_equipment_counts.
    - private_home: exact_equipment_counts (no se estima por m2 ni plantas).

Determinístico, sin LLM. No decide manual_review - eso ya lo resolvió el
nodo de exclusión (classify.py); este nodo asume que el caso ya no está
excluido y solo separa needs_info de automatable.

Devuelve un CompletenessCheck con dos cosas:

complete: True o False — ¿tiene todo lo necesario para cotizar?
missing_fields: la lista de campos que faltan (vacía si complete es True)

Si complete es True → el caso es automatable, pasa al nodo de cálculo.
Si complete es False → el caso es needs_info, y missing_fields le dice exactamente qué hay que pedirle al cliente.
"""

from src.models import BusinessType, CompletenessCheck, ExtractedFields, MissingField

# Placeholders conocidos que no cuentan como email real (source-excerpt.md:
# "Ignore placeholder emails such as no@no.es").
_PLACEHOLDER_EMAILS = {"no@no.es"}


def check_completeness(extracted: ExtractedFields, crm_request: dict) -> CompletenessCheck:
    missing: list[MissingField] = []

    email = (crm_request.get("client", {}).get("email") or "").strip().lower()
    if not email or email in _PLACEHOLDER_EMAILS:
        missing.append(MissingField.EMAIL)

    client_name = (crm_request.get("client", {}).get("name") or "").strip()
    if not client_name:
        missing.append(MissingField.CLIENT_NAME)

    region = (crm_request.get("region") or "").strip()
    if not region:
        missing.append(MissingField.REGION)

    has_exact_counts = bool(extracted.exact_equipment_counts)

    if extracted.business_type is None:
        missing.append(MissingField.BUSINESS_TYPE)
    elif (
        extracted.business_type == BusinessType.SMALL_COMMERCIAL_PREMISES
        and extracted.surface_area_m2 is None
        and not has_exact_counts
    ):
        missing.append(MissingField.SURFACE_AREA_OR_EQUIPMENT_COUNTS)
    elif (
        extracted.business_type == BusinessType.RESIDENTIAL_COMMUNITY
        and extracted.floor_count is None
        and not has_exact_counts 
        # Acá podría requerir que el ascensor sea obligatorio, no es el caso, pero podría ser un cambio si el negocio asi lo requiere
    ):
        missing.append(MissingField.FLOOR_COUNT_OR_EQUIPMENT_COUNTS)
    elif extracted.business_type == BusinessType.PRIVATE_HOME and not has_exact_counts:
        missing.append(MissingField.EQUIPMENT_COUNTS)

    return CompletenessCheck(complete=not missing, missing_fields=missing)
