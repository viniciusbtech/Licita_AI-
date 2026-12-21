#!/usr/bin/env bash
# Cria uma issue no GitHub para cada task Txxx de TASKS.md.
#
# Uso:
#   ./infra/scripts/criar-issues.sh --dry-run
#   ./infra/scripts/criar-issues.sh --repo USUARIO/licita-ai
#
# Pré-requisitos: repositório criado e `gh auth login` feito.
# Roteiro do quadro (rodar uma vez, depois do repositório existir):
#   gh project create --owner USUARIO --title "Licita_AI"
#   (no GitHub, o campo Status deve ter: Backlog, To Do, In Progress, Review, Done)
#   gh project item-add NUMERO --owner USUARIO --url URL_DA_ISSUE
set -euo pipefail

REPO=""
DRY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --repo) REPO="$2"; shift ;;
    *) echo "Argumento desconhecido: $1" >&2; exit 1 ;;
  esac
  shift
done

if [[ $DRY -eq 0 && -z "$REPO" ]]; then
  echo "Informe --repo USUARIO/NOME ou use --dry-run" >&2
  exit 1
fi

TASKS_FILE="$(dirname "$0")/../../TASKS.md"

milestone_for() {
  local n=$((10#$1))
  if   (( n <= 18  )); then echo "M1 — Planejamento e ambiente"
  elif (( n <= 41  )); then echo "M2 — Banco e ingestão"
  elif (( n <= 60  )); then echo "M3 — API e autorização"
  elif (( n <= 78  )); then echo "M4 — Dashboard"
  elif (( n <= 95  )); then echo "M5 — Text-to-SQL"
  elif (( n <= 115 )); then echo "M6 — RAG e chat"
  elif (( n <= 143 )); then echo "M7 — Qualidade e infra"
  else                      echo "M8 — Deploy e portfólio"
  fi
}

grep -E '^- \[[ x]\] \*\*T[0-9]{3}\*\* — ' "$TASKS_FILE" | while IFS= read -r line; do
  id=$(sed -E 's/^- \[[ x]\] \*\*(T[0-9]{3})\*\* — .*/\1/' <<<"$line")
  desc=$(sed -E 's/^- \[[ x]\] \*\*T[0-9]{3}\*\* — //' <<<"$line")
  ms=$(milestone_for "${id#T}")
  title="$id — $desc"
  if [[ $DRY -eq 1 ]]; then
    echo "[dry-run] ($ms) $title"
  else
    # Os milestones precisam existir antes: gh api repos/$REPO/milestones -f title="..."
    gh issue create --repo "$REPO" --title "$title" \
      --body "Task **$id** de TASKS.md.\n\nCritério: ver a seção correspondente em TASKS.md." \
      --milestone "$ms"
  fi
done
