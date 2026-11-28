"""Motor de geração de certificados do Projeto Grael.

Este módulo é responsável por montar o conteúdo textual e visual de cada
certificado em PDF, incluindo o nome do educando, o texto de conclusão,
a tabela de módulos e instrutores, além da composição com o fundo do
certificado.
"""
import os
import io
import re
import unicodedata
import pandas as pd
from reportlab.lib.pagesizes import A3, A4, A5, LETTER, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader, PdfWriter

import constants

# ── Paleta ───────────────────────────────────────────────────────────────────
COR_NOME  = colors.HexColor('#004b8d')
COR_TEXTO = colors.HexColor('#333333')
COR_TH    = colors.HexColor('#004b8d')

STATUS_CERTIFICADO = {
    'APROVADO',
    'CONCLUINTE',
    'CONCLUIU',
    'PARTICIPANTE',
    'PARTICIPOU',
}

# Limite de caracteres do nome do educando antes de reduzir a fonte.
LIMITE_CARACTERES_NOME = 30

# ── Tamanhos disponíveis ──────────────────────────────────────────────────────
TAMANHOS_DISPONIVEIS = {
    'A3':    A3,
    'A4':    A4,      # padrão atual
    'A5':    A5,
    'Carta': LETTER,
}


# ─────────────────────────────────────────────────────────────────────────────
# Layout proporcional
# ─────────────────────────────────────────────────────────────────────────────

def _layout(W: float, H: float) -> dict:
    """Calcula posições e tamanhos do layout com base na dimensão da página.

    Os valores são definidos proporcionalmente ao tamanho da página em
    landscape para manter o certificado consistente em A3, A4, A5 e Carta.
    """
    # Largura útil da tabela (70.1 % da página)
    table_w = W * 0.701
    # Proporção das 2 colunas dentro da tabela (Módulos Cursados | Instrutor(a))
    col_w = [table_w * 0.550, table_w * 0.450]

    # Fonte máxima do nome: proporcional à altura (cap em 48, mín em 15)
    font_nome_max = max(15, min(48, int(H * 0.054)))
    content_shift_y = H * 0.016

    return {
        # Nome do aluno
        'safe_center':   W * 0.500,          # centro horizontal da área impressa
        'safe_width':    W * 0.760,          # largura máxima do nome
        'y_nome':        H * 0.790 + content_shift_y,

        # Texto de conclusão
        'y_txt_start':   H * 0.722 + content_shift_y,
        'y_txt_step':    H * 0.034,
        'font_corpo':    max(9, int(H * 0.024)),

        # Tabela
        'table_left':    (W - table_w) / 2,
        'col_w':         col_w,
        'font_th':       max(8, int(H * 0.021)),
        'font_tc':       max(8, int(H * 0.021)),
        'row_h':         H * 0.068,
        'sig_max_w':     W * 0.107,
        'sig_max_h':     H * 0.064,
        'sig_name_gap':   max(3, H * 0.008),
        'gap_txt_tab':   H * 0.040,

        # Linha de carga horária total
        'gap_tab_ch':    H * 0.055,

        # Fonte adaptativa do nome
        'font_nome_max': font_nome_max,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _font_nome(nome: str, max_w: float, font_max: int) -> int:
    """Tamanho de fonte ideal para o nome caber em max_w pontos."""
    for size in range(font_max, 10, -1):
        if stringWidth(nome, 'Helvetica-Bold', size) <= max_w:
            return size
    return 10


def _sem_acentos(txt: str) -> str:
    """Remove acentos para comparar colunas e localizar arquivos."""
    return ''.join(
        ch for ch in unicodedata.normalize('NFKD', txt)
        if not unicodedata.combining(ch)
    )


def _normalizar_chave(txt: str) -> str:
    """Normaliza cabeçalhos vindos do Excel, preservando erros conhecidos."""
    txt = _sem_acentos(str(txt)).upper()
    return re.sub(r'\s+', ' ', txt).strip()


def _valor(dados, *colunas, padrao=None):
    """Busca uma coluna aceitando variações de espaços, quebras e acentos."""
    mapa = {_normalizar_chave(col): col for col in getattr(dados, 'index', [])}
    for coluna in colunas:
        original = mapa.get(_normalizar_chave(coluna))
        if original is not None:
            return dados.get(original, padrao)
    return padrao


def _texto_preenchido(valor) -> bool:
    return pd.notna(valor) and str(valor).strip() != ''


def _texto(valor, padrao: str = '') -> str:
    return str(valor).strip() if _texto_preenchido(valor) else padrao


def _status_valido(valor) -> bool:
    return _normalizar_chave(_texto(valor)) in STATUS_CERTIFICADO


def _status_permite_certificado(valor) -> bool:
    return not _texto_preenchido(valor) or _status_valido(valor)


def _slug_arquivo(nome: str) -> str:
    nome = _sem_acentos(nome).strip().lower()
    nome = re.sub(r'\s+', '_', nome)
    return re.sub(r'[^a-z0-9_]+', '', nome)


def _sig_path(educador: str) -> str:
    """Resolve o caminho da assinatura por slug e por nome original."""
    bases = [
        _slug_arquivo(educador),
        educador.strip().replace(' ', '_'),
    ]
    for base in [b for b in bases if b]:
        for sufixo in ['.png', '_PNG.png']:
            p = os.path.join(constants.PATH_ASSINATURAS, base + sufixo)
            if os.path.exists(p):
                return p
    return ''


def _signature_size(path: str, max_w: float, max_h: float) -> tuple[float, float]:
    """Retorna o tamanho final da assinatura respeitando proporção e limites."""
    if not path:
        return 0, 0
    from PIL import Image as PILImage
    iw, ih = PILImage.open(path).size
    ratio = iw / ih
    rw = min(max_w, max_h * ratio)
    rh = rw / ratio
    return rw, rh


def _draw_signature(c: canvas.Canvas, path: str,
                    cx: float, y_top: float,
                    max_w: float, max_h: float):
    """Desenha a assinatura centrada em cx, respeitando proporção e limites."""
    rw, rh = _signature_size(path, max_w, max_h)
    if not rw or not rh:
        return
    c.drawImage(path, cx - rw / 2, y_top - rh, width=rw, height=rh, mask='auto')


def _draw_table(c: canvas.Canvas, linhas: list, y_top: float, lyt: dict,
                ch_total: str = '') -> float:
    """
    Desenha cabeçalho + linhas da tabela a partir de y_top.
    Retorna a coordenada Y logo abaixo da última linha desenhada.

    Parâmetros
    ----------
    linhas    : lista de tuplas (modulo, educador) — sem carga horária.
    ch_total  : string da carga horária total, ex. '96h.' — se não vazia,
                é desenhada abaixo da tabela.
    """
    col_w     = lyt['col_w']
    tbl_left  = lyt['table_left']
    font_th   = lyt['font_th']
    font_tc   = lyt['font_tc']
    row_h     = lyt['row_h']
    sig_max_w = lyt['sig_max_w']
    sig_max_h = lyt['sig_max_h']
    sig_name_gap = lyt['sig_name_gap']

    cx = [
        tbl_left + col_w[0] / 2,
        tbl_left + col_w[0] + col_w[1] / 2,
    ]

    # ── Cabeçalho ────────────────────────────────────────────────────────────
    c.setFont('Helvetica-Bold', font_th)
    c.setFillColor(COR_TH)
    for txt, x in zip(['Módulos Cursados', 'Instrutor(a)'], cx):
        c.drawCentredString(x, y_top, txt)

    sep = font_th * 0.65          # distância do cabeçalho aos dados

    # ── Linhas de dados ───────────────────────────────────────────────────────
    y = y_top - sep
    for modulo, educador in linhas:
        mid = y - row_h / 2

        sig = _sig_path(educador)

        if sig:
            font_nome = max(8, font_tc - 1)
            nome_y = mid - font_nome * 0.15
            sig_bottom = nome_y + font_nome + sig_name_gap - 6.0
            sig_top_limite = y_top + font_th * 0.15
            if y == y_top - sep:
                sig_top_limite = y_top + font_th * 1.00
            sig_h_disponivel = max(1, sig_top_limite - sig_bottom)
            rw, rh = _signature_size(sig, sig_max_w, min(sig_max_h, sig_h_disponivel))
            sig_top = sig_bottom + rh - 2.0

            _draw_signature(c, sig, cx[1], sig_top, rw, rh)
            c.setFont('Helvetica', font_nome)
            c.setFillColor(COR_TEXTO)
            c.drawCentredString(cx[0], nome_y, str(modulo))
            c.drawCentredString(cx[1], nome_y, educador)
        else:
            c.setFont('Helvetica', font_tc)
            c.setFillColor(COR_TEXTO)
            texto_y = mid - font_tc * 0.35
            c.drawCentredString(cx[0], texto_y, str(modulo))
            c.drawCentredString(cx[1], texto_y, educador)

        y -= row_h

    # ── Carga Horária Total ───────────────────────────────────────────────────
    if ch_total:
        gap  = lyt['gap_tab_ch']
        y_ch = y - gap + row_h / 2       # uma linha abaixo da última linha
        c.setFont('Helvetica', font_tc)
        c.setFillColor(COR_TEXTO)
        c.drawCentredString(lyt['safe_center'], y_ch, ch_total)
        y = y_ch - font_tc

    return y


def _coletar_linhas(dados) -> list:
    """Extrai as linhas da tabela dos dados do aluno (sem carga horária).

    Regra de prioridade: se SITUAÇÃO FNAL PROF estiver preenchida com um
    valor válido (Concluinte, Concluiu, Aprovado, Participante, Participou),
    desconsidera SITUAÇÃO FINAL ESP e C.H ESP para aquela linha.
    """
    linhas = []

    # Profissionalizante
    disciplina_prof = _valor(dados, 'DISCIPLINA PROF')
    situacao_prof = _valor(dados, 'SITUAÇÃO FNAL PROF', 'SITUAÇÃO FINAL PROF')

    prof_valido = (
        _texto_preenchido(disciplina_prof)
        and _status_valido(situacao_prof)
    )

    if prof_valido:
        linhas.append((
            _texto(disciplina_prof).strip(),
            _texto(_valor(dados, 'EDUCADOR PROF')),
        ))
    else:
        # Esporte — só considera se PROF não tiver status válido preenchido
        disciplina_esp = _valor(dados, 'DISCIPLNA ESPORTE', 'DISCIPLINA ESPORTE')
        situacao_esp = _valor(dados, 'SITUAÇÃO FINAL ESP')
        if _texto_preenchido(disciplina_esp) and _status_permite_certificado(situacao_esp):
            materia = _texto(disciplina_esp).strip()
            nivel = _texto(_valor(dados, 'NÍVEL'), 'Básico')
            linhas.append((
                f'{materia} - {nivel}',
                _texto(_valor(dados, 'EDUCADOR ESP')),
            ))

    return linhas


def _carga_horaria_total(dados) -> str:
    """
    Retorna a string da carga horária total no formato 'Carga Horária Total: XXXh.'

    Regra: usa C.H ESP se preenchido, senão C.H PROF.
    As duas colunas nunca devem estar preenchidas simultaneamente na mesma linha
    — essa validação é feita em app.py antes da geração.
    """
    ch_esp  = _valor(dados, 'C.H ESP')
    ch_prof = _valor(dados, 'C.H PROF')

    if _texto_preenchido(ch_esp):
        valor = _texto(ch_esp).replace('.0', '')
    elif _texto_preenchido(ch_prof):
        valor = _texto(ch_prof).replace('.0', '')
    else:
        return ''

    return f'Carga Horária Total: {valor}h.'


def _quebrar_linhas_texto(texto: str) -> str:
    """Insere quebras de linha automáticas no texto de conclusão do certificado.

    Regras:
    - quebra antes de 'Programa' (ex.: 'Programa Profissionalizante');
    - quebra antes de 'Nº semestre' (ex.: '2º semestre de 2026');
    - preserva quebras de linha já existentes no texto (Alt+Enter na planilha);
    - textos sem esses padrões são retornados inalterados.
    """
    linhas = []
    for linha in str(texto).split('\n'):
        linha = re.sub(r'\s+', ' ', linha).strip()
        if not linha:
            continue
        linha = re.sub(r'(?i)\b(Programa)\b', r'\n\1', linha)
        linha = re.sub(r'(?i)\b(\d{1,2}º\s+semestre)\b', r'\n\1', linha)
        linhas.extend(l.strip() for l in linha.split('\n') if l.strip())
    return '\n'.join(linhas)


def _caminho_fundo_por_centro_custo(centro_custo: str) -> str | None:
    """Busca arquivo de fundo em modelos_certificado/ cujo nome corresponda ao centro de custo.

    Aceita formatos .png, .jpg, .jpeg. A comparação é feita ignorando acentos,
    maiúsculas/minúsculas e espaços extras. Se não encontrar correspondência,
    retorna None para que o fundo padrão (constants.PATH_FUNDO) seja usado.
    """
    if not centro_custo:
        return None

    pasta_modelos = os.path.join(constants.BASE_DIR, 'modelos_certificado')
    if not os.path.isdir(pasta_modelos):
        return None

    # Normaliza o nome do centro de custo para comparação
    alvo = _sem_acentos(str(centro_custo)).strip().lower()
    alvo = re.sub(r'\s+', ' ', alvo)

    # Extensões aceitas
    extensoes = ('.png', '.jpg', '.jpeg')

    for arquivo in os.listdir(pasta_modelos):
        nome_base, ext = os.path.splitext(arquivo)
        if ext.lower() not in extensoes:
            continue
        nome_normalizado = _sem_acentos(nome_base).strip().lower()
        nome_normalizado = re.sub(r'\s+', ' ', nome_normalizado)
        if nome_normalizado == alvo:
            return os.path.join(pasta_modelos, arquivo)

    return None


def _texto_certificado(dados_aluno) -> str:
    """Escolhe o texto coerente com as modalidades presentes na linha.

    Regra de prioridade: se SITUAÇÃO FNAL PROF estiver preenchida com um
    valor válido, considera apenas a modalidade profissionalizante,
    desconsiderando Esporte.
    """
    disciplina_prof = _valor(dados_aluno, 'DISCIPLINA PROF')
    situacao_prof = _valor(dados_aluno, 'SITUAÇÃO FNAL PROF', 'SITUAÇÃO FINAL PROF')
    disciplina_esp = _valor(dados_aluno, 'DISCIPLNA ESPORTE', 'DISCIPLINA ESPORTE')
    situacao_esp = _valor(dados_aluno, 'SITUAÇÃO FINAL ESP')

    prof_valido = (
        _texto_preenchido(disciplina_prof)
        and _status_valido(situacao_prof)
    )
    esp_valido = (
        _texto_preenchido(disciplina_esp)
        and _status_valido(situacao_esp)
    )

    texto_prof = _valor(dados_aluno, 'TEXTO PROFISISONALIZANTE', 'TEXTO PROFISSIONALIZANTE')
    texto_esp = _valor(dados_aluno, 'TEXTO ESPORTE')

    # Prioridade: PROF primeiro
    if prof_valido and _texto_preenchido(texto_prof):
        return _texto(texto_prof)
    if prof_valido and _texto_preenchido(texto_esp):
        return _texto(texto_esp)
    if prof_valido:
        return 'concluiu com sucesso as atividades do Projeto Grael.'

    # ESP só se PROF não estiver válido
    if esp_valido and _texto_preenchido(texto_esp):
        return _texto(texto_esp)
    if _texto_preenchido(texto_prof):
        return _texto(texto_prof)
    if _texto_preenchido(texto_esp):
        return _texto(texto_esp)
    return 'concluiu com sucesso as atividades do Projeto Grael.'


# ─────────────────────────────────────────────────────────────────────────────
# API pública
# ─────────────────────────────────────────────────────────────────────────────

def criar_certificado_em_memoria(dados_aluno,
                                  tamanho: str = 'A4',
                                  caminho_fundo: str | None = None) -> io.BytesIO:
    """
    Gera o certificado PDF em memória e retorna um BytesIO pronto para leitura.

    Parâmetros
    ----------
    dados_aluno : linha do DataFrame com os dados do aluno.
    tamanho     : chave do dicionário TAMANHOS_DISPONIVEIS ('A3', 'A4', 'A5', 'Carta').
                  Padrão: 'A4'.
    caminho_fundo : caminho opcional para imagem de fundo. Se fornecido e existir,
                   será usado em vez de constants.PATH_FUNDO.
    """
    pagesize_base = TAMANHOS_DISPONIVEIS.get(tamanho, A4)
    pagesize = landscape(pagesize_base)
    W, H = pagesize
    lyt  = _layout(W, H)

    # ── Overlay com conteúdo dinâmico ────────────────────────────────────────
    buf_overlay = io.BytesIO()
    c = canvas.Canvas(buf_overlay, pagesize=pagesize)

    # Nome do aluno
    nome = str(dados_aluno.get('EDUCANDO', 'Aluno')).strip()
    # Quando o nome ultrapassa o limite definido, a largura de impressão é reduzida
    # para evitar que o texto invada a área ocupada pela logo à esquerda.
    safe_w = lyt['safe_width'] if len(nome) <= LIMITE_CARACTERES_NOME else lyt['safe_width'] * 0.75
    font_size = _font_nome(nome, safe_w, lyt['font_nome_max'])
    c.setFont('Helvetica-Bold', font_size)
    c.setFillColor(COR_NOME)
    c.drawCentredString(lyt['safe_center'], lyt['y_nome'], nome)

    # Texto de conclusão
    texto_raw = _quebrar_linhas_texto(_texto_certificado(dados_aluno))

    font_corpo = lyt['font_corpo']
    y_txt = lyt['y_txt_start']
    for i, linha in enumerate([l.strip() for l in texto_raw.split('\n') if l.strip()]):
        c.setFont('Helvetica' if i == 0 else 'Helvetica-Bold', font_corpo)
        c.setFillColor(COR_TEXTO)
        c.drawCentredString(lyt['safe_center'], y_txt, linha)
        y_txt -= lyt['y_txt_step']

    # Tabela
    y_tabela = y_txt + lyt['y_txt_step'] - lyt['gap_txt_tab']
    linhas_tabela = _coletar_linhas(dados_aluno)
    if linhas_tabela:
        ch_total = _carga_horaria_total(dados_aluno)
        _draw_table(c, linhas_tabela, y_top=y_tabela, lyt=lyt, ch_total=ch_total)

    c.showPage()
    c.save()
    buf_overlay.seek(0)

    # ── Fundo ────────────────────────────────────────────────────────────────
    buf_fundo = io.BytesIO()
    cf = canvas.Canvas(buf_fundo, pagesize=pagesize)
    caminho_usado = caminho_fundo if caminho_fundo and os.path.exists(caminho_fundo) else constants.PATH_FUNDO
    if os.path.exists(caminho_usado):
        cf.drawImage(caminho_usado, 0, 0, width=W, height=H)
    else:
        cf.setFillColor(colors.white)
        cf.rect(0, 0, W, H, fill=1, stroke=0)
    cf.showPage()
    cf.save()
    buf_fundo.seek(0)

    # ── Mesclagem ────────────────────────────────────────────────────────────
    pg = PdfReader(buf_fundo).pages[0]
    pg.merge_page(PdfReader(buf_overlay).pages[0])

    writer = PdfWriter()
    writer.add_page(pg)
    buf_final = io.BytesIO()
    writer.write(buf_final)
    buf_final.seek(0)
    return buf_final