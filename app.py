import streamlit as st
import hmac
import pandas as pd
import plotly.express as px
from datetime import datetime
import importlib

# Carrega os módulos da pasta views de forma segura (ignorando restrição de nomes com números)
v01_painel_coordenadora = importlib.import_module("views.01_painel_coordenadora")
v02_carteira_os = importlib.import_module("views.02_carteira_os")
v03_processos_prazos = importlib.import_module("views.03_processos_prazos")
v04_controle_pecas = importlib.import_module("views.04_controle_pecas")
v05_controle_fabrica = importlib.import_module("views.05_controle_fabrica")
v06_devolucao_pecas = importlib.import_module("views.06_devolucao_pecas")
v07_campanhas_campo = importlib.import_module("views.07_campanhas_campo")
v08_entrega_tecnica = importlib.import_module("views.08_entrega_tecnica")
v09_acoes_coordenadora = importlib.import_module("views.09_acoes_coordenadora")
v10_carteira_consultora = importlib.import_module("views.10_carteira_consultora")
v11_regra_ouro = importlib.import_module("views.11_regra_ouro")

# Importações dos módulos de banco
from data.db_manager import carregar_dados_gestao, sincronizar_excel_com_db, atualizar_os_completa

st.set_page_config(
    page_title="VISÃO 360",
    page_icon="🧭",
    layout="wide"
)

# 1. Trava inicial de sessão
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False


def render_login_sofisticado():
    st.markdown(
        """
        <style>
            [data-testid="stSidebarNav"],
            [data-testid="stSidebar"],
            header[data-testid="stHeader"] {
                display: none !important;
            }

            .stApp {
                background:
                    radial-gradient(circle at 12% 18%, rgba(16, 185, 129, 0.18), transparent 36%),
                    radial-gradient(circle at 88% 82%, rgba(56, 189, 248, 0.12), transparent 40%),
                    linear-gradient(160deg, #070b10 0%, #0d131c 55%, #090d13 100%);
                color: #f8fafc;
            }

            .block-container {
                padding-top: 2.2rem !important;
                padding-bottom: 2.2rem !important;
            }

            .login-shell {
                max-width: 460px;
                margin: 2.2rem auto 0 auto;
                padding: 2.2rem 2.2rem 1.4rem 2.2rem;
                border-radius: 22px 22px 0 0;
                background: rgba(15, 23, 34, 0.88);
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-bottom: none;
                box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55);
                backdrop-filter: blur(14px);
            }

            .login-badge {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.09em;
                text-transform: uppercase;
                color: #34d399;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(52, 211, 153, 0.30);
                padding: 5px 12px;
                border-radius: 999px;
                margin-bottom: 14px;
            }

            .login-title {
                font-size: 1.95rem;
                font-weight: 800;
                color: #f8fafc;
                margin: 0;
                letter-spacing: -0.02em;
                line-height: 1.15;
            }

            .login-subtitle {
                font-size: 0.92rem;
                color: #94a3b8;
                margin: 8px 0 0 0;
                line-height: 1.45;
            }

            div[data-testid="stForm"] {
                max-width: 460px;
                margin: 0 auto 1.8rem auto;
                padding: 0.4rem 2.2rem 2.2rem 2.2rem;
                border-radius: 0 0 22px 22px;
                background: rgba(15, 23, 34, 0.88);
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-top: none;
                box-shadow: 0 28px 64px rgba(0, 0, 0, 0.6);
                backdrop-filter: blur(14px);
            }

            div[data-testid="stForm"] label {
                color: #cbd5e1 !important;
                font-size: 0.84rem !important;
                font-weight: 600 !important;
            }

            div[data-testid="stForm"] .stTextInput input {
                background-color: rgba(8, 13, 20, 0.92) !important;
                color: #f8fafc !important;
                border: 1px solid rgba(148, 163, 184, 0.24) !important;
                border-radius: 12px !important;
                padding: 0.72rem 0.95rem !important;
            }

            div[data-testid="stForm"] .stTextInput input:focus {
                border-color: #10b981 !important;
                box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.22) !important;
            }

            div[data-testid="stForm"] button,
            div[data-testid="stForm"] button[kind="formSubmit"],
            div[data-testid="stForm"] [data-testid="stBaseButton-formSubmit"] {
                width: 100%;
                background: linear-gradient(135deg, #059669 0%, #10b981 55%, #34d399 100%) !important;
                color: #04120c !important;
                font-weight: 800 !important;
                border: none !important;
                border-radius: 12px !important;
                padding: 0.78rem 1.1rem !important;
                margin-top: 0.6rem !important;
            }

            .login-footer {
                max-width: 460px;
                margin: -0.9rem auto 0 auto;
                text-align: center;
                font-size: 0.78rem;
                color: #64748b;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, col_login, _ = st.columns([1, 1.35, 1])
    with col_login:
        st.markdown(
            """
            <div class="login-shell">
                <div class="login-badge">🧭 VISÃO 360</div>
                <h1 class="login-title">VISÃO 360</h1>
                <p class="login-subtitle">Informe seu usuário e senha para continuar.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("form_seguranca"):
            input_usuario = st.text_input("Usuário", placeholder="Usuário").strip().lower()
            input_senha = st.text_input("Senha", type="password", placeholder="Senha").strip()
            botao_entrar = st.form_submit_button("Entrar", use_container_width=True)

            if botao_entrar:
                usuarios_validos = {}
                if hasattr(st, "secrets") and "users" in st.secrets:
                    usuarios_validos.update(dict(st.secrets["users"]))

                if input_usuario in usuarios_validos and hmac.compare_digest(
                    input_senha, str(usuarios_validos[input_usuario])
                ):
                    st.session_state["autenticado"] = True
                    st.session_state["usuario_conectado"] = input_usuario.lower()
                    st.session_state["usuario_nome"] = input_usuario.capitalize()
                    st.success("✅ Acesso autorizado!")
                    st.rerun()
                else:
                    st.error("❌ Usuário ou senha incorretos.")

        st.markdown(
            '<div class="login-footer">VISÃO 360 • Acesso autenticado</div>',
            unsafe_allow_html=True,
        )


def _render_painel_bacaba_fallback(modulo_ativo: str):
    st.markdown(
        f"""
        <div class="v360-card">
            <div class="v360-tag">Módulo • {modulo_ativo}</div>
            <h3>Resumo Base — Fazenda Bacaba</h3>
            <p>40 vacas (30 em lactação, 10 secas / 60 dias) • 8 novilhas • 10 bezerros • 18 ha em 18 piquetes (Mombaça, sem silagem).</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rebanho Total", "58 cab.", "40 vacas • 8 nov. • 10 bez.")
    c2.metric("Lactação / Secas", "30 / 10", "Descanso: 60 dias")
    c3.metric("Produção Diária", "700 L/dia", "23,33 L / vaca lactação")
    c4.metric("Ref. Receita / Dia", "R$ 1.050 – 2.450", "Coop R$ 1,50 • Pad. R$ 3,50")


def render_workspace_bacaba():
    st.markdown(
        """
        <style>
            [data-testid="stSidebarNav"],
            [data-testid="stSidebar"],
            header[data-testid="stHeader"] {
                display: none !important;
            }

            .stApp {
                background:
                    radial-gradient(circle at 12% 14%, rgba(16, 185, 129, 0.16), transparent 36%),
                    radial-gradient(circle at 88% 85%, rgba(56, 189, 248, 0.10), transparent 42%),
                    linear-gradient(160deg, #070b10 0%, #0d131c 55%, #090d13 100%);
                color: #f8fafc;
            }

            .block-container {
                max-width: 1280px !important;
                padding-top: 1.8rem !important;
                padding-bottom: 2.5rem !important;
            }

            .v360-topbar {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 16px;
                padding: 20px 24px;
                border-radius: 20px;
                background: rgba(15, 23, 34, 0.90);
                border: 1px solid rgba(148, 163, 184, 0.18);
                box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
                backdrop-filter: blur(14px);
                margin-bottom: 14px;
            }

            .v360-badge {
                display: inline-flex;
                font-size: 0.72rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: #34d399;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(52, 211, 153, 0.30);
                padding: 4px 12px;
                border-radius: 999px;
                margin-bottom: 8px;
            }

            .v360-title {
                margin: 0;
                font-size: 1.7rem;
                font-weight: 800;
                color: #f8fafc;
                letter-spacing: -0.02em;
            }

            .v360-sub {
                margin: 4px 0 0 0;
                font-size: 0.9rem;
                color: #94a3b8;
            }

            .v360-user-pill {
                font-size: 0.84rem;
                color: #cbd5e1;
                background: rgba(8, 13, 20, 0.85);
                border: 1px solid rgba(148, 163, 184, 0.22);
                padding: 8px 14px;
                border-radius: 12px;
                white-space: nowrap;
            }

            .v360-card {
                padding: 20px 24px;
                border-radius: 18px;
                background: rgba(15, 23, 34, 0.88);
                border: 1px solid rgba(148, 163, 184, 0.16);
                box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
                margin-bottom: 16px;
            }

            .v360-card h3 {
                margin: 6px 0 4px 0;
                color: #f8fafc;
                font-size: 1.25rem;
            }

            .v360-card p {
                margin: 0;
                color: #94a3b8;
                font-size: 0.92rem;
            }

            .v360-tag {
                font-size: 0.72rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #34d399;
            }

            div[data-testid="stMetric"] {
                background: rgba(15, 23, 34, 0.86);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 16px;
                padding: 14px 16px;
            }

            /* Botões da barra de módulos superior */
            div[data-testid="stHorizontalBlock"] button[kind="primary"],
            div[data-testid="stHorizontalBlock"] [data-testid="stBaseButton-primary"] {
                background: linear-gradient(135deg, #059669 0%, #10b981 60%, #34d399 100%) !important;
                color: #04120c !important;
                font-weight: 800 !important;
                border: none !important;
                border-radius: 12px !important;
            }

            div[data-testid="stHorizontalBlock"] button[kind="secondary"],
            div[data-testid="stHorizontalBlock"] [data-testid="stBaseButton-secondary"] {
                background: rgba(15, 23, 34, 0.88) !important;
                color: #cbd5e1 !important;
                border: 1px solid rgba(148, 163, 184, 0.20) !important;
                border-radius: 12px !important;
                font-weight: 600 !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    modulos = [
        ("Painel Bacaba", "views_bacaba.b01_painel"),
        ("Rebanho/Categorias", "views_bacaba.b02_rebanho"),
        ("Produção/Vendas", "views_bacaba.b03_producao_vendas"),
        ("Reprodução/Secagem", "views_bacaba.b04_reproducao_secagem"),
        ("Pastos/Nutrição", "views_bacaba.b05_pastos_nutricao"),
        ("Importar Planilha", "views_bacaba.b06_importar_planilha"),
    ]
    nomes = [m[0] for m in modulos]

    if st.session_state.get("menu_bacaba_ativo") not in nomes:
        st.session_state["menu_bacaba_ativo"] = "Painel Bacaba"

    usuario_nome = st.session_state.get("usuario_nome", "Bacaba")

    col_hdr, col_sair = st.columns([6, 1.2])
    with col_hdr:
        st.markdown(
            """
            <div class="v360-topbar">
                <div>
                    <div class="v360-badge">🧭 VISÃO 360 • Pecuária Leiteira</div>
                    <h1 class="v360-title">Fazenda Bacaba</h1>
                    <p class="v360-sub">18 ha • Mombaça rotacionado • Controle reprodutivo, produção e venda</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_sair:
        st.markdown(
            f'<div class="v360-user-pill" style="margin-top: 22px; text-align:center;">👤 {usuario_nome}</div>',
            unsafe_allow_html=True,
        )
        if st.button("Sair", use_container_width=True, key="sair_bacaba"):
            st.session_state["autenticado"] = False
            st.session_state["usuario_conectado"] = None
            st.session_state["usuario_nome"] = None
            st.rerun()

    # Navegação horizontal em cartão unificado (substitui o menu lateral antigo)
    cols_nav = st.columns(len(modulos))
    for idx, (nome, _) in enumerate(modulos):
        ativo = st.session_state["menu_bacaba_ativo"] == nome
        with cols_nav[idx]:
            if st.button(
                nome,
                use_container_width=True,
                type="primary" if ativo else "secondary",
                key=f"nav_bacaba_{idx}",
            ):
                st.session_state["menu_bacaba_ativo"] = nome
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    modulo_ativo = st.session_state["menu_bacaba_ativo"]
    caminho_modulo = dict(modulos)[modulo_ativo]

    try:
        mod = importlib.import_module(caminho_modulo)
        fn_render = getattr(mod, "render", None)
        if callable(fn_render):
            fn_render()
        else:
            _render_painel_bacaba_fallback(modulo_ativo)
    except Exception:
        _render_painel_bacaba_fallback(modulo_ativo)


# 2. Tela de Login se não estiver autenticado
if not st.session_state["autenticado"]:
    render_login_sofisticado()
    st.stop()

usuario_atual = st.session_state.get("usuario_conectado", "").lower()

if usuario_atual == "bacaba":
    render_workspace_bacaba()
    st.stop()

with st.sidebar:
    st.markdown(f"👤 Conectado: **{st.session_state.get('usuario_nome', 'Operador')}**")
    if st.button("🚪 Encerrar Sessão", use_container_width=True):
        st.session_state["autenticado"] = False
        st.session_state["usuario_conectado"] = None
        st.session_state["usuario_nome"] = None
        st.rerun()


def calcular_criticidade_e_prazos(df):
    if df.empty:
        return df

    hoje = datetime.now()
    dias_os = []
    semaforo_os = []

    for _, row in df.iterrows():
        dt_emissao = pd.to_datetime(row.get("Emissao"), format="%d/%m/%Y", errors="coerce")
        dias = 0 if pd.isna(dt_emissao) else (hoje - dt_emissao).days
        dias_os.append(dias)

        if dias <= 30:
            semaforo_os.append("🟢 Dentro do Prazo")
        elif dias <= 50:
            semaforo_os.append("🟡 Atenção")
        else:
            semaforo_os.append("🔴 Crítico (>60d)")

    df["Dias_Aberto_OS"] = dias_os
    df["Semáforo_Prazo"] = semaforo_os
    return df


# =========================================================================
# FLUXO EXCLUSIVO PARA A USUÁRIA: NAGILLA (11 Abas)
# =========================================================================
if usuario_atual == "nagilla":
    st.markdown("""
        <style>
            [data-testid="stSidebarNav"] { display: none !important; }
        </style>
    """, unsafe_allow_html=True)

    st.title("🧭 VISÃO 360")
    st.caption("Painel de Controle e Acompanhamento")

    col_sync, _ = st.columns([1, 4])
    with col_sync:
        if st.button("🔄 Sincronizar Base", use_container_width=True):
            sincronizar_excel_com_db()
            st.toast("Base sincronizada com sucesso!")
            st.rerun()

    df = carregar_dados_gestao()
    if not df.empty:
        df = calcular_criticidade_e_prazos(df)

    if "menu_garantia_ativo" not in st.session_state:
        st.session_state["menu_garantia_ativo"] = "🚦 1. Painel da Coordenadora"

    lista_modulos = [
        "🚦 1. Painel da Coordenadora",
        "📋 2. Carteira de O.S.",
        "⏱️ 3. Processos & Prazos",
        "📦 4. Controle de Peças",
        "💰 5. Controle Fábrica",
        "📦 6. Devolução de Peças",
        "🚜 7. Campanhas de Campo",
        "📑 8. Entrega Técnica",
        "🔴 9. Ações da Coordenadora",
        "👥 10. Carteira da Consultora",
        "⚠️ 11. Regra de Ouro"
    ]

    with st.sidebar:
        st.markdown("---")
        st.markdown("### 📌 Módulos de Gestão")
        for modulo in lista_modulos:
            tipo_botao = "primary" if st.session_state["menu_garantia_ativo"] == modulo else "secondary"
            if st.button(modulo, use_container_width=True, type=tipo_botao):
                st.session_state["menu_garantia_ativo"] = modulo
                st.rerun()
        st.markdown("---")

    menu_selecionado = st.session_state["menu_garantia_ativo"]

    if menu_selecionado == "🚦 1. Painel da Coordenadora":
        v01_painel_coordenadora.render(df)
    elif menu_selecionado == "📋 2. Carteira de O.S.":
        v02_carteira_os.render(df)
    elif menu_selecionado == "⏱️ 3. Processos & Prazos":
        v03_processos_prazos.render(df)
    elif menu_selecionado == "📦 4. Controle de Peças":
        v04_controle_pecas.render(df)
    elif menu_selecionado == "💰 5. Controle Fábrica":
        v05_controle_fabrica.render(df)
    elif menu_selecionado == "📦 6. Devolução de Peças":
        v06_devolucao_pecas.render(df)
    elif menu_selecionado == "🚜 7. Campanhas de Campo":
        v07_campanhas_campo.render(df)
    elif menu_selecionado == "📑 8. Entrega Técnica":
        v08_entrega_tecnica.render(df)
    elif menu_selecionado == "🔴 9. Ações da Coordenadora":
        v09_acoes_coordenadora.render(df)
    elif menu_selecionado == "👥 10. Carteira da Consultora":
        v10_carteira_consultora.render(df)
    elif menu_selecionado == "⚠️ 11. Regra de Ouro":
        v11_regra_ouro.render(df)

# =========================================================================
# FLUXO PARA DEMAIS USUÁRIOS
# =========================================================================
else:
    from data.repository import obter_dados_ativos
    from analytics.indicators import MetricasFinanceiras
    from components.navbar import renderizar_filtros_superiores

    st.title("🧭 VISÃO 360")
    st.caption("Visão Consolidada de Custos e Despesas Operacionais")

    df_completo = obter_dados_ativos()

    if df_completo.empty:
        st.error("Planilha padrão não encontrada em `data/raw/` ou sem dados válidos.")
        st.stop()

    df_filtrado = renderizar_filtros_superiores(df_completo)
    kpis = MetricasFinanceiras.calcular_kpis_gerais(df_filtrado)

    def fmt_brl(v):
        if v is None or pd.isna(v):
            return "R$ 0,00"
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Total de Despesas", fmt_brl(kpis["total"]))
    c2.metric(
        "👥 Despesas Pessoal",
        fmt_brl(kpis["total_pessoal"]),
        delta=f"{(kpis['total_pessoal']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None
    )
    c3.metric(
        "🏢 Administrativo",
        fmt_brl(kpis["total_adm"]),
        delta=f"{(kpis['total_adm']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None
    )
    c4.metric(
        "🚜 Vendas / Campo",
        fmt_brl(kpis["total_vendas"]),
        delta=f"{(kpis['total_vendas']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None
    )

    st.markdown("<br>", unsafe_allow_html=True)

    tab_visao, tab_ofensores, tab_matriz = st.tabs([
        "📈 Evolução & Tendência",
        "🚨 Ranking de Ofensores (Top 10)",
        "📋 Visão DRE Matricial"
    ])

    with tab_visao:
        col_g1, col_g2 = st.columns([2, 1])
        with col_g1:
            df_evo = MetricasFinanceiras.calcular_evolucao_mensal(df_filtrado)
            fig_evo = px.line(
                df_evo,
                x="Competencia",
                y="Valor_Liquido",
                color="Dre",
                markers=True,
                title="Evolução Mensal por Categoria DRE",
                template="plotly_dark",
                labels={"Valor_Liquido": "Valor (R$)", "Competencia": "Mês"}
            )
            fig_evo.update_layout(hovermode="x unified", legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig_evo, use_container_width=True)

        with col_g2:
            col_loja = "Unidade_Completa" if "Unidade_Completa" in df_filtrado.columns else (
                "Empresa_NomeFantasia" if "Empresa_NomeFantasia" in df_filtrado.columns else "Filial"
            )
            df_filial = df_filtrado.groupby(col_loja)["Valor_Liquido"].sum().reset_index()
            fig_pie = px.pie(
                df_filial,
                names=col_loja,
                values="Valor_Liquido",
                hole=0.45,
                title="Distribuição por Loja",
                template="plotly_dark"
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    with tab_ofensores:
        st.subheader("Contas que Mais Pressionam o Custo")
        df_top = MetricasFinanceiras.ranking_ofensores(df_filtrado, top_n=10)
        fig_bar = px.bar(
            df_top,
            x="Valor_Liquido",
            y="Conta",
            orientation="h",
            color="Dre",
            text_auto=".2s",
            title="Top 10 Contas com Maior Desembolso",
            template="plotly_dark"
        )
        fig_bar.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_bar, use_container_width=True)

    with tab_matriz:
        st.subheader("Matriz Dinâmica (Contas x Meses)")
        col_mes = "Mes_Ano" if "Mes_Ano" in df_filtrado.columns else "Lancamento_Mes"
        pivot = df_filtrado.pivot_table(
            index=["Dre", "Conta"],
            columns=col_mes,
            values="Valor_Liquido",
            aggfunc="sum",
            fill_value=0
        )
        pivot["TOTAL"] = pivot.sum(axis=1)
        pivot = pivot.sort_values(by="TOTAL", ascending=False)

        st.dataframe(
            pivot.style.format(fmt_brl).background_gradient(cmap="Reds", subset=["TOTAL"]),
            use_container_width=True
        )
