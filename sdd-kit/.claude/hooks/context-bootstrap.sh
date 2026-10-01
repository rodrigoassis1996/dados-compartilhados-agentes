#!/usr/bin/env bash
# context-bootstrap hook (UserPromptSubmit)
# Versao canonica unica (dona: hooks-sessao-kit; espelho identico em sdd-kit).
#
# Faz tres coisas, todas ancoradas no diretorio do projeto (nunca no cwd):
#   1. marca o inicio do turno em .sdd/.turn-start (epoch) para o retro-logger;
#   2. mantem o modo /concise: auto-ativa pelo perfil do usuario e reinjeta o
#      lembrete a cada turno enquanto o flag .sdd/.concise-mode existir;
#   3. injeta contexto condensado:
#        a) perfil/squad/projeto de context/ (context-kit), UMA vez por sessao;
#        b) fundacao e memoria de .sdd/ (sdd-kit), quando o prompt e um comando
#           SDD (/init /brownfield /discover /plan /spec /prototype /implement /review)
#           e o framework esta instalado (.sdd/CONSTITUTION.md existe).
# Sem jq e sem python o hook continua funcionando (fallback em sed), so perde
# prompt com aspas escapadas. Falha de parse nunca derruba o turno: sai 0.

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

PROMPT=$(json_field prompt)
SESSION_ID=$(json_field session_id)

# --- Ancora no diretorio do projeto -------------------------------------------
# Caminho relativo gravava .sdd/ espurio na subpasta onde a sessao abriu e nao
# achava context/ fora da raiz. CLAUDE_PROJECT_DIR vence; sem ele, a raiz do git.
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
SDD_DIR="${PROJECT_DIR}/.sdd"
MEMORY_DIR="${SDD_DIR}/memory"
CONTEXT_DIR="${PROJECT_DIR}/context"

mkdir -p "$SDD_DIR" 2>/dev/null
date +%s > "${SDD_DIR}/.turn-start" 2>/dev/null

# Sem session_id no payload, usa o da sessao do session-tracker (se houver).
if [ -z "$SESSION_ID" ] && [ -f "${SDD_DIR}/.session-id" ]; then
  SESSION_ID=$(grep "^SESSION_ID=" "${SDD_DIR}/.session-id" 2>/dev/null | cut -d= -f2)
fi
SESSION_ID="${SESSION_ID:-unknown}"
SESSION_ID=$(printf '%s' "$SESSION_ID" | tr -cd 'A-Za-z0-9._-')

# --- Perfil do usuario: um unico arquivo em context/_usuarios/ ------------------
PROFILE=""
PROFILE_COUNT=0
for f in "${CONTEXT_DIR}"/_usuarios/*.md; do
  [ -f "$f" ] || continue
  PROFILE_COUNT=$((PROFILE_COUNT + 1))
  PROFILE="$f"
done
[ "$PROFILE_COUNT" -eq 1 ] || PROFILE=""

# --- Modo concise: auto-ativa a partir do perfil, reinjeta enquanto o flag existir
if [ -n "$PROFILE" ] && [ ! -f "${SDD_DIR}/.concise-mode" ]; then
  AUTO_MODE=$(grep -m1 -iE "Modo de comunica" "$PROFILE" 2>/dev/null | grep -oE '`[a-z]+`' | head -1 | tr -d '`')
  [ -n "$AUTO_MODE" ] && printf '%s' "$AUTO_MODE" > "${SDD_DIR}/.concise-mode"
fi

if [ -f "${SDD_DIR}/.concise-mode" ]; then
  CONCISE_LEVEL=$(tr -d '[:space:]' < "${SDD_DIR}/.concise-mode" 2>/dev/null)
  echo "[CONCISE: ${CONCISE_LEVEL:-full}] Comprima a prosa neste nivel. NUNCA comprima codigo, testes, cenarios BDD, HTML de work item, comandos, mensagens de erro/log ou achados de seguranca/OWASP. Preserve o idioma. Desative com /concise off."
  echo ""
fi

# --- (a) Contexto de context/: so uma vez por sessao ----------------------------
inject_session_context() {
  local marker_dir="${SDD_DIR}/.context-injected"
  mkdir -p "$marker_dir" 2>/dev/null
  local marker="${marker_dir}/${SESSION_ID}"
  [ -f "$marker" ] && return 0
  touch "$marker" 2>/dev/null

  local profile_summary="" squad_name="" squad_slug="" papel="" detalhe=""
  if [ -n "$PROFILE" ]; then
    squad_name=$(grep -m1 -E '^squad_principal:' "$PROFILE" 2>/dev/null | sed -E 's/^squad_principal:[[:space:]]*//' | tr -d '"')
    papel=$(grep -m1 -E '^papel:' "$PROFILE" 2>/dev/null | sed -E 's/^papel:[[:space:]]*//' | tr -d '"')
    detalhe=$(grep -m1 -i "vel de detalhe t" "$PROFILE" 2>/dev/null | awk -F'|' '{print $3}' | sed -E 's/^ +| +$//g')
    profile_summary="Papel: ${papel:-?} | Squad: ${squad_name:-?}${detalhe:+ | Detalhe tecnico: ${detalhe}}"
    if [ -n "$squad_name" ]; then
      squad_slug=$(printf '%s' "$squad_name" | tr '[:upper:]' '[:lower:]' | sed -E 's/^squad +//' | tr -cd 'a-z0-9 ' | tr ' ' '-')
    fi
  fi

  local squad_summary=""
  if [ -n "$squad_slug" ] && [ -f "${CONTEXT_DIR}/_squads/${squad_slug}.md" ]; then
    squad_summary=$(grep -m3 -A2 -iE "^##.*OKR" "${CONTEXT_DIR}/_squads/${squad_slug}.md" 2>/dev/null | head -4 | tr '\n' ' ' | sed -E 's/ +/ /g')
  fi

  # Projeto mencionado no prompt (casa pelo nome da pasta em context/projetos/*)
  local project_summary="" proj_dir proj_name ctx_file
  if [ -d "${CONTEXT_DIR}/projetos" ] && [ -n "$PROMPT" ]; then
    for proj_dir in "${CONTEXT_DIR}"/projetos/*/; do
      [ -d "$proj_dir" ] || continue
      proj_name=$(basename "$proj_dir")
      ctx_file="${proj_dir}AGENT-CONTEXT.md"
      [ -f "$ctx_file" ] || continue
      if printf '%s' "$PROMPT" | grep -qiF "$proj_name"; then
        project_summary=$(grep -m4 -A2 -iE "^##" "$ctx_file" 2>/dev/null | head -6 | tr '\n' ' ' | sed -E 's/ +/ /g')
        project_summary="[${proj_name}] ${project_summary:-ver ${ctx_file}}"
        break
      fi
    done
  fi

  [ -z "$profile_summary" ] && [ -z "$project_summary" ] && return 0

  cat <<EOF
[CONTEXT] — carregado automaticamente neste turno
${profile_summary:+Perfil: ${profile_summary}}
${squad_summary:+Squad (${squad_slug}): ${squad_summary}}
${project_summary:+Projeto mencionado: ${project_summary}}

Isto é um resumo condensado — para o detalhe completo, releia o arquivo
correspondente em context/_usuarios/, context/_squads/ ou o AGENT-CONTEXT.md
do projeto antes de tomar decisões que dependam dele.
EOF
}

# --- (b) Fundacao SDD: so em comando SDD e com o framework instalado -------------
inject_sdd_context() {
  [ -f "${SDD_DIR}/CONSTITUTION.md" ] || return 0
  printf '%s' "$PROMPT" | grep -qE '^[[:space:]]*/(init|brownfield|discover|plan|spec|prototype|implement|review)([[:space:]]|$)' || return 0

  local missing=""
  [ ! -f "${SDD_DIR}/PROJECT-CONSTITUTION.md" ] && missing="${missing}\n  ✗ .sdd/PROJECT-CONSTITUTION.md ausente — rode /init ou /brownfield"
  [ ! -f "${SDD_DIR}/STACK.md" ]                && missing="${missing}\n  ✗ .sdd/STACK.md ausente — rode ./sdd scan"
  [ ! -f "${MEMORY_DIR}/PROJECT.md" ]           && missing="${missing}\n  ✗ .sdd/memory/PROJECT.md ausente — rode /init ou /brownfield"
  [ ! -f "${MEMORY_DIR}/DOMAIN.md" ]            && missing="${missing}\n  ✗ .sdd/memory/DOMAIN.md ausente — rode /init ou /brownfield"

  if [ -n "$missing" ]; then
    echo "[SDD BOOTSTRAP] Projeto sem fundação completa:"
    echo -e "$missing"
    echo ""
    echo "Informe o usuário antes de continuar."
    return 0
  fi

  local pname pctx entities principles stack
  pname=$(grep -m1 "^# " "${MEMORY_DIR}/PROJECT.md" 2>/dev/null | sed 's/^# //')
  pctx=$(grep -A5 "^## Contexto" "${MEMORY_DIR}/PROJECT.md" 2>/dev/null | grep -v "^##" | head -4 | tr '\n' ' ' | sed 's/[[:space:]]\+/ /g')
  entities=$(grep -A20 "^## Entidades" "${MEMORY_DIR}/DOMAIN.md" 2>/dev/null | grep "^###\|^- \*\*" | head -8 | sed 's/^### //' | sed 's/^- \*\*//' | sed 's/\*\*.*//' | tr '\n' ',' | sed 's/,$//')
  principles=$(grep -A3 "^### Lei do Dom\|^## Lei do Dom" "${SDD_DIR}/PROJECT-CONSTITUTION.md" 2>/dev/null | grep "^-" | head -3 | sed 's/^- //' | tr '\n' ' ')
  stack=$(grep -m1 "^|" "${SDD_DIR}/STACK.md" 2>/dev/null | tr -d '|' | tr -s ' ' | sed 's/^ //')

  cat <<EOF
[SDD CONTEXT LOADED] — leia antes de responder

Projeto: ${pname:-desconhecido}
Contexto: ${pctx:-ver .sdd/memory/PROJECT.md}
Entidades: ${entities:-ver .sdd/memory/DOMAIN.md}
Princípios: ${principles:-ver .sdd/PROJECT-CONSTITUTION.md}
Stack: ${stack:-ver .sdd/STACK.md}

Arquivos completos disponíveis em:
  .sdd/memory/PROJECT.md · .sdd/memory/DOMAIN.md · .sdd/PROJECT-CONSTITUTION.md
  .sdd/STACK.md · .sdd/PLAYBOOK.md · .sdd/memory/DECISIONS.md
EOF
}

inject_session_context
inject_sdd_context

exit 0
