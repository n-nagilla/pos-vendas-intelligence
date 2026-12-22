from datetime import date
import streamlit as st
from data.bacaba_db import listar_tabela, salvar_registro


def render():
    st.markdown("### 🐄 Cadastro do Rebanho & Categorias")
    st.caption("Cadastre vacas, novilhas, bezerros(as) e atualize status (Ativo, Morto, Vendido, Abatido).")

    with st.form("form_bacaba_rebanho", clear_on_submit=True):
        c1, c2 = st.columns(2)
        brinco = c1.text_input("Brinco / Código *", placeholder="Ex.: 1-9820-CF").strip()
        nome = c2.text_input("Nome / Apelido", placeholder="Ex.: Pavana preta grande").strip()

        c3, c4 = st.columns(2)
        categoria = c3.selectbox(
            "Categoria",
            ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerro(a)", "Touro/Rufião"],
        )
        raca = c4.text_input("Raça / Grau", value="Girolando").strip()

        c5, c6 = st.columns(2)
        status = c5.selectbox("Status", ["Ativo", "Morto", "Vendido", "Abatido"])
        data_nasc = c6.date_input("Nascimento / Entrada", value=date.today())

        obs = st.text_area("Observações", placeholder="Lote, origem, histórico...", height=72)
        if st.form_submit_button("Salvar Animal", use_container_width=True, type="primary"):
            if not brinco:
                st.error("Informe o brinco ou código.")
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
                        "observacoes": obs or None,
                    },
                    conflito_coluna="brinco",
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

    df = listar_tabela("bacaba_animais")
    if df.empty:
        st.info("Nenhum animal cadastrado ainda.")
    else:
        busca = st.text_input("Buscar por brinco ou nome", placeholder="Digite para filtrar...").strip().lower()
        if busca:
            mask = (
                df.get("brinco", "").astype(str).str.lower().str.contains(busca, na=False)
                | df.get("nome", "").astype(str).str.lower().str.contains(busca, na=False)
            )
            df = df[mask]
        st.dataframe(df, use_container_width=True, hide_index=True)
