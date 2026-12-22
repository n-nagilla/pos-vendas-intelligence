from datetime import date
import streamlit as st
from data.bacaba_db import listar_tabela, salvar_registro


def render():
    st.markdown("### 🐄 Cadastro do Rebanho")
    st.caption("Ficha individual por brinco/nome, categoria, raça e status de vida/saída.")

    with st.form("form_bacaba_animal", clear_on_submit=True):
        c1, c2 = st.columns(2)
        brinco = c1.text_input("Brinco / Código *", placeholder="Ex.: 1-9820-CF").strip()
        nome = c2.text_input("Nome / Apelido", placeholder="Ex.: Pavana preta grande").strip()

        c3, c4 = st.columns(2)
        categoria = c3.selectbox(
            "Categoria",
            ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerro(a)", "Touro/Rufião"],
        )
        raca = c4.text_input("Raça / Grau de sangue", value="Girolando").strip()

        c5, c6 = st.columns(2)
        status = c5.selectbox("Status", ["Ativo", "Morto", "Vendido", "Abatido"])
        data_nasc = c6.date_input("Data de nascimento / entrada", value=date.today())

        observacoes = st.text_area("Observações", placeholder="Origem, histórico ou observação de campo", height=76)
        submitted = st.form_submit_button("Salvar Animal", use_container_width=True, type="primary")

        if submitted:
            if not brinco:
                st.error("Informe o brinco ou código do animal.")
            else:
                ok, msg = salvar_registro(
                    "bacaba_animais",
                    {
                        "brinco": brinco,
                        "nome": nome or None,
                        "categoria": categoria,
                        "raca": raca or "Girolando",
                        "status": status,
                        "data_nascimento": data_nasc,
                        "observacoes": observacoes or None,
                    },
                    conflito_coluna="brinco",
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

    st.markdown("#### Rebanho Cadastrado")
    df = listar_tabela("bacaba_animais")
    if df.empty:
        st.info("Nenhum animal cadastrado ainda. Use o formulário acima para adicionar.")
    else:
        filtro_status = st.multiselect(
            "Filtrar por status",
            options=sorted(df["status"].dropna().unique().tolist()) if "status" in df.columns else [],
            default=None,
        )
        if filtro_status and "status" in df.columns:
            df = df[df["status"].isin(filtro_status)]
        st.dataframe(df, use_container_width=True, hide_index=True)

