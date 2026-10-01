#!/usr/bin/env bash
# Craft.ai - session-tracker hook (UserPromptSubmit)
# Versao canonica unica (espelho identico em sdd-kit e na raiz).
# Registra inicio de sessao e turno em .sdd/ do PROJETO (nunca do cwd).
# Silencioso: nao emite output para o Claude. Falha de parse ou de escrita
# nunca derruba o turno: sai 0.

INPUT=$(cat)

# --- Parse do JSON de entrada: jq -> python3 -> python -> sed -----------------
json_field() {
  # $1 = chave de primeiro nivel (prompt, session_id)
  local key="$1" val=""
  if command -v jq >/dev/null 2>&1; then
    val=$(printf '%s' "$INPUT" | jq -r --arg k "$key" '.[$k] // empty' 2>/dev/null)
  else
    local py=""
    command -v python3 >/dev/null 2>&1 && py=python3
    [ -z "$py" ] && command -v python >/dev/null 2>&1 && py=python
    if [ -n "$py" ]; then
      val=$(printf '%s' "$INPUT" | "$py" -c "import sys,json; print(json.load(sys.stdin).get('$key',''))" 2>/dev/null)
    fi
  fi
  if [ -z "$val" ] && ! command -v jq >/dev/null 2>&1; then
    val=$(printf '%s' "$INPUT" | sed -n "s/.*\"$key\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" | head -1)
  fi
  printf '%s' "$val"
}

# --- Ancora no diretorio do projeto -------------------------------------------
# Caminho relativo gravava .sdd/ espurio na subpasta onde a sessao abriu.
# CLAUDE_PROJECT_DIR vence; sem ele, a raiz do git; sem git, o PWD.
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
PROJECT_DIR="${PROJECT_DIR:-$PWD}"

PROMPT=$(json_field prompt)

SDD_DIR="${PROJECT_DIR}/.sdd"
SESSION_FILE="${SDD_DIR}/.session-id"
TURN_FILE="${SDD_DIR}/.turn-start"
COMMANDS_FILE="${SDD_DIR}/.session-commands"
SESSION_TIMEOUT=1800  # 30 minutos sem atividade = nova sessao
NOW=$(date +%s)

# Se nao der para criar a pasta de metricas, as metricas ficam degradadas,
# mas o fluxo do Claude nao trava.
if ! mkdir -p "${SDD_DIR}/metrics/sessions" 2>/dev/null; then
  echo "[session-tracker] aviso: nao foi possivel criar ${SDD_DIR}/metrics/sessions - metricas desta sessao nao serao persistidas" >&2
  exit 0
fi

# --- Gerencia sessao (timeout-based) -------------------------------------------
SESSION_ID=""
SESSION_START=""
LAST_ACTIVE=0
if [ -f "$SESSION_FILE" ]; then
  SESSION_ID=$(grep "^SESSION_ID=" "$SESSION_FILE" 2>/dev/null | cut -d= -f2)
  SESSION_START=$(grep "^SESSION_START=" "$SESSION_FILE" 2>/dev/null | cut -d= -f2)
  LAST_ACTIVE=$(grep "^LAST_ACTIVE=" "$SESSION_FILE" 2>/dev/null | cut -d= -f2)
  # Arquivo de sessao corrompido/nao numerico: trata como sessao nova.
  [[ "$LAST_ACTIVE" =~ ^[0-9]+$ ]] || LAST_ACTIVE=0
  AGE=$((NOW - LAST_ACTIVE))
  if [ "$AGE" -gt "$SESSION_TIMEOUT" ]; then
    SESSION_ID=""  # sessao expirou: abre nova
  fi
fi

if [ -z "$SESSION_ID" ]; then
  SESSION_ID=$(date +%Y%m%d-%H%M%S)
  SESSION_START="$NOW"
  rm -f "$COMMANDS_FILE" 2>/dev/null

  # Abre cabecalho da nova sessao no log diario
  LOG_DATE=$(date +%Y-%m-%d)
  LOG_FILE="${SDD_DIR}/metrics/sessions/${LOG_DATE}.md"
  {
    if [ ! -f "$LOG_FILE" ]; then
      echo "# Log de Sessões — ${LOG_DATE}"
      echo ""
    fi
    echo "## Sessão ${SESSION_ID}"
    echo ""
  } >> "$LOG_FILE" 2>/dev/null
fi
[[ "$SESSION_START" =~ ^[0-9]+$ ]] || SESSION_START="$NOW"

# Persiste estado da sessao. SESSION_START em epoch evita que o retro-logger
# precise de python so para reconverter o SESSION_ID em timestamp.
printf "SESSION_ID=%s\nSESSION_START=%s\nLAST_ACTIVE=%s\n" "$SESSION_ID" "$SESSION_START" "$NOW" > "$SESSION_FILE" 2>/dev/null

# Registra epoch de inicio do turno
echo "$NOW" > "$TURN_FILE" 2>/dev/null

# --- Detecta e registra comando SDD --------------------------------------------
# Lista alinhada com os comandos reais (tabela "Comandos" do CLAUDE.md).
for cmd in init brownfield discover spec plan implement review prototype concise compress-memory; do
  if printf '%s' "$PROMPT" | grep -qE "^[[:space:]]*/${cmd}([[:space:]]|$)"; then
    echo "/$cmd" >> "$COMMANDS_FILE" 2>/dev/null
    break
  fi
done

exit 0
