from datetime import date
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


def render():
    st.markdown("### 🌱 Pastos, Nutrição & Sanidade")
    st.caption(
        f"18 ha em {PARAMETROS_BACABA['piquetes']} piquetes de Mombaça (sem silagem) • "
        "Dieta: milho, farelo de soja, núcleo e sal mineral."
    )

    with st.form("form_bacaba_sanidade", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        brinco = c1.text_input("Brinco / Lote *", placeholder="Ex.: 1-9820-CF ou Lote 1").strip()
        tipo = c2.selectbox("Ocorrência", ["Vacina", "Mastite", "CCS/CMT", "Cascos", "Manejo/Piquete", "Tratamento"])
        data_ev = c3.date_input("Data", value=date.today())

        c4, c5 = st.columns(2)
        produto = c4.text_input("Produto / Piquete", placeholder="Ex.: Piquete 04 • Entrada manual").strip()
        carencia = c5.number_input("Carência de leite (dias)", min_value=0, max_value=60, value=0)

        obs = st.text_area("Observações", placeholder="Altura de entrada/saída, dose, manutenção de ordenha...", height=72)
        if st.form_submit_button("Registrar Ocorrência", use_container_width=True, type="primary"):
            if not brinco:
                st.error("Informe o brinco ou lote.")
            else:
                ok, msg = salvar_registro(
                    "bacaba_sanidade",
                    {
                        "brinco": brinco,
                        "tipo_evento": tipo,
                        "data_evento": data_ev,
                        "produto": produto or None,
                        "carencia_dias": int(carencia),
                        "observacoes": obs or None,
                    },
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

    df = listar_tabela("bacaba_sanidade")
    if df.empty:
        st.info("Nenhum registro de sanidade ou manejo ainda.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

