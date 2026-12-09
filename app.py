"""Aplicação Streamlit para emissão de certificados em lote.

A interface permite carregar a planilha com os dados dos educandos, definir
opções de layout e gerar um pacote ZIP com os certificados em PDF.
"""

import io
import os
import re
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


def _chave_coluna(nome) -> str:
    """Chave normalizada de nome de coluna: sem acentos, só A-Z0-9."""
    return re.sub(r'[^A-Z0-9]', '', pdf_engine._sem_acentos(str(nome)).upper())


def _coluna_contendo(df, trecho: str):
    """Retorna a primeira coluna compatível com o trecho informado.

    Ignora acentos, maiúsculas, espaços, quebras de linha e pontuação, e
    aceita as variações do pdf_engine — ex.: 'C.H TOTAL' casa com
    'C.H. TOTAL', 'CH TOTAL' e 'CARGA HORARIA TOTAL'.
    """
    alvos = {_chave_coluna(t) for t in [trecho] + pdf_engine._normalizar_variacoes(trecho)}
    alvos.discard('')
    for c in df.columns:
        kc = _chave_coluna(c)
        if any(a == kc or a in kc for a in alvos):
            return c
    return None

def _extrair_ch_total(valor):
    """Extrai o valor numérico de uma célula de carga horária total.

    Aceita inteiros, floats, strings numéricas ('40', '51,0', '51.0') e
    sufixos de texto ('40h', '40 h'). Retorna None quando não há valor
    numérico utilizável.
    """
    if valor is None or pd.isna(valor):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    limpo = re.sub(r'[^\d,.]', '', str(valor)).replace(',', '.')
    if not limpo:
        return None
    try:
        return float(limpo)
    except ValueError:
        return None


def _aluno_apto(linha, col_ch_total, col_ch_esp=None, col_ch_prof=None):
    """Verifica se o aluno da linha está apto a receber certificado.

    Retorna tupla (apto, motivo):
    - apto=True, motivo=None: status válido e C.H TOTAL numérica > 0.
    - motivo='sem_status': nenhuma coluna de situação tem status válido.
    - motivo='sem_coluna_ch_total': coluna de carga horária total ausente.
    - motivo='ch_invalida': C.H TOTAL vazia, não numérica ou <= 0.
    """
    if not pdf_engine._tem_status_valido(linha):
        return False, 'sem_status'
    if not col_ch_total:
        return False, 'sem_coluna_ch_total'
    ch = _extrair_ch_total(linha.get(col_ch_total))
    if ch is None or ch <= 0:
        return False, 'ch_invalida'
    return True, None


OPCOES_TAMANHO = list(pdf_engine.TAMANHOS_DISPONIVEIS.keys())  # ['A3','A4','A5','Carta']
TAMANHO_PADRAO = 'A4'

# Colunas obrigatórias da planilha (mínimo documentado no README).
# Cada item aceita as variações de nome reconhecidas pelo pdf_engine.
COLUNAS_OBRIGATORIAS = [
    ('EDUCANDO',                              ['EDUCANDO']),
    ('C.H TOTAL',                             ['C.H TOTAL']),
    ('DISCIPLINA PROF',                       ['DISCIPLINA PROF']),
    ('SITUAÇÃO FINAL PROF',                   ['SITUAÇÃO FNAL PROF', 'SITUAÇÃO FINAL PROF', 'SITUAÇÃO PROFISSIONALIZANTE']),
    ('EDUCADOR PROF',                         ['EDUCADOR PROF']),
    ('TEXTO PROFISSIONALIZANTE',              ['TEXTO PROFISISONALIZANTE', 'TEXTO PROFISSIONALIZANTE']),
    ('DISCIPLINA ESPORTE',                    ['DISCIPLNA ESPORTE', 'DISCIPLINA ESPORTE']),
    ('SITUAÇÃO FINAL ESP',                    ['SITUAÇÃO FINAL ESP', 'SITUAÇÃO ESPORTE']),
    ('EDUCADOR ESP',                          ['EDUCADOR ESP']),
    ('TEXTO ESPORTE',                         ['TEXTO ESPORTE']),
]


def _colunas_ausentes(df) -> list:
    """Retorna os rótulos das colunas obrigatórias não encontradas na planilha."""
    return [
        rotulo
        for rotulo, chaves in COLUNAS_OBRIGATORIAS
        if not any(_coluna_contendo(df, chave) for chave in chaves)
    ]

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

                    ausentes = _colunas_ausentes(df)
                    if ausentes:
                        st.error(
                            f"❌ {arquivo.name}: planilha incompleta — coluna(s) obrigatória(s) ausente(s): "
                            + ", ".join(ausentes)
                        )
                        continue

                    df = df.dropna(subset=['EDUCANDO'])
                    df = df[df['EDUCANDO'].astype(str).str.strip().str.upper() != 'TOTAL']

                    # Detecta coluna Centro de Custo nesta planilha
                    col_cc = _coluna_contendo(df, "CENTRO DE CUSTO")
                    centros_de_custo = []
                    if col_cc:
                        centros_de_custo = df[col_cc].dropna().astype(str).str.strip().unique().tolist()
                        centros_de_custo = [c for c in centros_de_custo if c]

                    # Validação: C.H ESP e C.H PROF nunca devem estar preenchidos juntos
                    col_ch_esp = _coluna_contendo(df, 'C.H ESP')
                    col_ch_prof = _coluna_contendo(df, 'C.H PROF')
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
                    col_ch_total = _coluna_contendo(df, 'C.H TOTAL')
                    erros_ch_total_nao_preenchida = []
                    erros_ch_total_valor_invalido = []
                    if col_ch_total:
                        ch_total_num = pd.to_numeric(df[col_ch_total], errors='coerce')
                        # 1. Células vazias / não preenchidas
                        mascara_nao_preenchida = (
                            df[col_ch_total].isna()
                            | (df[col_ch_total].astype(str).str.strip() == "")
                        )
                        # 2. Valores numéricos <= 0 (apenas valores realmente numéricos)
                        mascara_valor_invalido = (
                            ch_total_num.notna()
                            & (ch_total_num <= 0)
                        )
                        erros_ch_total_nao_preenchida = df.loc[mascara_nao_preenchida, 'EDUCANDO'].tolist()
                        erros_ch_total_valor_invalido = df.loc[mascara_valor_invalido, 'EDUCANDO'].tolist()
                        erros_ch_total = erros_ch_total_nao_preenchida + erros_ch_total_valor_invalido
                    else:
                        erros_ch_total = df['EDUCANDO'].tolist()

                    # Validação: status de certificado deve estar preenchido em pelo menos uma coluna
                    erros_status_planilha = []
                    for _, linha in df.iterrows():
                        nome_aluno = str(linha["EDUCANDO"]).strip()
                        if not pdf_engine._tem_status_valido(linha):
                            erros_status_planilha.append(nome_aluno)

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
                        if erros_ch_total_nao_preenchida:
                            st.error(
                                "C.H TOTAL não preenchida para: "
                                + ", ".join(erros_ch_total_nao_preenchida[:5])
                                + ("..." if len(erros_ch_total_nao_preenchida) > 5 else "")
                            )
                        if erros_ch_total_valor_invalido:
                            st.error(
                                "C.H TOTAL com valor igual a 0 ou menor para: "
                                + ", ".join(erros_ch_total_valor_invalido[:5])
                                + ("..." if len(erros_ch_total_valor_invalido) > 5 else "")
                            )
                        erros_planilha_lista = (
                            erros_ch_total_nao_preenchida
                            + erros_ch_total_valor_invalido
                            + conflitos
                        )
                        erros_planilha_set = set(erros_planilha_lista)
                        ficarao_sem_set = set(erros_status_planilha) - erros_planilha_set
                        sera_gerados_set = (
                            set(df["EDUCANDO"].tolist()) - erros_planilha_set - ficarao_sem_set
                        )
                        st.info(
                            "📊 Certificados a serem gerados: **"
                            + str(len(sera_gerados_set))
                            + "** · Sem status válido (ficarão sem): **"
                            + str(len(ficarao_sem_set))
                            + "** · Erro na planilha (não serão gerados): **"
                            + str(len(erros_planilha_set))
                            + "**"
                        )

                    dados_planilhas.append({
                        "nome_arquivo": arquivo.name,
                        "df": df,
                        "col_cc": col_cc,
                        "fundos_disponiveis": fundos_disponiveis,
                        "conflitos": conflitos,
                        "erros_ch_total": erros_ch_total,
                        "contagem": {
                            "total": len(df),
                            "sera_gerados": len(sera_gerados_set),
                            "ficarao_sem": len(ficarao_sem_set),
                            "erro_planilha": len(erros_planilha_set),
                        },
                    })

                    st.success(f"✅ {arquivo.name}: {len(df)} registros carregados.")

                except Exception as e:
                    st.error(f"❌ Erro ao ler {arquivo.name}: {e}")



            st.markdown("---")
            st.subheader("📤 Formato de saída")
            formato_saida = st.radio(
                "Como você deseja baixar os certificados?",
                options=[
                    "PDF único com todos os certificados (um único arquivo)",
                    "Um arquivo .zip com um PDF para cada aluno",
                ],
                index=0,
                horizontal=True,
            )

            # Botão de geração
            if dados_planilhas and st.button("🚀 Gerar PDFs em Lote"):
                barra_progresso = st.progress(0)
                status_texto = st.empty()

                # PDFs individuais usados pelos dois modos de saída
                pdfs_para_pdf_unico = []
                contador = 0

                total_geral = sum(p["contagem"]["sera_gerados"] for p in dados_planilhas)
                total_sem = sum(p["contagem"]["ficarao_sem"] for p in dados_planilhas)
                total_erro = sum(p["contagem"]["erro_planilha"] for p in dados_planilhas)

                st.info(
                    "📊 Resumo do lote: **"
                    + str(total_geral)
                    + "** certificado(s) será(ão) gerado(s), **"
                    + str(total_sem)
                    + "** aluno(s) ficarão sem certificado (sem status válido) e **"
                    + str(total_erro)
                    + "** aluno(s) não serão gerados devido a erro(s) na planilha."
                )

                if total_geral == 0:
                    st.error(
                        "❌ Nenhum aluno possui status válido. Pelo menos uma das colunas "
                        "**SITUAÇÃO PROFISSIONALIZANTE** ou **SITUAÇÃO ESPORTE** deve conter: "
                        "APROVADO, CONCLUINTE, CONCLUIU, PARTICIPANTE ou PARTICIPOU."
                    )
                    st.stop()

                # Conjunto de alunos a pular: sem status válido ou com erro na planilha
                alunos_para_pular = set()
                for plano in dados_planilhas:
                    for nome in plano["conflitos"] + plano["erros_ch_total"]:
                        alunos_para_pular.add(str(nome).strip())
                    for _, linha in plano["df"].iterrows():
                        if not pdf_engine._tem_status_valido(linha):
                            alunos_para_pular.add(str(linha["EDUCANDO"]).strip())

                # Armazena os PDFs individuais para o pacote .zip consolidado
                pdfs_individuais = []

                # Contadores para relatório final
                gerados_ok = 0
                gerados_erro = []
                contador = 0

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
                        if nome_aluno in alunos_para_pular:
                            continue
                        if not pdf_engine._tem_status_valido(linha):
                            continue

                        status_texto.text(
                            f"Renderizando ({contador+1}/{total_geral}): {nome_aluno} [{nome_base}]"
                        )

                        try:
                            # Determina o fundo adequado com base no Centro de Custo
                            caminho_fundo = None
                            if col_cc:
                                cc_valor = str(linha.get(col_cc, "")).strip()
                                if cc_valor and cc_valor in fundos_disp:
                                    caminho_fundo = fundos_disp[cc_valor]

                            pdf_gerado = pdf_engine.criar_certificado_em_memoria(
                                linha, tamanho=tamanho_escolhido, caminho_fundo=caminho_fundo
                            )
                            pdf_bytes = pdf_gerado.getvalue()
                            nome_arquivo_pdf = f"Certificado_{nome_aluno.replace(' ', '_')}.pdf"

                            # ─── Modo: PDF único com todos os certificados ───
                            if formato_saida == "PDF único com todos os certificados (um único arquivo)":
                                pdfs_para_pdf_unico.append(pdf_bytes)

                            # ─── Modo: Pacote .zip com um PDF por aluno ───
                            else:
                                prefixo = f"{nome_base}_" if len(dados_planilhas) > 1 else ""
                                pdfs_individuais.append(
                                    {
                                        "nome": f"{prefixo}{nome_arquivo_pdf}",
                                        "dados": pdf_bytes,
                                    }
                                )

                            gerados_ok += 1
                        except Exception as e:
                            gerados_erro.append(f"{nome_aluno}: {e}")
                        finally:
                            contador += 1
                            barra_progresso.progress(contador / total_geral)

                barra_progresso.empty()

                # Relatório final
                if gerados_erro:
                    st.warning(
                        "⚠️ Alguns certificados não puderam ser gerados:\n\n"
                        + "\n".join(f"• {e}" for e in gerados_erro[:10])
                        + (f"\n... e mais {len(gerados_erro) - 10}" if len(gerados_erro) > 10 else "")
                    )

                if gerados_ok > 0:
                    status_texto.text(
                        f"✨ {gerados_ok} certificado(s) gerado(s) com sucesso!"
                        + (f" · {len(gerados_erro)} erro(s)." if gerados_erro else "")
                    )
                elif gerados_erro:
                    status_texto.text("❌ Nenhum certificado pôde ser gerado devido a erros.")
                    st.stop()
                else:
                    status_texto.text("✨ Tudo pronto! O lote de certificados foi processado.")

                # ─── Download conforme o formato escolhido ───
                if formato_saida == "PDF único com todos os certificados (um único arquivo)":
                    # Nome do arquivo com base no(s) nome(s) da(s) planilha(s) enviada(s)
                    if len(arquivos_upload) == 1:
                        nome_arquivo_saida = os.path.splitext(arquivos_upload[0].name)[0] + ".pdf"
                    else:
                        nomes = [
                            os.path.splitext(f.name)[0]
                            for f in arquivos_upload[:3]
                        ]
                        sufixo = "..." if len(arquivos_upload) > 3 else ""
                        nome_arquivo_saida = f"certificados_{'_'.join(nomes)}{sufixo}.pdf"

                    try:
                        pdf_final_buffer = pdf_engine.criar_pdf_unico_em_memoria(
                            pdfs_para_pdf_unico
                        )
                        pdf_final_bytes = pdf_final_buffer.getvalue()
                    except Exception as e:
                        st.error(f"Não foi possível validar o PDF consolidado: {e}")
                        st.stop()

                    st.download_button(
                        label="📥 Baixar PDF com Todos os Certificados",
                        data=pdf_final_bytes,
                        file_name=nome_arquivo_saida,
                        mime="application/pdf",
                    )
                else:
                    # Um único .zip consolidado com um PDF por aluno
                    if len(arquivos_upload) == 1:
                        nome_zip_saida = os.path.splitext(arquivos_upload[0].name)[0] + ".zip"
                    else:
                        nomes = [
                            os.path.splitext(f.name)[0]
                            for f in arquivos_upload[:3]
                        ]
                        sufixo = "..." if len(arquivos_upload) > 3 else ""
                        nome_zip_saida = f"certificados_{'_'.join(nomes)}{sufixo}.zip"

                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                        for pdf_info in pdfs_individuais:
                            zf.writestr(pdf_info["nome"], pdf_info["dados"])
                    zip_buffer.seek(0)

                    st.success(
                        f"✅ {len(pdfs_individuais)} certificado(s) empacotado(s) em um único .zip!"
                    )
                    st.download_button(
                        label="📥 Baixar ZIP com Todos os Certificados",
                        data=zip_buffer.getvalue(),
                        file_name=nome_zip_saida,
                        mime="application/zip",
                    )



# ── RODAPÉ ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    _carregar_asset("footer.html").format(ano=date.today().year),
    unsafe_allow_html=True,
)
