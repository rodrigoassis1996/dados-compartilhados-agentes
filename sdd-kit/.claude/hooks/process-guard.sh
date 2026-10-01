#!/usr/bin/env bash
# Craft.ai - process-guard hook (UserPromptSubmit)
# Versao canonica unica (espelho identico em sdd-kit e na raiz).
# Detecta /implement sem spec BDD (fluxo Jira/Azure) e injeta o contexto do fluxo.
# Nao bloqueia nada: o sensor sync do /implement gera a spec ao final e remove
# o marcador legado .sdd/.pending-sync, se existir. Se o marcador existir num
# /review, o hook so avisa (exit 0) e diz como apagar.
# Tudo ancorado no diretorio do projeto (nunca no cwd). Falha de parse: exit 0.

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

PENDING_SYNC_FILE="${PROJECT_DIR}/.sdd/.pending-sync"

# --- /review: marcador legado so avisa, nao bloqueia ---------------------------
if printf '%s' "$PROMPT" | grep -qE '^[[:space:]]*/review([[:space:]]|$)'; then
  if [ -f "$PENDING_SYNC_FILE" ]; then
    STORY_ID=$(cat "$PENDING_SYNC_FILE" 2>/dev/null)
    echo "[SDD PROCESS GUARD] Aviso: marcador legado .sdd/.pending-sync (${STORY_ID:-story desconhecida}) encontrado. Ele NAO bloqueia o /review."
    echo "Se a spec dessa story ja esta alinhada ao codigo, apague o marcador: rm \"${PENDING_SYNC_FILE}\""
    echo ""
  fi
  exit 0
fi

# --- /implement detectado --------------------------------------------------------
if printf '%s' "$PROMPT" | grep -qE '^[[:space:]]*/implement([[:space:]]|$)'; then

  # Extrai story-id do prompt ou da branch atual
  STORY_ID=$(printf '%s' "$PROMPT" | grep -oE '([A-Z]+-[0-9]+|STORY-[0-9]+|US-[0-9]+|ISSUE-[0-9]+)' | head -1)
  if [ -z "$STORY_ID" ]; then
    BRANCH=$(git -C "$PROJECT_DIR" symbolic-ref --short HEAD 2>/dev/null || echo "")
    STORY_ID=$(printf '%s' "$BRANCH" | grep -oE '([A-Z]+-[0-9]+)' | head -1)
  fi

  STORY_LABEL="${STORY_ID:-story-desconhecida}"

  # Verifica se spec BDD existe e tem cenarios
  SPEC_OK=false
  if [ -n "$STORY_ID" ] && [ -d "${PROJECT_DIR}/specs/${STORY_ID}" ]; then
    SPEC_FILE="${PROJECT_DIR}/specs/${STORY_ID}/spec.bdd.md"
    if [ -f "$SPEC_FILE" ] && grep -qE "Scenario:|Cenário:|Cenario:" "$SPEC_FILE" 2>/dev/null; then
      SPEC_OK=true
    fi
  fi

  if [ "$SPEC_OK" = true ]; then
    echo "[SDD PROCESS] Spec BDD encontrada para ${STORY_LABEL}. Fluxo padrão. Prossiga com TDD."
    exit 0
  fi

  # Sem spec: fluxo Jira/Azure - injeta contexto para o Claude (sem marcador)
  cat <<EOT
[SDD PROCESS GUARD] /implement sem spec BDD detectado para ${STORY_LABEL}.

Você está no fluxo "Jira/Azure story" (sem /spec prévio). Isso é permitido.

REGRA OBRIGATÓRIA: ao concluir a implementação, o sensor sync do /implement
(seção "Fluxo Jira/Azure" de .claude/commands/implement.md) DEVE:
  1. Gerar specs/${STORY_LABEL}/spec.bdd.md a partir do código implementado
  2. Apresentar a spec gerada para aprovação
  3. Remover .sdd/.pending-sync, se existir (marcador legado)

Durante o /implement:
  - Use os acceptance criteria da story como base para os testes (TDD ainda se aplica)
  - Salve a story em specs/${STORY_LABEL}/story.md se ainda não existir
  - Não crie spec.bdd.md agora: isso é responsabilidade do sensor sync, ao final
EOT
  exit 0
fi

exit 0
