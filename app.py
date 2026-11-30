"""Aplicação Streamlit para emissão de certificados em lote.

A interface permite carregar a planilha com os dados dos educandos, definir
opções de layout e gerar um pacote ZIP com os certificados em PDF.
"""

import io
import os
import zipfile
from datetime import date

import pandas as pd
import streamlit as st

import constants
import pdf_engine


# ── Assets estáticos ─────────────────────────────────────────────────────────
def _carregar_asset(nome: str) -> str:
    """Lê um arquivo estático da pasta assets/ (CSS, HTML, etc.)."""
    caminho = os.path.join(constants.BASE_DIR, "assets", nome)
    with open(caminho, encoding="utf-8") as f:
        return f.read()

# ── Constantes ────────────────────────────────────────────────────────────────
LIMITE_FUNDO_MB    = 1
LIMITE_FUNDO_BYTES = LIMITE_FUNDO_MB * 1024 * 1024

OPCOES_TAMANHO = list(pdf_engine.TAMANHOS_DISPONIVEIS.keys())  # ['A3','A4','A5','Carta']
TAMANHO_PADRAO = 'A4'

st.set_page_config(
    page_title="Certifica",
    page_icon="🎓",
    layout="centered",
)

st.title("📜 Sistema de Emissão de Certificados")
st.markdown("---")

# Esconder mensagem padrão do Streamlit "200MB per file • PNG, JPG"
st.markdown(f"<style>{_carregar_asset('style.css')}</style>", unsafe_allow_html=True)


# ── 1. FUNDOS DO CERTIFICADO ──────────────────────────────────────────────────
# Esta seção permite enviar até 5 imagens de fundo. Cada Centro de Custo
# pode usar um fundo diferente conforme correspondência de nome.
st.subheader("🖼️ Modelos de fundo (máx. 5)")

LIMITE_FUNDOS = 5

# Lista fundos já existentes na pasta modelos_certificado
pasta_modelos = os.path.join(constants.BASE_DIR, "modelos_certificado")
os.makedirs(pasta_modelos, exist_ok=True)

fundos_existentes = {}
if os.path.isdir(pasta_modelos):
    for arquivo in os.listdir(pasta_modelos):
        nome_base, ext = os.path.splitext(arquivo)
        if ext.lower() in (".png", ".jpg", ".jpeg"):
            fundos_existentes[nome_base] = os.path.join(pasta_modelos, arquivo)

total_fundos = len(fundos_existentes)

if total_fundos > 0:
    st.caption(f"Fundos já disponíveis: **{total_fundos}** de {LIMITE_FUNDOS} | Limite: {LIMITE_FUNDO_MB} MB por imagem")
    cols = st.columns(min(total_fundos, 5))
    for i, (nome, caminho) in enumerate(list(fundos_existentes.items())[:5]):
        with cols[i]:
            st.image(caminho, caption=nome)
            tamanho_kb = os.path.getsize(caminho) / 1024
            st.caption(f"{tamanho_kb:.1f} KB")

st.info(f"📋 Limite: até {LIMITE_FUNDOS} imagens, máximo {LIMITE_FUNDO_MB} MB cada (.png, .jpg, .jpeg)")

fundos_upload = st.file_uploader(
    "Arraste ou selecione imagens de fundo (.png, .jpg ou .jpeg) — até 5 arquivos",
    type=["png", "jpg", "jpeg"],
    accept_multiple_files=True,
    help=(
        f"Tamanho máximo: {LIMITE_FUNDO_MB} MB por imagem. "
        "O nome do arquivo (sem extensão) deve corresponder ao Centro de Custo "
        "da planilha para ser usado automaticamente."
    ),
)

if fundos_upload:
    if len(fundos_upload) > LIMITE_FUNDOS:
        st.error(f"❌ Limite excedido: enviado(s) {len(fundos_upload)} arquivo(s). Máximo permitido: {LIMITE_FUNDOS}.")
    else:
        erros = []
        salvos = 0
        for img in fundos_upload:
            if img.size > LIMITE_FUNDO_BYTES:
                tamanho_mb = img.size / (1024 * 1024)
                erros.append(f"❌ {img.name}: {tamanho_mb:.1f} MB (limite: {LIMITE_FUNDO_MB} MB)")
                continue
            caminho_novo = os.path.join(pasta_modelos, img.name)
            with open(caminho_novo, "wb") as f:
                f.write(img.getbuffer())
            salvos += 1
            fundos_existentes[os.path.splitext(img.name)[0]] = caminho_novo

        if erros:
            for e in erros:
                st.error(e)
        if salvos > 0:
            st.success(f"✅ {salvos} fundo(s) enviado(s) com sucesso!")

st.markdown("---")


# ── 2. FORMATO DO CERTIFICADO ─────────────────────────────────────────────────
# Aqui o usuário escolhe o tamanho da página do certificado e visualiza as dimensões.
st.subheader("📐 Formato do certificado")

col_fmt, col_fmt_info = st.columns([1, 2])

with col_fmt:
    tamanho_escolhido = st.radio(
        "Tamanho da página",
        options=OPCOES_TAMANHO,
        index=OPCOES_TAMANHO.index(TAMANHO_PADRAO),
        horizontal=False,
    )

with col_fmt_info:
    from reportlab.lib.pagesizes import A3, A4, A5, LETTER, landscape
    info = {
        'A3':    ('420 × 297 mm', '1190 × 841 pt', 'Ideal para exposições e quadros de honra.'),
        'A4':    ('297 × 210 mm', '841 × 595 pt',  'Padrão atual — cabe em qualquer impressora.'),
        'A5':    ('210 × 148 mm', '595 × 420 pt',  'Compacto, ideal para certificados de participação.'),
        'Carta': ('279 × 216 mm', '792 × 612 pt',  'Padrão norte-americano (Letter), comum em impressoras domésticas.'),
    }
    dim_mm, dim_pt, descricao = info[tamanho_escolhido]
    st.markdown(f"**{tamanho_escolhido} landscape**")
    st.markdown(f"- Dimensões: {dim_mm} &nbsp;·&nbsp; {dim_pt}")
    st.markdown(f"- {descricao}")

st.markdown("---")


# ── 3. PLANILHAS E GERAÇÃO ───────────────────────────────────────────────────
# Esta etapa lê até 5 planilhas, valida os dados e gera o lote de PDFs.
st.subheader("📊 Planilhas de alunos (máx. 5 | 1 MB cada)")

LIMITE_PLANILHAS = 5
LIMITE_PLANILHA_MB = 1
LIMITE_PLANILHA_BYTES = LIMITE_PLANILHA_MB * 1024 * 1024

arquivos_upload = st.file_uploader(
    "Arraste ou selecione as planilhas Excel (.xlsx) — uma por unidade educacional",
    type=["xlsx"],
    accept_multiple_files=True,
    help=f"Máximo: {LIMITE_PLANILHAS} arquivo(s). Tamanho máximo: {LIMITE_PLANILHA_MB} MB por planilha.",
)

if arquivos_upload:
    if len(arquivos_upload) > LIMITE_PLANILHAS:
        st.error(
            f"❌ Limite excedido: enviado(s) {len(arquivos_upload)} arquivo(s). "
            f"Máximo permitido: {LIMITE_PLANILHAS}."
        )
    else:
        # Valida tamanho de cada planilha
        planilhas_validas = []
        erros_tamanho = []
        for arquivo in arquivos_upload:
            if arquivo.size > LIMITE_PLANILHA_BYTES:
                tamanho_mb = arquivo.size / (1024 * 1024)
                erros_tamanho.append(f"❌ {arquivo.name}: {tamanho_mb:.1f} MB (limite: {LIMITE_PLANILHA_MB} MB)")
            else:
                planilhas_validas.append(arquivo)

        if erros_tamanho:
            for e in erros_tamanho:
                st.error(e)

        if planilhas_validas:
            # Carrega e processa cada planilha
            dados_planilhas = []
            coluna_ordenacao = st.selectbox(
                "Ordenar certificados por",
                options=["EDUCANDO", "TURMA ESP", "TURMA PROF"],
                index=0,
                help="Escolha a coluna usada para organizar os certificados em ordem alfabética.",
            )

            st.markdown("---")
            st.subheader("📋 Resumo das planilhas")

            for arquivo in planilhas_validas:
                try:
                    df = pd.read_excel(arquivo)
                    df.columns = df.columns.str.strip()
                    df = df.dropna(subset=['EDUCANDO'])
                    df = df[df['EDUCANDO'].astype(str).str.strip().str.upper() != 'TOTAL']

                    # Detecta coluna Centro de Custo nesta planilha
                    col_cc = next((c for c in df.columns if 'CENTRO DE CUSTO' in c.upper()), None)
                    centros_de_custo = []
                    if col_cc:
                        centros_de_custo = df[col_cc].dropna().astype(str).str.strip().unique().tolist()
                        centros_de_custo = [c for c in centros_de_custo if c]

                    # Validação: C.H ESP e C.H PROF nunca devem estar preenchidos juntos
                    col_ch_esp = next((c for c in df.columns if 'C.H ESP' in c.upper()), None)
                    col_ch_prof = next((c for c in df.columns if 'C.H PROF' in c.upper()), None)
                    conflitos = []
                    if col_ch_esp and col_ch_prof:
                        mascara = (
                            df[col_ch_esp].notna()
                            & (df[col_ch_esp].astype(str).str.strip() != "")
                            & df[col_ch_prof].notna()
                            & (df[col_ch_prof].astype(str).str.strip() != "")
                        )
                        conflitos = df.loc[mascara, 'EDUCANDO'].tolist()

                    # Validação: C.H TOTAL deve estar preenchida com valores acima de 0
                    col_ch_total = next((c for c in df.columns if 'C.H TOTAL' in c.upper()), None)
                    erros_ch_total = []
                    if col_ch_total:
                        ch_total_num = pd.to_numeric(df[col_ch_total], errors='coerce')
                        mascara_ch_total = (
                            df[col_ch_total].isna()
                            | (df[col_ch_total].astype(str).str.strip() == "")
                            | (ch_total_num.fillna(0) <= 0)
                        )
                        erros_ch_total = df.loc[mascara_ch_total, 'EDUCANDO'].tolist()
                    else:
                        erros_ch_total = df['EDUCANDO'].tolist()

                    # Lista fundos disponíveis
                    fundos_disponiveis = {}
                    if os.path.isdir(pasta_modelos):
                        for arq in os.listdir(pasta_modelos):
                            nome_base, ext = os.path.splitext(arq)
                            if ext.lower() in (".png", ".jpg", ".jpeg"):
                                fundos_disponiveis[nome_base] = os.path.join(pasta_modelos, arq)

                    # Mostra resumo da planilha
                    with st.expander(f"📄 {arquivo.name} ({len(df)} alunos)", expanded=False):
                        if col_cc:
                            st.caption("Centro(s) de Custo encontrados:")
                            for cc in centros_de_custo:
                                if cc in fundos_disponiveis:
                                    st.markdown(f"  ✅ **{cc}** → `{os.path.basename(fundos_disponiveis[cc])}`")
                                else:
                                    st.markdown(f"  ⚠️ **{cc}** → fundo padrão")
                        else:
                            st.caption("⚠️ Coluna 'CENTRO DE CUSTO' não encontrada — usará fundo padrão.")
                        if conflitos:
                            st.error(
                                "Conflito: C.H ESP e C.H PROF preenchidos juntos para: "
                                + ", ".join(conflitos[:5])
                                + ("..." if len(conflitos) > 5 else "")
                            )
                        if erros_ch_total:
                            st.error(
                                "C.H TOTAL não preenchida ou com valor igual a 0 para: "
                                + ", ".join(erros_ch_total[:5])
                                + ("..." if len(erros_ch_total) > 5 else "")
                            )

                    dados_planilhas.append({
                        "nome_arquivo": arquivo.name,
                        "df": df,
                        "col_cc": col_cc,
                        "fundos_disponiveis": fundos_disponiveis,
                        "conflitos": conflitos,
                        "erros_ch_total": erros_ch_total,
                    })

                    st.success(f"✅ {arquivo.name}: {len(df)} registros carregados.")

                except Exception as e:
                    st.error(f"❌ Erro ao ler {arquivo.name}: {e}")



        # Botão de geração
        if dados_planilhas and st.button("🚀 Gerar PDFs em Lote"):
            barra_progresso = st.progress(0)
            status_texto = st.empty()

            zip_buffer = io.BytesIO()
            total_geral = sum(len(p["df"]) for p in dados_planilhas)
            contador = 0

            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                for plano in dados_planilhas:
                    df = plano["df"]
                    nome_base = os.path.splitext(plano["nome_arquivo"])[0]
                    col_cc = plano["col_cc"]
                    fundos_disp = plano["fundos_disponiveis"]

                    # Ordena por coluna escolhida (fallback EDUCANDO)
                    if coluna_ordenacao in df.columns:
                        df_ord = df.sort_values(
                            by=coluna_ordenacao,
                            key=lambda s: s.astype(str).str.strip().str.upper(),
                            na_position="last",
                            ignore_index=True,
                        )
                    else:
                        df_ord = df.sort_values(
                            by="EDUCANDO",
                            key=lambda s: s.astype(str).str.strip().str.upper(),
                            na_position="last",
                            ignore_index=True,
                        )

                    for _, linha in df_ord.iterrows():
                        nome_aluno = str(linha["EDUCANDO"]).strip()
                        status_texto.text(
                            f"Renderizando ({contador+1}/{total_geral}): {nome_aluno} [{nome_base}]"
                        )

                        # Determina o fundo adequado com base no Centro de Custo
                        caminho_fundo = None
                        if col_cc:
                            cc_valor = str(linha.get(col_cc, "")).strip()
                            if cc_valor and cc_valor in fundos_disp:
                                caminho_fundo = fundos_disp[cc_valor]

                        pdf_gerado = pdf_engine.criar_certificado_em_memoria(
                            linha, tamanho=tamanho_escolhido, caminho_fundo=caminho_fundo
                        )

                        nome_zip = f"{nome_base}/Certificado_{nome_aluno.replace(' ', '_')}.pdf"
                        zip_file.writestr(nome_zip, pdf_gerado.getvalue())

                        contador += 1
                        barra_progresso.progress(contador / total_geral)

            status_texto.text("✨ Tudo pronto! O lote de certificados foi processado.")
            barra_progresso.empty()

            st.download_button(
                label="📥 Baixar Arquivo ZIP com Certificados",
                data=zip_buffer.getvalue(),
                file_name=f"certificados_grael_{tamanho_escolhido}.zip",
                mime="application/zip",
            )



# ── RODAPÉ ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    _carregar_asset("footer.html").format(ano=date.today().year),
    unsafe_allow_html=True,
)
