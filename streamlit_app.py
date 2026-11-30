"""Classifica Incêndio PA — protótipo funcional 0.1 para Streamlit Community Cloud."""
from __future__ import annotations
import json
from datetime import datetime
import streamlit as st
from rules import OCCUPATIONS, SOURCES, summarize

st.set_page_config(page_title="Classifica Incêndio PA", page_icon="🧯", layout="centered")
st.markdown("""<style>
.block-container{max-width:850px;padding-top:1.6rem}
div.stButton>button[kind=primary]{border-radius:9px}
.small-note{font-size:0.85rem;color:#64748b}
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
        ("area", "Qual é a área construída total (m²)?", "positive_float"),
        ("floors", "Quantos pavimentos possui a edificação?", "floors"),
        ("height", "Qual é a altura normativa da edificação (m)?", "height"),
        ("mixed", "Existem ocupações secundárias de outro tipo?", "yesno"),
    ]
    if a.get("mixed") == "Sim":
        steps.extend([
            ("secondary_occupation", "Qual é a ocupação secundária?", "occupation"),
            ("secondary_area", "Quantos m² são ocupados pela atividade secundária?", "secondary_area"),
        ])
    count = int(a.get("floors", 0) or 0)
    if count > 0:
        for i in range(1, min(count, 30) + 1):
            steps.append((f"floor_{i}_pop", f"Qual é a população do pavimento {i}?", "population"))
    steps.append(("has_rooms", "Deseja avaliar saídas mínimas de ambientes específicos?", "yesno"))
    if a.get("has_rooms") == "Sim":
        steps.append(("room_count", "Quantos ambientes deseja avaliar?", "rooms"))
        for i in range(1, min(int(a.get("room_count", 0) or 0), 30) + 1):
            steps.append((f"room_{i}_pop", f"Qual é a população do ambiente {i}?", "population"))
    steps.append(("_result", "Relatório preliminar", "result"))
    return steps


def controls(kind: str, key: str, current):
    if kind == "text":
        return st.text_input("Nome", value=current or "", label_visibility="collapsed", key=f"input_{key}")
    if kind == "scenario":
        choices = ["Nova edificação", "Edificação existente"]
        return st.radio("Tipo", choices, index=choices.index(current) if current in choices else 0,
                        label_visibility="collapsed", key=f"input_{key}")
    if kind == "occupation":
        choices = list(OCCUPATIONS)
        return st.radio("Ocupação", choices, index=choices.index(current) if current in choices else 0,
                        label_visibility="collapsed", key=f"input_{key}")
    if kind == "yesno":
        choices = ["Não", "Sim"]
        return st.radio("Resposta", choices, index=choices.index(current) if current in choices else 0,
                        horizontal=True, label_visibility="collapsed", key=f"input_{key}")
    if kind in ("positive_float", "secondary_area", "height"):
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
                               help="Informe 0 somente se a população ainda for desconhecida.")
    return None


def valid(key, kind, val, a):
    if kind == "text" and not str(val).strip():
        return "Informe o nome da edificação."
    if kind in ("positive_float", "height") and float(val) <= 0:
        return "Informe um valor maior que zero."
    if kind == "secondary_area":
        if float(val) <= 0:
            return "Informe a área da ocupação secundária."
        if float(val) > float(a.get("area", 0)):
            return "A área secundária não pode superar a área total."
    return None


st.title("🧯 Classifica Incêndio PA")
st.caption("Assistente de classificação e pré-dimensionamento quantitativo | Protótipo 0.1")
st.info("A ferramenta não verifica plantas, distâncias reais, localização dos equipamentos ou conformidade global. Regras e condições especiais exigem validação do responsável técnico.")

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
        data=json.dumps({"versao": "0.1", "respostas": st.session_state.answers}, ensure_ascii=False, indent=2),
        file_name="estudo_classifica_incendio.json", mime="application/json", use_container_width=True)
    st.markdown("---")
    st.caption("Base: IT 01/I, IT 02/IV, IT 03/I e IT 05/I do CBMPA. Consulte sempre a vigência e as exceções normativas.")

answers = st.session_state.answers
steps = get_steps(answers)
step = min(st.session_state.step, len(steps)-1)
st.session_state.step = step
key, question, kind = steps[step]
st.progress(step / max(1, len(steps)-1))
st.caption(f"Etapa {step+1} de {len(steps)}")
st.subheader(question)

if kind != "result":
    if key == "occupation":
        st.caption("O CNAE auxilia no enquadramento, mas a classificação deve considerar o uso efetivo.")
    if key == "height":
        st.caption("Use a altura definida pela norma; não presuma altura = quantidade de pavimentos × pé-direito.")
    if kind == "population":
        st.caption("A classificação de risco depende da população. Zero será tratado como informação pendente.")
    value = controls(kind, key, answers.get(key))
    left, right = st.columns(2)
    with left:
        if st.button("← Voltar", disabled=step==0, use_container_width=True):
            st.session_state.step -= 1
            st.rerun()
    with right:
        if st.button("Continuar →", type="primary", use_container_width=True):
            err = valid(key, kind, value, answers)
            if err:
                st.error(err)
            else:
                answers[key] = value
                # Descartar dados dependentes quando sua estrutura muda.
                if key == "floors":
                    for k in list(answers):
                        if k.startswith("floor_") and k.endswith("_pop") and int(k.split("_")[1]) > int(value):
                            answers.pop(k)
                if key == "room_count":
                    for k in list(answers):
                        if k.startswith("room_") and k.endswith("_pop") and int(k.split("_")[1]) > int(value):
                            answers.pop(k)
                st.session_state.step = min(step+1, len(get_steps(answers))-1)
                st.rerun()
else:
    report = summarize(answers)
    a, b, c = st.columns(3)
    a.metric("Divisão", report["divisao"] or "Pendente")
    b.metric("Carga (MJ/m²)", str(report["carga_referencia_MJ_m2"] or "Pendente"))
    c.metric("Risco", report["risco"] or "Pendente")
    st.write(f"**População calculada:** {report['populacao_total'] if report['populacao_total'] is not None else 'Pendente'}")
    st.write("### Saídas por pavimento — Tabela A6")
    st.dataframe(report["populacao_por_pavimento"], use_container_width=True, hide_index=True)
    if report["ambientes"]:
        st.write("### Saídas por ambiente — Tabela A6")
        st.dataframe(report["ambientes"], use_container_width=True, hide_index=True)
    st.caption("A Tabela A6 fornece o número mínimo para ambiente, setor ou pavimento, segundo população. Não determina automaticamente o número de escadas ou de descargas finais.")
    st.write("### Outros parâmetros")
    st.write(f"**Perfil de risco à vida:** {report['perfil_risco_vida'] or 'Pendente'}")
    limits = report["limites_caminhamento_saida_m"]
    st.write("**Saídas de emergência:** " + (f"{limits['uma_direcao']} m (uma direção) / {limits['duas_direcoes']} m (duas direções)" if limits["uma_direcao"] else "Consultar IT 05 para o perfil aplicável"))
    st.write("**Distância máxima até extintor:** " + (f"{report['limite_caminhamento_extintor_m']} m" if report["limite_caminhamento_extintor_m"] else "Pendente"))
    st.write("**Saídas verticais e descarga final:** pendentes de avaliação normativa específica.")
    st.write("### Pendências e ressalvas")
    for note in report["alertas"]:
        st.warning(note)
    st.write("### Fontes")
    for item in SOURCES.values():
        st.caption("• " + item)
    st.caption("Catálogo oficial: https://www.bombeiros.pa.gov.br/instrucoes-tecnicas/")
    st.download_button("📥 Baixar relatório JSON", json.dumps(report, ensure_ascii=False, indent=2),
                       file_name="relatorio_classifica_incendio_pa.json", mime="application/json", use_container_width=True)
    st.download_button("📥 Baixar relatório TXT", "CLASSIFICA INCÊNDIO PA — RELATÓRIO PRELIMINAR\n" +
                       f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n" +
                       json.dumps(report, ensure_ascii=False, indent=2),
                       file_name="relatorio_classifica_incendio_pa.txt", mime="text/plain", use_container_width=True)
    if st.button("← Corrigir respostas", use_container_width=True):
        st.session_state.step = max(0, step-1)
        st.rerun()
