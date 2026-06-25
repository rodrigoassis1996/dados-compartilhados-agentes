---
description: Gera protótipo HTML navegável a partir de uma spec BDD aprovada — para validação visual com o cliente antes da implementação.
agent: agent
model: Claude Opus 4
argument-hint: spec-id (ex: 001-user-login)
---

# /prototype — Protótipo HTML navegável (Produto & Design)

Gera um **protótipo HTML estático navegável** a partir de uma spec aprovada — para validação visual com o cliente **antes** de o engineer começar o TDD. Vive entre `/spec` e `/implement` como fase **opcional e condicional**.

> Protótipo não é UI final — é uma representação navegável dos cenários BDD para alinhar **fluxo + estados visuais** antes do código.
> Se a spec não tem cenários de UI (backend puro, CLI, integração), o comando **pula** automaticamente.

## Pré-condições

Antes de qualquer ação, leia (silenciosamente, só comente se ausente):

- [.sdd/PROJECT-CONSTITUTION.md](../../.sdd/PROJECT-CONSTITUTION.md) — §0 (modo do projeto: greenfield/brownfield muda o que reusar)
- [.sdd/DESIGN.md](../../.sdd/DESIGN.md) — **obrigatório.** Sem design tokens, o protótipo fica genérico
- `specs/{spec-id}/story.md` — persona e valor
- `specs/{spec-id}/spec.bdd.md` — fonte dos cenários (cada cenário vira uma tab/estado)
- `specs/{spec-id}/blueprint.mermaid` (se existir) — referência de fluxo

---

## Fase 0 — Detecção condicional (UI vs não-UI)

Leia `specs/{spec-id}/spec.bdd.md` e `specs/{spec-id}/story.md`. Procure marcadores de UI em cenários BDD ou ACs:

- Verbos de interação: *clica*, *seleciona*, *digita*, *arrasta*, *toca*, *navega*, *abre*, *fecha*
- Substantivos de tela: *tela*, *página*, *modal*, *dialog*, *drawer*, *form*, *campo*, *botão*, *lista*, *card*, *menu*, *toast*, *banner*
- Verbos de percepção: *vê*, *aparece*, *exibe*, *mostra*, *destaca*, *esconde*

**Heurística:** se 2+ marcadores aparecem em pelo menos um cenário, há UI relevante. Senão, não há.

**Sem UI detectada** → **PARE** e encerre:

> ⏭️ Spec `{spec-id}` sem cenários de UI detectados. Protótipo não se aplica (backend/CLI/integração). Próximo passo: `/implement {spec-id}`.

**Com UI detectada** → segue para Fase 1.

---

## Fase 1 — Mapa de telas e estados (conversacional)

Releia cada cenário BDD e derive um mapa **tela → estado**. Exemplo:

```
Cenário 1 (registrar transação válida)       → tela: form-criar   / estado: vazio + sucesso
Cenário 2 (rejeitar valor negativo)           → tela: form-criar   / estado: erro inline
Cenário 3 (listar transações do mês)          → tela: lista        / estado: cheia + vazia
```

Mostre o mapa e pergunte: *"Esse mapa cobre os estados visíveis? Falta algum loading, vazio, ou edge case visual?"*

Itere até o usuário aprovar. **PARE** com confirmação explícita antes da Fase 2.

#### Regras desta fase

- **Uma tela pode ter múltiplos estados** — não crie tela nova para cada estado da mesma view.
- **Estados implícitos contam.** Loading e empty state quase sempre faltam na spec — pergunte explicitamente.
- **Máximo ~10 estados totais.** Se ultrapassa, sugira quebrar a spec.

---

## Fase 2 — Geração do HTML

Carregue `.sdd/DESIGN.md` e leia o YAML header — o campo `system:` determina o vocabulário de tokens. Valide:

- `system: unset` → **PARE**: *"Design system não resolvido. Rode `/greenfield` ou `/brownfield` para escolher um preset antes do `/prototype`."*
- `system: material-3` → vocabulário M3
- `system: tailwind` → vocabulário Tailwind
- `system: minimal` → vocabulário shadcn HSL
- `system: <custom>` → use o vocabulário declarado no DESIGN.md

Gere `specs/{spec-id}/prototype/index.html`:

1. **Estrutura SPA single-file** — `<header>` com tabs (uma por estado) + `<main>` com `<section class="state">`
2. **CSS embarcado** — copie os tokens do `.sdd/DESIGN.md` verbatim no `:root`
3. **Acessibilidade obrigatória** — contraste 4.5:1, touch targets 48dp, focus indicators, `lang="pt-BR"`
4. **Estados interativos stubados** — `onclick` troca classe ativa; sem fetch, sem framework JS
5. **Mobile-first** — breakpoints conforme o preset declarado

#### Regras desta fase

- **Single-file.** Tudo embarcado: HTML + CSS + JS num único `index.html`. Roda do file://.
- **Não use framework CSS.** CSS vanilla com variáveis.
- **Tokens, não cores hardcoded.** Toda cor vem de variável CSS do DESIGN.md.
- **Conteúdo de exemplo realista** — mas sem dados sensíveis.

---

## Fase 3 — Checklist de validação

Gere `specs/{spec-id}/prototype/README.md`:

```markdown
# Protótipo — {spec-id}

> Abra `index.html` em qualquer browser. Sem build, sem servidor.

## Mapa Cenário BDD ↔ Tab do protótipo

| Cenário BDD | Tab | Estado representado |
|-------------|-----|---------------------|
| Cenário 1 — ... | `form / vazio` | … |

## Checklist de validação (cliente)

- [ ] Estado 1: descrição do que deve aparecer
- [ ] Estado 2: ...

## O que NÃO está no protótipo (intencional)

- Comportamento real (sem backend; cliques mudam estado visual apenas)
- Validações de servidor
- Animações complexas
```

---

## Fase 4 — Encerramento

Após aprovação, **encerre** com:

> ✅ Protótipo gerado em `specs/{spec-id}/prototype/index.html` ({N} estados, baseado em {M} cenários BDD). Apresente ao cliente — abre direto no browser. Quando aprovado, rode `/implement {spec-id}`.

---

## Output

```
specs/{spec-id}/
└── prototype/
    ├── index.html     ← SPA single-file, navegável, acessível
    └── README.md      ← mapa cenário ↔ tab + checklist
```

## Regras

- **Não substitui `.sdd/DESIGN.md`.** O protótipo consome tokens; quem define é o DESIGN.md.
- **Não é gate.** Ausência de protótipo não bloqueia `/implement`.
- **Não regenere protótipos aprovados sem perguntar.**
- **Snapshot, não fonte viva.** `/implement` lê como referência — código é a verdade final.
- **Greenfield** — pode propor componentes novos.
- **Brownfield** — respeite componentes em uso; divergências viram ADR.
- **Pular quando:** spec trivial (1 cenário, 1 estado). Registre em tasks.md: *"Protótipo dispensado."*
