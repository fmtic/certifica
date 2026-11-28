"""Testes para o motor de geração de certificados (pdf_engine.py)."""

import os
import sys

import pandas as pd

# Adiciona o diretório ao path para importar os módulos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pdf_engine  # noqa: E402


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

    def test_coletar_linhas_prioridade_prof(self):
        """Se PROF tem status válido, ESP deve ser ignorado."""
        linha = pd.Series({
            'DISCIPLINA PROF': 'Informática',
            'SITUAÇÃO FNAL PROF': 'Concluinte',
            'EDUCADOR PROF': 'Prof. João',
            'DISCIPLNA ESPORTE': 'Natação',
            'SITUAÇÃO FINAL ESP': 'Aprovado',
            'EDUCADOR ESP': 'Prof. Maria',
        })
        linhas = pdf_engine._coletar_linhas(linha)
        assert len(linhas) == 1
        assert linhas[0][0] == 'Informática'
        assert linhas[0][1] == 'Prof. João'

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


def test_import_app():
    """Testa se o app.py pode ser importado sem erros."""
    import app  # noqa: F401
    assert hasattr(app, 'LIMITE_FUNDO_MB')
    assert app.LIMITE_FUNDO_MB == 1
    assert hasattr(app, 'LIMITE_FUNDOS')
    assert app.LIMITE_FUNDOS == 5