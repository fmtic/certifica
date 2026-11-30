# 🎓 Certifica - Sistema de Emissão de Certificados

O Certifica é uma ferramenta em Python para gerar certificados em lote a partir de planilhas Excel (.xlsx), com layout visual dinâmico, suporte a fundo personalizado e inserção automática de assinaturas.

---

## 🚀 Funcionalidades

- Upload de imagem de fundo diretamente pela interface do Streamlit.
- Escolha do tamanho da página em modo paisagem: A3, A4, A5 ou Carta.
- Leitura automática da planilha e validação de inconsistências nas colunas de carga horária.
- Geração de certificados individuais em lote e download em arquivo ZIP.
- Inserção automática de assinatura quando existe uma imagem correspondente na pasta de assinaturas.
- Ajuste automático de posicionamento do texto e da tabela para melhor aproveitamento do espaço do certificado.

---

## 📁 Estrutura da pasta

```text
certifica/
├── app.py
├── backlog.md
├── constants.py
├── pdf_engine.py
├── requirements.txt
├── README.md
├── assets/
│   ├── style.css
│   └── footer.html
├── modelos_certificado/
│   └── Ventos.png
└── assinaturas/
```

---

## 🛠️ Requisitos

- Python 3.10 ou superior
- Dependências listadas em requirements.txt

---

## ▶️ Como executar

### 1. Criar e ativar o ambiente virtual

No Windows, PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Instalar as dependências

```powershell
pip install -r requirements.txt
```

### 3. Iniciar a aplicação

```powershell
streamlit run app.py
```

A interface será aberta em http://localhost:8501.

---

## 📊 Estrutura esperada da planilha

A planilha deve conter, no mínimo, as colunas abaixo:

- EDUCANDO
- DISCIPLINA PROF
- SITUAÇÃO FINAL PROF
- C.H PROF
- EDUCADOR PROF
- TEXTO PROFISISONALIZANTE
- DISCIPLINA ESPORTE
- SITUAÇÃO FINAL ESP
- C.H ESP
- C.H TOTAL
- EDUCADOR ESP
- TEXTO ESPORTE

Também é recomendável manter o padrão de nomes sem acentos e com espaçamento consistente para evitar problemas de leitura.

> A aplicação valida se as colunas de carga horária profissional e esportiva não foram preenchidas ao mesmo tempo na mesma linha.
>
> A coluna **C.H TOTAL** deve estar preenchida com valores acima de 0 para todos os educandos.

---

## ✒️ Assinaturas

Para que a assinatura seja exibida automaticamente, coloque um arquivo PNG na pasta assinaturas com o nome correspondente ao educador, seguindo este padrão:

- letras minúsculas
- sem acentos
- espaços substituídos por underline (_)

Exemplo:

- Nome no Excel: Zezinho Faria
- Arquivo esperado: zezinho_faria.png

Se o arquivo não existir, o sistema exibe apenas o nome do educador.

---

## 🧩 Observações

- O fundo do certificado pode ser trocado pelo upload de uma nova imagem na interface.
- O layout do texto e da tabela é calculado proporcionalmente ao tamanho da página escolhida.
- Os PDFs são gerados em lote e disponibilizados para download em um arquivo ZIP.