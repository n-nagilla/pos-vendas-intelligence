import hmac
import importlib
from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="VISÃO 360",
    page_icon="🧭",
    layout="wide",
)

# 1. Trava inicial de sessão
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False


def _limpar_sessao():
    st.session_state["autenticado"] = False
    st.session_state["usuario_conectado"] = None
    st.session_state["usuario_nome"] = None


def render_login_visao_360():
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
                    st.rerun()
                else:
                    st.error("❌ Usuário ou senha incorretos.")

        st.markdown(
            '<div class="login-footer">VISÃO 360 • Acesso autenticado</div>',
            unsafe_allow_html=True,
        )


def _aplicar_estilo_workspace_sidebar():
    # Mantém o header/botão da sidebar visível para o menu retrátil funcionar no celular
    st.markdown(
        """
        <style>
            [data-testid="stSidebarNav"] { display: none !important; }

            .stApp {
                background:
                    radial-gradient(circle at 12% 14%, rgba(16, 185, 129, 0.14), transparent 36%),
                    radial-gradient(circle at 88% 85%, rgba(56, 189, 248, 0.08), transparent 42%),
                    linear-gradient(160deg, #070b10 0%, #0d131c 55%, #090d13 100%);
                color: #f8fafc;
            }

            section[data-testid="stSidebar"] {
                background: rgba(11, 17, 25, 0.96) !important;
                border-right: 1px solid rgba(148, 163, 184, 0.15) !important;
            }

            .v360-brand-card {
                padding: 14px 16px;
                border-radius: 16px;
                background: rgba(16, 185, 129, 0.10);
                border: 1px solid rgba(52, 211, 153, 0.28);
                margin: 10px 0 14px 0;
            }

            .v360-brand-tag {
                font-size: 0.70rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: #34d399;
            }

            .v360-brand-title {
                font-size: 1.04rem;
                font-weight: 700;
                color: #f8fafc;
                margin-top: 2px;
            }

            .v360-brand-sub {
                font-size: 0.78rem;
                color: #94a3b8;
                margin-top: 2px;
            }

            section[data-testid="stSidebar"] button[kind="secondary"],
            section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {
                width: 100%;
                justify-content: flex-start !important;
                text-align: left !important;
                background: rgba(17, 25, 36, 0.82) !important;
                color: #cbd5e1 !important;
                border: 1px solid rgba(148, 163, 184, 0.16) !important;
                border-radius: 12px !important;
                padding: 0.62rem 0.9rem !important;
                font-weight: 600 !important;
                margin-bottom: 4px !important;
            }

            section[data-testid="stSidebar"] button[kind="primary"],
            section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
                width: 100%;
                justify-content: flex-start !important;
                text-align: left !important;
                background: linear-gradient(135deg, #059669 0%, #10b981 60%, #34d399 100%) !important;
                color: #04120c !important;
                border: none !important;
                border-radius: 12px !important;
                padding: 0.66rem 0.95rem !important;
                font-weight: 800 !important;
                margin-bottom: 4px !important;
                box-shadow: 0 10px 22px rgba(16, 185, 129, 0.25) !important;
            }

            div[data-testid="stMetric"] {
                background: rgba(15, 23, 34, 0.86);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 16px;
                padding: 14px 16px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_fallback_bacaba(modulo_ativo: str, erro: Exception | None = None):
    st.warning(f"Módulo **{modulo_ativo}** em ajuste ou sem função `render()`.")
    if erro is not None:
        st.caption(f"Detalhe técnico: {type(erro).__name__}: {erro}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rebanho Ref.", "58 cab.", "40 vacas • 8 nov. • 10 bez.")
    c2.metric("Lactação / Secas", "30 / 10", "Descanso: 60 dias")
    c3.metric("Produção Ref.", "700 L/dia", "4h e 16h • Mombaça")
    c4.metric("Preço Ref.", "R$ 1,50 – 3,50", "Coop / Padaria")


def render_workspace_bacaba():
    _aplicar_estilo_workspace_sidebar()

    modulos_bacaba = [
        ("Painel do Rebanho", "views_bacaba.b01_painel"),
        ("Cadastro do Rebanho", "views_bacaba.b02_rebanho"),
        ("Produção & Vendas", "views_bacaba.b03_producao_vendas"),
        ("Reprodução & Secagem", "views_bacaba.b04_reproducao_secagem"),
        ("Pastos & Nutrição", "views_bacaba.b05_pastos_nutricao"),
        ("Descarte & Abate", "views_bacaba.b06_descarte"),
    ]
    nomes = [m[0] for m in modulos_bacaba]

    if st.session_state.get("menu_bacaba_ativo") not in nomes:
        st.session_state["menu_bacaba_ativo"] = nomes[0]

    with st.sidebar:
        st.markdown(
            f"""
            <div class="v360-brand-card">
                <div class="v360-brand-tag">🧭 VISÃO 360</div>
                <div class="v360-brand-title">Fazenda Bacaba</div>
                <div class="v360-brand-sub">Usuário: {st.session_state.get("usuario_nome", "Bacaba")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for nome in nomes:
            ativo = st.session_state["menu_bacaba_ativo"] == nome
            if st.button(
                nome,
                use_container_width=True,
                type="primary" if ativo else "secondary",
                key=f"nav_bacaba_{nome}",
            ):
                st.session_state["menu_bacaba_ativo"] = nome
                st.rerun()

        st.markdown("---")
        if st.button("🚪 Encerrar Sessão", use_container_width=True, key="logout_bacaba"):
            _limpar_sessao()
            st.rerun()

    modulo_ativo = st.session_state["menu_bacaba_ativo"]
    caminho_modulo = dict(modulos_bacaba)[modulo_ativo]

    try:
        mod = importlib.import_module(caminho_modulo)
        fn_render = getattr(mod, "render", None)
        if callable(fn_render):
            fn_render()
        else:
            _render_fallback_bacaba(modulo_ativo)
    except Exception as exc:
        _render_fallback_bacaba(modulo_ativo, exc)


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


def _carregar_modulo_os(candidatos: list[str]):
    ultimo_erro = None
    for caminho in candidatos:
        try:
            return importlib.import_module(caminho), None
        except Exception as exc:
            ultimo_erro = exc
    return None, ultimo_erro


def render_workspace_nagilla():
    _aplicar_estilo_workspace_sidebar()

    from data.db_manager import carregar_dados_gestao, sincronizar_excel_com_db

    # Apenas os 5 módulos ativos do Controle de O.S.
    definicao_modulos = [
        ("Painel de Controle", ["views.01_painel_coordenadora", "views.painel_controle"]),
        ("Leitor O.S", ["views.02_carteira_os", "views.leitor_os"]),
        ("Peças", ["views.03_processos_prazos", "views.04_controle_pecas", "views.pecas"]),
        ("Maquinas", ["views.04_controle_pecas", "views.maquinas"]),
        ("Financeiro", ["views.05_controle_fabrica", "views.financeiro"]),
    ]

    modulos_carregados = {}
    erros_modulos = {}
    for nome, candidatos in definicao_modulos:
        mod, err = _carregar_modulo_os(candidatos)
        modulos_carregados[nome] = mod
        if err is not None:
            erros_modulos[nome] = err

    v01 = modulos_carregados["Painel de Controle"]
    v02 = modulos_carregados["Leitor O.S"]
    v03 = modulos_carregados["Peças"]
    v04 = modulos_carregados["Maquinas"]
    v05 = modulos_carregados["Financeiro"]

    lista_modulos = [
        ("Painel de Controle", v01),
        ("Leitor O.S", v02),
        ("Peças", v03),
        ("Maquinas", v04),
        ("Financeiro", v05),
    ]
    nomes = [m[0] for m in lista_modulos]

    st.title("🧭 VISÃO 360")
    st.caption("Controle de O.S. • Painel de Controle e Acompanhamento")

    col_sync, _ = st.columns([1, 4])
    with col_sync:
        if st.button("🔄 Sincronizar Base", use_container_width=True):
            sincronizar_excel_com_db()
            st.toast("Base sincronizada com sucesso!")
            st.rerun()

    df = carregar_dados_gestao()
    if not df.empty:
        df = calcular_criticidade_e_prazos(df)

    if st.session_state.get("menu_os_ativo") not in nomes:
        st.session_state["menu_os_ativo"] = nomes[0]

    with st.sidebar:
        st.markdown(f"👤 Conectado: **{st.session_state.get('usuario_nome', 'Operador')}**")
        if st.button("🚪 Encerrar Sessão", use_container_width=True):
            _limpar_sessao()
            st.rerun()
        st.markdown("---")
        st.markdown("### 📌 Módulos de O.S.")
        for modulo, _ in lista_modulos:
            ativo = st.session_state["menu_os_ativo"] == modulo
            if st.button(
                modulo,
                use_container_width=True,
                type="primary" if ativo else "secondary",
                key=f"nav_os_{modulo}",
            ):
                st.session_state["menu_os_ativo"] = modulo
                st.rerun()

    modulo_selecionado = st.session_state["menu_os_ativo"]
    modulo_obj = dict(lista_modulos).get(modulo_selecionado)

    if modulo_obj is not None and callable(getattr(modulo_obj, "render", None)):
        modulo_obj.render(df)
    else:
        st.warning(f"Módulo **{modulo_selecionado}** indisponível ou sem função `render(df)`.")
        if modulo_selecionado in erros_modulos:
            err = erros_modulos[modulo_selecionado]
            st.caption(f"Detalhe técnico: {type(err).__name__}: {err}")


def render_workspace_padrao():
    _aplicar_estilo_workspace_sidebar()

    from analytics.indicators import MetricasFinanceiras
    from components.navbar import renderizar_filtros_superiores
    from data.repository import obter_dados_ativos

    with st.sidebar:
        st.markdown(f"👤 Conectado: **{st.session_state.get('usuario_nome', 'Operador')}**")
        if st.button("🚪 Encerrar Sessão", use_container_width=True):
            _limpar_sessao()
            st.rerun()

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
        delta=f"{(kpis['total_pessoal']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None,
    )
    c3.metric(
        "🏢 Administrativo",
        fmt_brl(kpis["total_adm"]),
        delta=f"{(kpis['total_adm']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None,
    )
    c4.metric(
        "🚜 Vendas / Campo",
        fmt_brl(kpis["total_vendas"]),
        delta=f"{(kpis['total_vendas']/kpis['total']*100):.1f}% do total" if kpis["total"] > 0 else None,
    )

    tab_visao, tab_ofensores, tab_matriz = st.tabs([
        "📈 Evolução & Tendência",
        "🚨 Ranking de Ofensores (Top 10)",
        "📋 Visão DRE Matricial",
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
            )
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
                template="plotly_dark",
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    with tab_ofensores:
        df_top = MetricasFinanceiras.ranking_ofensores(df_filtrado, top_n=10)
        fig_bar = px.bar(
            df_top,
            x="Valor_Liquido",
            y="Conta",
            orientation="h",
            color="Dre",
            text_auto=".2s",
            title="Top 10 Contas com Maior Desembolso",
            template="plotly_dark",
        )
        fig_bar.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_bar, use_container_width=True)

    with tab_matriz:
        col_mes = "Mes_Ano" if "Mes_Ano" in df_filtrado.columns else "Lancamento_Mes"
        pivot = df_filtrado.pivot_table(
            index=["Dre", "Conta"],
            columns=col_mes,
            values="Valor_Liquido",
            aggfunc="sum",
            fill_value=0,
        )
        pivot["TOTAL"] = pivot.sum(axis=1)
        pivot = pivot.sort_values(by="TOTAL", ascending=False)
        st.dataframe(
            pivot.style.format(fmt_brl).background_gradient(cmap="Reds", subset=["TOTAL"]),
            use_container_width=True,
        )


# 2. Tela de Login se não estiver autenticado
if not st.session_state["autenticado"]:
    render_login_visao_360()
    st.stop()

usuario_atual = st.session_state.get("usuario_conectado", "").lower()

if usuario_atual == "bacaba":
    render_workspace_bacaba()
elif usuario_atual == "nagilla":
    render_workspace_nagilla()
else:
    render_workspace_padrao()
