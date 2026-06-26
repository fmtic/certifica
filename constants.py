import os

"""Constantes compartilhadas pela aplicação de emissão de certificados."""

# Diretório raiz do projeto, usado como base para localizar templates e arquivos estáticos.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Imagem de fundo do certificado. Pode ser substituída pelo arquivo desejado em modelos_certificado/.
PATH_FUNDO = os.path.join(BASE_DIR, 'modelos_certificado', 'Ventos.png')

# Pasta contendo as imagens de assinatura dos instrutores no formato Nome_Sobrenome.png.
PATH_ASSINATURAS = os.path.join(BASE_DIR, 'assinaturas')