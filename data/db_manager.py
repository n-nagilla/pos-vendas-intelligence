import os
import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st
from supabase import Client, create_client

DB_PATH = "data/garantias.db"


def init_db():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ordens_servico (
            Numero INTEGER PRIMARY KEY,
            Tipo TEXT,
            Cliente TEXT,
            Modelo TEXT,
            Serie TEXT,
            Recep TEXT,
            Chassi TEXT,
            Emissao TEXT,
            Prometida TEXT,
            Itens_Liquido REAL DEFAULT 0,
            Serv_Liquido REAL DEFAULT 0,
            Valor_Liquido REAL DEFAULT 0,
            Operacao TEXT,
            Marca TEXT DEFAULT '',
            Consultor_Responsavel TEXT DEFAULT '',
            Dono_OS TEXT DEFAULT '',
            Descricao_Servico TEXT DEFAULT '',
            Necessita_Peca TEXT DEFAULT 'Não',
            Pedido_Peca TEXT DEFAULT '',
            Data_Pedido_Peca TEXT DEFAULT '',
            Previsao_Peca TEXT DEFAULT '',
            Peca_BO TEXT DEFAULT 'Não',
            Codigo_Descricao_Peca TEXT DEFAULT '',
            Data_Atendimento TEXT DEFAULT '',
            Servico_Concluido TEXT DEFAULT 'Não',
            Gargalo_Atual TEXT DEFAULT '',
            Status_Garantia TEXT DEFAULT 'Aberta na Oficina',
            AOL_Protocolo TEXT DEFAULT '',
            Processo_Fabrica TEXT DEFAULT '',
            Data_Submissao TEXT DEFAULT '',
            Data_Aprovacao TEXT DEFAULT '',
            Data_Rejeicao TEXT DEFAULT '',
            Motivo_Rejeicao TEXT DEFAULT '',
            Valor_Solicitado REAL DEFAULT 0,
            Valor_Aprovado REAL DEFAULT 0,
            Data_Faturamento TEXT DEFAULT '',
            Valor_Faturado REAL DEFAULT 0,
            Processo_Encerrado TEXT DEFAULT 'Não',
            Responsavel TEXT DEFAULT '',
            Proxima_Acao TEXT DEFAULT '',
            Prazo_Acao TEXT DEFAULT '',
            Observacoes TEXT DEFAULT '',
            Atualizado_Em TEXT
        )
    """)
    conn.commit()
    conn.close()


def sincronizar_excel_com_db(caminho_excel="data/raw/GARANTIAS EM ABERTO - MARDISA AGRO.xlsx"):
    init_db()
    if not os.path.exists(caminho_excel):
        return

    df_raw = pd.read_excel(caminho_excel, sheet_name=0)
    idx_header = 1
    df = df_raw.iloc[idx_header + 1 :].copy()
    df.columns = [str(c).strip() for c in df_raw.iloc[idx_header].tolist()]

    df["Numero"] = pd.to_numeric(df["Numero"], errors="coerce").fillna(0).astype(int)
    df = df[df["Numero"] > 0]

    for col in ["Itens Liquido", "Serv. Liquido", "Valor Liquido"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    def mapear_filial(cod):
        s = str(cod).upper()
        if "223" in s:
            return "Imperatriz"
        elif "225" in s:
            return "Alto Alegre"
        elif "221" in s:
            return "Fendt Balsas"
        elif "222" in s:
            return "Valtra Balsas"
        return "Regional"

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    agora = datetime.now().strftime("%Y-%m-%d %H:%M")

    for _, row in df.iterrows():
        num = int(row["Numero"])
        tipo = str(row.get("Tipo", ""))
        cliente = str(row.get("Cliente", ""))
        modelo = str(row.get("Modelo", ""))
        recep = str(row.get("Recep.", ""))
        chassi = str(row.get("Chassi", ""))
        emissao = str(row.get("Emissao", ""))
        prometida = str(row.get("Prometida", ""))
        itens = float(row.get("Itens Liquido", 0))
        serv = float(row.get("Serv. Liquido", 0))
        valor = float(row.get("Valor Liquido", 0))
        operacao = mapear_filial(recep)

        cursor.execute("SELECT Numero FROM ordens_servico WHERE Numero = ?", (num,))
        existe = cursor.fetchone()

        if not existe:
            cursor.execute(
                """
                INSERT INTO ordens_servico (
                    Numero, Tipo, Cliente, Modelo, Recep, Chassi, Emissao, Prometida,
                    Itens_Liquido, Serv_Liquido, Valor_Liquido, Operacao, Atualizado_Em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (num, tipo, cliente, modelo, recep, chassi, emissao, prometida, itens, serv, valor, operacao, agora),
            )
        else:
            cursor.execute(
                """
                UPDATE ordens_servico
                SET Itens_Liquido = ?, Serv_Liquido = ?, Valor_Liquido = ?, Operacao = ?
                WHERE Numero = ?
            """,
                (itens, serv, valor, operacao, num),
            )

    conn.commit()
    conn.close()


def carregar_dados_gestao():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM ordens_servico", conn)
    conn.close()

    if df.empty:
        return df

    df["Emissao_dt"] = pd.to_datetime(df["Emissao"], format="%d/%m/%Y", errors="coerce")
    hoje = datetime.now()
    df["Dias_Aberto"] = (hoje - df["Emissao_dt"]).dt.days.fillna(0).astype(int)
    return df


def atualizar_os_completa(num_os, dados_dict):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    agora = datetime.now().strftime("%Y-%m-%d %H:%M")

    campos = ", ".join([f"{k} = ?" for k in dados_dict.keys()])
    valores = list(dados_dict.values())
    valores.extend([agora, num_os])

    query = f"UPDATE ordens_servico SET {campos}, Atualizado_Em = ? WHERE Numero = ?"
    cursor.execute(query, valores)
    conn.commit()
    conn.close()


# --- INTEGRAÇÃO SUPABASE (ENTREGA TÉCNICA / GARANTIA NF-e) ---


def _get_supabase_client() -> Client | None:
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
        return create_client(url, key)
    except Exception:
        return None


def salvar_registro_garantia_supabase(registro: dict) -> tuple[bool, str]:
    client = _get_supabase_client()
    if client is None:
        return False, "Credenciais do Supabase não configuradas em st.secrets."

    payload = {
        "chassi": registro.get("Chassi", "").strip().upper(),
        "cliente": registro.get("Cliente", "").strip(),
        "cpf": registro.get("CPF", "").strip(),
        "fone": registro.get("Fone", "").strip(),
        "municipio_uf": registro.get("Municipio_UF", "").strip(),
        "cep": registro.get("CEP", "").strip(),
        "produto_marca": registro.get("Produto_Marca", "").strip(),
        "numero_motor": registro.get("Numero_Motor", "").strip(),
        "ano_modelo_fab": registro.get("Ano_Modelo_Fab", "").strip(),
        "emissao_nf": registro.get("Emissao_NF", "").strip(),
        "confirmado_em": datetime.now().isoformat(),
    }

    try:
        client.table("registros_garantia_nf").upsert(payload, on_conflict="chassi").execute()
        return True, "Registro salvo permanentemente no Supabase!"
    except Exception as e:
        return False, f"Erro ao salvar no Supabase: {e}"


def carregar_registros_garantia_supabase() -> pd.DataFrame:
    client = _get_supabase_client()
    if client is None:
        return pd.DataFrame()

    try:
        resp = (
            client.table("registros_garantia_nf")
            .select("*")
            .order("confirmado_em", desc=True)
            .execute()
        )
        dados = resp.data or []
        if not dados:
            return pd.DataFrame()

        df_supa = pd.DataFrame(dados)
        if "confirmado_em" in df_supa.columns:
            df_supa["confirmado_em"] = (
                pd.to_datetime(df_supa["confirmado_em"], errors="coerce")
                .dt.strftime("%d/%m/%Y %H:%M")
                .fillna("")
            )

        df_supa = df_supa.rename(
            columns={
                "cliente": "Cliente",
                "cpf": "CPF",
                "fone": "Fone",
                "municipio_uf": "Municipio_UF",
                "cep": "CEP",
                "produto_marca": "Produto_Marca",
                "chassi": "Chassi",
                "numero_motor": "Numero_Motor",
                "ano_modelo_fab": "Ano_Modelo_Fab",
                "emissao_nf": "Emissao_NF",
                "confirmado_em": "Confirmado_Em",
            }
        )
        colunas_ordem = [
            "Confirmado_Em",
            "Cliente",
            "CPF",
            "Fone",
            "Municipio_UF",
            "CEP",
            "Produto_Marca",
            "Chassi",
            "Numero_Motor",
            "Ano_Modelo_Fab",
            "Emissao_NF",
        ]
        colunas_existentes = [c for c in colunas_ordem if c in df_supa.columns]
        return df_supa[colunas_existentes]
    except Exception:
        return pd.DataFrame()
