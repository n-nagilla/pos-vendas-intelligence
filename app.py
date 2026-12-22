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

# Importações dos módulos de Garantia Control e banco
from data.db_manager import carregar_dados_gestao, sincronizar_excel_com_db, atualizar_os_completa

st.set_page_config(
    page_title="Pós-Vendas Intelligence | Mardisa Agro",
    page_icon="🚜",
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
                font-size: 1.9rem;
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
                margin: 0 auto 2.5rem auto;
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
                transition: border-color 0.2s ease, box-shadow 0.2s ease;
            }

            div[data-testid="stForm"] .stTextInput input:focus {
                border-color: #10b981 !important;
                box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.22) !important;
            }

            div[data-testid="stForm"] button[kind="formSubmit"] {
                width: 100%;
                background: linear-gradient(135deg, #059669 0%, #10b981 55%, #34d399 100%) !important;
                color: #04120c !important;
                font-weight: 800 !important;
                font-size: 0.96rem !important;
                letter-spacing: 0.01em;
                border: none !important;
                border-radius: 12px !important;
                padding: 0.78rem 1.1rem !important;
                margin-top: 0.6rem !important;
                box-shadow: 0 10px 24px rgba(16, 185, 129, 0.28) !important;
                transition: transform 0.16s ease, filter 0.16s ease, box-shadow 0.16s ease !important;
            }

            div[data-testid="stForm"] button[kind="formSubmit"]:hover {
                filter: brightness(1.06) !important;
                transform: translateY(-1px) !important;
                box-shadow: 0 14px 30px rgba(16, 185, 129, 0.38) !important;
                color: #020b07 !important;
            }

            .login-footer {
                max-width: 460px;
                margin: -1.4rem auto 0 auto;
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
                <div class="login-badge">🚜 Grupo Parvi • Fendt &amp; Valtra</div>
                <h1 class="login-title">Pós-Vendas Intelligence</h1>
                <p class="login-subtitle">Acesso corporativo a garantias, ordens de serviço e entrega técnica.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("form_seguranca"):
            input_usuario = st.text_input("Usuário", placeholder="Ex.: nagilla").strip().lower()
            input_senha = st.text_input("Senha", type="password", placeholder="Digite sua senha").strip()
            botao_entrar = st.form_submit_button("Entrar no Sistema", use_container_width=True)

            if botao_entrar:
                usuarios_validos = {
                    "admin": "Mardisa@2026",
                    "nagilla": "Agro#Nagilla2026",
                    "diretoria": "Parvi@PosVendas2026",
                    "coordenacao": "Garantia#2026",
                }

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
            '<div class="login-footer">Mardisa Agro • Ambiente protegido por credenciais</div>',
            unsafe_allow_html=True,
        )


# 2. Tela de Login se não estiver autenticado
if not st.session_state["autenticado"]:
    render_login_sofisticado()
    st.stop()

# Captura o identificador do usuário conectado
usuario_atual = st.session_state.get("usuario_conectado", "").lower()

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
# FLUXO EXCLUSIVO PARA A USUÁRIA: NAGILLA (Garantia Control - 11 Abas)
# =========================================================================
if usuario_atual == "nagilla":
    # Esconde a barra de navegação nativa do Streamlit
    st.markdown("""
        <style>
            [data-testid="stSidebarNav"] { display: none !important; }
        </style>
    """, unsafe_allow_html=True)

    st.title("🚜 Garantia Control | Mardisa Agro")
    st.caption("Central de Inteligência e Gestão de Garantias — Fendt & Valtra (Grupo Parvi)")

    col_sync, _ = st.columns([1, 4])
    with col_sync:
        if st.button("🔄 Sincronizar Base", use_container_width=True):
            sincronizar_excel_com_db()
            st.toast("Base sincronizada com sucesso!")
            st.rerun()

    df = carregar_dados_gestao()
    if not df.empty:
        df = calcular_criticidade_e_prazos(df)

    # Inicializa a aba ativa na sessão se não existir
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
            # Destaca o botão se ele for a aba ativa
            tipo_botao = "primary" if st.session_state["menu_garantia_ativo"] == modulo else "secondary"
            if st.button(modulo, use_container_width=True, type=tipo_botao):
                st.session_state["menu_garantia_ativo"] = modulo
                st.rerun()
        st.markdown("---")

    menu_selecionado = st.session_state["menu_garantia_ativo"]

    # Renderiza a tela escolhida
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
# FLUXO ORIGINAL PARA DEMAIS USUÁRIOS (Diretoria, Admin, Coordenação)
# =========================================================================
else:
    from data.repository import obter_dados_ativos
    from analytics.indicators import MetricasFinanceiras
    from components.navbar import renderizar_filtros_superiores

    st.title("🚜 Central de Inteligência do Pós-Vendas")
    st.caption("Visão Executiva Consolidada de Custos e Despesas Operacionais")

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
