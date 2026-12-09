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


def _valor_apos_cabecalho(linhas: list[str], padrao_cabecalho: str, filtros_ignorar: list[str] | None = None) -> str:
    """
    Procura uma linha com o cabeçalho desejado e captura o valor na mesma linha
    (se vier após ':' ou muitos espaços) ou na próxima linha útil.
    """
    filtros = filtros_ignorar or []
    for i, linha in enumerate(linhas):
        if re.search(padrao_cabecalho, linha, re.IGNORECASE):
            # 1. Tenta capturar na mesma linha após ':' ou 2+ espaços
            m_mesma = re.search(rf"{padrao_cabecalho}\s*(?::|\s{{2,}})\s*(.+)$", linha, re.IGNORECASE)
            if m_mesma:
                cand = _limpar(m_mesma.group(1))
                if cand and not any(re.search(f, cand, re.IGNORECASE) for f in filtros):
                    return cand

            # 2. Caso contrário, olha as próximas linhas não vazias
            for prox in linhas[i + 1 : i + 4]:
                if not prox or any(re.search(f, prox, re.IGNORECASE) for f in filtros):
                    continue
                return prox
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

    cabecalhos_tabela = [
        r"^NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL",
        r"^ENDERE[ÇC]O\b",
        r"^BAIRRO\s*/?\s*DISTRITO",
        r"^MUNIC[ÍI]PIO\b",
        r"^CEP\b",
        r"^FONE\s*/?\s*FAX\b",
        r"^CNPJ\s*/?\s*CPF\b",
        r"^INSCRI[ÇC][ÃA]O",
        r"^DATA\s+DA\s+EMISS",
    ]

    # --- CLIENTE (foco estrito nos cabeçalhos solicitados) ---
    nome_bruto = _valor_apos_cabecalho(linhas_dest, r"NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL", cabecalhos_tabela)
    nome_cliente = re.split(r"\s{2,}|\bCNPJ\b|\bCPF\b", nome_bruto)[0].strip(" -:")

    mun_bruto = _valor_apos_cabecalho(linhas_dest, r"MUNIC[ÍI]PIO", cabecalhos_tabela)
    # Remove UF final colada se houver (ex.: "FEIRA NOVA DO MARANHAO MA" ou "FEIRA NOVA DO MARANHAO/MA")
    m_mun_uf = re.match(r"^(.+?)\s*(?:[/\-]\s*|\s+)([A-Z]{2})$", mun_bruto)
    if m_mun_uf:
        municipio = _limpar(m_mun_uf.group(1))
        uf = m_mun_uf.group(2).upper()
    else:
        municipio = mun_bruto
        m_uf_fallback = re.search(r"\b([A-Z]{2})\b", mun_bruto)
        uf = m_uf_fallback.group(1).upper() if m_uf_fallback else ""

    cep_bruto = _valor_apos_cabecalho(linhas_dest, r"CEP", cabecalhos_tabela)
    m_cep = re.search(r"(\d{5}-?\d{3}|\d{8})", cep_bruto)
    cep = re.sub(r"\D", "", m_cep.group(1)) if m_cep else ""

    fone_bruto = _valor_apos_cabecalho(linhas_dest, r"FONE\s*/?\s*FAX", cabecalhos_tabela)
    m_fone = re.search(r"(\(?\d{2}\)?\s*\d{4,5}-?\d{4})", fone_bruto)
    telefone = re.sub(r"\D", "", m_fone.group(1)) if m_fone else ""

    cpf_bruto = _valor_apos_cabecalho(linhas_dest, r"CNPJ\s*/?\s*CPF", cabecalhos_tabela)
    m_cpf = re.search(r"(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})", cpf_bruto)
    cpf = m_cpf.group(1) if m_cpf else ""

    # Endereço e Bairro (mantidos caso apareçam no DANFE)
    end_bruto = _valor_apos_cabecalho(linhas_dest, r"ENDERE[ÇC]O", cabecalhos_tabela)
    endereco = re.split(r"\s{2,}|\bBAIRRO\b|\bCEP\b", end_bruto)[0].strip(" -:")
    endereco = re.sub(r",?\s*S/?N\b|,?\s*SN\b", "", endereco, flags=re.IGNORECASE).strip(" ,")

    bairro_bruto = _valor_apos_cabecalho(linhas_dest, r"(?:BAIRRO\s*/?\s*DISTRITO|BARRO\s*DIS\s*TRITO)", cabecalhos_tabela)
    bairro = re.split(r"\s{2,}|\bCEP\b|\bMUNIC", bairro_bruto)[0].strip(" -:")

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
        "telefone": telefone,
        "endereco": endereco,
        "bairro": bairro,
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
                ("Telefone", dados["telefone"]),
                ("Endereço", dados["endereco"]),
                ("Bairro / Distrito", dados["bairro"]),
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
            fone_val = st.text_input("Telefone", value=dados["telefone"])
            end_val = st.text_input("Endereço", value=dados["endereco"])
            bairro_val = st.text_input("Bairro / Distrito", value=dados["bairro"])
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
                    "telefone": fone_val,
                    "endereco": end_val,
                    "bairro": bairro_val,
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
