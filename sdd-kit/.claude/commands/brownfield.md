---
description: >
  Onboarding em projeto com código existente: gera blueprint, inventário de domínio e ADR-000, de forma idempotente. Use na primeira sessão em um repo que já tem código, ou quando disserem "onboarding do projeto", "mapear o código existente" ou "brownfield".
---

## /brownfield

Analise um projeto existente e gere ou complete os artefatos do Craft.ai, **respeitando o que já existe** e **focando no papel de quem está rodando**.

> Use este comando na **primeira sessão sua** com um projeto que já tem código. Ele é **idempotente** — rodar várias vezes não sobrescreve trabalho feito por outras pessoas; só preenche lacunas.
> Pré-requisito: `./sdd setup <nome>` e `./sdd scan` já executados.
> Para projetos novos (sem código), use `/init` em vez de `/brownfield`.

### Contexto

Antes de qualquer ação, leia:

1. `.sdd/CONSTITUTION.md` — regras do framework
2. `.sdd/STACK.md` — stack detectada pelo scan (se existir)
3. `.sdd/PLAYBOOK.md` — patterns e anti-patterns
4. `.sdd/memory/` — estado atual do que foi documentado
5. `docs/adr/` e `docs/blueprints/` — artefatos arquiteturais existentes
6. A **estrutura de pastas** do projeto e os **arquivos principais** (entrypoints, routers, models)

---

## Fase 0 — Stocktaking (o que já está pronto?)

Antes de qualquer geração, **inventarie o estado atual** dos artefatos. Apresente um mapa visual:

| Artefato | Status |
|---|---|
| `.sdd/STACK.md` | ✅ existe / ⚠ vazio / ✗ ausente |
| `.sdd/memory/PROJECT.md` | Preenchido ou só template? |
| `.sdd/memory/DOMAIN.md` | Entidades/fluxos/fronteiras preenchidos? |
| `docs/adr/ADR-000-*.md` | ✅ existe / ✗ ausente |
| `docs/blueprints/current-architecture.mermaid` | ✅ existe / ✗ ausente |
| `.discovery/` | Quantos discoveries? |
| `specs/` | Quantas stories? |

**PARE e apresente o mapa**:

```
Estado atual do Craft.ai neste projeto:

✅ Já feito:
  • .sdd/STACK.md            — TypeScript / Next.js / Vitest
  • docs/adr/ADR-000-...     — snapshot capturado
  • .sdd/memory/DOMAIN.md    — N entidades, M fluxos

⚠ Parcial:
  • .sdd/memory/PROJECT.md   — contexto OK, glossário vazio

✗ Faltando:
  • docs/blueprints/current-architecture.mermaid

Discoveries ativos: X  |  Stories abertas: Y
```

**Se tudo já existe e está preenchido**, encerre aqui: "Brownfield já foi feito. Você está pronto para trabalhar — sugiro `/discover` ou `/spec`."

---

## Fase 0.5 — Identifique o papel

Pergunte:

> "Qual é seu papel principal neste projeto?
> 1. **Dev** — vou implementar, revisar PRs, refactor
> 2. **PD (Produto & Design)** — vou refinar histórias, specs, discoveries
> 3. **Design** — vou desenhar fluxos, telas, interações
> 4. **Solo** — faço de tudo"

Use esta matriz:

| Artefato | Dev | PD | Design | Solo |
|---|---|---|---|---|
| Conflitos com frameworks | ✅ | ⚠ | ⚠ | ✅ |
| `STACK.md` | ✅ valida | ⚠ ler | ⚠ ler | ✅ valida |
| `PROJECT.md` | ⚠ ler | ✅ refina | ✅ refina | ✅ refina |
| `blueprint` C4 | ✅ gera | — | — | ✅ gera |
| `ADR-000` | ✅ gera | — | — | ✅ gera |
| `DOMAIN.md` entidades | ✅ gera | ⚠ contexto | ⚠ contexto | ✅ gera |
| `DOMAIN.md` fluxos | ✅ gera | ✅ valida | ✅ valida | ✅ gera |

---

## Fase 1 — Conflitos com frameworks existentes

*(Pula se papel = Design.)*

Procure por:

| O que procurar | Como detectar | Equivalência SDD |
|---|---|---|
| AI rules | `.cursorrules`, `.cursor/rules/`, `copilot-instructions.md`, `CLAUDE.md` | `.cursor/rules/*.mdc`, `.github/instructions/` |
| BDD/Spec | `*.feature`, `features/`, Cucumber, Behave | `specs/{id}/spec.bdd.md` |
| ADRs | `docs/decisions/`, Confluence | `docs/adr/ADR-*.md` |
| Git hooks | `.husky/`, `lint-staged` | `.sdd/hooks/` |
| Commit rules | Commitizen | Conventional Commits |

**Princípio**: Additive first. **PARE**: "Encontrei: [lista]. Como deseja proceder?"

---

## Fase 2 — `PROJECT.md` (contexto + glossário)

Preencha `.sdd/memory/PROJECT.md` com informações inferidas do código:
- Contexto: o que faz, para quem, por quê
- Glossário: termos de domínio (models, entidades, conceitos)
- Links: repositório, docs existentes

**PARE**: "Contexto correto? Posso avançar?"

---

## Fase 3 — Blueprint da arquitetura atual

Crie `docs/blueprints/current-architecture.mermaid` com diagrama C4 nível 2.

**PARE**: "Blueprint correto?"

---

## Fase 4 — ADR-000 estado atual

Crie `docs/adr/ADR-000-estado-atual.md` — snapshot do ponto de partida. Atualize `DECISIONS.md`.

**PARE**: "ADR-000 correto?"

---

## Fase 5 — Inventário de domínio

Crie `.sdd/memory/DOMAIN.md` com entidades, fluxos e fronteiras.

**PARE**: "Inventário correto?"

---

## Fase 6 — Resumo

```
Brownfield onboarding completo.

Artefatos gerados:
  ✓ .sdd/memory/PROJECT.md
  ✓ .sdd/memory/DOMAIN.md
  ✓ .sdd/memory/DECISIONS.md (atualizado)
  ✓ docs/blueprints/current-architecture.mermaid
  ✓ docs/adr/ADR-000-estado-atual.md

Próximo passo: ./sdd new STORY-001 e /spec
```

---

## Regras

- Não invente informação. Se não inferir, pergunte.
- Não crie specs — o brownfield documenta o que existe, não planeja.
- Não proponha refatorações. Apenas documente.
- Mantenha o blueprint simples (C4 nível 2).
- Projetos grandes: foque nos módulos principais.
