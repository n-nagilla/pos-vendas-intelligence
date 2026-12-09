import io
import re
import pdfplumber
import streamlit as st


def _limpar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def _extrair_texto_pdf(arquivo_bytes: bytes) -> str:
    partes = []
    with pdfplumber.open(io.BytesIO(arquivo_bytes)) as pdf:
        for pagina in pdf.pages:
            txt = pagina.extract_text(layout=True) or pagina.extract_text()
            if txt:
                partes.append(txt)
    return "\n".join(partes)


def _extrair_fone_celular(texto: str) -> str:
    """
    Busca números de telefone e prioriza celular (iniciando por 9, ex.: 99981..., 99985...),
    evitando telefones fixos como 3541 / 3542.
    """
    candidatos = re.findall(r"\(?\d{2}\)?\s*\d{4,5}-?\d{4}", texto or "")
    limpos = []
    for cand in candidatos:
        digitos = re.sub(r"\D", "", cand)
        # Se vier com DDD (10 ou 11 dígitos), pega o número local sem DDD para testar início
        if len(digitos) == 11:
            local = digitos[2:]
        elif len(digitos) == 10:
            local = digitos[2:]
        elif len(digitos) in (8, 9):
            local = digitos
        else:
            continue

        # Evita prefixos fixos comuns da região/filial (ex.: 3541, 3542)
        if local.startswith(("3541", "3542")):
            continue

        limpos.append((digitos, local))

    # 1ª prioridade: celular com 9 dígitos começando com 9 (ex.: 9981..., 9985...)
    for digitos, local in limpos:
        if len(local) == 9 and local.startswith("9"):
            return digitos

    # 2ª prioridade: qualquer número que comece com 9 no local
    for digitos, local in limpos:
        if local.startswith("9"):
            return digitos

    return ""


def _parsear_nf_garantia(texto: str) -> dict:
    t = texto or ""

    # Isola a seção DESTINATÁRIO / REMETENTE (até CÁLCULO DO IMPOSTO)
    m_dest = re.search(
        r"DESTINAT[ÁA]RIO(?:\s*/?\s*REMETENTE)?(.*?)(?:C[ÁA]LCULO\s+DO\s+IMPOSTO|$)",
        t,
        re.IGNORECASE | re.DOTALL,
    )
    bloco_dest = m_dest.group(1) if m_dest else t
    linhas_dest = [_limpar(l) for l in bloco_dest.splitlines() if _limpar(l)]

    # Isola bloco de produtos/dados adicionais para máquina e emissão
    m_prod_bloco = re.search(
        r"(?:DADOS\s+DOS\s+PRODUTOS|TRATOR\s+AGRICOLA)(.*?)(?:C[ÁA]LCULO\s+DO\s+ISSQN|RESERVADO\s+AO\s+FISCO|$)",
        t,
        re.IGNORECASE | re.DOTALL,
    )
    bloco_prod = m_prod_bloco.group(1) if m_prod_bloco else t

    # --- NOME / RAZÃO SOCIAL ---
    nome_cliente = ""
    for i, linha in enumerate(linhas_dest):
        if re.search(r"NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL", linha, re.IGNORECASE):
            for cand in linhas_dest[i + 1 : i + 4]:
                if re.search(r"(?:ENDERE[ÇC]O|CNPJ|CPF|INSCRI[ÇC][ÃA]O|DATA\s+DA\s+EMISS)", cand, re.IGNORECASE):
                    continue
                limpo = re.split(r"\s{2,}|\bCNPJ\b|\bCPF\b|\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}/\d{2}/\d{4}", cand)[0]
                limpo = re.sub(r"[^A-ZÀ-Ú\s.&-]", "", limpo, flags=re.IGNORECASE).strip(" -:")
                if len(limpo) >= 4:
                    nome_cliente = _limpar(limpo)
                    break
            break

    # --- CPF ---
    m_cpf = re.search(r"\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b", bloco_dest)
    if not m_cpf:
        todos_cpf = re.findall(r"\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b", t)
        cpf = todos_cpf[-1] if todos_cpf else ""
    else:
        cpf = m_cpf.group(1)

    # --- FONE (priorizando celular 99981... e ignorando fixos como 3541) ---
    fone = _extrair_fone_celular(bloco_dest) or _extrair_fone_celular(t)

    # --- MUNICÍPIO / UF ---
    municipio = ""
    uf = ""
    for i, linha in enumerate(linhas_dest):
        if re.search(r"^MUNIC[ÍI]PIO\b", linha, re.IGNORECASE):
            for cand in linhas_dest[i + 1 : i + 4]:
                m_uf = re.search(r"\b([A-Z]{2})\b", cand)
                if m_uf:
                    uf = m_uf.group(1).upper()
                    antes_uf = cand[: m_uf.start()].strip()
                    # Remove telefones/números soltos colados na linha
                    antes_uf = re.sub(r"\b\d{8,11}\b", "", antes_uf)
                    antes_uf = re.split(r"\s{2,}", antes_uf)[-1].strip(" -/.,")
                    antes_uf = re.sub(r"[^A-ZÀ-Ú\s]", "", antes_uf, flags=re.IGNORECASE).strip()
                    if len(antes_uf) >= 2:
                        municipio = _limpar(antes_uf)
                    break
            break

    # --- CEP ---
    cep = ""
    for i, linha in enumerate(linhas_dest):
        if re.search(r"\bCEP\b", linha, re.IGNORECASE):
            trecho = linha + " " + " ".join(linhas_dest[i + 1 : i + 3])
            m_cep = re.search(r"\b(\d{5}-?\d{3}|\d{8})\b", trecho)
            if m_cep:
                cep = re.sub(r"\D", "", m_cep.group(1))
                break

    # --- MÁQUINA / NF ---
    m_trator = re.search(r"\b(TRATOR\s+AGRICOLA\s+[A-Z0-9]+(?:\s+[A-Z0-9]+)*)", bloco_prod, re.IGNORECASE)
    if not m_trator:
        m_trator = re.search(r"\b(TRATOR\s+[^\n]+?)(?:\s+\d{8}\b|\s+MARCA:|\n)", bloco_prod, re.IGNORECASE)
    produto_base = _limpar(m_trator.group(1)).upper() if m_trator else ""
    produto_base = re.sub(r"\s+\d{7,8}\s+\d{3}\s+\d{4}.*$", "", produto_base).strip()

    m_marca = re.search(r"MARCA\s*:\s*([A-Z0-9]+)", bloco_prod, re.IGNORECASE)
    marca = m_marca.group(1).upper() if m_marca else ""
    produto_marca = f"{produto_base} ({marca})" if produto_base and marca else (produto_base or marca)

    m_chassi = re.search(r"(?:MONOBLOCO|CHASSI)\s*[:\s]*([A-Z0-9]{17})", t, re.IGNORECASE)
    if not m_chassi:
        m_chassi = re.search(r"\b(9[A-Z0-9]{16})\b", t)
    chassi = m_chassi.group(1).upper() if m_chassi else ""

    m_motor = re.search(r"(?:N\.?\s*MOTOR|N[ÚU]MERO\s+DO\s+MOTOR)\s*[:\s]*([A-Z0-9]+)", t, re.IGNORECASE)
    num_motor = m_motor.group(1).upper() if m_motor else ""

    m_anos = re.search(
        r"ANO\s+MODELO\s*[:\s]*(\d{4})\s*(?:/|\s+)?\s*ANO\s+FAB\.?\s*[:\s]*(\d{4})",
        t,
        re.IGNORECASE,
    )
    ano_modelo_fab = f"{m_anos.group(1)} / {m_anos.group(2)}" if m_anos else ""

    m_data = re.search(r"DATA\s+DA\s+EMISS[ÃA]O[^\d]{0,30}(\d{2}/\d{2}/\d{4})", bloco_dest, re.IGNORECASE)
    if not m_data:
        m_data = re.search(r"EMISS[ÃA]O\s*:\s*(\d{2}/\d{2}/\d{4})", t, re.IGNORECASE)
    data_emissao = m_data.group(1) if m_data else ""

    return {
        "nome_cliente": nome_cliente,
        "cpf": cpf,
        "fone": fone,
        "municipio": municipio,
        "uf": uf,
        "cep": cep,
        "produto_marca": produto_marca,
        "chassi": chassi,
        "num_motor": num_motor,
        "ano_modelo_fab": ano_modelo_fab,
        "data_emissao": data_emissao,
    }


def _card_bloco(titulo: str, itens: list[tuple[str, str]]):
    linhas_html = "".join(
        f"<div style='margin-bottom:6px;'><span style='color:#9ca3af;'>{rotulo}:</span> <b>{valor or '—'}</b></div>"
        for rotulo, valor in itens
    )
    st.markdown(
        f"""
        <div style="
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 10px;
            padding: 16px;
            background: rgba(255,255,255,0.03);
            margin-bottom: 12px;
        ">
            <div style="font-size: 1.05rem; font-weight: 700; margin-bottom: 10px;">{titulo}</div>
            {linhas_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_leitor_nf_garantia():
    st.markdown("### 📄 Leitura de NF-e para Registro de Garantia")
    st.caption("Importe o PDF da nota fiscal para pré-preencher os dados do cliente e da máquina.")

    arquivo = st.file_uploader("Enviar NF-e (PDF)", type=["pdf"], key="nf_garantia_aba08")
    if arquivo is None:
        return

    texto = _extrair_texto_pdf(arquivo.getvalue())
    if not texto.strip():
        st.warning("Não foi possível ler texto nativo deste PDF.")
        return

    dados = _parsear_nf_garantia(texto)
    mun_uf_padrao = f"{dados['municipio']} / {dados['uf']}".strip(" /")

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        _card_bloco(
            "👤 Dados do Cliente",
            [
                ("Nome / Razão Social", dados["nome_cliente"]),
                ("CPF", dados["cpf"]),
                ("Fone", dados["fone"]),
                ("Município / UF", mun_uf_padrao),
                ("CEP", dados["cep"]),
            ],
        )
    with col_c2:
        _card_bloco(
            "🚜 Dados da Máquina / NF",
            [
                ("Produto / Marca", dados["produto_marca"]),
                ("Chassi / Monobloco", dados["chassi"]),
                ("Nº do Motor", dados["num_motor"]),
                ("Ano Modelo / Fabricação", dados["ano_modelo_fab"]),
                ("Data de Emissão da NF", dados["data_emissao"]),
            ],
        )

    with st.form("form_registro_garantia_aba08"):
        st.markdown("#### Conferência dos Dados")
        c1, c2 = st.columns(2)
        with c1:
            nome_val = st.text_input("Nome / Razão Social", value=dados["nome_cliente"])
            cpf_val = st.text_input("CPF", value=dados["cpf"])
            fone_val = st.text_input("Fone", value=dados["fone"])
            mun_uf_val = st.text_input("Município / UF", value=mun_uf_padrao)
            cep_val = st.text_input("CEP", value=dados["cep"])
        with c2:
            prod_val = st.text_input("Produto / Marca", value=dados["produto_marca"])
            chassi_val = st.text_input("Chassi / Monobloco", value=dados["chassi"])
            motor_val = st.text_input("Nº do Motor", value=dados["num_motor"])
            anos_val = st.text_input("Ano Modelo / Ano Fabricação", value=dados["ano_modelo_fab"])
            emissao_val = st.text_input("Data de Emissão da NF", value=dados["data_emissao"])

        confirmar = st.form_submit_button("✅ Confirmar Dados da Garantia", use_container_width=True)
        if confirmar:
            if not chassi_val or not nome_val:
                st.error("Preencha ao menos o Nome / Razão Social e o Chassi / Monobloco.")
            else:
                st.session_state["ultimo_registro_garantia_nf"] = {
                    "nome_cliente": nome_val,
                    "cpf": cpf_val,
                    "fone": fone_val,
                    "municipio_uf": mun_uf_val,
                    "cep": cep_val,
                    "produto_marca": prod_val,
                    "chassi": chassi_val,
                    "num_motor": motor_val,
                    "ano_modelo_fab": anos_val,
                    "data_emissao": emissao_val,
                }
                st.success(f"Dados conferidos para o chassi `{chassi_val}`.")


def render(df):
    st.subheader("📑 Entrega Técnica e Registro de Garantia")
    st.caption("Apresentação do funcionamento, explicação da garantia e conclusão da documentação eletrônica.")

    _render_leitor_nf_garantia()

    st.markdown("---")
    st.markdown("### 📋 Registros de Entrega Técnica")

    if df is None or df.empty:
        st.info("Nenhum registro de entrega técnica encontrado.")
        return

    colunas = [c for c in [
        "Numero", "Cliente", "Modelo", "Serie", "Emissao", "Consultor_Responsavel"
    ] if c in df.columns]

    st.dataframe(df[colunas], use_container_width=True, hide_index=True)
