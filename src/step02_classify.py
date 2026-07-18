"""Nodo de clasificación por exclusión (nodo 2 del pipeline, ver CLAUDE.md).

Decide si un request debe ir directo a manual_review por pertenecer a una de
las categorías no automatizables en V1 (source-excerpt.md, "What Should Not
Be Automated In V1"): parking/EV chargers, industrial/cocina comercial,
detección/BIEs/supresión, o cuentas grandes/condiciones especiales.

Determinístico, sin LLM. No decide needs_info vs automatable — eso es del
nodo de completitud (nodo 3), que todavía no existe.
"""

from src.models import ExclusionCategory, ExclusionCheck, ExclusionSignal, ExtractedFields

# Valores literales que el propio CRM usa en request.business_type para las
# categorías ya excluidas (ver data/crm_requests/request_007/008/009.json).
_RAW_BUSINESS_TYPE_EXCLUSIONS = {
    "parking_garage": ExclusionCategory.PARKING_OR_EV_CHARGER,
    "industrial_site": ExclusionCategory.INDUSTRIAL_OR_COMMERCIAL_KITCHEN,
    "retail_chain": ExclusionCategory.LARGE_ACCOUNT_OR_SPECIAL_TERMS,
}


def _crm_field_signals(crm_request: dict) -> list[ExclusionSignal]:
    """Señales leídas directo de campos estructurados del CRM, independientes
    de lo que el LLM haya extraído del comment. Red de seguridad para el caso
    donde un operador marcó large_account=true en el CRM pero el cliente no
    lo dijo en su mensaje."""
    signals = []

    if crm_request.get("crm_fields", {}).get("large_account"):
        signals.append(
            ExclusionSignal(
                category=ExclusionCategory.LARGE_ACCOUNT_OR_SPECIAL_TERMS,
                evidence="crm_fields.large_account = true",
            )
        )

    raw_business_type = crm_request.get("request", {}).get("business_type")
    if raw_business_type in _RAW_BUSINESS_TYPE_EXCLUSIONS:
        signals.append(
            ExclusionSignal(
                category=_RAW_BUSINESS_TYPE_EXCLUSIONS[raw_business_type],
                evidence=f"request.business_type = {raw_business_type}",
            )
        )

    return signals


def check_exclusions(extracted: ExtractedFields, crm_request: dict) -> ExclusionCheck:
    """Une señales del LLM (texto) con señales estructuradas del CRM.

    Es una unión, no una intersección: si cualquiera de las dos fuentes marca
    una señal, el caso se excluye. Preferimos un falso positivo (mandar a
    revisión manual algo que en realidad era automatizable) sobre un falso
    negativo (cotizar automáticamente algo riesgoso) - ver "Operational
    Concerns" en source-excerpt.md.
    """
    signals = list(extracted.exclusion_signals) + _crm_field_signals(crm_request) # Si el CRM ya trae un business_type que debe ser excluído, se va a agregar al final de la lista (VER DEMO 7/8/9)
    # Esta es una capa de seguridad para V1 (prefiero que quede redundante el output y evitar posibles alucinaciones del LLM en no identificar cualquiera de estas exclusiones y que el request no vaya a control manual)
    return ExclusionCheck(excluded=bool(signals), signals=signals)
