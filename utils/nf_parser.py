import re
import io
import pdfplumber


def _limpar_espacos(texto: str) -> str:
    return re.sub(r"[ \t]+", " ", texto or "").strip()


def extrair_texto_pdf(arquivo_bytes: bytes) -> str:
    partes = []
    with pdfplumber.open(io.BytesIO(arquivo_bytes)) as pdf:
        for pagina in pdf.pages:
            txt = pagina.extract_text()
            if txt:
                partes.append(txt)
    return "\n".join(partes)


def parsear_nf_garantia(texto: str) -> dict:
    t = texto or ""

    # CPF (ex: 624.842.163-35)
    m_cpf = re.search(r"\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b", t)
    cpf = m_cpf.group(1) if m_cpf else ""

    # Telefone (10 ou 11 dígitos, ignorando telefone da filial se houver)
    m_fone = re.search(r"FONE(?:/FAX)?\s*[:\n]?\s*(\(?\d{2}\)?\s*\d{4,5}-?\d{4})", t, re.IGNORECASE)
    telefone = re.sub(r"\D", "", m_fone.group(1)) if m_fone else ""

    # Nome / Razão Social do destinatário (linha após NOME RAZÃO SOCIAL ou DESTINATÁRIO)
    m_nome = re.search(
        r"(?:NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL|DESTINAT[ÁA]RIO(?:\s+REMETENTE)?)\s*\n+([A-ZÀ-Ú0-9 .\-/]+)",
        t,
        re.IGNORECASE,
    )
    nome_cliente = _limpar_espacos(m_nome.group(1)) if m_nome else ""

    # Endereço
    m_end = re.search(r"ENDERE[ÇC]O\s*\n+([^\n]+)", t, re.IGNORECASE)
    endereco = _limpar_espacos(m_end.group(1)) if m_end else ""
    endereco = re.sub(r",\s*SN\b|,?\s*S/N\b", "", endereco, flags=re.IGNORECASE).strip(" ,")

    # Bairro / Distrito e Município / UF / CEP
    m_bairro = re.search(r"(?:BAIRRO\s*/?\s*DISTRITO|BARRO\s*DIS\s*TRITO)\s*\n+([^\n]+)", t, re.IGNORECASE)
    bairro = _limpar_espacos(m_bairro.group(1)) if m_bairro else ""

    m_mun_uf = re.search(r"MUNIC[ÍI]PIO\s*\n+([A-ZÀ-Ú ]+?)\s+([A-Z]{2})\b", t, re.IGNORECASE)
    municipio = _limpar_espacos(m_mun_uf.group(1)) if m_mun_uf else ""
    uf = m_mun_uf.group(2).upper() if m_mun_uf else ""

    m_cep = re.search(r"\bCEP\s*\n*(\d{5}-?\d{3}|\d{8})\b", t, re.IGNORECASE)
    if not m_cep:
        m_cep = re.search(r"\b(\d{8})\b", t)
    cep = re.sub(r"\D", "", m_cep.group(1)) if m_cep else ""

    # Chassi / Monobloco (padrão 17 caracteres alfanuméricos, ex: 9AGT2006KSC023948)
    m_chassi = re.search(r"(?:MONOBLOCO|CHASSI)\s*[:\s]*([A-Z0-9]{17})", t, re.IGNORECASE)
    if not m_chassi:
        m_chassi = re.search(r"\b(9[A-Z0-9]{16})\b", t)
    chassi = m_chassi.group(1).upper() if m_chassi else ""

    # Nº do Motor
    m_motor = re.search(r"(?:N\.?\s*MOTOR|N[ÚU]MERO\s+DO\s+MOTOR)\s*[:\s]*([A-Z0-9]+)", t, re.IGNORECASE)
    num_motor = m_motor.group(1).upper() if m_motor else ""

    # Produto / Marca
    m_prod = re.search(r"(TRATOR\s+[^\n]+)", t, re.IGNORECASE)
    m_marca = re.search(r"MARCA\s*:\s*([A-Z0-9]+)", t, re.IGNORECASE)
    produto_base = _limpar_espacos(m_prod.group(1)) if m_prod else ""
    marca = m_marca.group(1).upper() if m_marca else ""
    produto_marca = f"{produto_base} ({marca})" if produto_base and marca else (produto_base or marca)

    # Ano Modelo / Ano Fabricação
    m_anos = re.search(
        r"ANO\s+MODELO\s*[:\s]*(\d{4})\s*(?:/|\s+)?\s*ANO\s+FAB\.?\s*[:\s]*(\d{4})",
        t,
        re.IGNORECASE,
    )
    if m_anos:
        ano_modelo_fab = f"{m_anos.group(1)} / {m_anos.group(2)}"
    else:
        ano_modelo_fab = ""

    # Data de Emissão da NF
    m_data = re.search(r"DATA\s+DA\s+EMISS[ÃA]O\s*\n*(\d{2}/\d{2}/\d{4})", t, re.IGNORECASE)
    if not m_data:
        m_data = re.search(r"EMISS[ÃA]O\s*:\s*(\d{2}/\d{2}/\d{4})", t, re.IGNORECASE)
    data_emissao = m_data.group(1) if m_data else ""

    # Número da NF-e
    m_nf = re.search(r"N[°ºr.]*\s*[:\s]*0*(\d{5,9})", t, re.IGNORECASE)
    numero_nf = m_nf.group(1) if m_nf else ""

    return {
        "numero_nf": numero_nf,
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
