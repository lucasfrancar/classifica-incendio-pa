"""Classifica Incêndio PA — versão 0.2 para Streamlit Community Cloud."""
from __future__ import annotations
import json
from datetime import datetime
import streamlit as st
from rules import OCCUPATIONS, SOURCES, SOURCE_URLS, summarize

st.set_page_config(page_title="Classifica Incêndio PA", page_icon="🧯", layout="wide")
st.markdown("""<style>
.block-container{max-width:1100px;padding-top:1.5rem;padding-bottom:3rem}
div.stButton>button[kind=primary]{border-radius:9px}
div[data-testid="stMetric"]{background:rgba(100,120,140,.08);padding:12px;border-radius:12px}
</style>""", unsafe_allow_html=True)

if "answers" not in st.session_state:
    st.session_state.answers = {}
if "step" not in st.session_state:
    st.session_state.step = 0


def get_steps(a: dict) -> list[tuple[str, str, str]]:
    steps = [
        ("name", "Qual é o nome da edificação?", "text"),
        ("scenario", "Qual será o tipo de estudo?", "scenario"),
        ("occupation", "Qual é a ocupação predominante?", "occupation"),
        ("area", "Qual é a área construída total (m²)?", "area"),
        ("floors", "Quantos pavimentos possui a edificação?", "floors"),
        ("height", "Qual é a altura normativa da edificação (m)?", "height"),
        ("basement", "Existe subsolo na edificação?", "yesno"),
        ("mixed", "Existem ocupações secundárias de outro tipo?", "yesno"),
    ]
    if a.get("mixed") == "Sim":
        steps.extend([
            ("secondary_occupation", "Qual é a ocupação secundária?", "occupation"),
            ("secondary_area", "Quantos m² são ocupados pela atividade secundária?", "secondary_area"),
        ])
    floors = min(int(a.get("floors") or 0), 30)
    for i in range(1, floors + 1):
        steps.append((f"floor_{i}_pop", f"Qual é a população do pavimento {i}?", "population"))
    steps.append(("has_rooms", "Deseja avaliar saídas mínimas de ambientes específicos?", "yesno"))
    if a.get("has_rooms") == "Sim":
        steps.append(("room_count", "Quantos ambientes deseja avaliar?", "rooms"))
        for i in range(1, min(int(a.get("room_count") or 0), 30) + 1):
            steps.append((f"room_{i}_pop", f"Qual é a população do ambiente {i}?", "population"))
    if a.get("occupation", "").startswith("E-1") and a.get("mixed") != "Sim":
        steps.append(("profile_check", "O perfil a2 (ocupantes despertos, familiarizados e desenvolvimento moderado do fogo) corresponde ao caso?", "profile_e1"))
    else:
        steps.append(("profile_manual", "Há um perfil de risco à vida já fundamentado tecnicamente?", "profile_manual"))
    if floors > 1:
        steps.append(("evacuation", "Qual a estratégia prevista de abandono vertical?", "evacuation"))
    steps.append(("_result", "Relatório quantitativo preliminar", "result"))
    return steps


def radio(key: str, label: str, options: list[str], current: str | None):
    return st.radio(label, options, index=options.index(current) if current in options else 0,
                    key=f"input_{key}", label_visibility="collapsed")


def controls(kind: str, key: str, current):
    if kind == "text":
        return st.text_input("Nome", value=current or "", label_visibility="collapsed", key=f"input_{key}")
    if kind == "scenario":
        return radio(key, "Tipo", ["Nova edificação", "Edificação existente"], current)
    if kind == "occupation":
        return radio(key, "Ocupação", list(OCCUPATIONS), current)
    if kind == "yesno":
        return radio(key, "Resposta", ["Não", "Sim"], current)
    if kind == "profile_e1":
        return radio(key, "Perfil", ["Ainda não sei", "Sim — condições do perfil a2 confirmadas", "Não — necessário outro perfil"], current)
    if kind == "profile_manual":
        return radio(key, "Perfil", ["Ainda não definido", "a2 — perfil estabelecido pelo responsável"], current)
    if kind == "evacuation":
        return radio(key, "Estratégia", ["Não definida", "Simultâneo", "Faseado"], current)
    if kind in ("area", "secondary_area", "height"):
        return st.number_input("Valor", min_value=0.0, max_value=1000000.0,
                               value=float(current) if current is not None else 0.0,
                               step=1.0, label_visibility="collapsed", key=f"input_{key}")
    if kind == "floors":
        return st.number_input("Pavimentos", min_value=1, max_value=30,
                               value=int(current) if current is not None else 2, step=1,
                               label_visibility="collapsed", key=f"input_{key}")
    if kind == "rooms":
        return st.number_input("Ambientes", min_value=1, max_value=30,
                               value=int(current) if current is not None else 1, step=1,
                               label_visibility="collapsed", key=f"input_{key}")
    if kind == "population":
        return st.number_input("Pessoas", min_value=0, max_value=100000,
                               value=int(current) if current is not None else 0, step=1,
                               label_visibility="collapsed", key=f"input_{key}",
                               help="0 = dado não conhecido; não gera conformidade presumida.")
    return None


def valid(key: str, kind: str, val, a: dict):
    if kind == "text" and not str(val).strip():
        return "Informe o nome da edificação."
    if kind in ("area", "height") and float(val) <= 0 and not (key == "height" and int(a.get("floors", 0)) == 1):
        return "Informe um valor maior que zero."
    if kind == "secondary_area":
        if float(val) <= 0:
            return "Informe a área da ocupação secundária."
        if float(val) > float(a.get("area", 0)):
            return "A área secundária não pode superar a área total."
    return None


st.title("🧯 Classifica Incêndio PA")
st.caption("Assistente de classificação e pré-dimensionamento quantitativo | Protótipo 0.2")
st.info("A aplicação fornece quantitativos e limites normativos, mas não escolhe posições de portas, escadas, hidrantes, extintores ou luminárias. Não substitui a análise do responsável técnico.")

with st.sidebar:
    st.header("Estudo")
    if st.button("Iniciar novo estudo", use_container_width=True):
        st.session_state.answers = {}
        st.session_state.step = 0
        st.rerun()
    upload = st.file_uploader("Importar estudo (.json)", type="json", key="import_study")
    if upload is not None and st.button("Carregar arquivo", use_container_width=True):
        try:
            obj = json.loads(upload.getvalue().decode("utf-8"))
            loaded = obj.get("respostas", obj)
            if not isinstance(loaded, dict):
                raise ValueError("Formato de respostas inválido")
            st.session_state.answers = loaded
            st.session_state.step = 0
            st.rerun()
        except Exception as exc:
            st.error(f"Arquivo inválido: {exc}")
    st.download_button("Baixar respostas (.json)",
        data=json.dumps({"versao": "0.2", "respostas": st.session_state.answers}, ensure_ascii=False, indent=2),
        file_name="estudo_classifica_incendio.json", mime="application/json", use_container_width=True)
    st.divider()
    st.caption("Fontes: IT 01/I, IT 02/IV, IT 03/I, IT 05/I do CBMPA. Exigências de outras divisões e usos mistos devem ser conferidas.")

answers = st.session_state.answers
steps = get_steps(answers)
step = min(st.session_state.step, len(steps)-1)
st.session_state.step = step
key, question, kind = steps[step]
st.progress(step / max(1, len(steps)-1))
st.caption(f"Etapa {step + 1} de {len(steps)}")
st.subheader(question)

if kind != "result":
    hints = {
        "occupation": "O CNAE orienta, mas a ocupação depende do uso efetivo.",
        "height": "Use a altura normativa da IT; não multiplique automaticamente pavimentos × pé-direito.",
        "profile_e1": "O perfil a2 da Tabela A4 é referência para escolas, mas precisa corresponder ao uso real.",
        "profile_manual": "A seleção de a2 para outros usos só deve ocorrer se houver enquadramento fundamentado.",
        "evacuation": "A largura global para abandono simultâneo pode ser calculada no perfil a2; a quantidade de escadas não será inventada.",
    }
    if kind == "population":
        st.caption("Informe a população estimada/calculada. Zero será tratado como dado não disponível.")
    elif key in hints:
        st.caption(hints[key])
    value = controls(kind, key, answers.get(key))
    back, forward = st.columns(2)
    with back:
        if st.button("← Voltar", disabled=step == 0, use_container_width=True):
            st.session_state.step -= 1
            st.rerun()
    with forward:
        if st.button("Continuar →", type="primary", use_container_width=True):
            error = valid(key, kind, value, answers)
            if error:
                st.error(error)
            else:
                old_value = answers.get(key)
                answers[key] = value
                if key == "floors":
                    for k in list(answers):
                        if k.startswith("floor_") and k.endswith("_pop") and int(k.split("_")[1]) > int(value):
                            answers.pop(k)
                if key == "room_count":
                    for k in list(answers):
                        if k.startswith("room_") and k.endswith("_pop") and int(k.split("_")[1]) > int(value):
                            answers.pop(k)
                if key == "occupation" and old_value != value:
                    answers.pop("profile_check", None)
                    answers.pop("profile_manual", None)
                if key == "mixed" and old_value != value:
                    answers.pop("profile_check", None)
                    answers.pop("profile_manual", None)
                st.session_state.step = min(step + 1, len(get_steps(answers))-1)
                st.rerun()
else:
    report = summarize(answers)
    st.subheader("1. Classificação")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Divisão", report["divisao"] or "Pendente")
    m2.metric("Carga", f"{report['carga_referencia_MJ_m2']} MJ/m²" if report["carga_referencia_MJ_m2"] is not None else "Pendente")
    m3.metric("Risco", report["risco"] or "Pendente")
    m4.metric("População", report["populacao_total"] or "Pendente")
    st.caption(f"Área: {report['area_m2']:g} m² | Altura: {report['altura_normativa_m']:g} m | Faixa: {report['classe_altura'] or 'Pendente'}")

    st.subheader("2. Quantidade mínima de saídas horizontais")
    st.markdown("**Por pavimento — Tabela A6**")
    st.dataframe(report["populacao_por_pavimento"], use_container_width=True, hide_index=True)
    if report["ambientes"]:
        st.markdown("**Por ambiente — Tabela A6**")
        st.dataframe(report["ambientes"], use_container_width=True, hide_index=True)
    st.caption("Larguras indicadas são totais de referência para perfil a2 (IT 05/I, Tabela A9), não larguras de cada porta. Quantidade de saídas horizontais não equivale ao número de escadas.")

    st.subheader("3. Escadas e abandono")
    stair = report["escada_tipo"]
    st.write(f"**Tipo de escada:** {stair['tipo']}" + (f" (**{stair['sigla']}**)" if stair.get("sigla") else ""))
    st.caption(f"Fundamento: {stair['fonte']} | Situação: {stair['status']}")
    if stair.get("observacao"):
        st.caption(stair["observacao"])
    st.write(f"**Número de escadas:** {report['numero_escadas']}")
    if report["largura_vertical_total_referencia_m"] is not None:
        st.write(f"**Largura vertical total de referência (abandono simultâneo): {report['largura_vertical_total_referencia_m']:.2f} m**")
        st.caption("IT 05/I 6.5.7 e Tabela A11: largura global. Não divide o valor entre escadas e não valida redundância nem descarga.")
    st.write(f"**Descarga final:** {report['descarga_final']}")
    st.write(f"**Perfil de risco à vida:** {report['perfil_risco_vida'] or 'Pendente'} — {report['status_perfil']}")
    distance = report["limites_caminhamento_saida_m"]
    if distance["uma_direcao"] is not None:
        st.write(f"**Caminhamentos de referência:** {distance['uma_direcao']} m (uma direção) / {distance['duas_direcoes']} m (duas direções).")
        st.caption("Valores sem acréscimos por proteção. O aplicativo não mede percursos nem verifica independência das rotas.")

    st.subheader("4. Equipamentos e medidas exigidas")
    matrix = report["sistemas"]
    st.caption(f"Base principal: {matrix['tabela']}")
    st.dataframe(matrix["medidas"], use_container_width=True, hide_index=True)
    ext = report["limite_caminhamento_extintor_m"]
    st.write("**Extintores — distância máxima até o equipamento:** " + (f"{ext} m" if ext is not None else "Pendente"))
    st.caption("É distância máxima de caminhamento, não espaçamento obrigatório entre extintores.")

    st.subheader("5. Pendências e ressalvas")
    for note in report["alertas"]:
        st.warning(note)
    st.subheader("6. Referências normativas")
    for k, source in SOURCES.items():
        st.write("• " + source)
        if k in SOURCE_URLS:
            st.caption(SOURCE_URLS[k])
    st.caption("Catálogo: " + SOURCE_URLS["catalog"])
    st.download_button("📥 Baixar relatório JSON", json.dumps(report, ensure_ascii=False, indent=2),
                       file_name="relatorio_classifica_incendio_pa.json", mime="application/json", use_container_width=True)
    st.download_button("📥 Baixar relatório TXT", "CLASSIFICA INCÊNDIO PA — RELATÓRIO PRELIMINAR\n" +
                       f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n" +
                       json.dumps(report, ensure_ascii=False, indent=2),
                       file_name="relatorio_classifica_incendio_pa.txt", mime="text/plain", use_container_width=True)
    if st.button("← Corrigir respostas", use_container_width=True):
        st.session_state.step = max(0, step-1)
        st.rerun()
