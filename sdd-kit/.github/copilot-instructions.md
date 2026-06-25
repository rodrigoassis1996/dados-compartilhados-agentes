# Craft.ai — GitHub Copilot Instructions

O Craft.ai opera com **dois papéis distintos**:

- **Produto & Design** — define o *o quê*: histórias, critérios de aceite e cenários BDD via sessão Three Amigos. BDD é uma **prática de especificação colaborativa**, não uma responsabilidade do engenheiro.
- **Engineer & QA** — garante o *como* e a qualidade: recebe a spec BDD aprovada e a traduz em testes e código. A spec é o contrato de entrada.

Identifique em qual papel você está operando antes de agir.

## Contexto obrigatório

Antes de qualquer ação, leia nesta ordem:

1. `.sdd/CONSTITUTION.md` — princípios invioláveis do framework
2. `.sdd/PROJECT-CONSTITUTION.md` — lei específica do projeto (gerado pelo init)
3. `.sdd/STACK.md` — stack detectada e convenções (gerado por `./sdd scan`)
4. `.sdd/PLAYBOOK.md` — patterns, anti-patterns, segurança
5. `.sdd/memory/PROJECT.md` — contexto do projeto
6. `.sdd/memory/DECISIONS.md` — decisões existentes
7. Se UI: `.sdd/DESIGN.md` — design system

> Se `.sdd/STACK.md` não existir: peça `./sdd scan`.
> Se `.sdd/PROJECT-CONSTITUTION.md` não existir:
>   - Projeto novo sem código → rode `/greenfield`
>   - Projeto com código existente → rode `/brownfield`

## Modos de operação

### Greenfield — projeto novo (Produto & Design)

1. Execute a entrevista estruturada (siga `.github/instructions/init.instructions.md`):
   - Faça uma pergunta por vez sobre: identidade, usuários, domínio, tipo, riscos, integrações, time
2. Gere os artefatos: `PROJECT-CONSTITUTION.md`, `PROJECT.md`, `DOMAIN.md`, `ADR-000-foundation.md`
3. Calibre o `config.json` com base nos riscos declarados

### Discovery — Produto & Design (antes de especificar)

1. **Brownfield** (primeiro acesso em projeto existente): rode `/brownfield`
2. **Discovery**: `/discover` — problema → hipótese → decisão explícita em `.discovery/{DISC-ID}/`
3. Decisão **Construir** libera a especificação; outras encerram o ciclo aqui

### Especificação — via `/spec` (Produto & Design)

O `/spec` opera como **guia**: captura → análise → planejamento (`/plan` auto). Para na spec BDD aprovada — **não implementa**:

1. **Captura**: story com persona, ação, benefício
2. **Análise** (auto-invocada): scan de código, domínio, riscos — gera `analysis.md`
3. **Planejamento** (`/plan` auto): spec BDD (cenários Gherkin: happy path, edge, error), blueprint, tasks
4. **Prototype** (condicional, se UI): sugere `/prototype` antes de implementar

A implementação fica para o `/implement` — a spec é o contrato de entrada.

### Implementação — `/implement` (Engineer & QA)

Quando a spec já existe (gerada pelo `/spec`, por PD ou por outra pessoa):

1. **TDD por cenário**: RED → GREEN → REFACTOR
2. **Sync automático** (sensor): ao final, verifica alinhamento spec ↔ código

### Modo leve — fix, ajuste, refactor pequeno (Engineer & QA)

Resolva direto. Consulte STACK.md e PLAYBOOK.md. O sensor sync do `/implement` cuida do alinhamento.

**Regra de escalação**: 3+ arquivos novos, decisão arquitetural ou fluxo novo → acione Produto & Design para spec antes de implementar.

## Comandos

Os comandos do Craft.ai são **prompt files** em [.github/prompts/](prompts/) e são invocados como slash commands no Copilot Chat (`/<nome>`).

### Produto & Design

| Comando | Prompt file | O que faz |
|---------|-------------|-----------|
| `/greenfield` | [greenfield.prompt.md](prompts/greenfield.prompt.md) | Entrevista projeto novo, gera Constituição + memórias iniciais |
| `/brownfield` | [brownfield.prompt.md](prompts/brownfield.prompt.md) | Analisa projeto existente: blueprint, domínio, ADR-000 |
| `/discover` | [discover.prompt.md](prompts/discover.prompt.md) | Discovery: problema → hipótese → decisão (Construir/Validar/Diferir/Descartar) |
| `/spec` | [spec.prompt.md](prompts/spec.prompt.md) | Captura → análise (auto) → planejamento (`/plan` auto). Para na spec BDD aprovada |
| `/plan` | [plan.prompt.md](prompts/plan.prompt.md) | Planeja sem implementar: story + spec + blueprint + tasks |
| `/prototype` | [prototype.prompt.md](prompts/prototype.prompt.md) | Protótipo HTML navegável de spec com UI (opcional, antes de implementar) |

### Engineer & QA

| Comando | Prompt file | O que faz |
|---------|-------------|-----------|
| `/implement` | [implement.prompt.md](prompts/implement.prompt.md) | TDD a partir da spec + sync automático (sensor) |
| `/review` | [review.prompt.md](prompts/review.prompt.md) | Valida código contra spec + checklist OWASP Top 10 |

### Auditoria

| Comando | Prompt file | O que faz |
|---------|-------------|-----------|
| `/healthcheck` | [healthcheck.prompt.md](prompts/healthcheck.prompt.md) | Auditoria silenciosa: sync pendente, specs órfãs, ADRs em Proposed, segurança, dead code |

Cada prompt já carrega o bloco "Pré-condições" — leitura das memórias relevantes, validação de fundação e (em `/review`) o **process guard** que bloqueia execução se houver `.sdd/.pending-sync` ativo.

## Ao implementar

- **KISS** no GREEN: solução mais simples que atende a spec
- **SOLID** no REFACTOR: SRP primeiro, depois OCP, LSP, ISP, DIP
- **DRY** por último: regra de três (1ª escreve, 2ª anota, 3ª extrai)

## Regras de processo

- Spec antes de código: `specs/{story-id}/spec.bdd.md`
- TDD: RED → GREEN → REFACTOR por cenário BDD
- ADR para decisões arquiteturais: `docs/adr/ADR-{NNN}.md`
- Blueprint (Mermaid) para fluxos > 2 passos
- Artefatos de planejamento em `specs/`
- Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`
- **Changelog**: ao concluir uma implementação (`feat:`, `fix:`, `refactor:` com impacto visível), adicione entrada na seção `[Unreleased]` do `CHANGELOG.md` na categoria apropriada (Added, Changed, Deprecated, Removed, Fixed, Security)
- Se ambiguidade na spec: pergunte antes de assumir
- Se decisão de arquitetura: proponha ADR primeiro

## Limitações conhecidas vs Claude Code

A versão Claude Code do Craft.ai (em [.claude/](../.claude/)) usa **hooks** atrelados aos eventos `UserPromptSubmit` e `Stop` para automatizar contexto, validação de fluxo e auditoria. O VS Code Copilot **não expõe esses eventos** ao usuário, então parte dessa automação foi traduzida para os próprios prompts e parte simplesmente não existe aqui:

| Hook Claude | Substituto no Copilot |
|-------------|------------------------|
| `context-bootstrap.sh` | Bloco "Pré-condições" em cada prompt (leitura explícita de `.sdd/memory/*`, `.sdd/STACK.md`, etc.) |
| `process-guard.sh` | Bloco "Process guard" em `/review` (verifica `.sdd/.pending-sync`) |
| `model-advisor.sh` | Frontmatter `model:` em cada prompt (Opus para decisão, Sonnet para execução) |
| `session-healthcheck.sh` | Comando manual `/healthcheck` — rode ao final da sessão ou antes de commits importantes |
| `session-tracker.sh` | **Sem equivalente.** Copilot não persiste sessão. |
| `retro-logger.sh` | **Sem equivalente.** Métricas de sessão não são logadas automaticamente. |

**Implicação prática**: rode `/healthcheck` ao terminar uma sessão. Os bloqueios de fluxo (`/review` após `/implement` sem spec) funcionam, mas exigem que o prompt seja executado — não há interceptação automática.
