from datetime import date, timedelta
import pandas as pd
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela, salvar_registro


GESTACAO_DIAS = 283
DIAS_DESCANSO_SECA = int(PARAMETROS_BACABA.get("descanso_secagem_dias", 60))
DIAS_DG = 30
DIAS_RETORNO_CIO = 21
DIAS_PRE_PARTO = 15


def _aplicar_estilo_repro():
    st.markdown(
        """
        <style>
            .repro-hero {
                padding: 18px 22px;
                border-radius: 18px;
                background: rgba(15, 23, 34, 0.90);
                border: 1px solid rgba(52, 211, 153, 0.25);
                margin-bottom: 14px;
            }
            .repro-title {
                margin: 0;
                font-size: 1.38rem;
                font-weight: 800;
                color: #f8fafc;
            }
            .repro-sub {
                margin: 4px 0 0 0;
                font-size: 0.88rem;
                color: #94a3b8;
            }
            .alerta-card {
                padding: 14px 16px;
                border-radius: 14px;
                background: rgba(15, 23, 34, 0.92);
                border: 1px solid rgba(148, 163, 184, 0.16);
                margin-bottom: 10px;
            }
            .alerta-urgente {
                border-left: 4px solid #ef4444;
                background: rgba(239, 68, 68, 0.08);
            }
            .alerta-atencao {
                border-left: 4px solid #f59e0b;
                background: rgba(245, 158, 11, 0.08);
            }
            .alerta-info {
                border-left: 4px solid #10b981;
                background: rgba(16, 185, 129, 0.08);
            }
            .alerta-badge {
                display: inline-block;
                font-size: 0.70rem;
                font-weight: 800;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                padding: 2px 8px;
                border-radius: 999px;
                background: rgba(255, 255, 255, 0.08);
                color: #f8fafc;
                margin-bottom: 6px;
            }
            .alerta-head {
                font-size: 0.98rem;
                font-weight: 700;
                color: #f8fafc;
            }
            .alerta-desc {
                font-size: 0.83rem;
                color: #cbd5e1;
                margin-top: 2px;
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
            }
            div[data-testid="stForm"] {
                background: rgba(13, 20, 30, 0.94) !important;
                border: 1px solid rgba(52, 211, 153, 0.28) !important;
                border-radius: 18px !important;
                padding: 18px 20px !important;
                margin-bottom: 16px !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _fmt_br(d) -> str:
    dt = pd.to_datetime(d, errors="coerce")
    return "—" if pd.isna(dt) else dt.strftime("%d/%m/%Y")


def _carregar_opcoes_brinco(df_animais: pd.DataFrame) -> list[str]:
    if df_animais.empty or "brinco" not in df_animais.columns:
        return []
    ativos = df_animais
    if "status" in df_animais.columns:
        ativos = df_animais[df_animais["status"].astype(str) == "Ativo"]
    return sorted(ativos["brinco"].dropna().astype(str).unique().tolist())


def _gerar_alertas(df_repro: pd.DataFrame, df_secagem: pd.DataFrame) -> list[dict]:
    if df_repro.empty:
        return []

    hoje = date.today()
    secas_set = set()
    if not df_secagem.empty and "brinco" in df_secagem.columns:
        secas_set = set(df_secagem["brinco"].astype(str).str.strip().str.lower().tolist())

    alertas = []
    for _, row in df_repro.iterrows():
        brinco = str(row.get("brinco") or "").strip()
        if not brinco:
            continue

        dt_ev = pd.to_datetime(row.get("data_evento"), errors="coerce")
        dt_prev = pd.to_datetime(row.get("previsao_parto"), errors="coerce")
        diag = str(row.get("diagnostico") or "Pendente").strip()
        tipo = str(row.get("tipo") or "IATF")

        if pd.isna(dt_prev) and not pd.isna(dt_ev):
            dt_prev = dt_ev + pd.Timedelta(days=GESTACAO_DIAS)

        # 1) Retorno de cio (+21 dias) para pendentes
        if diag == "Pendente" and not pd.isna(dt_ev):
            alvo_cio = (dt_ev + pd.Timedelta(days=DIAS_RETORNO_CIO)).date()
            dias_rest = (alvo_cio - hoje).days
            if -5 <= dias_rest <= 7:
                alertas.append({
                    "nivel": "atencao" if dias_rest >= 0 else "urgente",
                    "prioridade": 1 if dias_rest < 0 else 2,
                    "tipo": "Retorno de Cio",
                    "brinco": brinco,
                    "data": alvo_cio,
                    "dias": dias_rest,
                    "msg": f"Observar cio pós-{tipo} (21 dias). Se repetir, agendar nova inseminação.",
                })

            # 2) Diagnóstico de Gestação (+30 dias)
            alvo_dg = (dt_ev + pd.Timedelta(days=DIAS_DG)).date()
            dias_dg = (alvo_dg - hoje).days
            if -15 <= dias_dg <= 14:
                alertas.append({
                    "nivel": "urgente" if dias_dg <= 2 else "atencao",
                    "prioridade": 0 if dias_dg <= 2 else 2,
                    "tipo": "Diagnóstico (DG)",
                    "brinco": brinco,
                    "data": alvo_dg,
                    "dias": dias_dg,
                    "msg": f"Realizar toque/ultrassom para confirmar prenhez ({tipo} em {dt_ev.strftime('%d/%m/%Y')}).",
                })

        # 3) Vaca vazia -> Nova inseminação
        if diag == "Vazia":
            alertas.append({
                "nivel": "urgente",
                "prioridade": 1,
                "tipo": "Nova Inseminação",
                "brinco": brinco,
                "data": hoje,
                "dias": 0,
                "msg": "Animal diagnosticado vazio. Incluir no próximo protocolo IATF / cobertura.",
            })

        # 4) Janela de secagem (60 dias antes do parto) e Parto previsto
        if diag == "Prenhe" and not pd.isna(dt_prev):
            parto_date = dt_prev.date()
            seca_date = parto_date - timedelta(days=DIAS_DESCANSO_SECA)
            pre_parto_date = parto_date - timedelta(days=DIAS_PRE_PARTO)

            dias_seca = (seca_date - hoje).days
            if brinco.lower() not in secas_set and -10 <= dias_seca <= 21:
                alertas.append({
                    "nivel": "urgente" if dias_seca <= 3 else "atencao",
                    "prioridade": 0 if dias_seca <= 3 else 2,
                    "tipo": "Secagem (60d)",
                    "brinco": brinco,
                    "data": seca_date,
                    "dias": dias_seca,
                    "msg": f"Programar secagem para descanso de {DIAS_DESCANSO_SECA} dias antes do parto ({parto_date.strftime('%d/%m/%Y')}).",
                })

            dias_parto = (parto_date - hoje).days
            if -7 <= dias_parto <= 30:
                if dias_parto <= DIAS_PRE_PARTO:
                    nivel = "urgente" if dias_parto <= 5 else "atencao"
                    prio = 0 if dias_parto <= 5 else 1
                else:
                    nivel = "info"
                    prio = 3
                alertas.append({
                    "nivel": nivel,
                    "prioridade": prio,
                    "tipo": "Previsão de Parto",
                    "brinco": brinco,
                    "data": parto_date,
                    "dias": dias_parto,
                    "msg": f"Parto previsto para {parto_date.strftime('%d/%m/%Y')} (lote maternidade a partir de {pre_parto_date.strftime('%d/%m/%Y')}).",
                })

    alertas.sort(key=lambda x: (x["prioridade"], x["dias"]))
    return alertas


def _montar_texto_whatsapp(alertas: list[dict]) -> str:
    if not alertas:
        return "Fazenda Bacaba — Controle Reprodutivo: nenhum alerta crítico para os próximos dias."

    linhas = [
        f"*VISÃO 360 • Fazenda Bacaba* ({date.today().strftime('%d/%m/%Y')})",
        "*Resumo de Alertas Reprodutivos:*",
        "",
    ]
    for a in alertas[:15]:
        if a["dias"] < 0:
            prazo = f"ATRASADO {abs(a['dias'])}d"
        elif a["dias"] == 0:
            prazo = "HOJE"
        else:
            prazo = f"em {a['dias']}d"
        linhas.append(f"• [{a['tipo']}] Brinco *{a['brinco']}* — {a['data'].strftime('%d/%m/%Y')} ({prazo})")
    return "\n".join(linhas)


def render():
    _aplicar_estilo_repro()

    if "bacaba_form_repro_aberto" not in st.session_state:
        st.session_state["bacaba_form_repro_aberto"] = False

    df_animais = listar_tabela("bacaba_animais")
    df_repro = listar_tabela("bacaba_reproducao")
    df_partos = listar_tabela("bacaba_partos")
    df_secagem = listar_tabela("bacaba_secagem")
    brincos = _carregar_opcoes_brinco(df_animais)

    col_tit, col_btn = st.columns([4.4, 1.6])
    with col_tit:
        st.markdown(
            """
            <div class="repro-hero">
                <h3 class="repro-title">🧬 Controle Reprodutivo & Inseminação</h3>
                <p class="repro-sub">Régua automática de 283 dias: retorno de cio (21d), DG (30d), secagem (60d pré-parto) e partos.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_btn:
        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        rotulo = "✖ Fechar" if st.session_state["bacaba_form_repro_aberto"] else "＋ Nova Inseminação"
        if st.button(rotulo, use_container_width=True, type="primary", key="btn_toggle_repro"):
            st.session_state["bacaba_form_repro_aberto"] = not st.session_state["bacaba_form_repro_aberto"]
            st.rerun()

    # Mini card recolhível para nova inseminação / cobertura
    if st.session_state["bacaba_form_repro_aberto"]:
        with st.form("form_repro_mini", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            if brincos:
                brinco = c1.selectbox("Brinco da vaca *", brincos)
            else:
                brinco = c1.text_input("Brinco da vaca *", placeholder="Ex.: 5737-CF").strip()
            tipo = c2.selectbox("Protocolo / Tipo", ["IATF", "Cobertura Natural", "Repasse", "Inseminação Conv."])
            data_ev = c3.date_input("Data da inseminação/cob.", value=date.today(), format="DD/MM/YYYY")

            c4, c5, c6 = st.columns(3)
            touro = c4.text_input("Touro / Sêmen / Lote", placeholder="Ex.: Girolando 5/8").strip()
            diag = c5.selectbox("Diagnóstico atual", ["Pendente", "Prenhe", "Vazia"])
            previsao = c6.date_input("Previsão de parto (283d)", value=data_ev + timedelta(days=GESTACAO_DIAS), format="DD/MM/YYYY")

            b1, b2 = st.columns([2, 1])
            salvar = b1.form_submit_button("Salvar Registro", use_container_width=True)
            cancelar = b2.form_submit_button("Cancelar", use_container_width=True)

            if cancelar:
                st.session_state["bacaba_form_repro_aberto"] = False
                st.rerun()

            if salvar:
                if not str(brinco).strip():
                    st.error("Informe o brinco da vaca.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_reproducao",
                        {
                            "brinco": str(brinco).strip(),
                            "tipo": tipo,
                            "data_evento": data_ev,
                            "touro_semen": touro or None,
                            "diagnostico": diag,
                            "previsao_parto": previsao,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.session_state["bacaba_form_repro_aberto"] = False
                    st.rerun()

    # Alertas e KPIs de eficiência
    alertas = _gerar_alertas(df_repro, df_secagem)
    urgentes = sum(1 for a in alertas if a["nivel"] == "urgente")

    total_reg = len(df_repro)
    prenhes = int((df_repro["diagnostico"] == "Prenhe").sum()) if (not df_repro.empty and "diagnostico" in df_repro.columns) else 0
    vazias = int((df_repro["diagnostico"] == "Vazia").sum()) if (not df_repro.empty and "diagnostico" in df_repro.columns) else 0
    pendentes = int((df_repro["diagnostico"] == "Pendente").sum()) if (not df_repro.empty and "diagnostico" in df_repro.columns) else 0
    avaliadas = prenhes + vazias
    taxa_prenhez = (prenhes / avaliadas * 100) if avaliadas > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Inseminações / Cob.", f"{total_reg}", f"Pendentes DG: {pendentes}")
    k2.metric("Prenhes", f"{prenhes}", f"Vazias: {vazias}")
    k3.metric("Taxa de Prenhez", f"{taxa_prenhez:.1f}%", "Sobre DGs concluídos")
    k4.metric("Alertas Ativos", f"{len(alertas)}", f"Urgentes: {urgentes}")

    tab_alertas, tab_hist, tab_partos, tab_sec = st.tabs([
        f"🔔 Alertas & WhatsApp ({len(alertas)})",
        "📋 Histórico IATF / Cob.",
        "🐣 Partos & Crias",
        "🛌 Secagem (60 dias)",
    ])

    with tab_alertas:
        if not alertas:
            st.info("Nenhum alerta pendente para os próximos dias. Assim que cadastrar inseminações, a régua automática avisa aqui.")
        else:
            for a in alertas:
                css_cls = f"alerta-{a['nivel']}"
                if a["dias"] < 0:
                    prazo_txt = f"Atrasado {abs(a['dias'])} dia(s)"
                elif a["dias"] == 0:
                    prazo_txt = "Hoje"
                else:
                    prazo_txt = f"Em {a['dias']} dia(s)"
                st.markdown(
                    f"""
                    <div class="alerta-card {css_cls}">
                        <span class="alerta-badge">{a['tipo']} • {prazo_txt}</span>
                        <div class="alerta-head">🏷️ Brinco {a['brinco']} — {a['data'].strftime('%d/%m/%Y')}</div>
                        <div class="alerta-desc">{a['msg']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with st.expander("📲 Comunicado pronto para copiar e enviar no WhatsApp", expanded=False):
                st.code(_montar_texto_whatsapp(alertas), language=None)

    with tab_hist:
        if df_repro.empty:
            st.info("Nenhuma inseminação ou cobertura registrada ainda.")
        else:
            f_diag = st.selectbox("Filtrar por diagnóstico", ["Todos", "Pendente", "Prenhe", "Vazia"])
            df_view = df_repro if f_diag == "Todos" else df_repro[df_repro["diagnostico"] == f_diag]
            st.dataframe(df_view, use_container_width=True, hide_index=True)

    with tab_partos:
        with st.form("form_parto_repro", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            mae = c1.selectbox("Brinco da mãe *", brincos) if brincos else c1.text_input("Brinco da mãe *").strip()
            dt_parto = c2.date_input("Data da parição", value=date.today(), format="DD/MM/YYYY")
            sexo = c3.selectbox("Sexo da cria", ["Fêmea", "Macho"])
            c4, c5, c6 = st.columns(3)
            nome_cria = c4.text_input("Nome da cria", placeholder="Ex.: DUQUESA").strip()
            brinco_cria = c5.text_input("Brinco da cria").strip()
            facilidade = c6.selectbox("Facilidade", ["Normal", "Auxiliada", "Distocia"])

            if st.form_submit_button("Registrar Parto", use_container_width=True):
                if not str(mae).strip():
                    st.error("Informe o brinco da mãe.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_partos",
                        {
                            "brinco_mae": str(mae).strip(),
                            "data_parto": dt_parto,
                            "sexo_cria": sexo,
                            "nome_cria": nome_cria or None,
                            "brinco_cria": brinco_cria or None,
                            "facilidade": facilidade,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.rerun()

        if not df_partos.empty:
            st.dataframe(df_partos, use_container_width=True, hide_index=True)

    with tab_sec:
        with st.form("form_secagem_repro", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            brinco_s = c1.selectbox("Brinco da vaca *", brincos, key="sec_brinco") if brincos else c1.text_input("Brinco da vaca *", key="sec_brinco_txt").strip()
            dt_sec = c2.date_input("Data da secagem", value=date.today(), format="DD/MM/YYYY")
            dias_desc = c3.number_input("Dias descanso", min_value=30, max_value=120, value=DIAS_DESCANSO_SECA)
            c4, c5 = st.columns(2)
            prev_p = c4.date_input("Previsão de parto", value=date.today() + timedelta(days=DIAS_DESCANSO_SECA), format="DD/MM/YYYY")
            lote_pp = c5.text_input("Lote pré-parto", value="Secas / Pré-parto").strip()

            if st.form_submit_button("Registrar Secagem", use_container_width=True):
                if not str(brinco_s).strip():
                    st.error("Informe o brinco da vaca.")
                else:
                    ok, msg = salvar_registro(
                        "bacaba_secagem",
                        {
                            "brinco": str(brinco_s).strip(),
                            "data_secagem": dt_sec,
                            "dias_descanso": int(dias_desc),
                            "previsao_parto": prev_p,
                            "lote_pre_parto": lote_pp or None,
                        },
                    )
                    (st.success if ok else st.warning)(msg)
                    st.rerun()

        if not df_secagem.empty:
            st.dataframe(df_secagem, use_container_width=True, hide_index=True)
