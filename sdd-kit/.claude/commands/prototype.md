---
description: >
  Gera protótipo HTML navegável a partir da spec BDD aprovada, só quando o fluxo tem UI. Use entre /spec e /implement, para validar com o cliente, ou quando disserem "protótipo" ou "mockup navegável".
---

## /prototype

Gera um **protótipo HTML estático navegável** a partir de uma spec aprovada — para validação visual com o cliente **antes** de o engineer começar o TDD. Vive entre `/spec` e `/implement` como fase **opcional e condicional**.

> Este comando é para **Produto & Design**, após `/spec` e antes de `/implement`.
> Protótipo não é UI final — é uma representação navegável dos cenários BDD para alinhar **fluxo + estados visuais** antes do código. O design real continua emergindo no `/implement` consumindo `.sdd/DESIGN.md`.
> Se a spec não tem cenários de UI (backend puro, CLI, integração), o comando **pula** automaticamente.

### Contexto

1. `.sdd/PROJECT-CONSTITUTION.md` — leia §0 (modo do projeto: greenfield/brownfield muda o que reusar)
2. `.sdd/DESIGN.md` — **obrigatório.** Sem design tokens (cores, tipografia, shape, touch targets), o protótipo fica genérico. Em brownfield, releia para refletir o sistema visual existente
3. `specs/{id}/story.md` — persona e valor do que está sendo prototipado
4. `specs/{id}/spec.bdd.md` — fonte dos cenários (cada cenário vira uma tab/estado)
5. `specs/{id}/blueprint.mermaid` (se existir) — referência de fluxo
6. `.discovery/{DISC-ID}/user_flow.mermaid` (se existir e estiver linkado na story) — referência de processo

### Argumento

`/prototype {spec-id}` onde `{spec-id}` é o `NNN-slug` da spec já criada por `/spec`. Se o usuário omitir, infira do nome da branch atual (`grep -oE '[0-9]{3}-[a-z0-9-]+'`). Se ainda assim ambíguo, pergunte.

Valide antes de prosseguir: `specs/{spec-id}/spec.bdd.md` precisa existir e ter pelo menos um `Scenario:`. Se não tem, **PARE**: *"Spec `{spec-id}` ainda não tem cenários BDD. Rode `/spec {spec-id}` para criar antes do protótipo."*

---

### Fase 0 — Detecção condicional (UI vs não-UI)

> Espelha a Fase 4 condicional do `/discover`. Sem UI, não tem o que prototipar.

Leia `specs/{spec-id}/spec.bdd.md` e `specs/{spec-id}/story.md`. Procure marcadores de UI em **cenários BDD ou ACs**:

- Verbos de interação: *clica*, *seleciona*, *digita*, *arrasta*, *toca*, *navega*, *abre*, *fecha*
- Substantivos de tela: *tela*, *página*, *modal*, *dialog*, *drawer*, *form*, *campo*, *botão*, *lista*, *card*, *menu*, *toast*, *banner*
- Verbos de percepção: *vê*, *aparece*, *exibe*, *mostra*, *destaca*, *esconde*

**Heurística:** se 2+ marcadores aparecem em pelo menos um cenário, há UI relevante. Senão, não há.

**Sem UI detectada** → **PARE** e encerre:

> ⏭️ Spec `{spec-id}` sem cenários de UI detectados. Protótipo não se aplica (é backend/CLI/integração). Próximo passo: rode `/implement {spec-id}` — com supervisão — ou `/goal {spec-id}` — sem supervisão.

**Com UI detectada** → segue para Fase 1.

---

### Fase 1 — Mapa de telas e estados (conversacional)

> Não peça pro usuário preencher template em branco. Proponha um primeiro mapa e itere.

Releia cada cenário BDD e derive um mapa **tela → estado**. Exemplo:

```
Cenário 1 (registrar transação válida)       → tela: form-criar   / estado: vazio + sucesso
Cenário 2 (rejeitar valor negativo)           → tela: form-criar   / estado: erro inline
Cenário 3 (rejeitar categoria inexistente)    → tela: form-criar   / estado: erro dropdown
Cenário 4 (listar transações do mês)          → tela: lista        / estado: cheia + vazia
```

Mostre o mapa e pergunte: *"Esse mapa cobre os estados visíveis? Falta algum loading, vazio, ou edge case visual?"*

Itere até o usuário aprovar. **PARE** com confirmação explícita antes da Fase 2.

#### Regras desta fase

- **Uma tela pode ter múltiplos estados** — não crie tela nova para cada estado da mesma view. `form-criar` com estados `vazio`, `preenchido`, `erro-valor`, `erro-categoria`, `sucesso` é uma tela só.
- **Estados implícitos contam.** Loading e empty state quase sempre faltam na spec — pergunte explicitamente.
- **Máximo ~10 estados totais.** Se ultrapassa, a spec provavelmente está cobrindo 2 features. Sugira quebrar.

---

### Fase 2 — Geração do HTML

Carregue `.sdd/DESIGN.md` e **leia o YAML header primeiro** — o campo `system:` determina o vocabulário de tokens. Valide:

- `system: unset` → **PARE**: *"Design system não resolvido. Rode `/init` (greenfield) ou `/brownfield` (existente) para escolher um preset antes do `/prototype`."*
- `system: material-3` → vocabulário M3 (`--md-sys-color-primary`, `--md-sys-typescale-body-large`, `--md-sys-shape-corner-medium`)
- `system: tailwind` → vocabulário Tailwind (`--primary`, `--accent-500`, `--text-base`, `--rounded-md`)
- `system: minimal` → vocabulário shadcn HSL (`hsl(var(--primary))`, `var(--radius)`, `--text-base`)
- `system: <custom>` (override) → use o vocabulário declarado no DESIGN.md exatamente como está

Carregue o template `.sdd/templates/prototype/index.html.template`.

Gere `specs/{spec-id}/prototype/index.html`:

1. **Estrutura SPA single-file** — `<header>` com tabs (uma por estado do mapa) + `<main>` com `<section class="state">` para cada estado. Mesmo padrão da [presentation.html](presentation.html) raiz do harness-claude (tabs com `data-state`, keyboard nav, footer-nav).
2. **CSS embarcado** — **copie os tokens do `.sdd/DESIGN.md` verbatim** (são hex/HSL pré-resolvidos por `/init` ou `/brownfield`). Não traduza entre presets, não invente token novo. O bloco `:root` do HTML deve conter os mesmos valores que estão no DESIGN.md.
3. **Acessibilidade obrigatória** — contraste mínimo 4.5:1, touch targets 48dp (44px), focus indicators visíveis, `lang="pt-BR"`, `<meta viewport>`.
4. **Estados interativos stubados** — `onclick` troca classe ativa; **sem fetch, sem JS framework, sem backend**. Mostrar é mais importante que funcionar.
5. **Mobile-first** — breakpoints conforme o preset declarado: compact/medium/expanded (M3) ou sm/md/lg/xl/2xl (Tailwind/Minimal). Default mostra layout mobile, expande pra desktop via media query.

#### Regras desta fase

- **Single-file.** Tudo embarcado: HTML + CSS + JS num único `index.html`. Sem `<link rel="stylesheet">`, sem `<script src=>`. Roda direto do file:// sem build, sem servidor.
- **Não use Tailwind / framework CSS.** CSS vanilla com variáveis. Replicável em qualquer stack na hora do `/implement`.
- **Tokens, não cores hardcoded.** Toda cor vem de variável CSS espelhando `DESIGN.md`. Se a feature precisa de cor nova, levanta como pergunta — vira proposta de ADR ou amendment ao DESIGN.md, não improvisa.
- **Conteúdo de exemplo realista** — mas não use dados sensíveis nem nomes reais. Personas: "Maria Silva", "joão@example.com", valores fictícios.

---

### Fase 3 — Checklist de validação

Gere `specs/{spec-id}/prototype/README.md` a partir do template `.sdd/templates/prototype/README.md.template`:

```markdown
# Protótipo — {spec-id}

> Abra `index.html` em qualquer browser. Sem build, sem servidor.

## Mapa Cenário BDD ↔ Tab do protótipo

| Cenário BDD | Tab | Estado representado |
|-------------|-----|---------------------|
| Cenário 1 — registrar transação válida | `form-criar / vazio` | …  |
| …            | …   | … |

## Checklist de validação (cliente)

- [ ] `form-criar / vazio`: campos limpos, botão "Salvar" desabilitado
- [ ] `form-criar / erro-valor`: mensagem inline em vermelho abaixo do campo
- [ ] …

## O que NÃO está no protótipo (intencional)

- Comportamento real (sem backend; cliques mudam estado visual apenas)
- Validações de servidor (apenas validações visíveis ao usuário)
- Animações complexas (transições básicas só)
```

---

### Fase 4 — Encerramento (transição obrigatória)

Após aprovação do mapa + geração do HTML + checklist, **encerre** com:

> ✅ Protótipo gerado em `specs/{spec-id}/prototype/index.html` ({N} estados, baseado em {M} cenários BDD). Apresente ao cliente — abre direto no browser. Quando aprovado, rode `/implement {spec-id}` — com supervisão — ou `/goal {spec-id}` — sem supervisão. O `/implement` Fase 0 vai ler o protótipo como referência visual antes do TDD.

---

### Output

```
specs/{spec-id}/
└── prototype/                ← criado por /prototype
    ├── index.html            ← SPA single-file, navegável, acessível
    └── README.md             ← mapa cenário ↔ tab + checklist de validação
```

### Regras

- **Não substitui `.sdd/DESIGN.md`.** O protótipo **consome** os tokens de design; quem define o sistema visual continua sendo `DESIGN.md`.
- **Não é gate.** Ausência de protótipo não bloqueia `/implement` nem `git push`. É validação upstream opcional.
- **Não regenere protótipos aprovados sem perguntar.** Se `specs/{id}/prototype/index.html` existe e o cliente já validou, pergunte: *"Protótipo aprovado em {data}. Substituir, gerar variante (`v2`), ou cancelar?"*
- **Snapshot, não fonte viva.** `/implement` lê o protótipo como referência — mas o código de produção é a fonte da verdade final. Divergências entre protótipo e produto final viram ADR se forem decisões deliberadas.
- **Ajuste por modo do projeto:**
  - 🌱 **Greenfield** — protótipo estabelece convenções visuais junto com a primeira feature. Pode propor componentes novos.
  - 🏗️ **Brownfield** — releia `DESIGN.md` antes; respeite componentes/padrões em uso. Protótipo novo que diverge do sistema atual é sinal de drift — vira ADR.
- **Pular esta fase quando:** spec é trivial (1 cenário, 1 estado, ex.: "ao clicar no botão, abre link externo"). Registre em `specs/{id}/tasks.md`: *"Protótipo dispensado — feature visual trivial."*
