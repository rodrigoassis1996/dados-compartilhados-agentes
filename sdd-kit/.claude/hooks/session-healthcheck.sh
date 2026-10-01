#!/usr/bin/env bash
# Craft.ai — session-healthcheck hook (Stop)
# Roda após cada resposta do Claude. Verifica a saúde do projeto
# e exibe alertas apenas quando há algo que precisa de atenção.
# Silencioso quando tudo está bem.

# Versao canonica unica (espelho identico em sdd-kit e na raiz).
# Hook de Stop: nao le stdin. Ancorado no diretorio do projeto (nunca no cwd):
# CLAUDE_PROJECT_DIR vence; sem ele, a raiz do git; sem git, o PWD. Todos os
# caminhos relativos abaixo valem a partir dessa raiz. Sai sempre 0.
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
cd "$PROJECT_DIR" 2>/dev/null || exit 0

ISSUES=""
WARNINGS=""

# ─── 1. Marcador legado .pending-sync (nao bloqueia nada) ────────────────────
if [ -f ".sdd/.pending-sync" ]; then
  STORY_ID=$(cat ".sdd/.pending-sync" 2>/dev/null)
  WARNINGS="${WARNINGS}\n  ⚠️  Marcador legado .sdd/.pending-sync (${STORY_ID:-story desconhecida}) — não bloqueia o /review. Se a spec já está alinhada ao código, apague: rm .sdd/.pending-sync (ou rode /implement: o sensor sync o remove)."
fi

# ─── 2. Stories sem spec BDD ─────────────────────────────────────────────────
if [ -d "specs" ]; then
  STORIES_WITHOUT_SPEC=""
  for story_dir in specs/*/; do
    [ -d "$story_dir" ] || continue
    story_id=$(basename "$story_dir")
    story_file="${story_dir}story.md"
    spec_file="${story_dir}spec.bdd.md"

    # Tem story.md mas não tem spec ou spec sem cenários
    if [ -f "$story_file" ]; then
      if [ ! -f "$spec_file" ]; then
        STORIES_WITHOUT_SPEC="${STORIES_WITHOUT_SPEC} ${story_id}"
      elif ! grep -qE "Scenario:|Cenário:|Cenario:" "$spec_file" 2>/dev/null; then
        STORIES_WITHOUT_SPEC="${STORIES_WITHOUT_SPEC} ${story_id}(sem cenários)"
      fi
    fi
  done

  if [ -n "$STORIES_WITHOUT_SPEC" ]; then
    WARNINGS="${WARNINGS}\n  ⚠️  Stories sem spec BDD:${STORIES_WITHOUT_SPEC}"
  fi
fi

# ─── 3. ADRs com status Proposed ─────────────────────────────────────────────
if [ -d "docs/adr" ]; then
  PROPOSED_ADRS=""
  for adr_file in docs/adr/ADR-*.md; do
    [ -f "$adr_file" ] || continue
    if grep -qi "Status.*Proposed\|Status.*Proposto" "$adr_file" 2>/dev/null; then
      adr_name=$(basename "$adr_file" .md)
      PROPOSED_ADRS="${PROPOSED_ADRS} ${adr_name}"
    fi
  done

  if [ -n "$PROPOSED_ADRS" ]; then
    WARNINGS="${WARNINGS}\n  ⚠️  ADRs em Proposed (requerem decisão):${PROPOSED_ADRS}"
  fi
fi

# ─── 4. Fundação incompleta ───────────────────────────────────────────────────
SDD_DIR=".sdd"
FOUNDATION_ISSUES=""
[ ! -f "${SDD_DIR}/PROJECT-CONSTITUTION.md" ] && FOUNDATION_ISSUES="${FOUNDATION_ISSUES} PROJECT-CONSTITUTION.md"
[ ! -f "${SDD_DIR}/memory/PROJECT.md" ]       && FOUNDATION_ISSUES="${FOUNDATION_ISSUES} memory/PROJECT.md"
[ ! -f "${SDD_DIR}/memory/DOMAIN.md" ]        && FOUNDATION_ISSUES="${FOUNDATION_ISSUES} memory/DOMAIN.md"

if [ -n "$FOUNDATION_ISSUES" ]; then
  WARNINGS="${WARNINGS}\n  ⚠️  Fundação incompleta — faltam:${FOUNDATION_ISSUES}"
  WARNINGS="${WARNINGS}\n     Execute /init (projeto novo) ou /brownfield (projeto existente)"
fi

# ─── 5. Discoveries sem decisão ──────────────────────────────────────────────
if [ -d ".discovery" ]; then
  UNDECIDED=""
  for disc_dir in .discovery/*/; do
    # Guard necessário: se .discovery/ só tem .gitkeep (sem subpastas), o glob
    # não expande e o loop roda uma vez com o literal ".discovery/*/" —
    # gerando um warning falso todo turno.
    [ -d "$disc_dir" ] || continue
    disc_id=$(basename "$disc_dir")
    decision_file="${disc_dir}decision.md"
    if [ ! -f "$decision_file" ]; then
      UNDECIDED="${UNDECIDED} ${disc_id}(sem decision.md)"
    elif grep -qE '^\- \[ \] \*\*(Construir|Validar|Diferir|Descartar)' "$decision_file" 2>/dev/null; then
      UNDECIDED="${UNDECIDED} ${disc_id}(decisão não tomada)"
    fi
  done
  if [ -n "$UNDECIDED" ]; then
    WARNINGS="${WARNINGS}\n  ⚠️  Discoveries sem decisão:${UNDECIDED}"
    WARNINGS="${WARNINGS}\n     Use /discover para concluir e registrar a decisão em decision.md"
  fi
fi

# ─── 6. Security drift ───────────────────────────────────────────────────────

# 5a. .env sem .gitignore (A05)
if [ -f ".env" ]; then
  if [ ! -f ".gitignore" ] || ! grep -qE '^\.env$' ".gitignore" 2>/dev/null; then
    ISSUES="${ISSUES}\n  ⛔ SECURITY A05: .env existe mas não está no .gitignore — risco de commit acidental"
  fi
fi

# 5b. Arquivos .env.* de ambiente sem proteção (exceto .example/.sample)
for env_file in .env.local .env.development .env.production .env.staging .env.test; do
  if [ -f "$env_file" ]; then
    if [ ! -f ".gitignore" ] || ! grep -qF "$env_file" ".gitignore" 2>/dev/null; then
      WARNINGS="${WARNINGS}\n  ⚠️  SECURITY A05: ${env_file} não está no .gitignore"
    fi
  fi
done

# 5c/5d. Dependências vulneráveis — npm audit / pip-audit (A06)
# Custam segundos (rede + análise) e este hook roda em TODO turno (Stop) — sem
# cache, isso soma latência real por resposta. TTL de 1h, invalidado por hash
# do lockfile: só reaudita quando o lockfile muda ou o cache expira.
AUDIT_CACHE=".sdd/.audit-cache"
AUDIT_TTL=3600
NOW_TS=$(date +%s)
CACHE_AGE=9999999
if [ -f "$AUDIT_CACHE" ]; then
  CACHE_TS=$(head -1 "$AUDIT_CACHE" 2>/dev/null | cut -d= -f2)
  [[ "$CACHE_TS" =~ ^[0-9]+$ ]] && CACHE_AGE=$((NOW_TS - CACHE_TS))
fi
LOCK_HASH="none"
LOCK_HASHES=""
for lf in package-lock.json yarn.lock Pipfile.lock; do
  [ -f "$lf" ] && LOCK_HASHES="${LOCK_HASHES}$(git hash-object "$lf" 2>/dev/null)"
done
[ -n "$LOCK_HASHES" ] && LOCK_HASH="$LOCK_HASHES"
CACHED_HASH=""
[ -f "$AUDIT_CACHE" ] && CACHED_HASH=$(sed -n '2p' "$AUDIT_CACHE" 2>/dev/null | cut -d= -f2)

if [ "$CACHE_AGE" -gt "$AUDIT_TTL" ] || [ "$LOCK_HASH" != "$CACHED_HASH" ]; then
  AUDIT_RESULT=""
  PIP_AUDIT=""

  if [ -f "package.json" ] && command -v npm &>/dev/null; then
    AUDIT_RESULT=$(npm audit --json 2>/dev/null | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    v = d.get('metadata', {}).get('vulnerabilities', {})
    c, h = v.get('critical', 0), v.get('high', 0)
    if c > 0 or h > 0:
        print(f'critical={c} high={h}')
except Exception:
    pass
" 2>/dev/null || true)
  fi

  if [ -f "requirements.txt" ] && command -v pip-audit &>/dev/null; then
    PIP_AUDIT=$(pip-audit --format=json 2>/dev/null | python3 -c "
import sys, json
try:
    vulns = json.load(sys.stdin)
    count = len(vulns)
    if count > 0:
        print(f'{count} vulnerabilidade(s)')
except Exception:
    pass
" 2>/dev/null || true)
  fi

  {
    echo "TS=${NOW_TS}"
    echo "LOCKHASH=${LOCK_HASH}"
    echo "NPM=${AUDIT_RESULT}"
    echo "PIP=${PIP_AUDIT}"
  } > "$AUDIT_CACHE" 2>/dev/null
else
  AUDIT_RESULT=$(sed -n '3p' "$AUDIT_CACHE" 2>/dev/null | cut -d= -f2-)
  PIP_AUDIT=$(sed -n '4p' "$AUDIT_CACHE" 2>/dev/null | cut -d= -f2-)
fi

if [ -n "$AUDIT_RESULT" ]; then
  WARNINGS="${WARNINGS}\n  ⚠️  SECURITY A06: dependências vulneráveis (${AUDIT_RESULT}) — rode: npm audit fix"
fi
if [ -n "$PIP_AUDIT" ]; then
  WARNINGS="${WARNINGS}\n  ⚠️  SECURITY A06: pip-audit detectou ${PIP_AUDIT} — rode: pip-audit --fix"
fi

# 5e. Secret no último commit (A02) — verificação pós-resposta
# Olha só as LINHAS ADICIONADAS (git diff -U0, filtrando '+'), não o arquivo
# inteiro — evita falso positivo em código pré-existente (ex.: uma constante
# chamada PASSWORD/REFRESH_TOKEN que não é um secret real, só o nome do campo).
if command -v git &>/dev/null && git rev-parse --git-dir &>/dev/null 2>&1; then
  ADDED_LAST=$(git diff -U0 HEAD~1 HEAD -- . ':(exclude)*.png' ':(exclude)*.jpg' ':(exclude)*.jpeg' ':(exclude)*.gif' ':(exclude)*.svg' ':(exclude)*.ico' ':(exclude)*.lock' ':(exclude)*.sum' ':(exclude)*.woff' ':(exclude)*.ttf' 2>/dev/null | grep '^+' | grep -v '^+++')
  if echo "$ADDED_LAST" | grep -iqE \
    '(password|passwd|secret|api_key|apikey|token|private_key)\s*[=:]\s*["\x27][^"\x27\$\{]{8,}|AKIA[0-9A-Z]{16}|sk-[a-zA-Z0-9]{48}|ghp_[a-zA-Z0-9]{36}|-----BEGIN.*PRIVATE KEY' 2>/dev/null; then
    ISSUES="${ISSUES}\n  ⛔ SECURITY A02: possível secret adicionado no último commit"
    ISSUES="${ISSUES}\n     Remova com: git rebase -i HEAD~1  →  edite o commit  →  force-push"
  fi
fi

# ─── 7. Dead code — imports e símbolos não utilizados ────────────────────────

# TypeScript/JavaScript — knip (preferido) ou fallback para ts-prune
if [ -f "package.json" ]; then
  if command -v knip &>/dev/null; then
    KNIP_OUT=$(knip --reporter json 2>/dev/null | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    files = d.get('files', [])
    exports = d.get('exports', [])
    total = len(files) + len(exports)
    if total > 0:
        print(f'{total} símbolo(s)/arquivo(s) não utilizados')
except Exception:
    pass
" 2>/dev/null || true)
    if [ -n "$KNIP_OUT" ]; then
      WARNINGS="${WARNINGS}\n  ⚠️  DEAD CODE: ${KNIP_OUT} — rode: knip"
    fi
  elif command -v ts-prune &>/dev/null && [ -f "tsconfig.json" ]; then
    TS_PRUNE_OUT=$(ts-prune 2>/dev/null | grep -v "(used in module)" | wc -l | tr -d ' ')
    if [ "${TS_PRUNE_OUT:-0}" -gt 0 ]; then
      WARNINGS="${WARNINGS}\n  ⚠️  DEAD CODE: ${TS_PRUNE_OUT} export(s) não utilizados — rode: ts-prune"
    fi
  fi
fi

# Python — vulture
if [ -f "requirements.txt" ] || find . -maxdepth 2 -name "*.py" -not -path "./.git/*" -print -quit 2>/dev/null | grep -q .; then
  if command -v vulture &>/dev/null; then
    VULTURE_OUT=$(vulture . --min-confidence 80 2>/dev/null | grep -v "^$" | wc -l | tr -d ' ')
    if [ "${VULTURE_OUT:-0}" -gt 0 ]; then
      WARNINGS="${WARNINGS}\n  ⚠️  DEAD CODE: ${VULTURE_OUT} item(ns) não utilizados (Python) — rode: vulture . --min-confidence 80"
    fi
  fi
fi

# ─── Saída — silencioso se tudo bem ──────────────────────────────────────────
if [ -z "$ISSUES" ] && [ -z "$WARNINGS" ]; then
  exit 0
fi

echo ""
echo "╔══ SDD Health Check ══════════════════════════════════════════╗"

if [ -n "$ISSUES" ]; then
  echo -e "$ISSUES"
fi

if [ -n "$WARNINGS" ]; then
  echo -e "$WARNINGS"
fi

echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

exit 0
