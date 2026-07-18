"""Nodo de empaquetado (nodo 5 del pipeline, ver CLAUDE.md).

Toma lo que ya calcularon los nodos anteriores (exclusión, completitud, y
cotización si aplica) y arma el artefacto final: decide la ruta
(automatable / needs_info / manual_review) y genera lo que corresponde a
cada una - un QuotePreview listo para aprobación comercial, un mensaje para
pedirle datos al cliente, o un mensaje de escalación al equipo comercial con
la justificación. Determinístico, sin LLM.
"""

from __future__ import annotations

from src.models import (
    Decision,
    ExclusionCategory,
    ExclusionCheck,
    ExclusionSignal,
    CompletenessCheck,
    MissingField,
    QuotePreview,
    QuoteResult,
)

_EXCLUSION_CATEGORY_LABELS = {
    ExclusionCategory.PARKING_OR_EV_CHARGER: "Parking o cargadores de vehículos eléctricos",
    ExclusionCategory.INDUSTRIAL_OR_COMMERCIAL_KITCHEN: "Nave industrial o cocina comercial",
    ExclusionCategory.DETECTION_OR_SUPPRESSION_SYSTEM: (
        "Sistema de detección, BIEs, tuberías o extinción/supresión más allá de extintores y señales"
    ),
    ExclusionCategory.LARGE_ACCOUNT_OR_SPECIAL_TERMS: "Cuenta grande o con condiciones comerciales especiales",
}

_MISSING_FIELD_PROMPTS = {
    MissingField.EMAIL: "un email de contacto válido",
    MissingField.CLIENT_NAME: "el nombre del cliente o empresa",
    MissingField.REGION: "la región donde está el inmueble",
    MissingField.BUSINESS_TYPE: (
        "qué tipo de inmueble es (local comercial, comunidad de vecinos, o vivienda particular)"
    ),
    MissingField.SURFACE_AREA_OR_EQUIPMENT_COUNTS: (
        "los metros cuadrados del local, o la cantidad exacta de equipos que necesita"
    ),
    MissingField.FLOOR_COUNT_OR_EQUIPMENT_COUNTS: (
        "el número de plantas del edificio y si tiene ascensor, o la cantidad exacta de equipos que necesita"
    ),
    MissingField.EQUIPMENT_COUNTS: (
        "qué equipos y en qué cantidad necesita (para viviendas particulares no estimamos por m2)"
    ),
}


def decide(exclusion: ExclusionCheck, completeness: CompletenessCheck) -> Decision:
    """La regla de ruteo completa: exclusión primero, completitud después.

    manual_review pisa a needs_info a propósito - un caso excluido no se
    arregla pidiendo más datos, hay que mandarlo a un comercial sí o sí.
    """
    if exclusion.excluded:
        return Decision.MANUAL_REVIEW # EL ORDEN IMPORTA, PRIMERO CHEQUEAMOS SI ESTA EXCLUIDO O NO, PORQUE PUEDE ESTAR COMPLETO EL REQUEST PERO SER UN LEAD NO AUTOMATIZABLE EN V1
    if not completeness.complete:
        return Decision.NEEDS_INFO
    return Decision.AUTOMATABLE


def _commercial_message(signals: list[ExclusionSignal]) -> str:
    """
    Mensaje para el comercial cuando es manual_review, listando las señales de exclusión con su evidencia.
    """
    lines = ["Este caso requiere revisión comercial antes de cotizar. Motivos detectados:"]
    for signal in signals:
        label = _EXCLUSION_CATEGORY_LABELS[signal.category]
        lines.append(f'- {label}: "{signal.evidence}"')
    return "\n".join(lines)


def _client_message(missing_fields: list[MissingField]) -> str:
    """
    Arma el texto para el cliente cuando es needs_info, listando exactamente qué datos faltan en lenguaje humano.
    """
    prompts = [_MISSING_FIELD_PROMPTS[field] for field in missing_fields]
    return "Para poder prepararte el presupuesto, necesitamos que nos indiques " + "; ".join(prompts) + "."


def _reason_codes(
    decision: Decision, exclusion: ExclusionCheck, completeness: CompletenessCheck
) -> list[str]:
    if decision == Decision.MANUAL_REVIEW:
        return [f"exclusion:{signal.category.value}" for signal in exclusion.signals]
    if decision == Decision.NEEDS_INFO:
        return [f"missing:{field.value}" for field in completeness.missing_fields]
    return ["automatable: sin señales de exclusión, datos completos"]


def package_output(
    crm_request: dict,
    decision: Decision,
    exclusion: ExclusionCheck,
    completeness: CompletenessCheck,
    quote: QuotePreview | None = None,
) -> QuoteResult:
    return QuoteResult(
        request_id=crm_request["request_id"],
        decision=decision,
        reason_codes=_reason_codes(decision, exclusion, completeness),
        quote_preview=quote if decision == Decision.AUTOMATABLE else None,
        client_message=_client_message(completeness.missing_fields) if decision == Decision.NEEDS_INFO else None,
        commercial_message=(
            _commercial_message(exclusion.signals) if decision == Decision.MANUAL_REVIEW else None
        ),
    )
