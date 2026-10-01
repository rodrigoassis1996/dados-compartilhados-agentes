#!/usr/bin/env bash
# Craft.ai — teste da granularidade da supressão `noqa: secret` no pre-commit.
#
# Complementa test-secret-patterns.sh: aquele valida QUAIS padrões casam, este valida o LAÇO que
# decide bloquear ou não. São falhas diferentes — um padrão perfeito num laço que suprime o arquivo
# inteiro deixa passar segredo do mesmo jeito.
#
# Origem (2026-08-10): a cópia canônica suprimia o ARQUIVO INTEIRO quando encontrava um
# `noqa: secret` em qualquer linha. Bastava um falso positivo legítimo no topo — ou uma linha de
# documentação citando a convenção — para cegar o scan em todo o resto do arquivo. A cópia do
# mrv_comercial_inteligente já fazia por linha; as duas linhagens foram unificadas por aqui.
#
# Roda o hook DE VERDADE contra um repositório git descartável, em vez de reimplementar o laço —
# reimplementar testaria a cópia, não o hook.
#
# Uso:  bash .sdd/hooks/tests/test-noqa-granularidade.sh [caminho/do/pre-commit]
# Saída: exit 0 = todos os casos passaram. exit 1 = pelo menos um falhou.

set -u
HOOK="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/pre-commit}"
R='\033[0;31m' G='\033[0;32m' N='\033[0m'

if [ ! -f "$HOOK" ]; then echo "pre-commit não encontrado em $HOOK"; exit 1; fi
HOOK="$(cd "$(dirname "$HOOK")" && pwd)/$(basename "$HOOK")"
echo "hook sob teste: $HOOK"

# Chave base64 sintética, gerada só para este teste — não é credencial de recurso nenhum.
SEGREDO='AccountKey=9xQm2LpV7RtY4wZ8bN3cK6fH1jD5sA0gE2iU7oT4yX9mB6vC3nL8kJ5hG1dF7aS4pR0wQ2eZ9xT6uY3iO==' # noqa: secret

falhas=0; total=0

# Monta um repo temporário, escreve $2 no arquivo, stageia e roda o hook.
# $1 = descrição, $2 = conteúdo, $3 = 'bloqueia' ou 'passa'
caso() {
  total=$((total + 1))
  local desc="$1" conteudo="$2" esperado="$3"
  local tmp; tmp="$(mktemp -d)"
  (
    cd "$tmp" || exit 1
    # autocrlf desligado: o repo descartável não precisa de conversão, e ligado ele imprime
    # um warning por arquivo que polui a saída do teste.
    git init -q .
    git config core.autocrlf false
    git config user.email t@t; git config user.name t; git config commit.gpgsign false
    git checkout -q -b chore/teste-noqa   # nome válido: senão o hook barra antes do scan
    printf '%s\n' "$conteudo" > alvo.txt
    git add alvo.txt
    bash "$HOOK" >/dev/null 2>&1
  )
  local rc=$?
  rm -rf "$tmp"

  local obtido; [ "$rc" -ne 0 ] && obtido='bloqueia' || obtido='passa'
  if [ "$obtido" = "$esperado" ]; then
    printf "  ${G}✓${N} %s (%s)\n" "$desc" "$obtido"
  else
    printf "  ${R}✗${N} %s — esperado '%s', obtido '%s'\n" "$desc" "$esperado" "$obtido"
    falhas=$((falhas + 1))
  fi
}

echo ""
caso "segredo sozinho" \
     "$SEGREDO" \
     bloqueia

caso "segredo na MESMA linha do noqa" \
     "$SEGREDO # noqa: secret" \
     passa

# O caso que motivou a unificação: com supressão por arquivo, o noqa da linha 1 cegava a linha 2.
caso "noqa numa linha, segredo em OUTRA" \
     "$(printf 'chave-de-exemplo=abc # noqa: secret\n%s' "$SEGREDO")" \
     bloqueia

caso "noqa exige marcador de comentário, não basta a palavra solta" \
     "$(printf 'texto citando noqa: secret sem comentario\n%s' "$SEGREDO")" \
     bloqueia

caso "arquivo limpo" \
     'nada de interessante aqui' \
     passa

# ── Supressão por construção: constante que guarda o NOME do secret ──────────────────────
# O idioma correto (segredo no Key Vault, código só com o ponteiro) não pode bloquear commit.
caso "constante com NOME de secret do Key Vault" \
     'public const string DbPropostaInteligentePassword = "DATABASE-SECURITYCODE";' \
     passa

caso "constante com NOME de secret, sufixo Secret" \
     'public const string KeyVaultClientSecret = "APR-PROPOSTA-INTELIGENTE-SECURITYCODE";' \
     passa

# O contrapeso: a supressão acima é case-SENSITIVE de propósito. Se fosse `-i`, estes três
# passariam também — e aí ela teria virado um buraco em vez de uma calibragem.
# Cada um numa linha só, com marcador: são literais que casam com os padrões, e sem isso o
# hook bloqueia o commit deste próprio teste. Valores inventados, não são senha de nada.
F_MIN='public const string DbPassword = "database-securitycode";' # noqa: secret
F_PT='public const string Senha = "trocar1agora";' # noqa: secret
F_LIT='password = "hunter2seguro"' # noqa: secret

caso "valor minúsculo NÃO é confundido com nome de secret" "$F_MIN"  bloqueia
caso "senha em português (lista era só em inglês)"          "$F_PT"   bloqueia
caso "senha real com minúscula e dígito"                    "$F_LIT"  bloqueia

echo ""
if [ "$falhas" -eq 0 ]; then
  printf "${G}✅ %d/%d casos passaram.${N}\n\n" "$total" "$total"; exit 0
else
  printf "${R}❌ %d de %d casos falharam.${N}\n\n" "$falhas" "$total"; exit 1
fi
