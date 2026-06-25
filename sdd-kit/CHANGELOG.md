# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added

- Paridade de comandos GitHub Copilot: prompts `concise.prompt.md` e `compress-memory.prompt.md` em `.github/prompts/` (modo `/concise` adaptado para valer durante a conversa, já que o Copilot não executa hooks de sessão)
- Paridade de comandos Cursor: os comandos do pipeline portados para `.cursor/commands/*.md` (formato de commands invocáveis do Cursor 1.6+). Hooks de ciclo de vida que o Cursor não suporta foram internalizados como instrução no próprio comando (ex: process-guard no `/review` verifica `.sdd/.pending-sync`) ou degradados com nota de portabilidade (`/concise`)
- Comando `/concise` — modo de comunicação enxuta que comprime a prosa do agente sem tocar em código, BDD, comandos ou achados de segurança; persiste entre turnos via flag `.sdd/.concise-mode` (inspirado no [Caveman](https://github.com/JuliusBrussee/caveman))
- Comando `/compress-memory` — compacta `.sdd/memory/*.md` preservando todos os fatos, decisões e fronteiras
- Hook `context-bootstrap`: reinjeta o modo `/concise` em todos os turnos enquanto o flag estiver ativo
- Hook `retro-logger`: registra o modo `/concise` ativo nas métricas de sessão
- Hook `concise-bash` (`PreToolUse:Bash`) — economia de tokens na **entrada** do modelo: sugere a forma enxuta de comandos verbosos (`git status`, `git diff`, `grep -r`, etc.). Modo `suggest` por padrão (zero dependência); modo `rewrite` opcional integra o binário [RTK](https://github.com/rtk-ai/rtk). Inspirado nos hooks do RTK
- README: seção **Princípios** em destaque — disciplinas de processo (SDD, BDD, TDD) e princípios de código (YAGNI, KISS, DRY) com ordem de aplicação

### Changed

- **Renomeação do projeto**: "SDD Kit" → **Craft.ai** em toda a documentação, prompts, regras de IDE e textos. O binário `./sdd` e o diretório `.sdd/` permanecem inalterados (paths, hooks e instalação intactos)
- **`/feature` → `/spec`**: o antigo pipeline `/feature` foi dividido. O novo `/spec` cobre captura → análise estratégica (auto) → planejamento, invocando `/plan` automaticamente, e **para na spec BDD aprovada** (não implementa). A implementação fica para o `/implement` (TDD + sensor sync). Portado para os três IDEs (`.claude/`, `.cursor/`, `.github/prompts/spec.prompt.md`)
- `process-guard`: como `/spec` não implementa código, o bloqueio por `/sync` pendente passa a valer apenas para `/review` (antes também bloqueava `/feature`). Atualizado em `process-guard.sh`, `session-healthcheck.sh`, prompts Copilot e docs
- `.gitignore`: `dist/` substituído por `dist/*` + `!dist/.gitkeep`; adicionado `.sdd/.backup-*`

### Removed

- Comando `/feature` (e `feature.prompt.md` / `.cursor/commands/feature.md`) — substituído por `/spec` + `/implement`

## [0.3.0] - 2026-05-25

### Added

- Reestruturação de comandos seguindo o padrão Harness (guides + sensors)
- Apresentação HTML navegável do Craft.ai (`sdd-kit-presentation.html`)

### Removed

- Diretórios `tests/` e `specs/` removidos (reset para novo ciclo)

## [0.2.0] - 2026-05-11

### Added

- Paridade Copilot: 11 prompt files com slash commands (`.github/prompts/`)
- Comando `/onboard` idempotente e role-aware
- Renomeação `./sdd init` → `./sdd setup` + novo comando `scaffold`
- Slide "Fluxo PD→EQA" na apresentação
- `.sdd` no `.gitignore`

## [0.1.0] - 2026-05-06

### Added

- Framework Craft.ai inicial com diagramas atualizados
- Hooks de sessão: `session-tracker`, `retro-logger` (métricas em `.sdd/metrics/`)
- Sensor de dead code
- Seção de referências e inspirações no README
- Documentação: `CLAUDE.md`, `CONSTITUTION.md`, `HARNESS.md`, `PLAYBOOK.md`
- Templates para ADR, spec BDD, discovery, project constitution
- Scripts operacionais (`scan.py`, etc.)
- Comandos Produto & Design: `/init`, `/brownfield`, `/discover`, `/plan`, `/prototype`
- Comandos Engineer & QA: `/feature`, `/implement`, `/review`

[Unreleased]: https://github.com/your-org/sdd-kit/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/your-org/sdd-kit/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/your-org/sdd-kit/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/your-org/sdd-kit/releases/tag/v0.1.0
