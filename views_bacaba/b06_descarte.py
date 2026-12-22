from datetime import date
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


def render():
    st.markdown("### ⚖️ Descarte & Abate")
    st.caption(f"Controle de saída de animais (referência de idade/descarte: ~{PARAMETROS_BACABA['descarte_idade_anos']} anos).")

    with st.form("form_bacaba_descarte", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        brinco = c1.text_input("Brinco / Código *").strip()
        motivo = c2.selectbox(
            "Motivo",
            ["Idade / baixa produtividade", "Repetidora de cio", "Sanitário / mastite", "Cascos / locomoção", "Outro"],
        )
        data_saida = c3.date_input("Data de saída", value=date.today())

        c4, c5, c6 = st.columns(3)
        peso_kg = c4.number_input("Peso (kg)", min_value=0.0, step=10.0, value=0.0)
        valor_venda = c5.number_input("Valor de venda (R$)", min_value=0.0, step=100.0, value=0.0)
        destino = c6.selectbox("Destino", ["Venda", "Abate"])

        if st.form_submit_button("Registrar Descarte", use_container_width=True, type="primary"):
            if not brinco:
                st.error("Informe o brinco ou código.")
            else:
                ok, msg = salvar_registro(
                    "bacaba_descarte",
                    {
                        "brinco": brinco,
                        "motivo": motivo,
                        "data_saida": data_saida,
                        "peso_kg": float(peso_kg) if peso_kg > 0 else None,
                        "valor_venda": float(valor_venda) if valor_venda > 0 else None,
                        "destino": destino,
                    },
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

    df = listar_tabela("bacaba_descarte")
    if df.empty:
        st.info("Nenhum descarte ou abate registrado.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

