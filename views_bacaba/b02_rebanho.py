from datetime import date
import pandas as pd
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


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

            div[data-testid="stForm"] {
                background: rgba(13, 20, 30, 0.94) !important;
                border: 1px solid rgba(52, 211, 153, 0.30) !important;
                border-radius: 18px !important;
                padding: 20px 22px !important;
                box-shadow: 0 20px 48px rgba(0, 0, 0, 0.45) !important;
                margin-bottom: 18px !important;
            }

            .animal-card {
                padding: 16px 18px;
                border-radius: 16px 16px 0 0;
                background: rgba(15, 23, 34, 0.92);
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-bottom: none;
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

            .ficha-hero {
                padding: 20px 24px;
                border-radius: 18px;
                background: rgba(15, 23, 34, 0.92);
                border: 1px solid rgba(52, 211, 153, 0.28);
                margin-bottom: 16px;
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


def _filtrar_por_brinco(df: pd.DataFrame, brinco: str, colunas: list[str]) -> pd.DataFrame:
    if df.empty:
        return df
    alvo = str(brinco).strip().lower()
    mask = pd.Series(False, index=df.index)
    for col in colunas:
        if col in df.columns:
            mask = mask | (df[col].astype(str).str.strip().str.lower() == alvo)
    return df[mask]


def _render_detalhe_animal(animal: dict):
    brinco = str(animal.get("brinco") or "")
    nome = animal.get("nome") or "Sem apelido"
    categoria = animal.get("categoria") or "—"
    raca = animal.get("raca") or "Girolando"
    status = animal.get("status") or "Ativo"
    nasc_txt = _formatar_data_br(animal.get("data_nascimento"))
    obs_atual = animal.get("observacoes") or ""

    col_voltar, _ = st.columns([1.8, 4.2])
    with col_voltar:
        if st.button("← Voltar para o rebanho", use_container_width=True, key="btn_voltar_rebanho"):
            st.session_state["bacaba_animal_selecionado"] = None
            st.rerun()

    st.markdown(
        f"""
        <div class="ficha-hero">
            <div class="animal-top">
                <span class="animal-brinco">🏷️ {brinco}</span>
                <span class="animal-status">{status}</span>
            </div>
            <h3 class="bacaba-sec-title" style="font-size:1.55rem;">{nome}</h3>
            <p class="bacaba-sec-sub">
                Categoria: <strong>{categoria}</strong> • Raça: <strong>{raca}</strong> •
                Entrada/Nasc.: <strong>{nasc_txt}</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Estimativa de idade (quando houver data válida)
    dt_nasc = pd.to_datetime(animal.get("data_nascimento"), errors="coerce")
    idade_txt = "—"
    alerta_descarte = ""
    if not pd.isna(dt_nasc):
        anos = (date.today() - dt_nasc.date()).days / 365.25
        idade_txt = f"{anos:.1f} anos"
        if anos >= PARAMETROS_BACABA["descarte_idade_anos"]:
            alerta_descarte = f"Atenção: idade igual ou superior à referência de descarte ({PARAMETROS_BACABA['descarte_idade_anos']} anos)."

    m1, m2, m3 = st.columns(3)
    m1.metric("Idade Estimada", idade_txt)
    m2.metric("Status Atual", status)
    m3.metric("Meta Descanso Seca", f"{PARAMETROS_BACABA['descanso_secagem_dias']} dias")

    if alerta_descarte:
        st.warning(alerta_descarte)

    # Edição rápida da ficha na própria página do animal
    with st.expander("✏️ Atualizar categoria, status ou observações", expanded=False):
        with st.form(f"form_editar_{brinco}"):
            c1, c2 = st.columns(2)
            nova_cat = c1.selectbox(
                "Categoria",
                ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerro(a)", "Touro/Rufião"],
                index=(
                    ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerro(a)", "Touro/Rufião"].index(categoria)
                    if categoria in ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerro(a)", "Touro/Rufião"]
                    else 0
                ),
            )
            novo_status = c2.selectbox(
                "Status",
                ["Ativo", "Morto", "Vendido", "Abatido"],
                index=(
                    ["Ativo", "Morto", "Vendido", "Abatido"].index(status)
                    if status in ["Ativo", "Morto", "Vendido", "Abatido"]
                    else 0
                ),
            )
            nova_obs = st.text_area("Observações", value=obs_atual, height=80)

            if st.form_submit_button("Salvar alterações", use_container_width=True):
                ok, msg = salvar_registro(
                    "bacaba_animais",
                    {
                        "brinco": brinco,
                        "nome": animal.get("nome"),
                        "categoria": nova_cat,
                        "raca": raca,
                        "status": novo_status,
                        "data_nascimento": animal.get("data_nascimento"),
                        "observacoes": nova_obs.strip() or None,
                    },
                    conflito_coluna="brinco",
                )
                (st.success if ok else st.warning)(msg)
                st.session_state["bacaba_animal_selecionado"] = brinco
                st.rerun()

    # Histórico consolidado do animal nas outras tabelas
    df_repro = _filtrar_por_brinco(listar_tabela("bacaba_reproducao"), brinco, ["brinco"])
    df_partos = _filtrar_por_brinco(listar_tabela("bacaba_partos"), brinco, ["brinco_mae", "brinco_cria"])
    df_sec = _filtrar_por_brinco(listar_tabela("bacaba_secagem"), brinco, ["brinco"])
    df_san = _filtrar_por_brinco(listar_tabela("bacaba_sanidade"), brinco, ["brinco"])
    df_desc = _filtrar_por_brinco(listar_tabela("bacaba_descarte"), brinco, ["brinco"])

    tab_r, tab_p, tab_s, tab_h, tab_d = st.tabs([
        f"Reprodução ({len(df_repro)})",
        f"Partos/Crias ({len(df_partos)})",
        f"Secagem ({len(df_sec)})",
        f"Sanidade ({len(df_san)})",
        f"Descarte ({len(df_desc)})",
    ])
    with tab_r:
        st.dataframe(df_repro, use_container_width=True, hide_index=True) if not df_repro.empty else st.info("Sem registros de reprodução.")
    with tab_p:
        st.dataframe(df_partos, use_container_width=True, hide_index=True) if not df_partos.empty else st.info("Sem registros de parto/cria.")
    with tab_s:
        st.dataframe(df_sec, use_container_width=True, hide_index=True) if not df_sec.empty else st.info("Sem registros de secagem.")
    with tab_h:
        st.dataframe(df_san, use_container_width=True, hide_index=True) if not df_san.empty else st.info("Sem ocorrências sanitárias.")
    with tab_d:
        st.dataframe(df_desc, use_container_width=True, hide_index=True) if not df_desc.empty else st.info("Sem registros de descarte.")


def render():
    _aplicar_estilo_cadastro()

    if "bacaba_mostrar_form_cadastro" not in st.session_state:
        st.session_state["bacaba_mostrar_form_cadastro"] = False
    if "bacaba_animal_selecionado" not in st.session_state:
        st.session_state["bacaba_animal_selecionado"] = None

    df = listar_tabela("bacaba_animais")
    brinco_ativo = st.session_state.get("bacaba_animal_selecionado")

    # Se houver um animal selecionado, abre a página individual dele
    if brinco_ativo and not df.empty and "brinco" in df.columns:
        match = df[df["brinco"].astype(str) == str(brinco_ativo)]
        if not match.empty:
            _render_detalhe_animal(match.iloc[0].to_dict())
            return
        st.session_state["bacaba_animal_selecionado"] = None

    col_tit, col_btn = st.columns([4.5, 1.5])
    with col_tit:
        st.markdown(
            """
            <div class="bacaba-sec-header">
                <div>
                    <h3 class="bacaba-sec-title">🐄 Cadastro do Rebanho</h3>
                    <p class="bacaba-sec-sub">Clique em <strong>Ver ficha completa</strong> no card para abrir a página da vaca.</p>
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

    registros = df.to_dict("records")
    for i in range(0, len(registros), 2):
        cols = st.columns(2)
        for j, row in enumerate(registros[i : i + 2]):
            brinco_txt = str(row.get("brinco") or "Sem brinco")
            nome_txt = row.get("nome") or "Sem apelido"
            cat_txt = row.get("categoria") or "—"
            raca_txt = row.get("raca") or "Girolando"
            status_txt = row.get("status") or "Ativo"
            nasc_txt = _formatar_data_br(row.get("data_nascimento"))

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
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("Ver ficha completa →", key=f"ficha_{brinco_txt}_{i}_{j}", use_container_width=True):
                    st.session_state["bacaba_animal_selecionado"] = brinco_txt
                    st.rerun()
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
