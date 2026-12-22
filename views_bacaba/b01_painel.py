import pandas as pd
import streamlit as st
from data.bacaba_db import PARAMETROS_BACABA, listar_tabela


def _fmt_brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render():
    st.markdown("### 📊 Painel do Rebanho — Fazenda Bacaba")
    st.caption("Visão executiva de rebanho, produção, receita estimada, secagem e alertas de descarte.")

    df_animais = listar_tabela("bacaba_animais")
    df_prod = listar_tabela("bacaba_producao_leite")
    df_repro = listar_tabela("bacaba_reproducao")
    df_descarte = listar_tabela("bacaba_descarte")

    total_cab = len(df_animais) if not df_animais.empty else (
        PARAMETROS_BACABA["vacas_total_ref"]
        + PARAMETROS_BACABA["novilhas_ref"]
        + PARAMETROS_BACABA["bezerros_ref"]
    )

    if not df_animais.empty and "categoria" in df_animais.columns:
        ativos = df_animais[df_animais.get("status", "Ativo") == "Ativo"] if "status" in df_animais.columns else df_animais
        lactacao = int((ativos["categoria"] == "Vaca em lactação").sum())
        secas = int((ativos["categoria"] == "Vaca seca").sum())
    else:
        lactacao = PARAMETROS_BACABA["lactacao_ref"]
        secas = PARAMETROS_BACABA["secas_ref"]

    if not df_prod.empty and "litros_total" in df_prod.columns:
        litros_serie = pd.to_numeric(df_prod["litros_total"], errors="coerce").fillna(0)
        prod_ref = float(litros_serie.tail(14).mean()) if len(litros_serie) > 0 else PARAMETROS_BACABA["producao_diaria_ref"]
        pad_ref = float(pd.to_numeric(df_prod.get("litros_padaria", 0), errors="coerce").fillna(0).tail(14).mean())
        coop_ref = float(pd.to_numeric(df_prod.get("litros_cooperativa", 0), errors="coerce").fillna(0).tail(14).mean())
        receita_dia = pad_ref * PARAMETROS_BACABA["preco_padaria"] + coop_ref * PARAMETROS_BACABA["preco_cooperativa"]
    else:
        prod_ref = PARAMETROS_BACABA["producao_diaria_ref"]
        receita_dia = prod_ref * PARAMETROS_BACABA["preco_cooperativa"]

    media_real_lact = (prod_ref / lactacao) if lactacao > 0 else 0.0
    prenhes = int((df_repro["diagnostico"] == "Prenhe").sum()) if (not df_repro.empty and "diagnostico" in df_repro.columns) else 0
    baixas = len(df_descarte) if not df_descarte.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rebanho Registrado", f"{total_cab} cab.", f"Lactação: {lactacao} • Secas: {secas}")
    c2.metric("Produção Ref. / Dia", f"{prod_ref:,.1f} L".replace(",", "X").replace(".", ",").replace("X", "."), f"Média: {media_real_lact:.1f} L/vaca")
    c3.metric("Prenhes (IATF/Cob.)", f"{prenhes}", "Janela seca: 60 dias")
    c4.metric("Receita Est. / Dia", _fmt_brl(receita_dia), "Pad. R$ 3,50 • Coop R$ 1,50")

    st.divider()
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Parâmetros Operacionais")
        st.write(
            f"- **Área / Piquetes:** {PARAMETROS_BACABA['area_ha']} ha em {PARAMETROS_BACABA['piquetes']} piquetes ({PARAMETROS_BACABA['capim']})\n"
            f"- **Ordenhas:** {PARAMETROS_BACABA['horarios_ordenha']} (confirmar 1x ou 2x no lançamento)\n"
            f"- **Descarte de referência:** ~{PARAMETROS_BACABA['descarte_idade_anos']} anos • **Baixas registradas:** {baixas}"
        )
    with col_b:
        st.markdown("#### Conferência de Base")
        if df_animais.empty:
            st.info("Ainda não há animais na tabela `bacaba_animais`. Use **Rebanho/Categorias** para cadastrar.")
        else:
            st.success(f"{len(df_animais)} ficha(s) carregada(s) no banco.")

