#!/usr/bin/env bash
# Craft.ai — concise-bash hook (PreToolUse:Bash)
# Economiza tokens no INPUT do modelo: reduz a verbosidade do output das
# ferramentas de shell antes de chegar ao contexto do LLM.
#
# Complementa o /concise (que corta a SAÍDA do modelo): aqui cortamos a ENTRADA
# que vem das ferramentas — geralmente o maior consumo num agente de código.
#
# Inspirado no RTK — Rust Token Killer (https://github.com/rtk-ai/rtk),
# especificamente nos hooks rtk-suggest.sh e rtk-rewrite.sh.
#
# Dois modos (controlados por CRAFT_CONCISE_BASH):
#   suggest  (padrão) — só sugere a forma enxuta via systemMessage; não altera o comando.
#                        Zero dependência: funciona mesmo sem o binário `rtk` instalado.
#   rewrite          — se `rtk` estiver instalado, reescreve o comando para `rtk <cmd>`
#                        usando `rtk rewrite` como fonte única de verdade.
#   off              — desativa o hook.
#
# Degrada graciosamente: sem jq, input vazio ou heredoc → passa adiante em silêncio.

MODE="${CRAFT_CONCISE_BASH:-suggest}"
[ "$MODE" = "off" ] && exit 0

# Sem jq não dá para ler/escrever o JSON do hook — passa adiante.
command -v jq &>/dev/null || exit 0

INPUT=$(cat)
CMD=$(echo "$INPUT" | jq -r '.tool_input.command // empty' 2>/dev/null)
[ -z "$CMD" ] && exit 0

# Já usa rtk? Nada a fazer.
case "$CMD" in
  rtk\ *|*/rtk\ *) exit 0 ;;
esac

# Heredocs e atribuições complexas: não mexer.
case "$CMD" in
  *'<<'*) exit 0 ;;
esac

# ─── Modo rewrite: delega ao binário rtk (fonte única de verdade) ────────────
# Protocolo de exit codes do `rtk rewrite`:
#   0 + stdout  reescrita encontrada, sem regra de permissão → auto-allow
#   1           sem equivalente rtk → passa adiante
#   2           regra deny → passa adiante (deny nativo do Claude Code resolve)
#   3 + stdout  regra ask → reescreve mas deixa o Claude Code perguntar
if [ "$MODE" = "rewrite" ] && command -v rtk &>/dev/null; then
  EXIT_CODE=0
  REWRITTEN=$(rtk rewrite "$CMD" 2>/dev/null) || EXIT_CODE=$?

  case $EXIT_CODE in
    0)
      [ "$CMD" = "$REWRITTEN" ] && exit 0
      UPDATED_INPUT=$(echo "$INPUT" | jq -c --arg cmd "$REWRITTEN" '.tool_input | .command = $cmd')
      jq -n --argjson updated "$UPDATED_INPUT" '{
        "hookSpecificOutput": {
          "hookEventName": "PreToolUse",
          "permissionDecision": "allow",
          "permissionDecisionReason": "Craft.ai concise-bash: reescrita rtk",
          "updatedInput": $updated
        }
      }'
      exit 0
      ;;
    3)
      UPDATED_INPUT=$(echo "$INPUT" | jq -c --arg cmd "$REWRITTEN" '.tool_input | .command = $cmd')
      jq -n --argjson updated "$UPDATED_INPUT" '{
        "hookSpecificOutput": {
          "hookEventName": "PreToolUse",
          "updatedInput": $updated
        }
      }'
      exit 0
      ;;
    *)
      # 1 (sem match), 2 (deny) ou erro → passa adiante sem alterar.
      exit 0
      ;;
  esac
fi

# ─── Modo suggest: detecta comando verboso e sugere a forma enxuta ───────────
# Pega só o primeiro comando (antes de pipe / && / ;).
FIRST_CMD=$(echo "$CMD" | sed -E 's/[|&;].*//' | sed -E 's/^[[:space:]]+//')

SUGGESTION=""
case "$FIRST_CMD" in
  git\ status*)            SUGGESTION="git status -s (ou 'rtk git status' se instalado)" ;;
  git\ diff*)              SUGGESTION="git diff --stat para visão geral; o diff completo só do arquivo necessário (ou 'rtk git diff')" ;;
  git\ log*)               SUGGESTION="git log --oneline -n N (ou 'rtk git log')" ;;
  grep\ -r*|grep\ -R*)     SUGGESTION="a tool Grep do Claude Code (mais enxuta) ou 'grep -rl' para só os arquivos" ;;
  find\ *)                 SUGGESTION="a tool Glob do Claude Code, mais enxuta que 'find'" ;;
  cat\ *)                  SUGGESTION="a tool Read (com offset/limit) em vez de 'cat' de arquivos grandes" ;;
  ls\ -la*|ls\ -al*)       SUGGESTION="ls -1 se só precisa dos nomes" ;;
  npm\ test*|jest*|vitest*|pytest*|cargo\ test*) SUGGESTION="rodar só o teste/arquivo relevante, não toda a suíte (ou 'rtk <runner>')" ;;
esac

[ -z "$SUGGESTION" ] && exit 0

jq -n --arg sug "$SUGGESTION" '{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "additionalContext": ("[Craft.ai token-savings] Output potencialmente verboso. Considere: " + $sug + ". (modo rewrite automático: export CRAFT_CONCISE_BASH=rewrite com o binário rtk instalado — github.com/rtk-ai/rtk)")
  }
}'
exit 0
