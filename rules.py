"""Regras verificadas nas ITs do CBMPA e hipóteses didáticas explícitas.

Versão 0.1: não faz análise geométrica nem comprova conformidade.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

OCCUPATIONS = {
    "E-1 — Ensino superior / salas de aula": {"division": "E-1", "fire_load": 300, "profile": "a2", "activity": "Ensino"},
    "D-1 — Administração / escritórios": {"division": "D-1", "fire_load": 700, "profile": None, "activity": "Administração"},
    "F-1 — Bibliotecas / arquivos": {"division": "F-1", "fire_load": 2000, "profile": None, "activity": "Biblioteca/arquivo"},
    "D-4 — Laboratório em geral": {"division": "D-4", "fire_load": 300, "profile": None, "activity": "Laboratório"},
    "D-4 — Laboratório químico (hipótese)": {"division": "D-4", "fire_load": 500, "profile": None, "activity": "Laboratório químico"},
    "Outra ocupação — exige enquadramento técnico": {"division": None, "fire_load": None, "profile": None, "activity": "Outra"},
}

SOURCES = {
    "risk": "IT 01 — Parte I, Tabela 3 (Matriz de Risco de Incêndio e Emergências)",
    "load": "IT 02 — Parte IV, Anexo A (carga de incêndio por atividade)",
    "exit": "IT 05 — Parte I, Tabela A6 (número mínimo de saídas de ambiente, setor ou pavimento)",
    "travel": "IT 05 — Parte I, Tabela A7 (perfil de risco à vida e caminhamento)",
    "ext": "IT 03 — Parte I, Tabela 1 (distância máxima percorrida até extintores)",
}


def fire_risk(population: Optional[int], load: Optional[float]) -> Optional[str]:
    if population is None or load is None or population <= 0 or load < 0:
        return None
    if load > 1200 or population > 1000:
        return "Alto"
    if load > 300 or population > 500:
        return "Médio"
    return "Baixo"


def exits_table_a6(population: Optional[int]) -> Optional[int]:
    """Requisito bruto da Tabela A6; não equivale automaticamente a escadas."""
    if population is None or population <= 0:
        return None
    if population <= 50:
        return 1
    if population <= 500:
        return 2
    if population <= 1000:
        return 3
    return 4


def max_walk_extinguisher(risk: Optional[str]) -> Optional[int]:
    return {"Baixo": 25, "Médio": 20, "Alto": 15}.get(risk)


def max_walk_exit(profile: Optional[str]) -> dict[str, Optional[int]]:
    if profile == "a2":
        return {"uma_direcao": 25, "duas_direcoes": 60}
    return {"uma_direcao": None, "duas_direcoes": None}


def secondary_percentage(total_area: Optional[float], secondary_area: Optional[float]) -> Optional[float]:
    if total_area is None or secondary_area is None or total_area <= 0 or secondary_area < 0:
        return None
    return 100.0 * secondary_area / total_area


def summarize(answers: dict) -> dict:
    occ_label = answers.get("occupation")
    occupation = OCCUPATIONS.get(occ_label, {})
    floors = int(answers.get("floors", 0) or 0)
    floor_pops = [int(answers.get(f"floor_{i}_pop", 0) or 0) for i in range(1, floors + 1)]
    population = sum(floor_pops) if floors and all(x > 0 for x in floor_pops) else None
    load = occupation.get("fire_load")
    has_secondary = answers.get("mixed") == "Sim"
    secondary = OCCUPATIONS.get(answers.get("secondary_occupation"), {}) if has_secondary else None
    area2 = float(answers.get("secondary_area") or 0) if has_secondary else 0
    percent = secondary_percentage(answers.get("area"), area2) if has_secondary else None
    notes = []
    if has_secondary:
        notes.append("Uso adicional informado: a classificação conjunta e as exigências da ocupação mista precisam de validação normativa. Não se adotou automaticamente uma carga de incêndio única para toda a edificação.")
        if percent is not None and percent > 10:
            notes.append("Uso adicional acima de 10% da área: verificar Decreto Estadual 2.247/2022, art. 7º, e as exceções aplicáveis.")
    if population is None:
        notes.append("População por pavimento incompleta: risco e dimensionamento populacional pendentes.")
    if load is None:
        notes.append("Atividade fora do catálogo inicial: carga de incêndio deve ser determinada pela IT 02.")
    if has_secondary:
        notes.append("Risco global não calculado automaticamente em ocupação mista: requer análise das regras de enquadramento.")
    risk = None if has_secondary else fire_risk(population, load)
    profile = occupation.get("profile") if not has_secondary else None
    if profile == "a2":
        notes.append("Perfil a2 é referência inicial para E-1; confirmar características reais da ocupação e condições da Tabela A7.")
    else:
        notes.append("Perfil de risco à vida ainda não parametrizado para esse caso; consultar IT 05 — Parte I.")
    room_count = int(answers.get("room_count", 0) or 0) if answers.get("has_rooms") == "Sim" else 0
    rooms = [{"ambiente": i, "populacao": int(answers.get(f"room_{i}_pop", 0) or 0), "saidas_minimas_A6": exits_table_a6(int(answers.get(f"room_{i}_pop", 0) or 0))} for i in range(1, room_count + 1)]
    floor_rows = [{"pavimento": i, "populacao": floor_pops[i-1], "saidas_minimas_A6": exits_table_a6(floor_pops[i-1])} for i in range(1, floors+1)]
    return {
        "nome": answers.get("name", ""), "tipo_estudo": answers.get("scenario", ""),
        "ocupacao": occ_label, "divisao": occupation.get("division"),
        "carga_referencia_MJ_m2": load, "risco": risk,
        "area_m2": answers.get("area"), "altura_normativa_m": answers.get("height"),
        "pavimentos": floors, "populacao_total": population, "populacao_por_pavimento": floor_rows,
        "ambientes": rooms, "uso_secundario": answers.get("secondary_occupation") if has_secondary else None,
        "percentual_uso_secundario": percent,
        "perfil_risco_vida": profile, "limites_caminhamento_saida_m": max_walk_exit(profile),
        "limite_caminhamento_extintor_m": max_walk_extinguisher(risk),
        "numero_escadas": "Pendente de dimensionamento normativo específico (não inferido da Tabela A6)",
        "saidas_finais_edificacao": "Pendente de dimensionamento normativo específico",
        "alertas": notes, "fontes": SOURCES,
        "escopo": "Classificação e requisitos quantitativos preliminares, sem verificação espacial ou aprovação pelo CBMPA."
    }
