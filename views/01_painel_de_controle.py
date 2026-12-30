from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

MAPA_RECEP_CASA = {
    "222NAGI221": "VALTRA BALSAS",
    "222RAYZ221": "VALTRA BALSAS",
    "221NAGILLA": "VALTRA BALSAS",  # Consolidado em VALTRA BALSAS
    "222NAGILA": "FENDT BALSAS",
    "222RAYZA": "FENDT BALSAS",
    "222RARI": "FENDT BALSAS",
    "223NADYLA": "VALTRA ALTO ALEGRE",
    "216ANTO223": "VALTRA ALTO ALEGRE",
    "223JOAB": "VALTRA ALTO ALEGRE",
    "225BALMEID": "VALTRA IMPERATRIZ",
    "225JAILSO": "VALTRA IMPERATRIZ",
    "222NAGI225": "VALTRA IMPERATRIZ",
    "225ALUS": "VALTRA IMPERATRIZ",
    "222RAYZ225": "VALTRA IMPERATRIZ",
}

CORES_CASAS = {
    "FENDT BALSAS": "#10b981",
    "VALTRA BALSAS": "#d97706",
    "VALTRA ALTO ALEGRE": "#38bdf8",
    "VALTRA IMPERATRIZ": "#a855f7",
}

MESES_PT = [
    (1, "Jan"), (2, "Fev"), (3, "Mar"), (4, "Abr"),
    (5, "Mai"), (6, "Jun"), (7, "Jul"), (8, "Ago"),
    (9, "Set"), (10, "Out"), (11, "Nov"), (12, "Dez"),
]
MAPA_MES_NUM = {lbl: num for num, lbl in MESES_PT}

# Ordem solicitada: 2026 (1ª planilha) e 2025 (2ª planilha)
FONTES_PLANILHAS = [
    ("OS_FATURADAS_GARANTIA.xlsx", 2026),
    ("OS_FATURADAS_2025.xlsx", 2025),
]


def _fmt_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _to_num(serie: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce").fillna(0.0)
    limpo = (
        serie.astype(str)
        .str.replace("R$", "", regex=False)
        .str.replace(" ", "", regex=False)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(limpo, errors="coerce").fillna(0.0)


def _normalizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    mapa_cols = {
        "N?mero": "Numero",
        "Número": "Numero",
        "Emiss?o": "Emissao",
        "Emissão": "Emissao",
        "Itens L?quido": "Itens Liquido",
        "Itens Líquido": "Itens Liquido",
        "Serv. L?quido": "Serv. Liquido",
        "Serv. Líquido": "Serv. Liquido",
        "Valor L?quido": "Valor Liquido",
        "Valor Líquido": "Valor Liquido",
    }
    return df.rename(columns={c: mapa_cols.get(c, c) for c in df.columns})


def _localizar_arquivo(nome: str) -> Path | None:
    candidatos = [
        Path(nome),
        Path("dados/cru") / nome,
        Path("data/raw") / nome,
    ]
    for p in candidatos:
        if p.exists():
            return p
    return None


@st.cache_data(show_spinner=False)
def _carregar_planilhas_garantia() -> pd.DataFrame:
    frames = []
    for nome, ano_ref in FONTES_PLANILHAS:
        caminho = _localizar_arquivo(nome)
        if caminho is not None:
            xls = pd.ExcelFile(caminho)
            df_tmp = _normalizar_colunas(pd.read_excel(caminho, sheet_name=xls.sheet_names[0]))
            df_tmp["Ano_Ref"] = ano_ref
            df_tmp["__origem"] = nome
            frames.append(df_tmp)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)


def _injetar_js_interativo(tema: str):
    components.html(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const tema = "{tema}";
            const cards = doc.querySelectorAll(".v360-kpi-glass");
            cards.forEach((card) => {{
                card.addEventListener("mousemove", (e) => {{
                    const rect = card.getBoundingClientRect();
                    const x = e.clientX - rect.left;
                    const y = e.clientY - rect.top;
                    const glow = tema === "claro"
                        ? "rgba(217, 119, 6, 0.14)"
                        : "rgba(251, 191, 36, 0.18)";
                    card.style.background = `radial-gradient(280px circle at ${{x}}px ${{y}}px, ${{glow}}, ${{tema === "claro" ? "rgba(255,255,255,0.96)" : "rgba(15,23,34,0.92)"}})`;
                }});
                card.addEventListener("mouseleave", () => {{
                    card.style.background = tema === "claro" ? "#ffffff" : "rgba(15, 23, 34, 0.90)";
                }});
            }});
        }})();
        </script>
        """,
        height=0,
    )


def render(df):
    tema = st.session_state.get("tema_ui", "noturno")
    is_claro = tema == "claro"

    card_bg = "#ffffff" if is_claro else "rgba(15, 23, 34, 0.90)"
    card_border = "#d97706" if is_claro else "rgba(251, 191, 36, 0.30)"
    txt_main = "#090d16" if is_claro else "#f8fafc"
    txt_sub = "#475569" if is_claro else "#94a3b8"
    label_color = "#92400e" if is_claro else "#fbbf24"
    leg_bg = "#f8fafc" if is_claro else "rgba(15, 23, 34, 0.80)"
    leg_border = "#cbd5e1" if is_claro else "rgba(148, 163, 184, 0.18)"
    plotly_template = "plotly_white" if is_claro else "plotly_dark"

    st.markdown(
        f"""
        <style>
            @keyframes fadeSlideUp {{
                from {{ opacity: 0; transform: translateY(8px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}
            .v360-dash-banner {{
                display: flex;
                flex-wrap: wrap;
                justify-content: space-between;
                align-items: center;
                gap: 12px;
                padding: 18px 22px;
                border-radius: 18px;
                background: {card_bg};
                border: 1.5px solid {card_border};
                box-shadow: 0 14px 32px rgba(0, 0, 0, 0.12);
                margin-bottom: 16px;
                animation: fadeSlideUp 0.35s ease;
            }}
            .v360-dash-title {{
                margin: 0;
                font-size: 1.35rem;
                font-weight: 900;
                color: {txt_main};
                letter-spacing: -0.02em;
            }}
            .v360-dash-sub {{
                margin: 4px 0 0 0;
                font-size: 0.92rem;
                font-weight: 700;
                color: {txt_sub};
            }}
            .v360-chip {{
                display: inline-flex;
                align-items: center;
                gap: 6px;
                padding: 6px 12px;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 800;
                background: linear-gradient(135deg, #b45309 0%, #d97706 55%, #fbbf24 100%);
                color: #160d02;
            }}
            .v360-kpi-glass {{
                padding: 20px 22px;
                border-radius: 18px;
                background: {card_bg};
                border: 1.5px solid {card_border};
                box-shadow: 0 16px 36px rgba(0, 0, 0, 0.14);
                transition: transform 0.18s ease, border-color 0.18s ease;
                animation: fadeSlideUp 0.4s ease;
                margin-bottom: 12px;
            }}
            .v360-kpi-glass:hover {{
                transform: translateY(-3px);
                border-color: #f59e0b;
            }}
            .v360-kpi-label {{
                font-size: 0.78rem;
                font-weight: 900;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: {label_color};
            }}
            .v360-kpi-value {{
                font-size: 1.62rem;
                font-weight: 900;
                color: {txt_main};
                margin-top: 6px;
                line-height: 1.15;
            }}
            .v360-kpi-sub {{
                font-size: 0.85rem;
                font-weight: 700;
                color: {txt_sub};
                margin-top: 5px;
            }}
            .v360-leg-item {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 10px;
                padding: 10px 14px;
                border-radius: 12px;
                background: {leg_bg};
                border: 1.5px solid {leg_border};
                margin-bottom: 8px;
                font-size: 0.88rem;
                font-weight: 800;
                color: {txt_main};
            }}
            .v360-leg-left {{
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .v360-leg-dot {{
                width: 14px;
                height: 14px;
                border-radius: 4px;
                flex-shrink: 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    df_base = _carregar_planilhas_garantia()
    if df_base.empty:
        df_base = st.session_state.get("df_os_global", df)

    if df_base is None or df_base.empty:
        st.info("Nenhuma Ordem de Serviço faturada encontrada.")
        return

    df_work = _normalizar_colunas(df_base.copy())

    if "Ano_Ref" not in df_work.columns:
        dt_fallback = pd.to_datetime(df_work.get("Emissao"), format="%d/%m/%Y", errors="coerce")
        df_work["Ano_Ref"] = dt_fallback.dt.year

    col_recep = "Recep." if "Recep." in df_work.columns else ("Recep" if "Recep" in df_work.columns else None)
    casa_mapa = (
        df_work[col_recep].astype(str).str.strip().str.upper().map(MAPA_RECEP_CASA)
        if col_recep
        else pd.Series(index=df_work.index, dtype="object")
    )

    if "Filial" in df_work.columns:
        filial_limpa = df_work["Filial"].astype(str).str.strip().str.upper()
        filial_valida = filial_limpa.where(filial_limpa.isin(CORES_CASAS.keys()))
        df_work["Casa"] = filial_valida.fillna(casa_mapa).fillna("VALTRA BALSAS")
    else:
        df_work["Casa"] = casa_mapa.fillna("VALTRA BALSAS")

    df_work["itens_num"] = _to_num(df_work["Itens Liquido"]) if "Itens Liquido" in df_work.columns else 0.0
    df_work["serv_num"] = _to_num(df_work["Serv. Liquido"]) if "Serv. Liquido" in df_work.columns else 0.0
    if "Valor Liquido" in df_work.columns:
        df_work["valor_num"] = _to_num(df_work["Valor Liquido"])
    else:
        df_work["valor_num"] = df_work["itens_num"] + df_work["serv_num"]

    dt_emissao = pd.to_datetime(df_work.get("Emissao"), format="%d/%m/%Y", errors="coerce")
    df_work["mes"] = dt_emissao.dt.month

    col_titulo, col_ano, col_mes, col_casa = st.columns([3.0, 1.15, 1.15, 1.55])
    with col_titulo:
        st.markdown(
            """
            <div class="v360-dash-banner">
                <div>
                    <h3 class="v360-dash-title">Painel de Controle</h3>
                    <p class="v360-dash-sub">Faturamento Geral</p>
                </div>
                <span class="v360-chip">4 Casas Consolidadas</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_ano:
        opcoes_ano = ["2025 + 2026", "2026", "2025"]
        ano_sel = st.selectbox("Ano", opcoes_ano, index=0, key="filtro_ano_garantia")
    with col_mes:
        opcoes_mes = ["Todos"] + [lbl for _, lbl in MESES_PT]
        mes_sel = st.selectbox("Mês", opcoes_mes, index=0, key="filtro_mes_garantia")
    with col_casa:
        casas_filtro = [
            "Geral",
            "VALTRA BALSAS",
            "FENDT BALSAS",
            "VALTRA ALTO ALEGRE",
            "VALTRA IMPERATRIZ",
        ]
        casa_sel = st.selectbox("Filtrar Casa", casas_filtro, index=0, key="filtro_casa_garantia")

    if ano_sel == "2025 + 2026":
        df_ano = df_work[df_work["Ano_Ref"].isin([2025, 2026])]
    else:
        df_ano = df_work[df_work["Ano_Ref"] == int(ano_sel)]

    df_ano_casa = df_ano if casa_sel == "Geral" else df_ano[df_ano["Casa"] == casa_sel]

    if mes_sel == "Todos":
        df_filtrado = df_ano_casa
        sub_pecas = f"{len(df_filtrado)} O.S. faturadas"
    else:
        mes_num = MAPA_MES_NUM.get(mes_sel)
        df_filtrado = df_ano_casa[df_ano_casa["mes"] == mes_num] if mes_num else df_ano_casa
        sub_pecas = f"{len(df_filtrado)} O.S. faturadas em {mes_sel}"

    total_itens = float(df_filtrado["itens_num"].sum())
    total_serv = float(df_filtrado["serv_num"].sum())
    total_liq = float(df_filtrado["valor_num"].sum())

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f"""
            <div class="v360-kpi-glass">
                <div class="v360-kpi-label">PEÇAS</div>
                <div class="v360-kpi-value">{_fmt_brl(total_itens)}</div>
                <div class="v360-kpi-sub">{sub_pecas}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div class="v360-kpi-glass">
                <div class="v360-kpi-label">SERVIÇOS</div>
                <div class="v360-kpi-value">{_fmt_brl(total_serv)}</div>
                <div class="v360-kpi-sub">Mão de obra em garantia</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div class="v360-kpi-glass">
                <div class="v360-kpi-label">VALOR LÍQUIDO (Peças + Serviços)</div>
                <div class="v360-kpi-value">{_fmt_brl(total_liq)}</div>
                <div class="v360-kpi-sub">Total líquido • {ano_sel}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    mensal = (
        df_ano_casa.dropna(subset=["mes"])
        .groupby("mes")["valor_num"]
        .sum()
        .reindex([m for m, _ in MESES_PT], fill_value=0.0)
    )
    rotulos_mensais = [_fmt_brl(float(v)) for v in mensal.values]
    max_y = float(mensal.max()) if len(mensal) else 0.0

    titulo_linha = f"Faturamento Geral • {ano_sel}" if casa_sel == "Geral" else f"Faturamento Geral • {casa_sel} ({ano_sel})"
    fig_linha = go.Figure()
    fig_linha.add_trace(
        go.Scatter(
            x=[lbl for _, lbl in MESES_PT],
            y=mensal.values,
            mode="lines+markers+text",
            text=rotulos_mensais,
            textposition="top center",
            textfont=dict(size=10, color=txt_main),
            cliponaxis=False,
            name=f"Valor Líquido ({ano_sel})",
            line=dict(color="#d97706", width=3.2),
            marker=dict(size=8, color="#fbbf24", line=dict(color="#78350f", width=1.5)),
            fill="tozeroy",
            fillcolor="rgba(245, 158, 11, 0.16)",
        )
    )
    fig_linha.update_layout(
        title=titulo_linha,
        xaxis_title="Mês",
        yaxis_title="Valor Líquido (R$)",
        yaxis=dict(range=[0, max_y * 1.18] if max_y > 0 else None),
        height=360,
        margin=dict(l=16, r=24, t=58, b=16),
        template=plotly_template,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_linha, use_container_width=True)

    df_pizza = df_ano if mes_sel == "Todos" else df_ano[df_ano["mes"] == MAPA_MES_NUM.get(mes_sel)]
    st.markdown(f"### O.S. por Casa ({ano_sel} • {mes_sel})")
    ordem_casas = ["VALTRA BALSAS", "FENDT BALSAS", "VALTRA ALTO ALEGRE", "VALTRA IMPERATRIZ"]
    contagem_raw = df_pizza["Casa"].value_counts()
    labels_pie = [c for c in ordem_casas if contagem_raw.get(c, 0) > 0]
    valores_pie = [int(contagem_raw.get(c, 0)) for c in labels_pie]
    cores_pie = [CORES_CASAS[c] for c in labels_pie]

    col_pizza, col_leg = st.columns([2.2, 1.35])
    with col_pizza:
        fig_pie = go.Figure(
            data=[
                go.Pie(
                    labels=labels_pie,
                    values=valores_pie,
                    marker=dict(colors=cores_pie, line=dict(color="#0b1119" if not is_claro else "#ffffff", width=2)),
                    textinfo="percent+value",
                    showlegend=False,
                )
            ]
        )
        fig_pie.update_layout(
            height=330,
            margin=dict(l=10, r=10, t=20, b=10),
            template=plotly_template,
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_leg:
        total_periodo = sum(valores_pie) or 1
        for casa_nome, qtd in zip(labels_pie, valores_pie):
            cor = CORES_CASAS[casa_nome]
            pct = (qtd / total_periodo) * 100
            st.markdown(
                f"""
                <div class="v360-leg-item">
                    <div class="v360-leg-left">
                        <span class="v360-leg-dot" style="background:{cor};"></span>
                        <span>{casa_nome}</span>
                    </div>
                    <span>{qtd} O.S. ({pct:.1f}%)</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    _injetar_js_interativo(tema)
