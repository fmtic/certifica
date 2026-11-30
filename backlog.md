# Backlog / Histórico de Mudanças — Certifica

Registro cronológico das mudanças do projeto.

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
