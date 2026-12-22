from datetime import date, timedelta
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


def render():
    st.markdown("### 🧬 Reprodução, Partos & Secagem")
    st.caption("Registre IATF/cobertura, parições com nome/sexo da cria e janela de secagem (60 dias).")

    aba1, aba2, aba3 = st.tabs(["IATF / Cobertura", "Partos & Crias", "Secagem (60d)"])

    with aba1:
        with st.form("form_bacaba_repro", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            brinco = c1.text_input("Brinco da vaca *").strip()
            tipo = c2.selectbox("Tipo", ["IATF", "Cobertura", "Repasse"])
            data_ev = c3.date_input("Data do evento", value=date.today())

            c4, c5, c6 = st.columns(3)
            touro = c4.text_input("Touro / Sêmen", placeholder="Ex.: Girolando / Código").strip()
            diag = c5.selectbox("Diagnóstico", ["Pendente", "Prenhe", "Vazia"])
            previsao = c6.date_input("Previsão de parto", value=date.today() + timedelta(days=283))

            if st.form_submit_button("Salvar Reprodução", use_container_width=True, type="primary"):
                if not brinco:
                    st.error("Informe o brinco da vaca.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_reproducao",
                        {
                            "brinco": brinco,
                            "tipo": tipo,
                            "data_evento": data_ev,
                            "touro_semen": touro or None,
                            "diagnostico": diag,
                            "previsao_parto": previsao,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.rerun()

        df_r = listar_tabela("bacaba_reproducao")
        if not df_r.empty:
            st.dataframe(df_r, use_container_width=True, hide_index=True)

    with aba2:
        with st.form("form_bacaba_parto", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            mae = c1.text_input("Brinco da mãe *").strip()
            data_parto = c2.date_input("Data da parição", value=date.today())
            sexo = c3.selectbox("Sexo da cria", ["Fêmea", "Macho"])

            c4, c5, c6 = st.columns(3)
            nome_cria = c4.text_input("Nome da cria", placeholder="Ex.: DUQUESA").strip()
            brinco_cria = c5.text_input("Brinco da cria").strip()
            facilidade = c6.selectbox("Facilidade", ["Normal", "Auxiliada", "Distocia"])

            if st.form_submit_button("Salvar Parto", use_container_width=True, type="primary"):
                if not mae:
                    st.error("Informe o brinco da mãe.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_partos",
                        {
                            "brinco_mae": mae,
                            "data_parto": data_parto,
                            "sexo_cria": sexo,
                            "nome_cria": nome_cria or None,
                            "brinco_cria": brinco_cria or None,
                            "facilidade": facilidade,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.rerun()

        df_p = listar_tabela("bacaba_partos")
        if not df_p.empty:
            st.dataframe(df_p, use_container_width=True, hide_index=True)

    with aba3:
        with st.form("form_bacaba_secagem", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            brinco_s = c1.text_input("Brinco da vaca *").strip()
            data_sec = c2.date_input("Data da secagem", value=date.today())
            dias_desc = c3.number_input("Dias descanso", min_value=30, max_value=120, value=PARAMETROS_BACABA["descanso_secagem_dias"])

            c4, c5 = st.columns(2)
            prev_parto = c4.date_input("Previsão de parto", value=date.today() + timedelta(days=60))
            lote_pp = c5.text_input("Lote pré-parto", value="Secas / Pré-parto").strip()

            if st.form_submit_button("Salvar Secagem", use_container_width=True, type="primary"):
                if not brinco_s:
                    st.error("Informe o brinco da vaca.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_secagem",
                        {
                            "brinco": brinco_s,
                            "data_secagem": data_sec,
                            "dias_descanso": int(dias_desc),
                            "previsao_parto": prev_parto,
                            "lote_pre_parto": lote_pp or None,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.rerun()

        df_s = listar_tabela("bacaba_secagem")
        if not df_s.empty:
            st.dataframe(df_s, use_container_width=True, hide_index=True)

