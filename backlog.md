# Backlog / Histórico de Mudanças — Certifica

Registro cronológico das mudanças do projeto.

---

## [2026-12-08] Validação de colunas obrigatórias e rebalanceamento do layout A5

- **Colunas obrigatórias:** nova constante `COLUNAS_OBRIGATORIAS` e função `_colunas_ausentes()` em `app.py`. Ao ler cada planilha, a aplicação verifica a presença das 10 colunas mínimas do README (`EDUCANDO`, `C.H TOTAL`, disciplinas, situações, educadores e textos — `NÍVEL` segue opcional), aceitando as mesmas variações de nome do `pdf_engine`. Planilha incompleta é rejeitada individualmente com mensagem explícita, ex.: `❌ arquivo.xlsx: planilha incompleta — coluna(s) obrigatória(s) ausente(s): C.H TOTAL`. A verificação roda antes do `dropna`, evitando erro genérico quando `EDUCANDO` também está ausente.
- **Causa do erro "Nenhum certificado válido foi gerado":** quando `C.H TOTAL` não existia, todos os alunos eram marcados como erro de planilha, nenhum PDF era gerado e a consolidação falhava com mensagem pouco clara. Agora a coluna ausente é reportada diretamente.
- **Fontes maiores e proporcionais:** `_layout()` passou a definir fontes por faixa de altura da página — corpo do texto e tabela aumentaram em todos os formatos (A5, A4/Carta, A3), mantendo proporcionalidade.
- **Layout A5 reequilibrado:** no tier `H < 500` os espaçamentos verticais foram ampliados (`y_txt_step`, `gap_txt_tab`, `row_h` 0,068→0,095·H, `gap_tab_ch`) e os limites de assinatura aumentados (`sig_max_w` 0,120→0,135·W, `sig_max_h` 0,078→0,110·H), distribuindo o conteúdo na página e dando altura real às linhas da tabela.
- **Assinaturas nas linhas seguintes:** em `_draw_table()`, a assinatura das linhas após a primeira agora pode ocupar o espaço acima da linha até logo abaixo do nome do instrutor anterior (antes só a primeira linha usava o espaço do cabeçalho). Isso eliminava o achatamento — a segunda assinatura saía com ~9 pt de altura; agora sai com proporção correta (~20 pt).
- **Testes:** `test_fontes_por_formato` atualizado com os novos valores de fonte; 48 testes passando.

---

## [2026-11-30] Nível opcional, ZIP único consolidado e robustez de colunas

- **Nível opcional:** `_coletar_linhas()` não usa mais `'Básico'` como default — quando `NÍVEL` está vazia, a disciplina de esporte é impressa sem sufixo (ex.: "Vivência Náutica" em vez de "Vivência Náutica - Básico").
- **ZIP único:** a opção "Um arquivo .zip com um PDF para cada aluno" agora gera **um único `.zip` consolidado** com um PDF por aluno (antes gerava um `.zip` por aluno com um botão de download cada). Com múltiplas planilhas, o nome do PDF dentro do ZIP é prefixado pelo nome da planilha para evitar colisão.
- **`_coluna_contendo()` robusta:** passou a ignorar acentos, pontuação e quebras de linha e a aceitar as variações do `_normalizar_variacoes()` — `C.H TOTAL` agora casa com `C.H. TOTAL`, `CH TOTAL` e `CARGA HORARIA TOTAL`.
- **`FINAL` colado:** `_normalizar_variacoes()` gera variações com `FINAL` sem espaço (`SITUAÇÃOFINAL ESP` ↔ `SITUAÇÃO FINAL ESP`), cobrindo planilhas com cabeçalho colado.
- **Novos helpers em `app.py`:** `_extrair_ch_total()` e `_aluno_apto()`, usados pelos testes e disponíveis para sincronizar a regra de aptidão.
- **Testes:** 4 novos casos (ESP sem/com NÍVEL, layout real da NIT, `SITUAÇÃOFINAL` colado). 41 testes passando.
- **Validação com planilhas reais:** MGB-Conselho-2026-2 → 85 certificados; NIT-Conselho-2026-2 → 347 certificados (cabeçalhos curtos `SITUAÇÃO ESP`/`DISCIPLINA \nESP` reconhecidos pelo matching flexível).
- **Esporte sem situação própria:** quando `SITUAÇÃO ESP` está vazia mas `SITUAÇÃO PROF` é válida, a linha de esporte (disciplina + educador + assinatura) passa a ser impressa abaixo da profissionalizante. Situação de esporte preenchida com valor inválido continua ignorada. Impacto na NIT: 57 alunos passam a exibir as duas linhas; MGB: sem impacto.

---

## [2026-11-30] Correção do fluxo de geração PDF Único e Pacote ZIP e robustez de cabeçalhos

- **Causa corrigida:** Cabeçalhos com quebras de linha (`\n`), pontos e variações (como `C.H \nTOTAL`, `CENTRO \nDE CUSTO`, `C.H. TOTAL`, `CH TOTAL`, `CARGA HORARIA TOTAL`) causavam falha silenciosa na identificação de `C.H TOTAL`, gerando descarte de todos os alunos no loop (`contador = 0`).
- **PDF Único:** Corrigido o problema onde o arquivo não abria quando gerado sem páginas. Agora há guarda de validação e o arquivo consolidado de múltiplas páginas é gerado corretamente com todas as páginas dos alunos aptos.
- **Pacote ZIP:** A opção de arquivos individuais agora gera um pacote `.zip` consolidado contendo os PDFs individuais de todos os alunos aptos da turma, além de um expander para download individual direto em PDF, substituindo a criação incorreta de múltiplos zips unitários vazios.
- **Sincronização 100% confiável:** Criada a função `_aluno_apto()` que padroniza e sincroniza a prévia visual da tela com o loop de geração de certificados, eliminando divergências de contagem, problemas com espaços nos nomes e conjuntos globais frágeis.
- **Extração numérica resiliente:** `_extrair_ch_total()` e `_carga_horaria_total()` agora tratam números inteiros, floats, formatos com vírgula (ex.: `40,0`) e sufixos de texto (ex.: `40h`, `40 h`).
- **Testes unitários:** Adicionados testes para variações de pontuação, quebra de linha, validação de aptidão e extração de carga horária. Testado com sucesso de ponta a ponta na planilha real `MGB-Conselho-2026-2.xlsx` (85 certificados gerados perfeitamente em ambos os modos).

---

## [2026-11-30] Ordem PROF acima de ESPORTE e geração parcial do lote

- A tabela do certificado agora inclui **as duas modalidades** quando ambas têm status válido: a linha de `SITUAÇÃO PROFISSIONALIZANTE` (módulo + instrutor) é sempre impressa **acima** da linha de `SITUAÇÃO ESPORTE`. Antes, ESPORTE era descartado quando PROFISSIONALIZANTE era válido.
- A linha de ESPORTE só é incluída quando sua situação também é válida; disciplina preenchida com situação vazia/inválida não gera linha.
- Alunos sem status válido em nenhuma das duas colunas (`APROVADO`, `CONCLUINTE`, `CONCLUIU`, `PARTICIPANTE`, `PARTICIPOU`) agora são **ignorados individualmente**: o lote continua e gera os certificados dos demais. O resumo da planilha exibe um aviso com os nomes ignorados.
- A comparação dos status continua sem diferenciar maiúsculas/minúsculas.
- Corrigido o reconhecimento da grafia `PROFISSIONALZANTE` (sem o "I"), usada na planilha real em `DISCIPLINA PROFISSIONALZANTE`. Antes, a disciplina profissionalizante não era encontrada e a linha correspondente ficava ausente da tabela.
- A validação de `C.H TOTAL` agora encontra cabeçalhos com quebra de linha (ex.: `C.H\nTOTAL`), evitando o erro falso de coluna não preenchida.
- Com duas linhas na tabela, a altura das assinaturas passou a ser limitada à faixa da própria linha, evitando sobreposição com a linha profissionalizante acima.
- Testes atualizados/adicionados para ordem PROF → ESPORTE, cabeçalhos reais da planilha, ESPORTE sem status válido e aluno sem nenhum status válido.

---

## [2026-11-30] Validação de status, matching flexível de colunas, nome do ZIP e correção C.H TOTAL

- **Nova validação:** certificados não são gerados se nenhuma das colunas de situação (`SITUAÇÃO PROFISSIONALIZANTE` / `SITUAÇÃO ESPORTE`) tiver um valor válido de `STATUS_CERTIFICADO` (APROVADO, CONCLUINTE, CONCLUIU, PARTICIPANTE, PARTICIPOU). Alunos sem status válido são listados em erro e o lote é interrompido.
- Corrigida validação de `C.H TOTAL` em `app.py`: a máscara anterior usava `ch_total_num.fillna(0) <= 0`, que convertia células vazias/não-numéricas para `0` e as flagava incorretamente como "valor ≤ 0". Agora separa duas condições:
  - Células não preenchidas → erro "C.H TOTAL não preenchida"
  - Valores numéricos ≤ 0 → erro "C.H TOTAL com valor igual a 0 ou menor"
- Mensagens de erro separadas e mais descritivas para cada caso.
- Nome do arquivo ZIP de saída agora usa o nome da(s) planilha(s) enviada(s) (ex: `turma_a.zip`) em vez do nome fixo `certificados_grael_{tamanho}.zip`. Quando há múltiplas planilhas, concatena até 3 nomes com sufixo `...` se houver mais de 3.
- **Novo:** `_valor()` em `pdf_engine.py` agora aceita matching flexível de nomes de coluna:
  - Tenta match exato primeiro
  - Depois tenta variações removendo `FINAL`, expandindo abreviações (`PROF` → `PROFISSIONALIZANTE`, `ESP` → `ESPORTE`) e contraindo (`PROFISSIONALIZANTE` → `PROF`, `ESPORTE` → `ESP`)
  - Isso permite usar colunas como `SITUAÇÃO PROFISSIONALIZANTE` e `SITUAÇÃO ESPORTE` (sem a palavra `FINAL`) no lugar de `SITUAÇÃO FINAL PROF` e `SITUAÇÃO FINAL ESP`
- Nova função `_tem_status_valido()` em `pdf_engine.py` verifica se pelo menos uma coluna de situação tem status válido.
- Adicionados 13 novos testes em `test_pdf_engine.py` cobrindo matching flexível e validação de status (28 testes passando no total).

---

## [2026-11-30] Correção na validação de C.H TOTAL e nome do ZIP baseado na planilha

- Corrigida validação de `C.H TOTAL` em `app.py`: a máscara anterior usava `ch_total_num.fillna(0) <= 0`, que convertia células vazias/não-numéricas para `0` e as flagava incorretamente como "valor ≤ 0". Agora separa duas condições:
  - Células não preenchidas → erro "C.H TOTAL não preenchida"
  - Valores numéricos ≤ 0 → erro "C.H TOTAL com valor igual a 0 ou menor"
- Mensagens de erro separadas e mais descritivas para cada caso.
- Nome do arquivo ZIP de saída agora usa o nome da(s) planilha(s) enviada(s) (ex: `turma_a.zip`) em vez do nome fixo `certificados_grael_{tamanho}.zip`. Quando há múltiplas planilhas, concatena até 3 nomes com sufixo `...` se houver mais de 3.

---

## [2026-11-30] Uso da coluna C.H TOTAL com validação de valores acima de 0

- Adicionada coluna `C.H TOTAL` à estrutura esperada da planilha (documentada em `README.md`).
- `pdf_engine._carga_horaria_total()` agora lê exclusivamente da coluna `C.H TOTAL` (soma das cargas horárias), deixando de usar `C.H ESP` / `C.H PROF` como fallback.
- `app.py` valida que `C.H TOTAL` esteja preenchida com valores acima de 0 para todos os educandos, exibindo erro caso contrário.
- `README.md` atualizado com a nova coluna e a regra de validação.

---

## [2026-11-27] Quebra de linha automática no texto de conclusão

- Adicionada `_quebrar_linhas_texto()` em `pdf_engine.py`: insere quebras antes de "Programa" e antes de "Nº semestre" no texto de conclusão, gerando o layout de 3 linhas dos certificados modelo — sem necessidade de editar as planilhas.
- Preserva quebras manuais existentes (Alt+Enter) e não altera textos livres sem os padrões.
- Adicionados 5 testes em `test_pdf_engine.py` (15 testes passando no total).

## [2026-11-27] Remoção do botão "Excluir" dos fundos

- Removido o botão "🗑️ Excluir" da listagem de fundos de certificado — a exclusão já é possível pelo "x" do próprio file uploader.
- Removido também o uso de `use_container_width` (parâmetro deprecado no Streamlit 1.57).

## [2026-11-27] Separação de assets e correção do layout dos uploaders

- Corrigido o CSS que oculta as mensagens padrão dos `st.file_uploader` ("200MB per file • PNG, JPG" / "• XLSX"). Os seletores anteriores não correspondiam ao DOM do Streamlit 1.57; agora usa `[data-testid="stFileUploaderDropzoneInstructions"]`.
- Extraído o CSS inline de `app.py` para `assets/style.css`.
- Extraído o rodapé HTML de `app.py` para `assets/footer.html` (placeholder `{ano}`).
- Adicionado helper `_carregar_asset()` em `app.py` para ler arquivos de `assets/`.
- Criado este arquivo `backlog.md` como changelog do projeto.

---

## [2026-06-26] Limite de caracteres para o nome do educando

- Nome do educando limitado a 30 caracteres antes de reduzir a fonte (`LIMITE_CARACTERES_NOME` em `pdf_engine.py`).
- Ajustes na documentação do código.

## [2026-06-24] Atualização do README e ajustes de layout

- README atualizado com funcionalidades, estrutura de pastas e instruções de uso.
- Ajustes visuais no layout da aplicação e do certificado.

## [2026-06-22] Ajustes na infra e layout

- Ajustes de infraestrutura e no layout da aplicação.

## [2026-05-28] Versão inicial

- Primeiro commit do projeto.
- Adicionada pasta `assinaturas/` com imagens de assinatura dos instrutores.
- Adicionada pasta `modelos_certificado/` com fundos de certificado.
- Criação do README e atualização do arquivo PlainText.
- Adicionada pasta `.devcontainer`.
- Merge da branch `main` do repositório remoto.
