import re
import io
import pdfplumber
import streamlit as st


def _limpar_espacos(texto: str) -> str:
    return re.sub(r"[ \t]+", " ", texto or "").strip()


def _extrair_texto_pdf(arquivo_bytes: bytes) -> str:
    partes = []
    with pdfplumber.open(io.BytesIO(arquivo_bytes)) as pdf:
        for pagina in pdf.pages:
            txt = pagina.extract_text()
            if txt:
                partes.append(txt)
    return "\n".join(partes)


def _parsear_nf_garantia(texto: str) -> dict:
    t = texto or ""

    m_cpf = re.search(r"\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b", t)
    cpf = m_cpf.group(1) if m_cpf else ""

    m_fone = re.search(
        r"FONE(?:/FAX)?\s*[:\n]?\s*(\(?\d{2}\)?\s*\d{4,5}-?\d{4})",
        t,
        re.IGNORECASE,
    )
    telefone = re.sub(r"\D", "", m_fone.group(1)) if m_fone else ""

    m_nome = re.search(
        r"(?:NOME\s*/?\s*RAZ[ÃA]O\s+SOCIAL|DESTINAT[ÁA]RIO(?:\s+REMETENTE)?)\s*\n+([A-ZÀ-Ú0-9 .\-/]+)",
        t,
        re.IGNORECASE,
    )
    nome_cliente = _limpar_espacos(m_nome.group(1)) if m_nome else ""

    m_end = re.search(r"ENDERE[ÇC]O\s*\n+([^\n]+)", t, re.IGNORECASE)
    endereco = _limpar_espacos(m_end.group(1)) if m_end else ""
    endereco = re.sub(r",\s*SN\b|,?\s*S/N\b", "", endereco, flags=re.IGNORECASE).strip(" ,")

    m_bairro = re.search(
        r"(?:BAIRRO\s*/?\s*DISTRITO|BARRO\s*DIS\s*TRITO)\s*\n+([^\n]+)",
        t,
        re.IGNORECASE,
    )
    bairro = _limpar_espacos(m_bairro.group(1)) if m_bairro else ""

    m_mun_uf = re.search(
        r"MUNIC[ÍI]PIO\s*\n+([A-ZÀ-Ú ]+?)\s+([A-Z]{2})\b",
        t,
        re.IGNORECASE,
    )
    municipio = _limpar_espacos(m_mun_uf.group(1)) if m_mun_uf else ""
    uf = m_mun_uf.group(2).upper() if m_mun_uf else ""

    m_cep = re.search(r"\bCEP\s*\n*(\d{5}-?\d{3}|\d{8})\b", t, re.IGNORECASE)
    if not m_cep:
        m_cep = re.search(r"\b(\d{8})\b", t)
    cep = re.sub(r"\D", "", m_cep.group(1)) if m_cep else ""

    m_chassi = re.search(r"(?:MONOBLOCO|CHASSI)\s*[:\s]*([A-Z0-9]{17})", t, re.IGNORECASE)
    if not m_chassi:
        m_chassi = re.search(r"\b(9[A-Z0-9]{16})\b", t)
    chassi = m_chassi.group(1).upper() if m_chassi else ""

    m_motor = re.search(
        r"(?:N\.?\s*MOTOR|N[ÚU]MERO\s+DO\s+MOTOR)\s*[:\s]*([A-Z0-9]+)",
        t,
        re.IGNORECASE,
    )
    num_motor = m_motor.group(1).upper() if m_motor else ""

    m_prod = re.search(r"(TRATOR\s+[^\n]+)", t, re.IGNORECASE)
    m_marca = re.search(r"MARCA\s*:\s*([A-Z0-9]+)", t, re.IGNORECASE)
    produto_base = _limpar_espacos(m_prod.group(1)) if m_prod else ""
    marca = m_marca.group(1).upper() if m_marca else ""
    produto_marca = f"{produto_base} ({marca})" if produto_base and marca else (produto_base or marca)

    m_anos = re.search(
        r"ANO\s+MODELO\s*[:\s]*(\d{4})\s*(?:/|\s+)?\s*ANO\s+FAB\.?\s*[:\s]*(\d{4})",
        t,
        re.IGNORECASE,
    )
    ano_modelo_fab = f"{m_anos.group(1)} / {m_anos.group(2)}" if m_anos else ""

    m_data = re.search(r"DATA\s+DA\s+EMISS[ÃA]O\s*\n*(\d{2}/\d{2}/\d{4})", t, re.IGNORECASE)
    if not m_data:
        m_data = re.search(r"EMISS[ÃA]O\s*:\s*(\d{2}/\d{2}/\d{4})", t, re.IGNORECASE)
    data_emissao = m_data.group(1) if m_data else ""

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
                ("NF-e", dados["numero_nf"]),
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
                    "numero_nf": dados["numero_nf"],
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
