"""Classifica Incêndio PA v0.2: regras determinísticas e escopo quantitativo.

Base consultada: IT 01 Parte I (Tabelas 3, 4, 4D e 4E),
IT 05 Parte I (Tabelas A6, A7, A9, A11, A12; itens 6.5.2-6.5.8)
e IT 03 Parte I (extintores). Não substitui o responsável técnico.
"""
from __future__ import annotations
from typing import Optional
from math import ceil

OCCUPATIONS = {
    "E-1 — Ensino superior / salas de aula": {"division": "E-1", "fire_load": 300, "profile": "a2", "activity": "Ensino"},
    "D-1 — Administração / escritórios": {"division": "D-1", "fire_load": 700, "profile": None, "activity": "Administração"},
    "F-1 — Bibliotecas / arquivos": {"division": "F-1", "fire_load": 2000, "profile": None, "activity": "Biblioteca/arquivo"},
    "D-4 — Laboratório em geral": {"division": "D-4", "fire_load": 300, "profile": None, "activity": "Laboratório"},
    "D-4 — Laboratório químico (hipótese)": {"division": "D-4", "fire_load": 500, "profile": None, "activity": "Laboratório químico"},
    "Outra ocupação — exige enquadramento técnico": {"division": None, "fire_load": None, "profile": None, "activity": "Outra"},
}

SOURCES = {
    "it01": "IT 01 – Parte I, Tabelas 3, 4, 4D e 4E (matriz de risco e medidas exigidas)",
    "it02": "IT 02 – Parte IV, Anexo A (carga de incêndio por atividade)",
    "it05": "IT 05 – Parte I, Tabelas A6, A7, A9, A11 e A12 (saídas, larguras, escadas)",
    "it03": "IT 03 – Parte I (proteção por extintores)",
}
SOURCE_URLS = {
    "it01": "https://www.bombeiros.pa.gov.br/wp-content/uploads/2021/04/IT-01-PARTE-I-EXIGENCIAS-DAS-MEDIDAS-DE-SEGURANCA-CONTRA-INCENDIO-E-EMERGENCIAS-1.pdf",
    "it05": "https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-05-Parte-I.pdf",
    "catalog": "https://www.bombeiros.pa.gov.br/instrucoes-tecnicas/",
}

MEASURE_NAMES = [
    "Extintores", "Hidrantes ou mangotinhos", "Chuveiros automáticos",
    "Detecção automática", "Alarme de incêndio", "Saídas de emergência",
    "Iluminação de emergência", "Sinalização de emergência", "Brigada de incêndio",
    "Segurança estrutural", "Controle de acabamento e revestimento (CMAR)",
    "Compartimentação vertical", "Compartimentação horizontal", "Acesso de viaturas",
    "Brigada profissional", "Programa de segurança (PSIE)", "Plano de emergência",
    "Controle de fumaça", "SPDA",
]


def fire_risk(population: Optional[int], load: Optional[float]) -> Optional[str]:
    if population is None or load is None or population <= 0 or load < 0:
        return None
    if load > 1200 or population > 1000:
        return "Alto"
    if load > 300 or population > 500:
        return "Médio"
    return "Baixo"


def exits_table_a6(population: Optional[int]) -> Optional[int]:
    """Saídas HORIZONTAIS: ambientes, setores ou pavimentos; NÃO é contagem de escadas."""
    if population is None or population <= 0:
        return None
    return 1 if population <= 50 else 2 if population <= 500 else 3 if population <= 1000 else 4


def max_walk_extinguisher(risk: Optional[str]) -> Optional[int]:
    return {"Baixo": 25, "Médio": 20, "Alto": 15}.get(risk)


def max_walk_exit(profile: Optional[str]) -> dict[str, Optional[int]]:
    # Tabela A7; outros perfis permanecem sem carga automática até parametrização.
    if profile == "a2":
        return {"uma_direcao": 25, "duas_direcoes": 60}
    return {"uma_direcao": None, "duas_direcoes": None}


def secondary_percentage(total_area: Optional[float], secondary_area: Optional[float]) -> Optional[float]:
    if total_area is None or secondary_area is None or total_area <= 0 or secondary_area < 0:
        return None
    return 100 * secondary_area / total_area


def height_band(height: Optional[float], floors: int) -> Optional[str]:
    if floors == 1:
        return "Térrea"
    if height is None or height <= 0:
        return None
    if height <= 6:
        return "H ≤ 6 m"
    if height <= 12:
        return "6 < H ≤ 12 m"
    if height <= 30:
        return "12 < H ≤ 30 m"
    return "H > 30 m"


def stair_type(profile: Optional[str], height: Optional[float], floors: int) -> dict:
    """Tipo básico conforme IT 05/I Tabela A12. NÃO calcula quantidade de escadas."""
    src = "IT 05 – Parte I, Tabela A12"
    if floors <= 1:
        return {"tipo": "Não aplicável a edificação térrea", "sigla": None, "status": "Não aplicável", "fonte": src}
    if profile is None or height is None or height <= 0:
        return {"tipo": "Pendente: perfil de risco e altura", "sigla": None, "status": "Pendente", "fonte": src}
    family = profile[:1].lower()
    # coluna a = a1..a4, coluna b = b1..b4; demais perfis exigem especificação ci/cii/ciii.
    limits = {"a": (6, 30), "b": (6, 12), "e": (6, 12)}
    if family not in limits:
        return {"tipo": "Pendente de enquadramento detalhado do perfil", "sigla": None, "status": "Pendente", "fonte": src}
    open_limit, protected_limit = limits[family]
    if height <= open_limit:
        return {"tipo": "Escada aberta (não enclausurada)", "sigla": "AB", "status": "Condicionada", "fonte": src,
                "observacao": "Nota 1 da Tabela A12: exige condições de gerenciamento e verificação de caminhamento/acessibilidade."}
    if height <= protected_limit:
        return {"tipo": "Escada protegida", "sigla": "EP", "status": "Referência normativa", "fonte": src,
                "observacao": "Verificar requisitos da caixa de escada e das portas na IT 05."}
    return {"tipo": "Escada à prova de fumaça", "sigla": "PF", "status": "Referência normativa", "fonte": src,
            "observacao": "Tabela A12 admite alternativas construtivas (antecâmara, pressurização ou externa) sob condições específicas."}


def horizontal_width_total(pop: Optional[int], profile: Optional[str]) -> Optional[float]:
    """Largura calculada TOTAL em m para rota horizontal; não distribui por porta.

    IT 05/I Tabela A9: a2 = 3,6 mm/pessoa; acesso mínimo geral 1,20m.
    """
    if pop is None or pop <= 0 or profile != "a2":
        return None
    return round(max(1.2, pop * 3.6 / 1000), 2)


def vertical_width_simultaneous(pop: Optional[int], floors: int, profile: Optional[str]) -> Optional[float]:
    """Largura global de referência em metros (IT 05/I 6.5.7 e Tabela A11).

    Considera somente perfil a2 e abandono simultâneo; não reparte entre escadas.
    """
    if profile != "a2" or pop is None or pop <= 0 or floors < 2:
        return None
    # Tabela A11: a2, 1 a 10 ou mais andares.
    mm_per_person = [4.55, 4.00, 3.60, 3.25, 3.00, 2.75, 2.55, 2.40, 2.25, 2.10][min(floors, 10)-1]
    return round(max(1.2, pop * mm_per_person / 1000), 2)


def _item(name: str, status: str, citation: str, detail: str = "") -> dict:
    return {"medida": name, "situacao": status, "base": citation, "observacao": detail}


def required_systems(division: Optional[str], area: Optional[float], height: Optional[float],
                     floors: int, risk: Optional[str], mixed: bool = False, basement: bool = False) -> dict:
    """Matriz explícita para Tabela 4 (pequenos), 4D e 4E; outros grupos pendentes."""
    result = {n: _item(n, "Pendente", "IT 01 – Parte I", "Enquadramento não parametrizado") for n in MEASURE_NAMES}
    if division is None or area is None or height is None or area <= 0 or height < 0 or floors < 1:
        return {"tabela": "Pendente", "medidas": list(result.values()), "observacoes": ["Informe ocupação, área e altura normativa."]}
    if mixed:
        return {"tabela": "Ocupação mista — analisar exigências mais rigorosas", "medidas": list(result.values()),
                "observacoes": ["A regra de ocupação mista e suas exceções precisam ser verificadas antes de definir a lista global."]}
    group = division[0]
    small = area <= 750 and height <= 12
    notes = []
    if small and group in "DE":
        table = "IT 01/I, Tabela 4 — área ≤ 750 m² e altura ≤ 12 m"
        for name in ["Extintores", "Saídas de emergência", "Iluminação de emergência", "Sinalização de emergência"]:
            result[name] = _item(name, "Exigido", table)
        for name in ["Hidrantes ou mangotinhos", "Chuveiros automáticos", "Detecção automática", "Alarme de incêndio",
                     "Brigada de incêndio", "Segurança estrutural", "SPDA", "Compartimentação vertical", "Compartimentação horizontal"]:
            result[name] = _item(name, "Não indicado na tabela-base", table, "Outras condições podem modificar a exigência")
        result["Plano de emergência"] = _item("Plano de emergência", "Condicional" if group == "E" else "Não indicado na tabela-base",
                                              table, "Grupo E: indicado quando população superior a 250" if group == "E" else "")
        notes.append("A Tabela 4 não dispensa verificações relacionadas a ocupações especiais, subsolos e riscos específicos.")
    elif group in "DE":
        table = "IT 01/I, Tabela 4E" if group == "E" else "IT 01/I, Tabela 4D"
        base = ["Extintores", "Hidrantes ou mangotinhos", "Alarme de incêndio", "Saídas de emergência",
                "Iluminação de emergência", "Sinalização de emergência", "Brigada de incêndio", "Segurança estrutural",
                "Controle de acabamento e revestimento (CMAR)"]
        for name in base:
            result[name] = _item(name, "Exigido", table)
        for name in ["Chuveiros automáticos", "Detecção automática"]:
            result[name] = _item(name, "Exigido" if height > 30 else "Não indicado na tabela-base", table,
                                 "A exigência pode ser alterada por condições especiais e ocupações subsidiárias")
        result["Compartimentação vertical"] = _item("Compartimentação vertical", "Condicional" if height > 12 else "Não indicado na tabela-base", table,
            "Grupo E entre 12–30 m: Nota 1 (escadas, fachadas e selagens de shafts/dutos); acima de 30 m: Nota 2" if group == "E" else "Grupo D: consultar Nota 3 e alternativas")
        result["Acesso de viaturas"] = _item("Acesso de viaturas", "Condicional", table,
                                             "A tabela exige verificação do acesso/portão e das notas específicas, sem determinar geometria")
        if group == "E":
            result["Plano de emergência"] = _item("Plano de emergência", "Exigido", table)
            result["Programa de segurança (PSIE)"] = _item("Programa de segurança (PSIE)",
                "Exigido" if risk in ("Médio", "Alto") else "Não indicado na condição atual" if risk == "Baixo" else "Condicional",
                table, "Nota 6: exigido para risco médio ou alto")
            result["Brigada profissional"] = _item("Brigada profissional", "Condicional" if height > 30 else "Não indicado na tabela-base",
                table, "Nota 5: dimensionamento conforme IT 08 – Parte II" if height > 30 else "")
            result["Controle de fumaça"] = _item("Controle de fumaça", "Condicional" if height > 60 else "Não indicado na tabela-base",
                table, "Nota 7: acima de 60 m" if height > 60 else "")
        else:
            result["SPDA"] = _item("SPDA", "Exigido", table)
            result["Compartimentação horizontal"] = _item("Compartimentação horizontal", "Condicional" if floors > 1 else "Não indicado na tabela-base",
                table, "Notas 1 e 2: existem possibilidades de substituição por outras proteções")
            result["Alarme de incêndio"] = _item("Alarme de incêndio", "Exigido" if height > 12 else "Condicional",
                table, "Nota 4: abaixo/até 12 m, exige caso rotas horizontais ultrapassem 20 m" if height <= 12 else "")
            result["Brigada profissional"] = _item("Brigada profissional", "Condicional" if height > 30 else "Não indicado na tabela-base",
                table, "Nota 7: observar IT 08 – Parte II" if height > 30 else "")
            result["Plano de emergência"] = _item("Plano de emergência", "Condicional" if height > 30 else "Não indicado na tabela-base", table)
            result["Programa de segurança (PSIE)"] = _item("Programa de segurança (PSIE)", "Condicional" if height > 30 else "Não indicado na tabela-base", table)
            result["Controle de fumaça"] = _item("Controle de fumaça", "Condicional" if height > 60 else "Não indicado na tabela-base", table)
        notes.append("Exigências da tabela-base não equivalem a dimensionamento dos sistemas.")
    else:
        return {"tabela": "Outras tabelas específicas da IT 01/I", "medidas": list(result.values()),
                "observacoes": ["Para a divisão selecionada, a matriz ainda não foi digitalizada: não inferir exigências do Grupo D ou E."]}
    if basement:
        notes.append("Subsolo informado: consultar Tabela 5 da IT 01 e condições específicas; pode haver medidas adicionais.")
        # Conservar exigências confirmadas e evitar falsas dispensa em presença de subsolo.
        for name, item in result.items():
            if item["situacao"] in ("Não indicado na tabela-base", "Não indicado na condição atual"):
                item["situacao"] = "Condicional"
                item["observacao"] = (item["observacao"] + "; " if item["observacao"] else "") + "Verificar exigências adicionais de subsolo"
    return {"tabela": table, "medidas": list(result.values()), "observacoes": notes}


def summarize(answers: dict) -> dict:
    occ_label = answers.get("occupation")
    occ = OCCUPATIONS.get(occ_label, {})
    division = occ.get("division")
    floors = int(answers.get("floors") or 0)
    floor_pops = [int(answers.get(f"floor_{i}_pop") or 0) for i in range(1, floors + 1)]
    population = sum(floor_pops) if floor_pops and all(x > 0 for x in floor_pops) else None
    area = float(answers.get("area") or 0)
    height = float(answers.get("height") or 0)
    mixed = answers.get("mixed") == "Sim"
    secondary = OCCUPATIONS.get(answers.get("secondary_occupation"), {}) if mixed else None
    secondary_area = float(answers.get("secondary_area") or 0) if mixed else None
    percent = secondary_percentage(area, secondary_area) if mixed else None
    load = occ.get("fire_load")
    risk = fire_risk(population, load) if not mixed else None
    profile_status = "Pendente"
    profile = None
    if occ.get("profile") == "a2":
        if answers.get("profile_check") == "Sim — condições do perfil a2 confirmadas":
            profile, profile_status = "a2", "Declarado pelo usuário — verificar tecnicamente"
        elif answers.get("profile_check") == "Ainda não sei":
            profile, profile_status = "a2", "Referência preliminar (não confirmada)"
    # Demais ocupações: não forçar perfil a2 por default.
    if answers.get("profile_manual") == "a2 — perfil estabelecido pelo responsável":
        profile, profile_status = "a2", "Informado pelo usuário — confirmar critérios IT 05"
    group = division[0] if division else ""
    matrix = required_systems(division, area, height, floors, risk, mixed, answers.get("basement") == "Sim")
    stairs = stair_type(profile, height, floors)
    if mixed:
        stairs["status"] = "Pendente"
        stairs["observacao"] = "Ocupação mista exige avaliar o perfil mais desfavorável e compartimentação."
        stairs["tipo"] = "Pendente de avaliação dos usos mistos"
        stairs["sigla"] = None
    room_count = int(answers.get("room_count") or 0) if answers.get("has_rooms") == "Sim" else 0
    rooms = []
    for i in range(1, room_count + 1):
        p = int(answers.get(f"room_{i}_pop") or 0)
        rooms.append({"ambiente": i, "populacao": p, "saidas_horizontais_minimas_A6": exits_table_a6(p),
                      "largura_total_referencia_m": horizontal_width_total(p, profile),
                      "barra_antipanico": "Verificar exigência e exceções" if p > 100 else "Conforme portas e uso"})
    levels = []
    for i, p in enumerate(floor_pops, 1):
        levels.append({"pavimento": i, "populacao": p, "saidas_horizontais_minimas_A6": exits_table_a6(p),
                       "largura_total_referencia_m": horizontal_width_total(p, profile),
                       "barra_antipanico": "Verificar exigência e exceções" if p > 100 else "Conforme portas e uso"})
    if floors > 1:
        vertical_count = "Pendente: depende do abandono, distâncias, independência das rotas e IT 05, itens 6.5.2–6.5.4"
    else:
        vertical_count = "Não aplicável — edificação térrea"
    width_stairs = None
    if answers.get("evacuation") == "Simultâneo" and floors > 1:
        width_stairs = vertical_width_simultaneous(population, floors, profile)
    warnings = []
    if mixed:
        warnings.append("Ocupação mista: a maior carga não foi atribuída automaticamente ao edifício; sistemas exigidos aguardam enquadramento dos usos.")
        if percent is not None:
            warnings.append(f"Ocupação secundária: {percent:.2f}% da área; verificar regra dos 10% e limite de 930 m² e suas condições.")
    if population is None:
        warnings.append("População incompleta: matriz de risco e larguras dependem de informação válida.")
    if profile is None:
        warnings.append("Perfil de risco à vida não validado: tipo de escada, caminhamentos e larguras específicas ficam pendentes.")
    elif "preliminar" in profile_status:
        warnings.append("Perfil a2 de referência ainda não confirmado: validar características dos ocupantes e evolução do incêndio.")
    if floors > 1:
        warnings.append("A Tabela A6 dimensiona saídas horizontais por ambiente/pavimento. Não representa número de escadas nem descargas finais.")
    if height > 30:
        warnings.append("Edificação alta: podem existir exigências e condições especiais não parametrizadas no MVP.")
    for note in matrix["observacoes"]:
        warnings.append(note)
    return {
        "versao": "0.2", "nome": answers.get("name", ""), "tipo_estudo": answers.get("scenario", ""),
        "ocupacao": occ_label, "divisao": division, "carga_referencia_MJ_m2": load, "risco": risk,
        "area_m2": area, "altura_normativa_m": height, "classe_altura": height_band(height, floors),
        "pavimentos": floors, "populacao_total": population, "populacao_por_pavimento": levels,
        "ambientes": rooms, "ocupacao_mista": mixed,
        "uso_secundario": answers.get("secondary_occupation") if mixed else None,
        "percentual_uso_secundario": percent,
        "perfil_risco_vida": profile, "status_perfil": profile_status,
        "limites_caminhamento_saida_m": max_walk_exit(profile),
        "limite_caminhamento_extintor_m": max_walk_extinguisher(risk),
        "escada_tipo": stairs, "numero_escadas": vertical_count,
        "largura_vertical_total_referencia_m": width_stairs,
        "descarga_final": "Dimensionamento específico de população e larguras; quantidade não inferida automaticamente da A6",
        "sistemas": matrix, "alertas": warnings, "fontes": SOURCES,
        "urls_normas": SOURCE_URLS,
        "escopo": "Pré-dimensionamento quantitativo: sem análise geométrica e sem aprovação pelo CBMPA.",
    }
