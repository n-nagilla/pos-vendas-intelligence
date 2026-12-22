from datetime import date
import pandas as pd
import streamlit as st
from data.bacaba_db import listar_tabela, salvar_registro


def _aplicar_estilo_cadastro():
    st.markdown(
        """
        <style>
            .bacaba-sec-header {
                display: flex;
                flex-wrap: wrap;
                justify-content: space-between;
                align-items: center;
                gap: 12px;
                padding: 18px 22px;
                border-radius: 18px;
                background: rgba(15, 23, 34, 0.88);
                border: 1px solid rgba(148, 163, 184, 0.16);
                margin-bottom: 14px;
            }
            .bacaba-sec-title {
                margin: 0;
                font-size: 1.35rem;
                font-weight: 800;
                color: #f8fafc;
            }
            .bacaba-sec-sub {
                margin: 4px 0 0 0;
                font-size: 0.88rem;
                color: #94a3b8;
            }

            /* Botões primários em esmeralda (inclui formSubmit) */
            button[kind="primary"],
            [data-testid="stBaseButton-primary"],
            div[data-testid="stForm"] button,
            div[data-testid="stForm"] [data-testid="stBaseButton-formSubmit"] {
                background: linear-gradient(135deg, #059669 0%, #10b981 60%, #34d399 100%) !important;
                color: #04120c !important;
                border: none !important;
                border-radius: 12px !important;
                font-weight: 800 !important;
                box-shadow: 0 10px 22px rgba(16, 185, 129, 0.24) !important;
            }

            /* Mini card do formulário */
            div[data-testid="stForm"] {
                background: rgba(13, 20, 30, 0.94) !important;
                border: 1px solid rgba(52, 211, 153, 0.30) !important;
                border-radius: 18px !important;
                padding: 20px 22px !important;
                box-shadow: 0 20px 48px rgba(0, 0, 0, 0.45) !important;
                margin-bottom: 18px !important;
            }

            div[data-testid="stForm"] .stTextInput input,
            div[data-testid="stForm"] .stTextArea textarea,
            div[data-testid="stForm"] div[data-baseweb="select"] > div {
                background-color: rgba(8, 13, 20, 0.92) !important;
                color: #f8fafc !important;
                border: 1px solid rgba(148, 163, 184, 0.24) !important;
                border-radius: 12px !important;
            }

            /* Cartões individuais dos animais */
            .animal-card {
                height: 100%;
                padding: 16px 18px;
                border-radius: 16px;
                background: rgba(15, 23, 34, 0.88);
                border: 1px solid rgba(148, 163, 184, 0.16);
                box-shadow: 0 14px 30px rgba(0, 0, 0, 0.28);
                transition: border-color 0.15s ease, transform 0.15s ease;
            }
            .animal-card:hover {
                border-color: rgba(52, 211, 153, 0.42);
                transform: translateY(-2px);
            }
            .animal-top {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 8px;
                margin-bottom: 8px;
            }
            .animal-brinco {
                font-size: 0.78rem;
                font-weight: 800;
                letter-spacing: 0.05em;
                color: #34d399;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(52, 211, 153, 0.28);
                padding: 3px 9px;
                border-radius: 999px;
            }
            .animal-status {
                font-size: 0.74rem;
                font-weight: 700;
                color: #e2e8f0;
                background: rgba(148, 163, 184, 0.14);
                padding: 3px 9px;
                border-radius: 999px;
            }
            .animal-nome {
                font-size: 1.05rem;
                font-weight: 700;
                color: #f8fafc;
                margin: 2px 0 6px 0;
            }
            .animal-meta {
                font-size: 0.84rem;
                color: #94a3b8;
                line-height: 1.45;
            }
            .animal-obs {
                margin-top: 8px;
                padding-top: 8px;
                border-top: 1px solid rgba(148, 163, 184, 0.12);
                font-size: 0.80rem;
                color: #cbd5e1;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _formatar_data_br(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return "—"
    dt = pd.to_datetime(valor, errors="coerce")
    if pd.isna(dt):
        return str(valor)
    return dt.strftime("%d/%m/%Y")


def render():
    _aplicar_estilo_cadastro()

    if "bacaba_mostrar_form_cadastro" not in st.session_state:
        st.session_state["bacaba_mostrar_form_cadastro"] = False

    col_tit, col_btn = st.columns([4.5, 1.5])
    with col_tit:
        st.markdown(
            """
            <div class="bacaba-sec-header">
                <div>
                    <h3 class="bacaba-sec-title">🐄 Cadastro do Rebanho</h3>
                    <p class="bacaba-sec-sub">Ficha individual por brinco, categoria, raça e status de manejo.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_btn:
        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        rotulo_btn = "✖ Fechar" if st.session_state["bacaba_mostrar_form_cadastro"] else "＋ Cadastrar"
        if st.button(rotulo_btn, use_container_width=True, type="primary", key="btn_toggle_cadastro"):
            st.session_state["bacaba_mostrar_form_cadastro"] = not st.session_state["bacaba_mostrar_form_cadastro"]
            st.rerun()

    # Mini card de cadastro (só aparece ao clicar em Cadastrar)
    if st.session_state["bacaba_mostrar_form_cadastro"]:
        st.markdown("#### Novo Animal")
        with st.form("form_bacaba_rebanho_card", clear_on_submit=True):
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
            data_nasc = c6.date_input("Nascimento / Entrada", value=date.today(), format="DD/MM/YYYY")

            obs = st.text_area("Observações", placeholder="Lote, origem, histórico...", height=72)

            b_salvar, b_cancelar = st.columns([2, 1])
            salvar = b_salvar.form_submit_button("Salvar Animal", use_container_width=True)
            cancelar = b_cancelar.form_submit_button("Cancelar", use_container_width=True)

            if cancelar:
                st.session_state["bacaba_mostrar_form_cadastro"] = False
                st.rerun()

            if salvar:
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
                            "observacoes": obs or None,
                        },
                        conflito_coluna="brinco",
                    )
                    (st.success if ok else st.warning)(msg)
                    st.session_state["bacaba_mostrar_form_cadastro"] = False
                    st.rerun()

    # Filtros rápidos para PC e celular
    df = listar_tabela("bacaba_animais")
    if df.empty:
        st.info("Nenhum animal cadastrado ainda. Clique em **＋ Cadastrar** para adicionar o primeiro.")
        return

    f1, f2 = st.columns([2.5, 1.5])
    busca = f1.text_input("Buscar por brinco ou nome", placeholder="Ex.: 5737-CF ou Pavana").strip().lower()
    opcoes_status = sorted(df["status"].dropna().unique().tolist()) if "status" in df.columns else []
    status_filtro = f2.selectbox("Status", ["Todos"] + opcoes_status)

    if busca:
        mask = (
            df.get("brinco", pd.Series("", index=df.index)).astype(str).str.lower().str.contains(busca, na=False)
            | df.get("nome", pd.Series("", index=df.index)).astype(str).str.lower().str.contains(busca, na=False)
        )
        df = df[mask]

    if status_filtro != "Todos" and "status" in df.columns:
        df = df[df["status"] == status_filtro]

    if df.empty:
        st.warning("Nenhum animal encontrado com esse filtro.")
        return

    # Grade de cartões (2 colunas no desktop; empilha naturalmente no celular)
    registros = df.to_dict("records")
    for i in range(0, len(registros), 2):
        cols = st.columns(2)
        for j, row in enumerate(registros[i : i + 2]):
            brinco_txt = row.get("brinco") or "Sem brinco"
            nome_txt = row.get("nome") or "Sem apelido"
            cat_txt = row.get("categoria") or "—"
            raca_txt = row.get("raca") or "Girolando"
            status_txt = row.get("status") or "Ativo"
            nasc_txt = _formatar_data_br(row.get("data_nascimento"))
            obs_raw = row.get("observacoes")
            obs_html = f'<div class="animal-obs">📝 {obs_raw}</div>' if obs_raw else ""

            with cols[j]:
                st.markdown(
                    f"""
                    <div class="animal-card">
                        <div class="animal-top">
                            <span class="animal-brinco">🏷️ {brinco_txt}</span>
                            <span class="animal-status">{status_txt}</span>
                        </div>
                        <div class="animal-nome">{nome_txt}</div>
                        <div class="animal-meta">
                            <strong>Categoria:</strong> {cat_txt}<br>
                            <strong>Raça:</strong> {raca_txt} • <strong>Entrada/Nasc.:</strong> {nasc_txt}
                        </div>
                        {obs_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
