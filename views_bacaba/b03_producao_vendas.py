from datetime import date
import pandas as pd
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


def render():
    st.markdown("### 🥛 Produção de Leite & Vendas")
    st.caption("Lançamento por turno (4h / 16h), frequência de ordenha e divisão entre padaria, cooperativa e descarte.")

    with st.form("form_bacaba_producao", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        data_reg = c1.date_input("Data", value=date.today())
        turno = c2.selectbox("Turno", ["4h (Manhã)", "16h (Tarde)", "Total do Dia"])
        ordenhas = c3.selectbox("Ordenhas no dia", [2, 1], index=0)

        c4, c5, c6, c7 = st.columns(4)
        litros_total = c4.number_input("Total (L) *", min_value=0.0, step=5.0, value=0.0)
        litros_pad = c5.number_input("Padaria (R$ 3,50)", min_value=0.0, step=5.0, value=0.0)
        litros_coop = c6.number_input("Cooperativa (R$ 1,50)", min_value=0.0, step=5.0, value=0.0)
        litros_desc = c7.number_input("Descarte/Carência (L)", min_value=0.0, step=1.0, value=0.0)

        if st.form_submit_button("Registrar Produção", use_container_width=True, type="primary"):
            if litros_total <= 0:
                st.error("Informe um volume total maior que zero.")
            elif (litros_pad + litros_coop + litros_desc) > litros_total + 0.01:
                st.warning("A soma de padaria + cooperativa + descarte ultrapassou o total informado; confira antes de depender do fechamento.")
            else:
                ok, msg = salvar_registro(
                    "bacaba_producao_leite",
                    {
                        "data_registro": data_reg,
                        "turno": turno,
                        "ordenhas_dia": int(ordenhas),
                        "litros_total": float(litros_total),
                        "litros_padaria": float(litros_pad),
                        "litros_cooperativa": float(litros_coop),
                        "litros_descarte": float(litros_desc),
                    },
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

    df = listar_tabela("bacaba_producao_leite")
    if df.empty:
        st.info(f"Referência inicial: **{PARAMETROS_BACABA['producao_diaria_ref']:.0f} L/dia**.")
    else:
        total_l = pd.to_numeric(df.get("litros_total", 0), errors="coerce").fillna(0).sum()
        rec = (
            pd.to_numeric(df.get("litros_padaria", 0), errors="coerce").fillna(0) * PARAMETROS_BACABA["preco_padaria"]
            + pd.to_numeric(df.get("litros_cooperativa", 0), errors="coerce").fillna(0) * PARAMETROS_BACABA["preco_cooperativa"]
        ).sum()
        m1, m2 = st.columns(2)
        m1.metric("Litros Acumulados", f"{total_l:,.1f} L".replace(",", "X").replace(".", ",").replace("X", "."))
        m2.metric("Receita Estimada", f"R$ {rec:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        st.dataframe(df, use_container_width=True, hide_index=True)

