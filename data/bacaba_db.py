from datetime import date
import pandas as pd
import streamlit as st

try:
    from supabase import create_client
except Exception:  # pragma: no cover
    create_client = None


PARAMETROS_BACABA = {
    "vacas_total_ref": 40,
    "lactacao_ref": 30,
    "secas_ref": 10,
    "novilhas_ref": 8,
    "bezerros_ref": 10,
    "area_ha": 18,
    "piquetes": 18,
    "capim": "Mombaça (rotacionado, sem silagem)",
    "horarios_ordenha": "4h e 16h",
    "producao_diaria_ref": 700.0,
    "preco_padaria": 3.50,
    "preco_cooperativa": 1.50,
    "descanso_secagem_dias": 60,
    "descarte_idade_anos": 10,
}


def _get_client():
    if create_client is None or "supabase" not in st.secrets:
        return None
    cfg = st.secrets["supabase"]
    url = str(cfg.get("url", "")).strip().rstrip("/")
    key = str(cfg.get("key", "")).strip()
    if not url or not key:
        return None
    return create_client(url, key)


def _cache_key(tabela: str) -> str:
    return f"bacaba_mem_{tabela}"


def listar_tabela(tabela: str, limite: int = 200) -> pd.DataFrame:
    client = _get_client()
    if client is not None:
        try:
            resp = client.table(tabela).select("*").order("id", desc=True).limit(limite).execute()
            rows = resp.data or []
            st.session_state[_cache_key(tabela)] = rows
            return pd.DataFrame(rows)
        except Exception as exc:
            st.session_state["bacaba_db_aviso"] = f"Modo local/sessão ativo em `{tabela}`: {exc}"

    rows = st.session_state.get(_cache_key(tabela), [])
    return pd.DataFrame(rows)


def salvar_registro(tabela: str, payload: dict, conflito_coluna: str | None = None) -> tuple[bool, str]:
    limpo = {
        k: (v.isoformat() if isinstance(v, date) else v)
        for k, v in payload.items()
    }
    client = _get_client()
    if client is not None:
        try:
            query = client.table(tabela)
            if conflito_coluna:
                query.upsert(limpo, on_conflict=conflito_coluna).execute()
            else:
                query.insert(limpo).execute()
            return True, "Salvo no Supabase."
        except Exception as exc:
            # Fallback para não perder o lançamento no celular/campo
            rows = list(st.session_state.get(_cache_key(tabela), []))
            rows.insert(0, limpo)
            st.session_state[_cache_key(tabela)] = rows
            return False, f"Salvo apenas na sessão (Supabase: {exc})"

    rows = list(st.session_state.get(_cache_key(tabela), []))
    rows.insert(0, limpo)
    st.session_state[_cache_key(tabela)] = rows
    return True, "Salvo na sessão (configure [supabase] nos Secrets para persistir na nuvem)."
