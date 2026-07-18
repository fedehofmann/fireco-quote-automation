"""Orquestador del pipeline (ver CLAUDE.md, sección "Arquitectura").

Encadena los 5 nodos en un flujo fijo y determinístico. Sin lógica de
negocio acá - cada decisión vive en su nodo; este archivo solo define el
orden y pasa los datos de uno al siguiente. quote.py solo se llama cuando la
ruta es automatable (los otros nodos ya garantizan que hay datos suficientes
para calcular en ese caso).
"""

from src.step02_classify import check_exclusions
from src.step03_completeness import check_completeness
from src.step01_extract import extract_fields
from src.models import Decision, QuoteResult
from src.step05_package_output import decide, package_output
from src.step04_quote import build_quote


def run_pipeline(crm_request: dict) -> QuoteResult:
    extracted = extract_fields(crm_request["request"]["comments"]) # Nodo 1
    exclusion = check_exclusions(extracted, crm_request) # Nodo 2
    completeness = check_completeness(extracted, crm_request) # Nodo 3
    decision = decide(exclusion, completeness) # Nodo 4 (quote)

    quote = build_quote(extracted, crm_request) if decision == Decision.AUTOMATABLE else None# Nodo 4 (quote) 

    return package_output(crm_request, decision, exclusion, completeness, quote)
