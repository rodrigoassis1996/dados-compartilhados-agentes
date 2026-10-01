# Craft.ai

> Framework operacional para times de produto. Discovery → Spec → Test → Code.
>
> **[Walkthrough completo com exemplo prático →](docs/WALKTHROUGH.md)**

---

## Princípios

O Craft.ai é guiado por seis princípios — três **disciplinas de processo** que definem a ordem de trabalho e três **princípios de código** que regem como escrever.

### Disciplinas de processo

| Princípio | Significado | O que impõe |
|-----------|-------------|-------------|
| **SDD** — Spec-Driven Development | A spec é o contrato. Código que diverge da spec é código errado. | Nada se implementa sem spec. Spec e código nunca divergem (sensor sync). |
| **BDD** — Behavior-Driven Development | Requisitos como cenários `Given/When/Then`, escritos colaborativamente (Three Amigos). | O comportamento é especificado antes do código — produto, design e QA convergem na spec. |
| **TDD** — Test-Driven Development | `RED → GREEN → REFACTOR`, um cenário por vez. | O teste vem antes da implementação; cada cenário BDD vira um teste que falha primeiro. |

### Princípios de código

| Princípio | Significado | Quando aplicar |
|-----------|-------------|----------------|
| **YAGNI** — You Aren't Gonna Need It | Não construa o que ainda não é necessário. | Sempre — só implemente o que o cenário atual exige. |
| **KISS** — Keep It Simple | A solução mais simples que funciona. | Primeiro — no GREEN, o mínimo para passar. |
| **DRY** — Don't Repeat Yourself | Elimine duplicação de conhecimento. | No refactor, **quando o padrão se repetiu 3x** — não antes. |

> **Ordem de aplicação:** **YAGNI** filtra o escopo → **KISS** guia a primeira implementação → **SOLID** estrutura no refactor → **DRY** só depois que o padrão estabiliza.

---

## Quick Start

### Projeto novo

```bash
# Clone (ou copie) o Craft.ai para o seu projeto
git clone <repo-url> meu-projeto
cd meu-projeto

./sdd setup meu-projeto   # scaffolda estrutura + instala git hooks + detecta stack

# Produto & Design — Claude Code ou Copilot Chat (/comando):
/greenfield  # entrevista estruturada → gera a Constituição do projeto
/discover    # sessão de discovery: problema → hipótese → decisão

# Engineer & QA — Claude Code ou Copilot Chat (/comando):
/spec        # captura → análise → planejamento (/plan auto) — para na spec BDD aprovada
/implement   # TDD a partir da spec + sync automático (sensor)
```

### Projeto existente

```bash
# Copie os diretórios do Craft.ai (.claude/, .github/, .cursor/, .sdd/ e o sdd)
# para a raiz do seu projeto, então:
cd /caminho/do/seu-projeto
./sdd setup meu-projeto   # idempotente: detecta código existente e faz auto-scan

# Claude Code ou Copilot Chat — detecta conflitos + gera blueprint (idempotente + role-aware)
/brownfield
```

O `/brownfield` é **idempotente** — detecta o que já existe e só preenche lacunas. Pergunta seu papel (Dev / PD / Design / Solo) e adapta o que gera.

### Story já refinada no Jira ou Azure

Quando o refinamento aconteceu fora do Craft.ai, o `/implement` detecta a ausência de spec e gera uma automaticamente (sensor sync):

```bash
# Engineer & QA — Claude Code ou Copilot Chat (/comando):
/implement   # TDD + sensor sync automático (gera spec retroativa se ausente)
```

O sensor sync ao final do `/implement` gera a spec BDD a partir do código e dos ACs — não é mais um comando separado.

---

## Por que Craft.ai?

O modo tradicional de usar IA — mandar uma descrição no chat e copiar o código gerado — é rápido para protótipos, mas cria problemas em projetos reais: sem descoberta do problema real, sem spec, sem testes, sem decisões registradas, contexto perdido a cada sessão.

O Craft.ai estrutura a interação com IA em fases com artefatos persistidos. Cada fase produz um arquivo que a próxima fase consome. Nada existe apenas na conversa.

---

## Dois Papéis

O Craft.ai opera com dois papéis distintos, cada um com comandos e artefatos específicos:

| Papel | Responsabilidade | Comandos |
|-------|-----------------|----------|
| **Produto & Design** | Define o *o quê*: problema, hipótese, spec BDD | `/discover` `/spec` `/plan` `/greenfield` `/brownfield` `/prototype` |
| **Engineer & QA** | Garante o *como*, qualidade e segurança | `/implement` `/review` |

**Regra de ouro:** o Engineer não escreve BDD — ele o consome. A spec é o contrato de entrada.

---

## Filosofia

**Discovery antes de especificar. Especificação antes de código. Teste antes de implementar. Segurança em todo cenário.**

| Disciplina | Papel |
|-----------|-------|
| **Discovery** | Entender o problema antes de decidir a solução. |
| **SDD** | A spec é o contrato. Código diverge → código errado. |
| **BDD** | Requisitos como Given/When/Then — Three Amigos. |
| **TDD** | RED → GREEN → REFACTOR por cenário. |
| **Segurança** | OWASP Top 10 em cada review. Secrets nunca no código. |

Princípios de código: **YAGNI** filtra o escopo → **KISS** primeiro → **SOLID** no refactor → **DRY** quando o padrão estabiliza. Ver [Princípios](#princípios).

---

## Discovery

Discovery é contínuo — não é uma fase que termina, é uma prática que acompanha o projeto do início ao fim. O `/discover` conduz sessões estruturadas que terminam com uma decisão explícita.

```
/discover → .discovery/{DISC-ID}/
               ├── problem.md      # persona, problema, impacto, evidências
               ├── hypothesis.md   # hipótese + métricas + suposições críticas
               └── decision.md     # Construir / Validar / Diferir / Descartar
```

Apenas quando a decisão é **Construir** o fluxo `/spec` → `/implement` é acionado. As outras decisões também têm valor — ficam registradas como memória institucional.

```bash
./sdd discover   # lista todos os discoveries e seus status
./sdd status     # visão geral: discoveries + stories + ADRs
```

### Árvore de decisão do /discover

| Decisão | Quando | Próximo passo |
|---------|--------|---------------|
| **Construir** | Hipótese clara, prioridade confirmada | `/spec` → story + BDD, depois `/implement` → TDD |
| **Validar primeiro** | Suposição crítica incerta | Experimento / pesquisa antes de construir |
| **Diferir** | Válido, mas não agora | Registra condição de revisão |
| **Descartar** | Problema não confirmado ou fora de escopo | Registra motivo — evita repetir a discussão |

---

## A Constituição do Projeto

O Craft.ai tem duas camadas de lei:

| Camada | Arquivo | O que define |
|--------|---------|--------------|
| **Lei universal** | `.sdd/CONSTITUTION.md` | Princípios invioláveis (Discovery First, Spec First, TDD, Security First, ADR) |
| **Lei do projeto** | `.sdd/PROJECT-CONSTITUTION.md` | Contrato específico *deste* software — gerado pelo `/init` |

```
/init gera:

  PROJECT-CONSTITUTION.md     ← Lei do projeto
  ├── Identidade (problema, usuários, tipo, horizonte)
  ├── Lei do Domínio (princípios específicos e falsificáveis)
  ├── Mandatos de Qualidade (invioláveis / críticos / desejáveis)
  ├── Técnicas Prioritárias (patterns do PLAYBOOK calibrados)
  ├── Fronteiras e Integrações
  ├── Acordos do Time
  └── Emendas (versionadas)

  memory/PROJECT.md           ← Contexto e glossário
  memory/DOMAIN.md            ← Entidades e fronteiras
  docs/adr/ADR-000-foundation.md
```

---

## Fluxo completo

```
Produto & Design:
  /discover → decisão "Construir" → /spec (captura + análise + /plan auto)

Engineer & QA:
  spec aprovada → /implement (TDD + sensor sync) → /review
```

```mermaid
flowchart LR
    A["Problema"] --> B["/discover\n.discovery/"]
    B --> C{"Construir?"}
    C -->|sim| D["/spec\ncaptura + análise + /plan"]
    C -->|não| Z["Validar/Diferir\n/Descartar"]
    D --> E{"Gate\nspec OK?"}
    E -->|sim| F["/implement\nTDD: RED→GREEN→REFACTOR"]
    E -->|ajustar| D
    F --> G["/review\nOWASP + spec"]
    G --> H["Sensor sync\n(automático)"]
```

---

## Segurança

Segurança é responsabilidade do Engineer & QA — não é uma fase separada, é uma dimensão de cada cenário implementado.

### Sensor computacional — pre-commit hook

O hook roda automaticamente em todo commit e **bloqueia** se detectar:

| O que detecta | OWASP | Comportamento |
|--------------|-------|---------------|
| Arquivo `.env` staged | A05 | **Bloqueia** |
| Secrets hardcoded (15 padrões: AWS, OpenAI, GitHub, Slack, JWT, RSA keys…) | A02 | **Bloqueia** |
| Padrões perigosos (`innerHTML`, SQL concatenado, `eval`, `pickle.loads`, `shell=True`) | A03 | Avisa |

### Sensor inferencial — /review (OWASP Top 10)

O `/review` inclui checklist completo por categoria:

| Categoria | O que verifica |
|-----------|---------------|
| A01 Broken Access Control | queries filtram por userId? Sem IDOR? |
| A02 Cryptographic Failures | secrets no código? bcrypt/argon2? httpOnly cookie? |
| A03 Injection | queries parametrizadas? innerHTML com input? |
| A04 Insecure Design | rate limit em login/reset/OTP? mensagens genéricas? |
| A05 Security Misconfiguration | `.env` no gitignore? CORS restrito? headers de segurança? |
| A06 Vulnerable Components | `npm audit` / `pip-audit` limpos? |
| A07 Auth Failures | tokens expiram? logout invalida no servidor? |
| A09 Logging Failures | logs sem dados sensíveis? audit log em ações críticas? |
| A10 SSRF | URLs validadas contra allowlist? redirects por identificador? |

### Drift contínuo — session-healthcheck

Roda após cada resposta do Claude e avisa se:
- `.env` existe sem estar no `.gitignore`
- Dependências com CVEs críticos ou altos
- Secret detectado no último commit

---

## Estrutura

```
.discovery/                    # Discovery contínuo (Produto & Design)
└── {DISC-ID}-{slug}/
    ├── problem.md             # Persona, problema, impacto, evidências
    ├── hypothesis.md          # Hipótese + métricas + suposições críticas
    └── decision.md            # Construir / Validar / Diferir / Descartar

.sdd/                          # Framework core (compartilhado com o time)
├── CONSTITUTION.md            # Regras invioláveis (Discovery/Spec/Security First…)
├── PROJECT-CONSTITUTION.md    # Lei específica do projeto (gerado por /init)
├── PLAYBOOK.md                # Patterns, anti-patterns, OWASP Top 10, harness
├── STACK.md                   # Stack detectada (gerado por ./sdd scan)
├── DESIGN.md                  # Design system (opcional)
├── config.json                # Convenções e MCPs
├── hooks/                     # Git hooks (pre-commit com security scan, commit-msg)
├── scripts/scan.py            # Scanner de stack
├── memory/
│   ├── PROJECT.md             # Contexto e glossário (gerado por /greenfield ou /brownfield)
│   ├── DOMAIN.md              # Entidades, fluxos, fronteiras
│   └── DECISIONS.md           # Índice de ADRs
└── templates/
    ├── story.md · spec.bdd.md · tasks.md · blueprint.md · adr.md
    └── discovery/             # problem.md · hypothesis.md · decision.md

specs/                         # Artefatos de implementação por história (EQA)
└── {story-id}/
    ├── story.md               # Persona, ação, benefício — referencia .discovery/
    ├── spec.bdd.md            # Cenários BDD (Three Amigos)
    ├── blueprint.mermaid      # Diagrama (se fluxo > 2 passos)
    └── tasks.md               # Breakdown de tasks

docs/
├── adr/                       # Architecture Decision Records
└── blueprints/                # Diagramas globais

.claude/
├── commands/                  # Slash commands: /discover /spec /implement /review…
├── hooks/                     # Claude Code hooks (bootstrap, process-guard, healthcheck)
└── settings.json              # Config de hooks compartilhada (não commitar settings.local.json)

> `context-bootstrap.sh` e `retro-logger.sh` são espelho idêntico da versão canônica do `hooks-sessao-kit` (decisão de 01/10/2026: ancoragem em `CLAUDE_PROJECT_DIR`, gate de comando SDD, sem `.pending-sync`). Corrija na fonte, em `hooks-sessao-kit/.claude/hooks/`, e copie para cá; o teste `tests/hooks-sessao-kit/espelho-canonico.Tests.ps1` acusa divergência.
>
> `session-tracker.sh`, `process-guard.sh` e `session-healthcheck.sh` (01/10/2026): versão única, idêntica à da raiz do ecossistema, ancorada em `CLAUDE_PROJECT_DIR` (depois `git rev-parse --show-toplevel`, depois `PWD`), sem criar `.sdd/` em subpasta, sem comandos absorvidos e sem bloquear o `/review` por `.sdd/.pending-sync` (marcador legado só gera aviso). Teste: `tests/sdd-kit/hooks-ancorados.Tests.ps1`.

.gitignore                     # .env, .claude/settings.local.json, .sdd/.pending-sync
src/                           # Código
tests/fixtures/                # Dados de teste (JSON com _meta rastreando spec)
```

---

## Comandos

### Produto & Design

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/greenfield` | Entrevista → Constituição + memórias | Início absoluto — projeto novo |
| `/brownfield` | Analisa código + detecta conflitos com frameworks existentes | Projeto existente adotando Craft.ai |
| `/discover` | Sessão de discovery: problema → hipótese → decisão | Antes de qualquer spec — entender o problema |
| `/spec` | Captura → análise (auto) → planejamento (`/plan` auto). Para na spec BDD aprovada | Decisão "Construir": especificar a feature antes do código |
| `/plan` | Planeja sem implementar: story + spec + blueprint + tasks | Primitivo de planejamento — auto-invocado pelo `/spec`, ou direto |
| `/prototype` | Protótipo HTML navegável a partir de spec com UI | Validação visual antes de implementar |

### Engineer & QA

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/implement` | TDD a partir da spec + sync automático (sensor) | Spec aprovada pelo produto |
| `/review` | Valida código vs spec + checklist OWASP Top 10 | Pós-implementação |

### Utilitários (transversais)

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `/concise` | Ativa modo de comunicação enxuta — comprime a prosa do agente sem tocar em código, BDD, comandos ou achados de segurança | Quando quiser respostas mais curtas e economizar tokens |
| `/compress-memory` | Compacta `.sdd/memory/*.md` preservando todos os fatos, decisões e fronteiras | Quando a memória do projeto crescer e ficar redundante |

> Inspirados no [Caveman](https://github.com/JuliusBrussee/caveman) (*"why use many token when few token do trick"*), adaptados para nunca comprimir conteúdo técnico ou de segurança. Complementam o `model-advisor`: ele economiza tokens escolhendo o modelo certo; estes economizam reduzindo a verbosidade.

### Comandos absorvidos

| Antigo | Absorvido por | Papel no harness |
|--------|---------------|------------------|
| `/feature` | `/spec` + `/implement` | Pipeline dividido: `/spec` planeja, `/implement` executa (TDD + sync) |
| `/analyze` | `/spec` (Fase 2) | Análise estratégica auto-invocada |
| `/sync` | `/implement` (Sensor) | Sync automático pós-TDD garante alinhamento |
| `/onboard` | `/brownfield` | Renomeado — mesmo conceito, nome mais claro |
| `/init` | `/greenfield` (Copilot) | No Claude Code, `/init` continua nativo |

### Dois fluxos de implementação

```
Fluxo padrão (PD → EQA):
  /discover → decisão Construir → /spec → /implement → /review

Fluxo Jira/Azure (story já refinada externamente):
  story nos ACs → /implement (sensor gera spec) → /review
```

---

## CLI

```bash
./sdd setup <nome>       # Inicializa projeto + instala git hooks (auto-scan se detectar código)
./sdd hooks              # Instala (ou reinstala) os git hooks do Craft.ai
./sdd scan               # Detecta stack e gera .sdd/STACK.md
./sdd new <story-id>     # Cria story em specs/
./sdd discover           # Lista todos os discoveries e seus status
./sdd status             # Visão geral: discoveries + stories + ADRs
./sdd help               # Ajuda com todos os comandos e papéis
```

---

## Git Hooks

O `./sdd setup` instala automaticamente os hooks em `.git/hooks/`. Para reinstalar: `./sdd hooks`.

### `pre-commit` — Security scan + Branch naming

**Security scan** (bloqueia o commit se detectar):
- Arquivo `.env` sendo commitado (A05)
- Secrets hardcoded: senhas, API keys, tokens JWT, chaves AWS/OpenAI/GitHub/Slack, RSA private keys (A02)
- Padrões OWASP perigosos — avisa sem bloquear (A03): `innerHTML`, SQL concatenado, `eval`, `shell=True`, `pickle.loads`

**Branch naming** — avisa quando a branch não segue a convenção:
```
feature/STORY-001-user-login       ✓
fix/STORY-042-null-payment         ✓
docs/update-api-readme             ✓

minha-branch                       ⚠  aviso
```

Se a branch tiver um `STORY-NNN`, também avisa quando a spec BDD está ausente — reforçando o **Spec First**.

### `commit-msg` — Conventional Commits

```
feat(auth): add JWT refresh token rotation       ✓
fix(api): handle null response from gateway      ✓
test(order): add edge case for zero-value cart   ✓

Added login feature                              ✗  rejeitado
WIP: stuff                                       ✗  rejeitado
```

**Tipos válidos:** `feat` · `fix` · `test` · `refactor` · `docs` · `chore` · `perf` · `style` · `ci` · `build` · `revert`

---

## Claude Code Hooks

```
Evento              Hook                    O que faz
──────────────────────────────────────────────────────────────────────────
UserPromptSubmit    session-tracker         Registra início de sessão e turno
UserPromptSubmit    context-bootstrap       Injeta contexto do projeto (.sdd/memory/)
UserPromptSubmit    process-guard           Injeta contexto do /implement sem spec; avisa (não bloqueia) sobre marcador legado no /review
UserPromptSubmit    model-advisor           Recomenda modelo ideal por comando
PreToolUse:Bash     concise-bash            Sugere forma enxuta de comandos verbosos
Stop                session-healthcheck     Auditoria silenciosa pós-resposta
Stop                retro-logger            Persiste métricas em .sdd/metrics/sessions/
```

### `context-bootstrap` — Memória automática de sessão

Injeta contexto do projeto antes de Claude processar qualquer comando SDD — elimina a necessidade de pedir o carregamento manualmente. Também reinjeta o **modo concise** (flag `.sdd/.concise-mode`, escrito por `/concise`) em todos os turnos enquanto estiver ativo, para que o agente fale enxuto desde a primeira mensagem.

### `process-guard` — Guardião do fluxo

| Situação | Comportamento |
|---|---|
| `/implement` com spec BDD existente | Passa silenciosamente |
| `/implement` sem spec (fluxo Jira/Azure) | Injeta o contexto do fluxo (o sensor sync gera a spec ao final); não cria marcador |
| `/review` com marcador legado `.sdd/.pending-sync` | **Não bloqueia**: avisa e diz como apagar o marcador |
| `/implement` conclui o sync automático (sensor) | Remove o marcador legado, se existir |

### `model-advisor` — Economia de tokens por tarefa

| Comandos | Modelo recomendado |
|---|---|
| `/init` `/brownfield` `/discover` `/plan` `/spec` | `claude-opus-5-5` + extended thinking |
| `/implement` `/prototype` `/review` | `claude-sonnet-5-5` |

### `concise-bash` — Economia de tokens nas ferramentas

Roda no evento `PreToolUse:Bash`. Enquanto o `/concise` e o `model-advisor` reduzem tokens na **saída** do modelo, este hook reduz tokens na **entrada** — o output verboso de comandos de shell que enche o contexto.

Por padrão opera em **modo suggest** (zero dependência): detecta comandos verbosos (`git status`, `git diff`, `git log`, `grep -r`, `find`, `cat`, test runners) e injeta uma dica para o agente preferir a forma enxuta — sem alterar nem auto-aprovar nada.

| Modo | Comportamento | Como ativar |
|---|---|---|
| `suggest` | **Padrão.** Só sugere a forma enxuta via `additionalContext` | já ativo |
| `rewrite` | Reescreve para `rtk <cmd>` (se o binário [rtk](https://github.com/rtk-ai/rtk) estiver instalado) e auto-aprova | `export CRAFT_CONCISE_BASH=rewrite` + editar o hook em settings.json |
| `off` | Desativa o hook | `export CRAFT_CONCISE_BASH=off` |

> O modo `rewrite` concede ao hook auto-aprovação de comandos Bash reescritos — por isso fica **fora** do padrão e exige opt-in explícito. O registro em `settings.json` vem travado em `suggest`.
> Inspirado no [RTK — Rust Token Killer](https://github.com/rtk-ai/rtk), que compacta o output de 100+ comandos de dev. O Craft.ai integra como dependência opcional, não reimplementa.

### `session-tracker` — Cronômetro de sessão

Roda no evento `UserPromptSubmit`, sempre o primeiro. Gerencia a sessão com timeout de 30 minutos de inatividade. A cada turno registra o epoch de início em `.sdd/.turn-start` e o comando SDD detectado.

### `session-healthcheck` — Auditoria pós-resposta

Roda no evento `Stop`. Silencioso quando tudo está bem. Alerta quando:

| Check | Alerta quando |
|---|---|
| Marcador legado | `.sdd/.pending-sync` existe (aviso, não bloqueia) |
| Discoveries sem decisão | `.discovery/*/decision.md` ausente ou incompleto |
| Stories sem spec | `specs/*/story.md` sem `spec.bdd.md` correspondente |
| ADRs em Proposed | Decisão não finalizada |
| `.env` desprotegido | Existe sem estar no `.gitignore` |
| Dependências vulneráveis | `npm audit` / `pip-audit` com críticos ou altos |
| Secret no último commit | Padrão de secret detectado no HEAD |
| Dead code | `knip` / `ts-prune` / `vulture` detectam símbolos não utilizados |

### `retro-logger` — Métricas e retrospectiva

Roda no evento `Stop`, sempre o último. Persiste um log estruturado em `.sdd/metrics/sessions/YYYY-MM-DD.md`:

| O que registra | Como detecta |
| --- | --- |
| Duração do turno | `date +%s` no início e no fim |
| Tempo total de sessão | Timestamp do `SESSION_ID` vs agora |
| Decisões tomadas | `git status` — ADRs, specs BDD, discovery decisions novos |
| Erros de processo | `.sdd/.pending-sync` — `/implement` sem spec |
| Modo concise ativo | `.sdd/.concise-mode` — sinaliza economia por verbosidade |

**Saída no terminal:** `[SDD] /spec → 1m 45s | sessão: 3m 20s` após cada turno com comando SDD. Box `╔══ SDD Retro ══╗` somente quando há decisões ou erros notáveis.

### Copilot — equivalentes embutidos nos prompts

O VS Code Copilot não expõe eventos `UserPromptSubmit`/`Stop`, então os hooks são traduzidos da seguinte forma nos [prompt files](.github/prompts/):

| Hook Claude Code | Equivalente Copilot |
|-----------------|---------------------|
| `context-bootstrap` | Bloco "Pré-condições" em cada prompt (lê `.sdd/memory/*` explicitamente) |
| `process-guard` | Bloco "Process guard" em `/review` (verifica `.sdd/.pending-sync`) |
| `model-advisor` | Frontmatter `model:` em cada prompt (Opus para decisão, Sonnet para execução) |
| `session-healthcheck` | Comando manual [`/healthcheck`](.github/prompts/healthcheck.prompt.md) |
| `session-tracker` / `retro-logger` | Sem equivalente nativo no Copilot |

---

## Projeto com framework existente

Ao adotar o Craft.ai em um projeto que já tem regras de IA, BDD ou ADRs próprios, o `/brownfield` detecta automaticamente os conflitos e propõe equivalência antes de qualquer merge:

| O que pode existir | Equivalência no Craft.ai | Ação |
|-------------------|------------------------|------|
| `.cursorrules`, Cursor MDC | `.cursor/rules/*.mdc` | Merge: Craft.ai como base + regras do time |
| `CLAUDE.md` próprio | `CLAUDE.md` (base Craft.ai) | Merge preservando regras do projeto |
| `copilot-instructions` próprio | `.github/instructions/` | Merge |
| Cucumber / feature files | `specs/{id}/spec.bdd.md` | Mova mantendo conteúdo |
| ADRs em outro formato | `docs/adr/ADR-*.md` | Importe; ADR-000 documenta o estado atual |
| Husky / lint-staged | `.sdd/hooks/` + `.claude/hooks/` | Complemente, não substitua |

**Princípio:** Additive first — nenhum artefato é deletado sem decisão explícita documentada em ADR.

---

## Stack Scanner

```bash
./sdd scan   # ou automático via ./sdd setup
```

Detecta: linguagem, framework, test runner, banco, UI library, ORM, package manager, monorepo.

Gera `.sdd/STACK.md` com convenções específicas da stack.

**Stacks suportadas:** TypeScript/JavaScript, Python, Java/Kotlin, Go, Rust, Ruby, PHP, Dart.

---

## O que commitar

| Commitar | `.gitignore` |
|----------|-------------|
| `.discovery/` — memória institucional de produto | `.env`, `.env.*` |
| `.sdd/` — framework core | `.claude/settings.local.json` |
| `.claude/commands/` + `.claude/hooks/` + `.claude/settings.json` | `.sdd/.pending-sync` |
| `.github/` — instruções Copilot | `node_modules/`, `dist/`, `__pycache__/` |
| `specs/` — stories + BDD | `.DS_Store`, `.idea/` |
| `docs/adr/` — decisões arquiteturais | |
| `sdd` + `CLAUDE.md` | |

---

## Setup de IDEs

| IDE | Pasta | Arquivo global |
|-----|-------|----------------|
| **Cursor** | `.cursor/rules/` | `sdd-kit.mdc` (alwaysApply) |
| **GitHub Copilot** | `.github/instructions/` + `.github/prompts/` | `copilot-instructions.md` + 11 slash commands (`/init` `/discover` … `/healthcheck`) via prompt files |
| **Claude Code** | `.claude/commands/` | `CLAUDE.md` + slash commands + hooks automáticos |

**Documentação completa:** [`docs/IDE-SETUP.md`](docs/IDE-SETUP.md)

---

## MCPs

| MCP | Para quê |
|-----|----------|
| Git | Commits, branches, PRs |
| Context7 | Docs atualizadas da stack |
| Markitdown | Converte docs para .md |
| Playwright | Testes E2E (opcional) |
| Sonar | Qualidade (opcional) |
| Dbhub | Schema do banco (opcional) |

---

## Referências e inspirações

O Craft.ai foi construído a partir das seguintes referências:

| Referência | Contribuição |
|------------|-------------|
| [Harness Engineering — Martin Fowler](https://martinfowler.com/articles/harness-engineering.html) | Conceito de Agent = Model + Harness, Guides (feedforward) e Sensors (feedback) |
| [BMAD Method](https://docs.bmad-method.org/) | Estrutura de papéis, ciclos de discovery e especificação colaborativa |
| [github/spec-kit](https://github.com/github/spec-kit) | Referência para estrutura de specs e BDD em projetos assistidos por IA |
| [spec-driven-ai-coding — andreskull](https://github.com/andreskull/spec-driven-ai-coding) | Prática de spec-driven development com agentes de codificação |
| [CursorRIPER — johnpeterman72](https://github.com/johnpeterman72/CursorRIPER) | Padrões de regras e memória persistente para IDEs com IA |
| [Claude Skills](https://docs.anthropic.com/en/docs/build-with-claude/claude-code/skills) | Comandos slash e capacidades de agente no Claude Code |
| [Claude Hooks](https://docs.anthropic.com/en/docs/build-with-claude/claude-code/hooks) | Sensores computacionais via hooks de ciclo de vida do agente |
| [Caveman — JuliusBrussee](https://github.com/JuliusBrussee/caveman) | Compressão de output do agente para economia de tokens — base de `/concise` e `/compress-memory`, adaptados para preservar código, BDD e achados de segurança |
| [RTK — Rust Token Killer](https://github.com/rtk-ai/rtk) | Compressão do output das ferramentas de shell (entrada do modelo) via hook `PreToolUse` — base do `concise-bash`; integrável como dependência opcional |
| Refactor AI | dti digital - Práticas de refactoring seguro em bases de código assistidas por IA |
| AI Readiness | dti digital |

---

## Licença

MIT
