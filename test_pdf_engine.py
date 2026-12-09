"""Testes para o motor de geração de certificados (pdf_engine.py)."""

import os
import sys

import pandas as pd

# Adiciona o diretório ao path para importar os módulos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pdf_engine  # noqa: E402


class TestLayoutFontes:
    """Garante tamanhos maiores sem alterar a geometria dos formatos."""

    def test_fontes_por_formato(self):
        formatos = {
            'A3': (pdf_engine.landscape(pdf_engine.A3), (48, 23, 21)),
            'A4': (pdf_engine.landscape(pdf_engine.A4), (34, 16, 15)),
            'A5': (pdf_engine.landscape(pdf_engine.A5), (24, 12, 14)),
            'Carta': (pdf_engine.landscape(pdf_engine.LETTER), (35, 16, 15)),
        }

        for tamanho, (page_size, esperado) in formatos.items():
            w, h = page_size
            layout = pdf_engine._layout(w, h)
            atual = (
                layout['font_nome_max'],
                layout['font_corpo'],
                layout['font_tc'],
            )
            assert atual == esperado, f'{tamanho}: {atual} != {esperado}'

    def test_layout_nao_muda_posicoes_verticais_existentes(self):
        w, h = pdf_engine.landscape(pdf_engine.A4)
        layout = pdf_engine._layout(w, h)

        assert layout['y_nome'] == h * 0.790 + h * 0.016
        assert layout['row_h'] == h * 0.068
        assert layout['gap_txt_tab'] == h * 0.040


class TestStatusValido:
    """Testes para validação de status de certificado."""

    def test_status_validos_devem_ser_aceitos(self):
        """Concluinte, Concluiu, Aprovado, Participante, Participou devem ser válidos."""
        validos = ["Concluinte", "Concluiu", "Aprovado", "Participante", "Participou"]
        for v in validos:
            assert pdf_engine._status_valido(v) is True, f"{v} deveria ser válido"

    def test_status_validos_devem_ser_case_insensitive(self):
        """Maiúsculas, minúsculas e misturadas devem ser aceitas."""
        casos = [
            "CONCLUINTE", "concluinte", "Concluinte",
            "CONCLUIU", "concluiu", "Concluiu",
            "APROVADO", "aprovado", "Aprovado",
            "PARTICIPANTE", "participante", "Participante",
            "PARTICIPOU", "participou", "Participou",
        ]
        for v in casos:
            assert pdf_engine._status_valido(v) is True, f"{v} deveria ser válido (case insensitive)"

    def test_status_invalidos_devem_ser_rejeitados(self):
        """Status que não estão na lista devem ser rejeitados."""
        invalidos = ["Reprovado", "Reprovado com frequência", "", None, "Pendente"]
        for v in invalidos:
            assert pdf_engine._status_valido(v) is False, f"{v} não deveria ser válido"

    def test_coletar_linhas_prof_acima_de_esp(self):
        """Com as duas situações válidas, PROF deve vir acima (primeiro) e ESP abaixo."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Concluinte',
            'EDUCADOR PROF': 'Prof. João',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': 'Aprovado',
            'EDUCADOR ESP': 'Prof. Maria',
            'NÍVEL': 'Básico',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert linhas == [
            ('Informática', 'Prof. João'),
            ('Natação - Básico', 'Prof. Maria'),
        ]

    def test_coletar_linhas_cabecalhos_reais_planilha(self):
        """Deve funcionar com os cabeçalhos reais (quebras de linha e grafia PROFISSIONALZANTE)."""
        linha = pd.Series({
            'DISCIPLINA \nESPORTE': 'Natação',
            'SITUAÇÃO \nESPORTE': 'APROVADO',
            'EDUCADOR ESP': 'Rosana Faria',
            'NÍVEL': 'Básico',
            'DISCIPLINA\nPROFISSIONALZANTE': 'Mecânica de Popa',
            'SITUAÇÃO \nPROFISSIONALIZANTE': 'aprovado',
            'EDUCADOR PROF': 'Carlos Venito',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert linhas == [
            ('Mecânica de Popa', 'Carlos Venito'),
            ('Natação - Básico', 'Rosana Faria'),
        ]

    def test_valor_encontra_coluna_com_grafia_profissionalzante(self):
        """Grafia 'PROFISSIONALZANTE' (sem o I) deve ser reconhecida."""
        linha = pd.Series({
            'DISCIPLINA\nPROFISSIONALZANTE': 'Mecânica de Popa',
        })
        assert pdf_engine._valor(linha, 'DISCIPLINA PROF') == 'Mecânica de Popa'

    def test_coletar_linhas_esp_sem_status_inclui_quando_prof_valido(self):
        """ESP com situação vazia entra na tabela quando PROF tem status válido."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Concluinte',
            'EDUCADOR PROF': 'Prof. João',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': '',
            'EDUCADOR ESP': 'Prof. Maria',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert linhas == [
            ('Informática', 'Prof. João'),
            ('Natação', 'Prof. Maria'),
        ]

    def test_coletar_linhas_esp_status_invalido_ignorado(self):
        """ESP com situação preenchida mas inválida não entra, mesmo com PROF válido."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Concluinte',
            'EDUCADOR PROF': 'Prof. João',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': 'Evadido',
            'EDUCADOR ESP': 'Prof. Maria',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert linhas == [('Informática', 'Prof. João')]

    def test_coletar_linhas_esp_vazio_sem_prof_valido_ignorado(self):
        """ESP com situação vazia e PROF inválido continua fora da tabela."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Reprovado',
            'EDUCADOR PROF': 'Prof. João',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': '',
            'EDUCADOR ESP': 'Prof. Maria',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert linhas == []

    def test_coletar_linhas_sem_status_valido_retorna_vazio(self):
        """Sem status válido em nenhuma das colunas, a tabela deve ficar vazia."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Evadido',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': 'Reprovado por falta',
        })
        assert pdf_engine._coletar_linhas(linha) == []

    def test_coletar_linhas_sem_prof_valido_usa_esp(self):
        """Se PROF não é válido, ESP deve ser considerado."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Administração',
            'SITUAÇÃO FNAL PROF': 'Reprovado',
            'EDUCADOR PROF': 'Prof. Carlos',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': 'Participante',
            'EDUCADOR ESP': 'Prof. Ana',
            'NÍVEL': 'Básico',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert len(linhas) == 1
        assert 'Natação' in linhas[0][0]
        assert linhas[0][1] == 'Prof. Ana'

    def test_caminho_fundo_por_centro_custo_encontra_correspondente(self):
        """Deve encontrar arquivo de fundo pelo nome do centro de custo."""
        caminho = pdf_engine._caminho_fundo_por_centro_custo("Ventos")
        assert caminho is not None
        assert os.path.exists(caminho)
        assert "Ventos" in caminho

    def test_caminho_fundo_por_centro_custo_case_insensitive(self):
        """Busca deve ser case insensitive."""
        c1 = pdf_engine._caminho_fundo_por_centro_custo("ventos")
        c2 = pdf_engine._caminho_fundo_por_centro_custo("VENTOS")
        c3 = pdf_engine._caminho_fundo_por_centro_custo("Ventos")
        assert c1 == c2 == c3

    def test_caminho_fundo_por_centro_custo_nao_encontrado_retorna_none(self):
        """Centro de custo inexistente deve retornar None."""
        resultado = pdf_engine._caminho_fundo_por_centro_custo("Centro Inexistente")
        assert resultado is None

    def test_texto_certificado_prioridade_prof(self):
        """Texto deve priorizar PROF quando tem status válido."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Concluinte',
            'TEXTO PROFISISONALIZANTE': 'concluiu com sucesso o curso de Informática',
            'TEXTO ESPORTE': 'texto esporte',
        })
        texto = pdf_engine._texto_certificado(linha)
        assert 'Informática' in texto

    def test_normalizar_variacoes_remove_final(self):
        """Remover 'FINAL' deve gerar variações alternativas."""
        variacoes = pdf_engine._normalizar_variacoes('SITUAÇÃO FINAL PROF')
        assert 'SITUACAO PROF' in variacoes
        assert 'SITUACAO FINAL PROF' in variacoes

    def test_normalizar_variacoes_expande_prof(self):
        """Expandir PROF para PROFISSIONALIZANTE."""
        variacoes = pdf_engine._normalizar_variacoes('SITUAÇÃO FINAL PROF')
        assert 'SITUACAO FINAL PROFISSIONALIZANTE' in variacoes
        assert 'SITUACAO PROFISSIONALIZANTE' in variacoes

    def test_normalizar_variacoes_expande_esp(self):
        """Expandir ESP para ESPORTE."""
        variacoes = pdf_engine._normalizar_variacoes('SITUAÇÃO FINAL ESP')
        assert 'SITUACAO FINAL ESPORTE' in variacoes
        assert 'SITUACAO ESPORTE' in variacoes

    def test_valor_encontra_coluna_sem_final(self):
        """_valor deve encontrar coluna mesmo sem 'FINAL' no nome."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': 'Concluinte',
        })
        resultado = pdf_engine._valor(linha, 'SITUAÇÃO FINAL PROF')
        assert resultado == 'Concluinte'

    def test_valor_encontra_coluna_profissionalizante(self):
        """_valor deve encontrar coluna 'SITUAÇÃO PROFISSIONALIZANTE' buscando por 'SITUAÇÃO FINAL PROF'."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': 'Concluinte',
        })
        resultado = pdf_engine._valor(linha, 'SITUAÇÃO FINAL PROF')
        assert resultado == 'Concluinte'

    def test_valor_encontra_coluna_esporte(self):
        """_valor deve encontrar coluna 'SITUAÇÃO ESPORTE' buscando por 'SITUAÇÃO FINAL ESP'."""
        linha = pd.Series({
            'SITUAÇÃO ESPORTE': 'Participante',
        })
        resultado = pdf_engine._valor(linha, 'SITUAÇÃO FINAL ESP')
        assert resultado == 'Participante'

    def test_coletar_linhas_colunas_usuario(self):
        """_coletar_linhas deve funcionar com colunas 'SITUAÇÃO PROFISSIONALIZANTE' e 'SITUAÇÃO ESPORTE'."""
        linha = pd.Series({
            'EDUCANDO': 'João Silva',
            'SITUAÇÃO PROFISSIONALIZANTE': 'Concluinte',
            'DISCIPLINA PROF': 'Informática',
            'EDUCADOR PROF': 'Prof. João',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert len(linhas) == 1
        assert linhas[0][0] == 'Informática'
        assert linhas[0][1] == 'Prof. João'

    def test_texto_certificado_colunas_usuario(self):
        """_texto_certificado deve funcionar com colunas do usuário."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': 'Concluinte',
            'DISCIPLINA PROF': 'Informática',
            'TEXTO PROFISISONALIZANTE': 'concluiu com sucesso o curso de Informática',
        })
        texto = pdf_engine._texto_certificado(linha)
        assert 'Informática' in texto

    def test_tem_status_valido_prof(self):
        """_tem_status_valido retorna True quando SITUAÇÃO PROFISSIONALIZANTE tem status válido."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': 'Concluinte',
        })
        assert pdf_engine._tem_status_valido(linha) is True

    def test_tem_status_valido_esp(self):
        """_tem_status_valido retorna True quando SITUAÇÃO ESPORTE tem status válido."""
        linha = pd.Series({
            'SITUAÇÃO ESPORTE': 'Participante',
        })
        assert pdf_engine._tem_status_valido(linha) is True

    def test_tem_status_valido_ambos_invalidos(self):
        """_tem_status_valido retorna False quando nenhuma coluna tem status válido."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': 'Reprovado',
            'SITUAÇÃO ESPORTE': 'Pendente',
        })
        assert pdf_engine._tem_status_valido(linha) is False

    def test_tem_status_valido_ambos_vazios(self):
        """_tem_status_valido retorna False quando ambas as colunas estão vazias."""
        linha = pd.Series({
            'SITUAÇÃO PROFISSIONALIZANTE': '',
            'SITUAÇÃO ESPORTE': None,
        })
        assert pdf_engine._tem_status_valido(linha) is False

    def test_tem_status_valido_colunas_finais(self):
        """_tem_status_valido funciona com colunas SITUAÇÃO FINAL PROF / SITUAÇÃO FINAL ESP."""
        linha = pd.Series({
            'SITUAÇÃO FINAL PROF': 'Aprovado',
        })
        assert pdf_engine._tem_status_valido(linha) is True


class TestQuebraLinhasTexto:
    """Testes para a quebra automática de linhas do texto de conclusão."""

    def test_quebra_antes_de_programa_e_semestre(self):
        """Texto padrão deve virar 3 linhas."""
        texto = pdf_engine._quebrar_linhas_texto(
            'Concluiu com sucesso o Programa Profissionalizante 2º semestre de 2026'
        )
        assert texto.split('\n') == [
            'Concluiu com sucesso o',
            'Programa Profissionalizante',
            '2º semestre de 2026',
        ]

    def test_quebra_texto_esporte(self):
        """Texto de esporte com 'do Programa de Desenvolvimento Esportivo'."""
        texto = pdf_engine._quebrar_linhas_texto(
            'participou do Programa de Desenvolvimento Esportivo 1º semestre de 2026'
        )
        assert texto.split('\n') == [
            'participou do',
            'Programa de Desenvolvimento Esportivo',
            '1º semestre de 2026',
        ]

    def test_preserva_quebras_existentes(self):
        """Quebras manuais (Alt+Enter) devem ser mantidas."""
        texto = pdf_engine._quebrar_linhas_texto(
            'Concluiu com sucesso o\nPrograma Profissionalizante\n2º semestre de 2026'
        )
        assert texto.split('\n') == [
            'Concluiu com sucesso o',
            'Programa Profissionalizante',
            '2º semestre de 2026',
        ]

    def test_texto_livre_inalterado(self):
        """Texto sem os padrões não deve ser modificado."""
        texto = pdf_engine._quebrar_linhas_texto(
            'Texto livre de conclusão do curso.'
        )
        assert texto == 'Texto livre de conclusão do curso.'

    def test_semester_case_insensitive(self):
        """Padrão de semestre deve aceitar maiúsculas/minúsculas."""
        texto = pdf_engine._quebrar_linhas_texto(
            'Concluiu o Programa X 2º SEMESTRE DE 2026'
        )
        assert '2º SEMESTRE DE 2026' in texto.split('\n')


def test_coluna_contendo_ignora_quebras_de_linha():
    """Cabeçalhos com quebra de linha (ex.: 'C.H\\nTOTAL') devem ser encontrados."""
    import app

    df = pd.DataFrame(columns=['C.H\nTOTAL', 'CENTRO \nDE CUSTO'])
    assert app._coluna_contendo(df, 'C.H TOTAL') == 'C.H\nTOTAL'
    assert app._coluna_contendo(df, 'CENTRO DE CUSTO') == 'CENTRO \nDE CUSTO'
    assert app._coluna_contendo(df, 'C.H ESP') is None


def test_coluna_contendo_variacoes_pontuacao():
    """Deve casar variações com e sem pontos (ex: 'C.H. TOTAL' com busca 'C.H TOTAL' ou 'CH TOTAL')."""
    import app

    df1 = pd.DataFrame(columns=['C.H. TOTAL'])
    df2 = pd.DataFrame(columns=['CH TOTAL'])
    df3 = pd.DataFrame(columns=['CARGA HORARIA TOTAL'])

    assert app._coluna_contendo(df1, 'C.H TOTAL') == 'C.H. TOTAL'
    assert app._coluna_contendo(df2, 'C.H TOTAL') == 'CH TOTAL'
    assert app._coluna_contendo(df3, 'C.H TOTAL') == 'CARGA HORARIA TOTAL'


def test_extrair_ch_total():
    """Testa extração de valores numéricos de carga horária."""
    import app

    assert app._extrair_ch_total('40') == 40.0
    assert app._extrair_ch_total(51) == 51.0
    assert app._extrair_ch_total('51.0') == 51.0
    assert app._extrair_ch_total('51,0') == 51.0
    assert app._extrair_ch_total('51h') == 51.0
    assert app._extrair_ch_total('51 h') == 51.0
    assert app._extrair_ch_total('0') == 0.0
    assert app._extrair_ch_total('') is None
    assert app._extrair_ch_total(None) is None


def test_aluno_apto():
    """Testa regra de aluno apto para certificação."""
    import app

    linha_ok = pd.Series({
        'EDUCANDO': 'Maria Silva',
        'SITUAÇÃO ESPORTE': 'Aprovado',
        'C.H TOTAL': 60,
    })
    apto, motivo = app._aluno_apto(linha_ok, 'C.H TOTAL', None, None)
    assert apto is True
    assert motivo is None

    linha_sem_status = pd.Series({
        'EDUCANDO': 'Maria Silva',
        'SITUAÇÃO ESPORTE': 'Evadido',
        'C.H TOTAL': 60,
    })
    apto, motivo = app._aluno_apto(linha_sem_status, 'C.H TOTAL', None, None)
    assert apto is False
    assert motivo == 'sem_status'

    linha_ch_zero = pd.Series({
        'EDUCANDO': 'Maria Silva',
        'SITUAÇÃO ESPORTE': 'Aprovado',
        'C.H TOTAL': 0,
    })
    apto, motivo = app._aluno_apto(linha_ch_zero, 'C.H TOTAL', None, None)
    assert apto is False
    assert motivo == 'ch_invalida'

    linha_sem_col_ch = pd.Series({
        'EDUCANDO': 'Maria Silva',
        'SITUAÇÃO ESPORTE': 'Aprovado',
    })
    apto, motivo = app._aluno_apto(linha_sem_col_ch, None, None, None)
    assert apto is False
    assert motivo == 'sem_coluna_ch_total'


def test_coletar_linhas_esp_sem_nivel():
    """ESP sem NÍVEL preenchido não deve receber sufixo de nível."""
    linha = pd.Series({
        'DISCIPLINA ESPORTE': 'Vivência Náutica',
        'SITUAÇÃO FINAL ESP': 'Aprovado',
        'EDUCADOR ESP': 'Prof. Ana',
    })
    linhas = pdf_engine._coletar_linhas(linha)
    assert linhas == [('Vivência Náutica', 'Prof. Ana')]


def test_coletar_linhas_esp_com_nivel():
    """ESP com NÍVEL preenchido mantém o sufixo ' - {nível}'."""
    linha = pd.Series({
        'DISCIPLINA ESPORTE': 'Natação',
        'SITUAÇÃO FINAL ESP': 'Aprovado',
        'EDUCADOR ESP': 'Prof. Ana',
        'NÍVEL': 'Intermediário',
    })
    linhas = pdf_engine._coletar_linhas(linha)
    assert linhas == [('Natação - Intermediário', 'Prof. Ana')]


def test_coletar_linhas_layout_nit():
    """Deve funcionar com os cabeçalhos curtos usados na planilha NIT."""
    linha = pd.Series({
        'EDUCANDO': 'Aluno Teste',
        'DISCIPLINA \nESP': 'Vela Dingue',
        'NÍVEL': 'Básico',
        'SITUAÇÃO ESP': 'Concluinte',
        'TEXTO ESP': 'concluiu o programa',
        'EDUCADOR ESP': 'Prof. X',
        'DISCIPLINA PROF': 'Informática',
        'SITUAÇÃO PROF': 'Aprovado',
        'TEXTO PROF': 'texto prof',
        'EDUCADOR PROF': 'Prof. Y',
        'C.H TOTAL': 60,
    })
    linhas = pdf_engine._coletar_linhas(linha)
    assert linhas == [
        ('Informática', 'Prof. Y'),
        ('Vela Dingue - Básico', 'Prof. X'),
    ]
    assert pdf_engine._tem_status_valido(linha) is True
    assert pdf_engine._carga_horaria_total(linha) == 'Carga Horária Total: 60h.'


def test_status_valido_coluna_final_colado():
    """Cabeçalho 'SITUAÇÃOFINAL ESP' (sem espaço) deve ser reconhecido."""
    linha = pd.Series({
        'SITUAÇÃOFINAL ESP': 'Concluinte',
    })
    assert pdf_engine._tem_status_valido(linha) is True
    assert pdf_engine._valor(linha, 'SITUAÇÃO FINAL ESP') == 'Concluinte'


def test_carga_horaria_total_variacoes():
    """_carga_horaria_total deve encontrar colunas com quebra de linha ou pontos."""
    linha_com_quebra = pd.Series({'C.H \nTOTAL': 51})
    linha_com_ponto = pd.Series({'C.H. TOTAL': '60h'})
    linha_ch = pd.Series({'CH TOTAL': '40,0'})

    assert pdf_engine._carga_horaria_total(linha_com_quebra) == 'Carga Horária Total: 51h.'
    assert pdf_engine._carga_horaria_total(linha_com_ponto) == 'Carga Horária Total: 60h.'
    assert pdf_engine._carga_horaria_total(linha_ch) == 'Carga Horária Total: 40h.'


def test_import_app():
    """Testa se o app.py pode ser importado sem erros."""
    import app  # noqa: F401
    assert hasattr(app, 'LIMITE_FUNDO_MB')
    assert app.LIMITE_FUNDO_MB == 1
    assert hasattr(app, 'LIMITE_FUNDOS')
    assert app.LIMITE_FUNDOS == 5


def test_pdf_unico_rejeita_lista_vazia():
    """Não deve permitir a criação de um PDF consolidado sem páginas."""
    try:
        pdf_engine.criar_pdf_unico_em_memoria([])
    except ValueError:
        return
    raise AssertionError('Lista vazia deveria gerar ValueError')


def test_pdf_unico_rejeita_pdf_sem_paginas():
    """Não deve permitir consolidar um PDF vazio."""
    writer = pdf_engine.PdfWriter()
    buffer = __import__('io').BytesIO()
    writer.write(buffer)

    try:
        pdf_engine.criar_pdf_unico_em_memoria([buffer.getvalue()])
    except ValueError:
        return
    raise AssertionError('PDF vazio deveria gerar ValueError')


def test_pdf_unico_consolida_certificados_validos():
    """O PDF consolidado deve conter todas as páginas dos certificados."""
    linha = pd.Series({
        'EDUCANDO': 'Aluno Teste',
        'DISCIPLINA PROF': 'Informática',
        'SITUAÇÃO FNAL PROF': 'Concluinte',
        'EDUCADOR PROF': 'Prof. João',
        'C.H TOTAL': 40,
    })

    primeiro = pdf_engine.criar_certificado_em_memoria(linha, 'A4').getvalue()
    segundo = pdf_engine.criar_certificado_em_memoria(linha, 'A5').getvalue()
    consolidado = pdf_engine.criar_pdf_unico_em_memoria([primeiro, segundo])

    from pypdf import PdfReader
    assert len(PdfReader(consolidado).pages) == 2