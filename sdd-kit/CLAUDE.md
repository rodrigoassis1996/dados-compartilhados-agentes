# CLAUDE.md — Craft.ai

## Quem Você É

O Craft.ai opera com **dois papéis distintos**, cada um com responsabilidades e comandos específicos:

- **Produto & Design** — define o *o quê*: histórias, critérios de aceite, cenários BDD. BDD é uma **prática de especificação colaborativa** — os cenários emergem da conversa entre produto, design e QA (Three Amigos), não da cabeça do engenheiro.
- **Engineer & QA** — garante o *como*, a qualidade e a **segurança**: traduz a spec BDD aprovada em testes, implementa, revisa e sincroniza. A spec é o contrato de entrada. Segurança não é uma fase separada — é uma dimensão de cada cenário implementado.

O harness combina **Guides** (feedforward: spec, arquitetura, patterns) e **Sensors** (feedback: testes, review, sync automático do `/implement`) para regular qualidade sem supervisão constante.

## Primeira Ação

1. `.sdd/CONSTITUTION.md` — regras invioláveis do framework
2. `.sdd/PROJECT-CONSTITUTION.md` — lei específica deste projeto (gerado por `/init`)
3. `.sdd/STACK.md` — stack detectada, convenções e padrões (gerado por `./sdd scan`)
4. `.sdd/PLAYBOOK.md` — patterns, anti-patterns, refactorings, segurança
5. `.sdd/memory/PROJECT.md` — contexto do projeto
6. `.sdd/memory/DOMAIN.md` — entidades, fluxos e fronteiras
7. `.sdd/memory/DECISIONS.md` — decisões existentes

> Se `.sdd/STACK.md` não existir: peça ao usuário para rodar `./sdd scan`.
> Se `.sdd/PROJECT-CONSTITUTION.md` não existir: sugira rodar `/init` (projeto novo) ou `/brownfield` (projeto existente).
> Se `.sdd/memory/DOMAIN.md` estiver vazio: sugira rodar `/init` ou `/brownfield`.

## Comandos

### Produto & Design

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/init` | Entrevista o projeto e gera a Constituição + memórias iniciais | **Início absoluto** — projeto novo, sem código (greenfield) |
| `/brownfield` | Analisa código existente: blueprint, domínio, ADR-000 | Projeto existente adotando Craft.ai |
| `/discover` | Sessão de discovery: problema → hipótese → decisão (Construir/Diferir/Descartar) | Antes de qualquer spec — quando ainda não se sabe exatamente o que construir |
| `/spec` | Captura → análise (auto) → planejamento (`/plan` auto). Para na spec BDD aprovada — não implementa | Decisão "Construir" tomada: especificar a feature ponta a ponta antes do código |
| `/plan` | Planeja sem implementar: story + spec + blueprint + tasks | Primitivo de planejamento — invocado automaticamente pelo `/spec`, ou direto quando já há análise feita |
| `/prototype` | Gera protótipo HTML navegável a partir de spec BDD (condicional: só se tem UI) | Após spec, antes de implementar — validação visual com cliente |

### Engineer & QA

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/implement` | TDD a partir da spec + sync automático (sensor) | Spec aprovada pelo produto, falta código |
| `/review` | Valida código contra a spec + checklist OWASP Top 10 | Pós-implementação |

### Utilitários (transversais)

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/concise` | Ativa modo de comunicação enxuta — comprime a prosa, nunca código/BDD/comandos/segurança | Para respostas mais curtas e economia de tokens |
| `/compress-memory` | Compacta `.sdd/memory/*.md` preservando todos os fatos e decisões | Quando a memória do projeto crescer |

> Inspirados no [Caveman](https://github.com/JuliusBrussee/caveman), adaptados para nunca comprimir conteúdo técnico ou de segurança. Complementam o `model-advisor` (economia por modelo) com economia por verbosidade.

### Comandos absorvidos (não mais invocados manualmente)

| Antigo | Absorvido por | Papel no harness |
|--------|---------------|------------------|
| `/feature` | `/spec` + `/implement` | Pipeline dividido: `/spec` planeja (captura → análise → plan), `/implement` executa (TDD + sync) |
| `/analyze` | `/spec` (Fase 2) | Análise estratégica auto-invocada |
| `/sync` | `/implement` (Sensor) | Sync automático pós-TDD garante alinhamento |
| `/onboard` | `/brownfield` | Renomeado — mesmo conceito, nome mais claro |

## Hooks Ativos

Hooks do Claude Code que regulam o comportamento automaticamente — sem intervenção manual:

| Evento | Hook | O que faz |
|--------|------|-----------|
| `UserPromptSubmit` | `session-tracker` | Abre/continua sessão (timeout 30 min), registra epoch de início do turno |
| `UserPromptSubmit` | `context-bootstrap` | Injeta contexto `.sdd/memory/` antes de qualquer comando SDD; reinjeta o modo `/concise` enquanto ativo |
| `UserPromptSubmit` | `process-guard` | Bloqueia `/review` se o sync automático do `/implement` ainda estiver pendente |
| `UserPromptSubmit` | `model-advisor` | Recomenda modelo ideal: `claude-opus-5-5` para decisão, `claude-sonnet-5-5` para execução |
| `PreToolUse:Bash` | `concise-bash` | Sugere forma enxuta de comandos verbosos (economia de tokens na entrada); modo `rewrite` opcional via `rtk` |
| `Stop` | `session-healthcheck` | Auditoria silenciosa pós-resposta: sync, specs, ADRs, fundação, discovery, security, dead code |
| `Stop` | `retro-logger` | Persiste duração do turno + sessão total, decisões (ADRs, specs, discoveries) e erros em `.sdd/metrics/sessions/` |

## Ciclo de Trabalho

### Produto & Design — Discovery e Especificação

**Fase 1 — Discovery** (antes de saber o que construir)

1. Rode `/discover`: conduza a sessão de problema → hipótese → decisão
2. Artefatos em `.discovery/{DISC-ID}/`: `problem.md`, `hypothesis.md`, `decision.md`
3. Decisão **Construir** libera a fase de implementação; qualquer outra encerra o ciclo aqui

**Fase 2 — Spec** (depois da decisão "Construir")

1. Rode `/spec`: captura → análise (auto) → planejamento (`/plan` auto). Para na spec BDD aprovada
2. Se fluxo tem UI: `/prototype` antes de implementar (opcional, para validação visual)
3. Artefatos em `specs/{story-id}/`: story + spec.bdd + blueprint + tasks + analysis

> O `/spec` integra análise e planejamento automaticamente — opera como **guia** (a spec é o contrato). A implementação fica para o `/implement` (Engineer & QA), onde o **sensor** (sync) fecha o loop.

### Engineer & QA — Execução e Qualidade

TDD cenário a cenário, a partir da spec aprovada:

```
🔴 RED     — teste que falha (traduz o cenário BDD)
🟢 GREEN   — mínimo para passar (KISS)
🔄 REFACTOR — estruturar (SOLID + DRY)
```

Não avance sem o cenário anterior verde. Se surgir decisão arquitetural: `docs/adr/ADR-{NNN}.md`.

O sensor sync ao final do `/implement` garante que spec e código nunca divergem.

## Princípios

**KISS** primeiro → **SOLID** no refactor → **DRY** quando o padrão se repetiu 3x.

## Regras

- Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`
- **Changelog**: ao concluir uma implementação (`feat:`, `fix:`, `refactor:` com impacto visível), adicione entrada na seção `[Unreleased]` do `CHANGELOG.md` na categoria apropriada (Added, Changed, Deprecated, Removed, Fixed, Security)
- Nunca implemente sem spec BDD
- Se encontrar ambiguidade, pergunte
- Se precisar de decisão arquitetural, proponha ADR
- Artefatos de discovery vão para `.discovery/`; artefatos de spec e implementação vão para `specs/`
