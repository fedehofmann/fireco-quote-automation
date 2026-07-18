"""Contrato de datos entre nodos del pipeline (ver CLAUDE.md).

Sin lógica de negocio: solo estructura y validación de tipos. Las reglas
que justifican estos campos están en source-excerpt.md.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class BusinessType(str, Enum):
    """Las únicas 3 categorías cotizables en V1 (source-excerpt.md, 'Required Data').

    Parking, industrial, retail chain, etc. NO son valores de este enum:
    si el comment describe uno de esos casos, business_type queda en None
    y el motivo se registra en ExtractedFields.exclusion_signals.
    """

    SMALL_COMMERCIAL_PREMISES = "small_commercial_premises"
    RESIDENTIAL_COMMUNITY = "residential_community"
    PRIVATE_HOME = "private_home"


class ExclusionCategory(str, Enum):
    """Las 4 categorías de 'What Should Not Be Automated In V1' (source-excerpt.md)."""

    PARKING_OR_EV_CHARGER = "parking_or_ev_charger"
    INDUSTRIAL_OR_COMMERCIAL_KITCHEN = "industrial_or_commercial_kitchen"
    DETECTION_OR_SUPPRESSION_SYSTEM = "detection_or_suppression_system"
    LARGE_ACCOUNT_OR_SPECIAL_TERMS = "large_account_or_special_terms"


class EquipmentType(str, Enum):
    """Los 5 SKUs de pricing_table.csv (item_name es constante entre regiones)."""

    POWDER_6KG = "powder_6kg"
    CO2_2KG = "co2_2kg"
    CO2_5KG = "co2_5kg"
    PVC_SIGN_07 = "pvc_sign_07"
    CO2_SIGN_07 = "co2_sign_07"


class ExclusionSignal(BaseModel):
    """Una señal de exclusión encontrada en el texto libre, con su evidencia.

    evidence permite auditar por qué se escaló un caso sin tener que releer
    el comment completo (ver transcript-excerpt.md: Elena quiere ver "qué
    regla aplicó y por qué rechazó algo").
    """

    category: ExclusionCategory
    evidence: str = Field(
        description="Fragmento del comment que dispara esta señal de exclusión."
    )


class EquipmentItem(BaseModel):
    """Un conteo exacto de equipo que el cliente ya indicó (no estimado)."""

    equipment_type: EquipmentType
    quantity: int = Field(gt=0)


class ExclusionCheck(BaseModel):
    """Salida del nodo de clasificación por exclusión (src/classify.py).

    signals une señales de dos fuentes: lo que el LLM detectó en el texto
    (ExtractedFields.exclusion_signals) y lo que se detecta directo de campos
    estructurados del CRM (crm_fields.large_account, business_type crudo).
    excluded es explícito en vez de inferirse de "signals no vacía" porque
    es más legible en el output de la demo.
    """

    excluded: bool
    signals: list[ExclusionSignal] = Field(default_factory=list)


class MissingField(str, Enum):
    """Datos mínimos según source-excerpt.md ('Required Data' y la regla de
    private_home en 'Simple Calculation Rules'). Los combinados con _OR_
    reflejan que el negocio acepta cualquiera de las dos formas de dar el dato
    (conteo exacto siempre sirve como alternativa a estimar por m2/plantas).
    """

    EMAIL = "email"
    CLIENT_NAME = "client_name"
    REGION = "region"
    BUSINESS_TYPE = "business_type"
    SURFACE_AREA_OR_EQUIPMENT_COUNTS = "surface_area_or_equipment_counts"
    FLOOR_COUNT_OR_EQUIPMENT_COUNTS = "floor_count_or_equipment_counts"
    EQUIPMENT_COUNTS = "equipment_counts"


class CompletenessCheck(BaseModel):
    """Salida del nodo de completitud (src/completeness.py)."""

    complete: bool
    missing_fields: list[MissingField] = Field(default_factory=list)


class ExtractedFields(BaseModel):
    """Salida del nodo de extracción (src/extract.py): comments -> estructura.

    Alcance deliberadamente angosto: solo hechos que viven en el texto libre.
    Los campos administrativos (email, client_name, region, request_type,
    client_type) ya están estructurados en el JSON del CRM y los lee node 3
    directo de ahí, sin pasar por el LLM.
    """

    business_type: Optional[BusinessType] = Field(
        default=None,
        description=(
            "Tipo de negocio inferido del comment, limitado a las 3 categorías "
            "cotizables. None si el comment no da para inferir ninguna de las 3 "
            "(incluye casos que son en realidad una categoría excluida)."
        ),
    )
    surface_area_m2: Optional[float] = Field(
        default=None,
        gt=0,
        description="Superficie en m2 mencionada en el comment, para small_commercial_premises.",
    )
    floor_count: Optional[int] = Field(
        default=None,
        gt=0,
        description="Número exacto de plantas mencionado en el comment, para residential_community.",
    )
    has_elevator: Optional[bool] = Field(
        default=None,
        description=(
            "True/False solo si el comment lo indica explícitamente. "
            "None si no se menciona o queda ambiguo (no asumir False por defecto)."
        ),
    )
    exact_equipment_counts: list[EquipmentItem] = Field(
        default_factory=list,
        description=(
            "Conteos exactos de equipo que el cliente ya indicó, limitados a los "
            "5 tipos de EquipmentType. Lista vacía significa que no dio conteos "
            "exactos (dispara estimación por m2/plantas en quote.py)."
        ),
    )
    exclusion_signals: list[ExclusionSignal] = Field(
        default_factory=list,
        description="Señales de exclusión encontradas en el comment, cada una con su evidencia.",
    )


class QuoteLine(BaseModel):
    """Una línea del presupuesto, calculada a partir de la pricing_table regional."""

    equipment_type: EquipmentType
    item_code: str
    item_name: str
    quantity: int = Field(gt=0)
    unit_price_eur: float = Field(ge=0)
    line_total_eur: float = Field(ge=0)
    basis: str = Field(
        description=(
            "Explicación humana de cómo se calculó esta línea, ej. "
            "'estimado: 120 m2 / 50 = 3 (redondeo arriba)' o "
            "'conteo exacto informado por cliente'."
        )
    )


class QuotePreview(BaseModel):
    """Salida del nodo de cálculo (src/quote.py) para un caso automatable."""

    request_id: str
    region: str
    business_type: BusinessType
    lines: list[QuoteLine]
    total_eur: float = Field(ge=0)
    estimated: bool = Field(
        description="True si alguna línea vino de estimación por m2/plantas en vez de conteo exacto."
    )
    disclaimer: Optional[str] = Field(
        default=None,
        description="Texto obligatorio cuando estimated=True: presupuesto es estimación sujeta a revisión técnica.",
    )


class Decision(str, Enum):
    """Las 3 rutas posibles de un request, según README ("Expected Demo")."""

    AUTOMATABLE = "automatable"
    NEEDS_INFO = "needs_info"
    MANUAL_REVIEW = "manual_review"


class QuoteResult(BaseModel):
    """Artefacto final del pipeline (nodo 5, src/package_output.py).

    La forma depende de decision: solo uno de quote_preview / client_message
    / commercial_message queda poblado, según la ruta tomada. reason_codes es
    la versión corta y machine-readable (para logs/auditoría); los mensajes
    son la versión en prosa para mandarle a una persona.
    """

    request_id: str
    decision: Decision
    reason_codes: list[str] = Field(default_factory=list)
    quote_preview: Optional[QuotePreview] = None
    client_message: Optional[str] = None
    commercial_message: Optional[str] = None
