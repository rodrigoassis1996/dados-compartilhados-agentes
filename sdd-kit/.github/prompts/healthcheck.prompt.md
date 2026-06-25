---
description: Auditoria SDD — sync pendente, specs órfãs, ADRs em Proposed, segurança, dead code.
agent: agent
model: Claude Sonnet 4
---

# /healthcheck — Auditoria do projeto

Auditoria silenciosa do estado do projeto. Equivalente manual ao hook `Stop` `session-healthcheck.sh` do Claude Code — o Copilot não dispara automaticamente ao final da resposta, então execute este comando ao encerrar uma sessão ou antes de commits importantes.

Reporte apenas o que **requer atenção**. Se está tudo bem, diga "✅ Tudo OK" e nada mais.

## Pré-condições

Leia (silenciosamente, só comente se ausente):

- [.sdd/PROJECT-CONSTITUTION.md](../../.sdd/PROJECT-CONSTITUTION.md)
- [.sdd/memory/PROJECT.md](../../.sdd/memory/PROJECT.md)
- [.sdd/memory/DOMAIN.md](../../.sdd/memory/DOMAIN.md)
- [.sdd/memory/DECISIONS.md](../../.sdd/memory/DECISIONS.md)

---

## Checklist (rode em ordem, agregue um único relatório no final)

### 1. `/sync` pendente

- `.sdd/.pending-sync` existe? → reporte como ⛔ **bloqueio**: identifica que `/review` está bloqueado, e diga a `{story-id}` (conteúdo do arquivo).

### 2. Stories sem spec BDD

Para cada `specs/*/`:
- Tem `story.md` mas **não tem** `spec.bdd.md`? → ⚠️
- Tem `spec.bdd.md` mas **sem `Scenario:`**? → ⚠️ ("sem cenários")

Liste todas as stories afetadas em uma linha agregada.

### 3. ADRs em Proposed

Para cada `docs/adr/ADR-*.md`:
- Contém `Status: Proposed` ou `Status: Proposto`? → ⚠️ liste os ADRs em Proposed.

### 4. Fundação incompleta

Reporte ⚠️ se algum destes faltar:
- `.sdd/PROJECT-CONSTITUTION.md`
- `.sdd/memory/PROJECT.md`
- `.sdd/memory/DOMAIN.md`

Sugira `/init` (projeto novo) ou `/onboard` (projeto existente).

### 5. Discoveries sem decisão

Para cada `.discovery/*/`:
- Não tem `decision.md`? → ⚠️ "sem decision.md"
- `decision.md` ainda tem checkboxes não marcados (`- [ ] **Construir|Validar|Diferir|Descartar`)? → ⚠️ "decisão não tomada"

### 6. Security drift

- `.env` existe mas **não está** no `.gitignore` (linha `^\.env$`)? → ⛔ **A05** risco de commit acidental.
- `.env.local`, `.env.development`, `.env.production`, `.env.staging`, `.env.test` existem mas não estão no `.gitignore`? → ⚠️ **A05** liste arquivos.
- Se `package.json` existe: rode `npm audit --json` e reporte `critical`/`high` se > 0 → ⚠️ **A06** sugira `npm audit fix`.
- Se `requirements.txt` existe: rode `pip-audit --format=json` (se disponível) e reporte total → ⚠️ **A06** sugira `pip-audit --fix`.
- Inspecione o último commit (`git diff --name-only HEAD~1 HEAD`, ignorando binários): se algum arquivo contém padrões de secret (`password|secret|api_key|token|private_key\s*[=:]\s*"..."`, `AKIA[0-9A-Z]{16}`, `sk-[a-zA-Z0-9]{48}`, `ghp_[a-zA-Z0-9]{36}`, `-----BEGIN ... PRIVATE KEY`) → ⛔ **A02** liste arquivos e sugira `git rebase -i HEAD~1` + force-push após remoção.

### 7. Dead code

- **TypeScript/JavaScript**: se `package.json` existe e `knip` está disponível, rode `knip --reporter json` e reporte `files + exports` não utilizados. Fallback: `ts-prune` (se `tsconfig.json` existir) — conte exports não usados.
- **Python**: se há `requirements.txt` ou arquivos `.py`, rode `vulture . --min-confidence 80` e conte linhas de output.

Reporte ⚠️ com o comando para o usuário rodar.

---

## Formato de saída

Se há issues ou warnings:

```
╔══ SDD Health Check ══════════════════════════════════════════╗

  ⛔ <issue crítico 1>
  ⛔ <issue crítico 2>
  ⚠️  <warning 1>
  ⚠️  <warning 2>

╚══════════════════════════════════════════════════════════════╝
```

Se tudo OK: apenas `✅ Tudo OK`.

## Regras

- Seja **conciso**. Uma linha por issue.
- Não duplique informação que já foi comentada nesta sessão.
- ⛔ = bloqueio (precisa resolver agora); ⚠️ = atenção (resolver em breve).
- Não execute comandos destrutivos — apenas reporte e sugira.
