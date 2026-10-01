#!/usr/bin/env bash
# Craft.ai — model-advisor hook (UserPromptSubmit)
# Recomenda o modelo Claude ideal para cada comando SDD.
# Objetivo: economizar tokens usando o modelo certo para cada tipo de tarefa.
#
# Lógica de custo/benefício:
#   Comandos estratégicos (decisão, arquitetura, descoberta) → claude-opus-5-5 + thinking
#     Motivo: uma iteração bem pensada evita 3-4 iterações de retrabalho
#   Comandos de execução (código, TDD) → claude-sonnet-5-5
#     Motivo: geração de código não precisa de raciocínio profundo — velocidade ganha

INPUT=$(cat)
# jq evita subir um interpreter python3 por prompt (~150-300ms cada no Windows/
# Git Bash) -- os 4 hooks de UserPromptSubmit faziam isso em serie a cada
# mensagem do usuario, somando ~1s de latencia fixa por turno.
if command -v jq &>/dev/null; then
  PROMPT=$(echo "$INPUT" | jq -r '.prompt // empty' 2>/dev/null)
else
  PROMPT=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('prompt',''))" 2>/dev/null || echo "")
fi

# Comandos reais hoje (ver CLAUDE.md, tabela "Comandos").
SDD_STRATEGIC='init|brownfield|discover|plan|spec'
SDD_EXEC='implement|review|prototype'

# Nenhum comando SDD detectado: silêncio
if ! echo "$PROMPT" | grep -qE "^[[:space:]]*/(${SDD_STRATEGIC}|${SDD_EXEC})([[:space:]]|\$)"; then
  exit 0
fi

MATCHED=$(echo "$PROMPT" | grep -oE "/(${SDD_STRATEGIC}|${SDD_EXEC})" | head -1)

# ─── Mapa de comandos → modelo ideal ─────────────────────────────────────────

case "$MATCHED" in
  /init|/brownfield|/discover|/plan|/spec)
    cat <<EOF
[SDD MODEL ADVISOR] Comando ${MATCHED} detectado.

  Modelo recomendado: claude-opus-5-5 com extended thinking
  Modelo atual pode ser subótimo para esta tarefa.

  Por quê Opus + thinking aqui:
    ${MATCHED} exige raciocínio estratégico — arquitetura, domínio, decisões de design.
    Com thinking ativado, Opus resolve em 1 iteração o que Sonnet resolve em 3-4.
    Resultado: menos tokens no total, mesmo sendo mais caro por token.

  Para trocar: /model  →  selecione claude-opus-5-5
  Para ativar thinking: settings → extended thinking on

  Informe o usuário desta recomendação antes de prosseguir.
EOF
    ;;

  /implement|/prototype)
    cat <<EOF
[SDD MODEL ADVISOR] Comando ${MATCHED} detectado.

  Modelo recomendado: claude-sonnet-5-5 (padrão atual)
  Sonnet é ideal para geração de código/protótipo — velocidade e qualidade equilibradas.

  Se estiver em Opus: considere trocar para Sonnet para economizar tokens.
  ${MATCHED} é execução, não estratégia — Opus não agrega aqui.

  Para trocar: /model  →  selecione claude-sonnet-5-5
EOF
    ;;

  /review)
    cat <<EOF
[SDD MODEL ADVISOR] Comando /review detectado.

  Modelo recomendado: claude-sonnet-5-5 (padrão atual)
  /review é validação — Sonnet lida bem com análise focada.

  Se estiver em Opus: trocar para Sonnet economiza tokens sem perda de qualidade aqui.
EOF
    ;;
esac

exit 0
