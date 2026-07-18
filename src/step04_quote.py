"""Nodo de cálculo (nodo 4 del pipeline, ver CLAUDE.md).

Convierte ExtractedFields en un QuotePreview con líneas de precio, usando
pricing_table.csv. Determinístico, sin LLM.

Reglas (source-excerpt.md, "Simple Calculation Rules" y "Required Data"):
- Si el cliente dio conteos exactos, se usan esos conteos tal cual (para
  cualquier business_type, incluye private_home) y se agregan las señales
  correspondientes.
- Si no dio conteos exactos:
    - small_commercial_premises: 1 polvo 6kg cada 50 m2 (redondeo hacia
      arriba), 1 señal PVC por cada polvo 6kg, 1 CO2 2kg por defecto para el
      cuadro eléctrico, 1 señal CO2 por cada CO2.
    - residential_community: 1 polvo 6kg por planta, 1 señal PVC por cada
      polvo 6kg, 1 CO2 2kg por defecto para el cuadro eléctrico (+1 CO2 5kg
      si hay ascensor), 1 señal CO2 por cada CO2.
    - private_home nunca llega a este branch: completeness.py ya exige
      conteos exactos para este tipo, así que siempre entra por la rama de
      arriba.
  En este caso el preview queda marcado estimated=True con disclaimer.

Este nodo asume que el request ya pasó classify.py (no excluido) y
completeness.py (complete=True) - no vuelve a validar eso.

Devuelve un QuotePreview — que es la clase que definimos en models.py. Tiene:

   - Las líneas de cotización (lines) — cada una con el código de item, nombre, cantidad, precio unitario, subtotal, y el basis que explica cómo se calculó esa línea
   - El total en euros
   - Si es estimado o no (estimated)
   - El disclaimer si es estimado
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

from src.models import BusinessType, EquipmentItem, EquipmentType, ExtractedFields, QuoteLine, QuotePreview

_PRICING_TABLE_PATH = Path(__file__).resolve().parent.parent / "data" / "pricing_table.csv"

_M2_PER_POWDER_EXTINGUISHER = 50

_ESTIMATE_DISCLAIMER = (
    "Presupuesto estimado a partir de superficie/plantas informadas. "
    "Sujeto a revisión técnica antes de confirmar."
)

# item_name tal como aparece en pricing_table.csv (constante entre regiones).
_ITEM_NAME_BY_EQUIPMENT_TYPE = {
    EquipmentType.POWDER_6KG: "Extintor polvo 6kg",
    EquipmentType.CO2_2KG: "Extintor CO2 2kg",
    EquipmentType.CO2_5KG: "Extintor CO2 5kg",
    EquipmentType.PVC_SIGN_07: "Senal PVC 0.7",
    EquipmentType.CO2_SIGN_07: "Senal CO2 0.7",
}

# Qué señal corresponde a cada extintor ("1 PVC sign per powder 6kg", "1 CO2
# sign for each CO2 extinguisher" - aplica a CO2 2kg y CO2 5kg por igual).
_SIGN_FOR_EXTINGUISHER = {
    EquipmentType.POWDER_6KG: EquipmentType.PVC_SIGN_07,
    EquipmentType.CO2_2KG: EquipmentType.CO2_SIGN_07,
    EquipmentType.CO2_5KG: EquipmentType.CO2_SIGN_07,
} # Muchas veces los clientes especifican extintores pero se olvidan de las señales que son necesarias


def _load_pricing_table() -> dict[tuple[str, str], tuple[str, float]]:
    table = {}
    with open(_PRICING_TABLE_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            table[(row["region"], row["item_name"])] = (row["item_code"], float(row["unit_price_eur"]))
    return table


_PRICING_TABLE = _load_pricing_table()


def _lookup_price(region: str, equipment_type: EquipmentType) -> tuple[str, str, float]:
    item_name = _ITEM_NAME_BY_EQUIPMENT_TYPE[equipment_type]
    item_code, unit_price_eur = _PRICING_TABLE[(region, item_name)]
    return item_code, item_name, unit_price_eur


def _quantities_from_exact_counts(
    exact_equipment_counts: list[EquipmentItem],
) -> tuple[dict[EquipmentType, int], dict[EquipmentType, str]]:
    """Conteos tal cual los dio el cliente, más las señales correspondientes.

    Si el cliente ya incluyó una señal explícita (poco común en los ejemplos,
    pero posible), no la duplicamos con el auto-agregado.
    """
    quantities: dict[EquipmentType, int] = {}
    basis: dict[EquipmentType, str] = {}

    for item in exact_equipment_counts:
        quantities[item.equipment_type] = quantities.get(item.equipment_type, 0) + item.quantity
        basis[item.equipment_type] = "conteo exacto informado por cliente"

    for extinguisher_type, sign_type in _SIGN_FOR_EXTINGUISHER.items():
        if extinguisher_type in quantities and sign_type not in quantities: # Si ya la pidió explícitamente, no la agregamos denuevo
            quantities[sign_type] = quantities[extinguisher_type]
            basis[sign_type] = f"1 señal por cada {extinguisher_type.value} indicado por el cliente"

    return quantities, basis


def _quantities_for_small_commercial(
    surface_area_m2: float,
) -> tuple[dict[EquipmentType, int], dict[EquipmentType, str]]:
    powder_count = math.ceil(surface_area_m2 / _M2_PER_POWDER_EXTINGUISHER)

    return (
        {
            EquipmentType.POWDER_6KG: powder_count,
            EquipmentType.PVC_SIGN_07: powder_count, # 1 señal PVC por cada extintor de polvo 6kg (3 unidades)
            EquipmentType.CO2_2KG: 1, # Este viene por defecto
            EquipmentType.CO2_SIGN_07: 1, # Este también viene por defecto
        },
        {
            EquipmentType.POWDER_6KG: (
                f"estimado: {surface_area_m2:g} m2 / {_M2_PER_POWDER_EXTINGUISHER} "
                f"= {powder_count} (redondeo hacia arriba)"
            ),
            EquipmentType.PVC_SIGN_07: f"1 señal PVC por cada extintor de polvo 6kg ({powder_count} unidades)",
            EquipmentType.CO2_2KG: "1 CO2 2kg por defecto para el cuadro eléctrico",
            EquipmentType.CO2_SIGN_07: "1 señal CO2 por el extintor CO2 del cuadro eléctrico",
        },
    )


def _quantities_for_residential(
    floor_count: int, has_elevator: bool | None
) -> tuple[dict[EquipmentType, int], dict[EquipmentType, str]]:
    co2_count = 2 if has_elevator else 1 # "If the building has an elevator, add 1 CO2 extinguisher 5kg." --> esta es la señal de cuántos tienen que ser, pero no discrimina kilaje!

    quantities = {
        EquipmentType.POWDER_6KG: floor_count, # Un extintor de 6kg por cada piso
        EquipmentType.PVC_SIGN_07: floor_count, # Un PVC 0.7 por cada extintor, que a su vez depende del número de pisos
        EquipmentType.CO2_2KG: 1, # Un CO2 2kg por definición
        EquipmentType.CO2_SIGN_07: co2_count, # Un CO2 0.7 por cada extintor de CO2 (uno por definición + uno de 5kg por tener ascensor)
    }
    basis = {
        EquipmentType.POWDER_6KG: f"1 extintor de polvo 6kg por planta ({floor_count} plantas)",
        EquipmentType.PVC_SIGN_07: f"1 señal PVC por cada extintor de polvo 6kg ({floor_count} unidades)",
        EquipmentType.CO2_2KG: "1 CO2 2kg por defecto para el cuadro eléctrico",
        EquipmentType.CO2_SIGN_07: f"1 señal CO2 por cada extintor CO2 ({co2_count} unidades)",
    }

    if has_elevator:
        quantities[EquipmentType.CO2_5KG] = 1
        basis[EquipmentType.CO2_5KG] = "1 CO2 5kg adicional por tener ascensor" # Adicional por tener ascensor (CO2 5kg)

    return quantities, basis


def build_quote(extracted: ExtractedFields, crm_request: dict) -> QuotePreview: # Función principal del archivo
    region = crm_request["region"]

    if extracted.exact_equipment_counts: # Si el cliente ya provee el número exacto de equipos, retornamos equipo y cantidad
        quantities, basis = _quantities_from_exact_counts(extracted.exact_equipment_counts)
        estimated = False # No hay estimación por lo que devolvemos False el flag, útil para hacer el disclaimer más adelante
    
    elif extracted.business_type == BusinessType.SMALL_COMMERCIAL_PREMISES: # Si el cliente no da conteo exacto y cae dentro de esta categoría, se calcula en función de los m2
        quantities, basis = _quantities_for_small_commercial(extracted.surface_area_m2)
        estimated = True # Flag true
    
    elif extracted.business_type == BusinessType.RESIDENTIAL_COMMUNITY: # Si el cliente no da conteo exacto y cae dengtro de esta categoría, se calcula en función del número de pisos y de si tiene o no ascensor
        quantities, basis = _quantities_for_residential(extracted.floor_count, extracted.has_elevator)
        estimated = True # Flag true
    
    else:
        raise ValueError(
            f"build_quote llamado con datos insuficientes para cotizar (business_type={extracted.business_type}); "
            "esto no debería pasar si completeness.py ya marcó el caso como complete=True."
        ) # No debería suceder porque en el pipeline diseñado se supone que completeness filtró aquellos requests que no tenían la info necesaria para armar la cotización

    lines = []
    for equipment_type, quantity in quantities.items():
        item_code, item_name, unit_price_eur = _lookup_price(region, equipment_type)
        lines.append(
            QuoteLine(
                equipment_type=equipment_type,
                item_code=item_code,
                item_name=item_name,
                quantity=quantity,
                unit_price_eur=unit_price_eur,
                line_total_eur=round(quantity * unit_price_eur, 2),
                basis=basis[equipment_type],
            )
        )

    return QuotePreview(
        request_id=crm_request["request_id"],
        region=region,
        business_type=extracted.business_type,
        lines=lines,
        total_eur=round(sum(line.line_total_eur for line in lines), 2),
        estimated=estimated,
        disclaimer=_ESTIMATE_DISCLAIMER if estimated else None,
    )
