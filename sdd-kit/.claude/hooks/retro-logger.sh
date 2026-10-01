#!/usr/bin/env bash
# retro-logger hook (Stop)
# Versao canonica unica (dona: hooks-sessao-kit; espelho identico em sdd-kit).
#
# Persiste em .sdd/metrics/sessions/YYYY-MM-DD.md, ancorado no diretorio do
# projeto (nunca no cwd): duracao do turno (epoch gravado pelo context-bootstrap
# ou pelo session-tracker), tempo total da sessao (.sdd/.session-id, se houver),
# ultimo comando SDD, modo concise, decisoes novas (ADR, spec BDD, decisao de
# discovery) e arquivos de context/ tocados. Silencioso quando nao ha nada notavel.
# Nunca falha o turno: sai 0.

# Caminho relativo gravava onde o cwd estivesse no Stop (subagente, workspace em
# repos/), criando .sdd/ espurio. CLAUDE_PROJECT_DIR vence; sem ele, raiz do git.
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
SDD_DIR="${PROJECT_DIR}/.sdd"

SESSION_FILE="${SDD_DIR}/.session-id"
TURN_FILE="${SDD_DIR}/.turn-start"
COMMANDS_FILE="${SDD_DIR}/.session-commands"

NOW=$(date +%s)
LOG_DATE=$(date +%Y-%m-%d)
LOG_FILE="${SDD_DIR}/metrics/sessions/${LOG_DATE}.md"
TIMESTAMP=$(date "+%H:%M:%S")

mkdir -p "${SDD_DIR}/metrics/sessions" 2>/dev/null

fmt_dur() {
  local d="$1"
  if [ "$d" -ge 3600 ]; then
    echo "$((d / 3600))h $((d % 3600 / 60))m"
  elif [ "$d" -ge 60 ]; then
    echo "$((d / 60))m $((d % 60))s"
  else
    echo "${d}s"
  fi
}

# --- Sessao (escrita pelo session-tracker do sdd-kit, quando instalado) --------
SESSION_ID=""
SESSION_START_TS=0
if [ -f "$SESSION_FILE" ]; then
  SESSION_ID=$(grep "^SESSION_ID=" "$SESSION_FILE" 2>/dev/null | cut -d= -f2)
  SESSION_START_TS=$(grep "^SESSION_START=" "$SESSION_FILE" 2>/dev/null | cut -d= -f2)
  [[ "$SESSION_START_TS" =~ ^[0-9]+$ ]] || SESSION_START_TS=0
fi

# --- Duracao do turno -----------------------------------------------------------
TURN_DURATION="?"
if [ -f "$TURN_FILE" ]; then
  START_TS=$(cat "$TURN_FILE" 2>/dev/null)
  if [[ "$START_TS" =~ ^[0-9]+$ ]]; then
    DIFF=$((NOW - START_TS))
    [ "$DIFF" -lt 0 ] && DIFF=0
    TURN_DURATION=$(fmt_dur "$DIFF")
  fi
  rm -f "$TURN_FILE"
fi

SESSION_ELAPSED=""
if [ -n "$SESSION_ID" ] && [ "$SESSION_START_TS" -gt 0 ]; then
  ELAPSED=$((NOW - SESSION_START_TS))
  [ "$ELAPSED" -lt 0 ] && ELAPSED=0
  SESSION_ELAPSED="$(fmt_dur "$ELAPSED") total"
fi

LAST_COMMAND=""
[ -f "$COMMANDS_FILE" ] && LAST_COMMAND=$(tail -1 "$COMMANDS_FILE" 2>/dev/null)

CONCISE_MODE=""
[ -f "${SDD_DIR}/.concise-mode" ] && CONCISE_MODE=$(tr -d '[:space:]' < "${SDD_DIR}/.concise-mode" 2>/dev/null)

# --- Decisoes e context/ tocado (git status) -------------------------------------
# `cut -c4-` e nao `awk '{print $2}'`: porcelain v1 e 2 chars de status + espaco +
# caminho, e o awk cortava no primeiro espaco do caminho (a raiz tem espaco).
# core.quotepath=false evita octal em caminho acentuado; o sed tira as aspas que o
# git poe em volta de caminho com espaco.
DECISIONS=""
CHANGES=""
if command -v git >/dev/null 2>&1 && git -C "$PROJECT_DIR" rev-parse --git-dir >/dev/null 2>&1; then
  while IFS= read -r line; do
    file=$(printf '%s' "$line" | cut -c4- | sed -E 's/^"//; s/"$//')
    [ -z "$file" ] && continue
    case "$file" in
      *docs/adr/ADR-[0-9]*)          DECISIONS="${DECISIONS}\n  - ADR: ${file}" ;;
      *specs/*/spec.bdd.md)          DECISIONS="${DECISIONS}\n  - Spec: ${file}" ;;
      *.discovery/*/decision.md)     DECISIONS="${DECISIONS}\n  - Discovery: ${file}" ;;
    esac
    case "$file" in
      context/*) CHANGES="${CHANGES}\n  - ${file}" ;;
    esac
  done < <(git -C "$PROJECT_DIR" -c core.quotepath=false status --short --untracked-files=all -- context/ '*docs/adr/*' '*specs/*' '*.discovery/*' 2>/dev/null || true)
fi

# --- Grava entrada no log --------------------------------------------------------
# IS_NEW_LOG antes do bloco: o redirect `>>` cria o arquivo antes de o bloco rodar.
IS_NEW_LOG=0
[ -f "$LOG_FILE" ] || IS_NEW_LOG=1
{
  if [ "$IS_NEW_LOG" -eq 1 ]; then
    echo "# Log de Sessões — ${LOG_DATE}"
    echo ""
    [ -n "$SESSION_ID" ] && { echo "## Sessão ${SESSION_ID}"; echo ""; }
  fi
  echo "### Turno ${TIMESTAMP}"
  [ -n "$LAST_COMMAND" ] && echo "- **Comando**: \`${LAST_COMMAND}\`"
  echo "- **Duração**: ${TURN_DURATION}${SESSION_ELAPSED:+ | Sessão: ${SESSION_ELAPSED}}"
  [ -n "$CONCISE_MODE" ] && echo "- **Concise**: modo \`${CONCISE_MODE}\` ativo"
  if [ -n "$DECISIONS" ]; then
    echo "- **Decisões**:"
    echo -e "$DECISIONS"
  fi
  if [ -n "$CHANGES" ]; then
    echo "- **Context/ tocado**:"
    echo -e "$CHANGES"
  fi
  echo ""
} >> "$LOG_FILE" 2>/dev/null

# --- Saida visivel: so com comando SDD ou evento notavel -------------------------
if [ -n "$LAST_COMMAND" ]; then
  echo ""
  echo "[SDD] ${LAST_COMMAND} → ${TURN_DURATION}${SESSION_ELAPSED:+ | sessão: ${SESSION_ELAPSED}}${CONCISE_MODE:+ | concise: ${CONCISE_MODE}}"
  echo ""
fi

if [ -n "$DECISIONS" ] || [ -n "$CHANGES" ]; then
  echo "[RETRO] turno ${TURN_DURATION}${CONCISE_MODE:+ | concise: ${CONCISE_MODE}} — log em ${LOG_FILE}"
  [ -n "$DECISIONS" ] && { echo "  Decisões:"; echo -e "$DECISIONS"; }
  [ -n "$CHANGES" ] && { echo "  Context/ tocado:"; echo -e "$CHANGES"; }
  echo ""
fi

exit 0
