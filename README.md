# 🎓 Certifica - Sistema de Emissão de Certificados

O Certifica é uma ferramenta em Python para gerar certificados em lote a partir de planilhas Excel (.xlsx), com layout visual dinâmico, suporte a fundo personalizado e inserção automática de assinaturas.

---

## 🚀 Funcionalidades

- Upload de imagem de fundo diretamente pela interface do Streamlit.
- Escolha do tamanho da página em modo paisagem: A3, A4, A5 ou Carta.
- Leitura automática da planilha e validação de inconsistências nas colunas de carga horária.
- Validação de colunas obrigatórias: planilhas incompletas são rejeitadas com mensagem indicando exatamente quais colunas faltam.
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

A planilha deve conter, no mínimo, as colunas abaixo. Se alguma estiver ausente, a planilha é rejeitada e a aplicação exibe uma mensagem listando as colunas faltantes (o restante do lote, se houver outras planilhas válidas, continua normalmente):

- EDUCANDO
- DISCIPLINA PROF
- SITUAÇÃO FINAL PROF (ou SITUAÇÃO PROFISSIONALIZANTE)
- EDUCADOR PROF
- TEXTO PROFISISONALIZANTE
- DISCIPLINA ESPORTE
- SITUAÇÃO FINAL ESP (ou SITUAÇÃO ESPORTE)
- C.H TOTAL
- EDUCADOR ESP
- TEXTO ESPORTE
- NÍVEL (opcional — usado apenas na linha de esporte; quando vazio, imprime somente o nome da disciplina, sem sufixo de nível)

As colunas de situação (`SITUAÇÃO FINAL PROF` / `SITUAÇÃO FINAL ESP`) aceitam variações: com ou sem a palavra `FINAL`, e com abreviações (`PROF` ↔ `PROFISSIONALIZANTE`, `ESP` ↔ `ESPORTE`). Por exemplo, `SITUAÇÃO PROFISSIONALIZANTE` é reconhecido como equivalente a `SITUAÇÃO FINAL PROF`. A grafia `PROFISSIONALZANTE` (sem o "I") também é aceita, assim como cabeçalhos com quebra de linha.

Também é recomendável manter o padrão de nomes sem acentos e com espaçamento consistente para evitar problemas de leitura.

> A aplicação valida se as colunas de carga horária profissional e esportiva não foram preenchidas ao mesmo tempo na mesma linha.
>
> A coluna **C.H TOTAL** deve estar preenchida com valores acima de 0 para todos os educandos.
>
> **Status do certificado:** pelo menos uma das colunas `SITUAÇÃO PROFISSIONALIZANTE` ou `SITUAÇÃO ESPORTE` deve conter um dos valores válidos (sem diferenciar maiúsculas/minúsculas): `APROVADO`, `CONCLUINTE`, `CONCLUIU`, `PARTICIPANTE` ou `PARTICIPOU`. Alunos sem nenhum status válido são ignorados no lote (os demais certificados continuam sendo gerados).
>
> Quando o aluno tem status válido nas duas modalidades, o conteúdo de **PROFISSIONALIZANTE** é sempre impresso acima do conteúdo de **ESPORTE** na tabela (Módulos Cursados / Instrutor).
>
> Se a situação de **ESPORTE** estiver vazia mas a de **PROFISSIONALIZANTE** for válida, a linha de esporte ainda é impressa (com disciplina, educador e assinatura), desde que a disciplina esteja preenchida. Situação de esporte preenchida com valor inválido (ex.: EVADIDO) continua sendo ignorada.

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
- O layout do texto e da tabela é calculado proporcionalmente ao tamanho da página escolhida, com fontes e espaçamentos ajustados por formato (A5, A4/Carta e A3). No A5, as linhas da tabela são mais altas para acomodar as assinaturas em tamanho legível.
- Os certificados podem ser gerados e baixados em dois formatos: como um **PDF único consolidado** com todos os certificados em páginas sequenciais, ou como um **pacote ZIP único** contendo um PDF individual por aluno (útil para enviar a cada educando). O nome de cada PDF dentro do ZIP é prefixado com o nome da planilha quando há mais de uma enviada. O arquivo de saída é nomeado com base na(s) planilha(s) enviada(s) (ex: `turma_a.pdf` / `turma_a.zip`, ou `certificados_turma_a_turma_b...`).