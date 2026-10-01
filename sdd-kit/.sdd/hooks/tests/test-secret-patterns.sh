#!/usr/bin/env bash
# Craft.ai — teste dos padrões de detecção de segredo do pre-commit.
#
# Origem (2026-08-10): `local.settings.json` de uma Azure Function passou pelo hook sem nenhum
# padrão casar. O achado era falso alarme (o valor era o placeholder público do Service Bus
# Emulator), mas a investigação expôs uma lacuna real: o hook não tinha NENHUM padrão de
# connection string do Azure — `SharedAccessKey=`, `AccountKey=`, `InstrumentationKey=` e
# `Password=` dentro de valor de connection string passavam todos. E `connection_string` só
# casava em snake_case, enquanto a convenção .NET (`ConnectionStrings__X`) é PascalCase.
#
# Os padrões são LIDOS do próprio pre-commit — não duplicados aqui — para que teste e hook
# nunca divirjam.
#
# Uso:  bash .sdd/hooks/tests/test-secret-patterns.sh
# Saída: exit 0 = todos os casos passaram. exit 1 = pelo menos um caso falhou.

set -u
# Aceita um caminho de hook como argumento: a mesma bateria valida a cópia canônica do kit,
# a cópia versionada em `.sdd/hooks/` de cada repo e a instalada em `.git/hooks/`.
HOOK="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/pre-commit}"
R='\033[0;31m' G='\033[0;32m' Y='\033[1;33m' N='\033[0m'

if [ ! -f "$HOOK" ]; then echo "pre-commit não encontrado em $HOOK"; exit 1; fi
echo "hook sob teste: $HOOK"

# Extrai o array SECRET_PATTERNS do hook: fonte única de verdade.
# `tr -d '\r'` porque as cópias em repo Windows estão em CRLF, e sem isso o `\r` entra no
# último padrão e o `$` do endereço do sed nunca casa com a linha de fechamento `  )`.
eval "$(tr -d '\r' < "$HOOK" | sed -n '/^  SECRET_PATTERNS=(/,/^  )$/p')"
if [ "${#SECRET_PATTERNS[@]}" -eq 0 ]; then echo "não consegui extrair SECRET_PATTERNS do hook"; exit 1; fi

GREP_ARGS=()
for pattern in "${SECRET_PATTERNS[@]}"; do GREP_ARGS+=(-e "$pattern"); done

casa() { printf '%s' "$1" | grep -qiE "${GREP_ARGS[@]}"; }

falhas=0
total=0

# DEVE detectar — valor de credencial real.
deve_pegar() {
  total=$((total + 1))
  if casa "$2"; then
    printf "  ${G}✓${N} pega: %s\n" "$1"
  else
    printf "  ${R}✗ FALSO NEGATIVO${N}: %s\n" "$1"
    falhas=$((falhas + 1))
  fi
}

# NÃO deve detectar — placeholder, emulador, variável de ambiente ou prosa.
# Crítico para arquivo JSON/YAML, que não aceita comentário e portanto não tem como
# carregar um `# noqa: secret` para suprimir falso positivo.
nao_deve_pegar() {
  total=$((total + 1))
  if casa "$2"; then
    printf "  ${R}✗ FALSO POSITIVO${N}: %s\n" "$1"
    falhas=$((falhas + 1))
  else
    printf "  ${G}✓${N} ignora: %s\n" "$1"
  fi
}

echo ""
echo "── Devem ser detectados ────────────────────────────────────────────"

# Fixtures com forma de credencial. Valores base64/GUID sintéticos, gerados só para este teste —
# não são credencial de nenhum recurso, de nenhum ambiente. Ainda assim cada linha carrega
# `noqa: secret`: é um arquivo versionado com strings que casam com os padrões, então sem o marcador
# o próprio hook bloquearia todo commit que tocasse este teste. Cada fixture cabe numa linha só,
# porque a supressão é POR LINHA — quebrar com `\` deixaria o valor numa linha sem marcador.
F_SB='Endpoint=sb://ns.servicebus.windows.net/;SharedAccessKeyName=Root;SharedAccessKey=aB3xK9mQ2pR7wL5nT8vY4hJ6cF1dG0sZ2eN5uI9oP3k=' # noqa: secret
F_ST='DefaultEndpointsProtocol=https;AccountName=st;AccountKey=9xQm2LpV7RtY4wZ8bN3cK6fH1jD5sA0gE2iU7oT4yX9mB6vC3nL8kJ5hG1dF7aS4pR0wQ2eZ9xT6uY3iO==' # noqa: secret
F_AI='InstrumentationKey=3f2a1b9c-7d4e-4a8f-9b2c-6e1d5a0f3c87;IngestionEndpoint=https://brazilsouth.in.applicationinsights.azure.com/' # noqa: secret
F_SQL='"ConnectionStrings__Db": "Server=sql.database.windows.net;Database=X;User Id=app;Password=Tr0ub4dor3xK;"' # noqa: secret
F_CODE='https://fn-proposta.azurewebsites.net/api/sync?code=aB3xK9mQ2pR7wL5nT8vY4hJ6cF1dG0sZ2eN5uI9oP3k' # noqa: secret
F_SIG='https://st.blob.core.windows.net/c/f.json?sv=2023-01-03&sig=aB3xK9mQ2pR7wL5nT8vY4hJ6cF1dG0sZ' # noqa: secret
F_PEM='-----BEGIN RSA PRIVATE KEY-----' # noqa: secret
F_AWS='AKIAIOSFODNN7EXAMPLE' # noqa: secret
F_PWD='password: "hunter2seguro"' # noqa: secret

deve_pegar "Service Bus — SharedAccessKey real"                  "$F_SB"
deve_pegar "Storage — AccountKey real"                           "$F_ST"
deve_pegar "App Insights — InstrumentationKey"                   "$F_AI"
deve_pegar "SQL Server — Password dentro da connection string"   "$F_SQL"
deve_pegar "URL de Function com ?code="                          "$F_CODE"
deve_pegar "URL de Blob com ?sig="                               "$F_SIG"
deve_pegar "chave privada PEM"                                   "$F_PEM"
deve_pegar "AWS access key"                                      "$F_AWS"
deve_pegar "password= com literal entre aspas"                   "$F_PWD"

echo ""
echo "── NÃO devem ser detectados (falso positivo quebra JSON, que não tem noqa) ──"

nao_deve_pegar "Service Bus Emulator (placeholder público da Microsoft)" \
  'Endpoint=sb://localhost;SharedAccessKeyName=RootManageSharedAccessKey;SharedAccessKey=SAS_KEY_VALUE;UseDevelopmentEmulator=true'
nao_deve_pegar "Azurite / storage emulator" 'AzureWebJobsStorage=UseDevelopmentStorage=true'
nao_deve_pegar "SQL local com Trusted_Connection" \
  '"ConnectionStrings__DbPropostaInteligente": "Server=localhost;Database=PropostaInteligente;Trusted_Connection=True;TrustServerCertificate=True;"'
nao_deve_pegar "valor vindo de variável de ambiente" 'Password=${SQL_PASSWORD};'
nao_deve_pegar "valor vindo de referência do Key Vault" \
  'ConnectionStringServiceBus=@Microsoft.KeyVault(SecretUri=https://kv.vault.azure.net/secrets/sb/)'
nao_deve_pegar "chave vazia / placeholder de template" '"Salesforce__PublicKey": ""'
nao_deve_pegar "prosa da regra citando os campos" \
  'Segredo continua fora: PAT, connection string, instrumentation key e URL com ?code=/sig=/key=.'
nao_deve_pegar "nome de app setting sem valor" '"ConnectionStringServiceBus": ""'
# Regressão 2026-08-10: com a classe negativa `[^;"\s\$\{@]` esta linha casava, porque dentro de
# uma expressão de colchete do ERE `\s` é o literal `\`+`s`, não espaço em branco — o padrão
# engolia o resto da frase. Documentação da própria regra não pode bloquear commit.
nao_deve_pegar "prosa de CHANGELOG citando Password= entre crases" \
  'InstrumentationKey= e `Password=` dentro de valor de connection string passavam todos'
nao_deve_pegar "campo de formulário vazio em doc" 'password= (preencher no primeiro acesso)'

echo ""
if [ "$falhas" -eq 0 ]; then
  printf "${G}✅ %d/%d casos passaram.${N}\n\n" "$total" "$total"
  exit 0
else
  printf "${R}❌ %d de %d casos falharam.${N}\n\n" "$falhas" "$total"
  exit 1
fi
