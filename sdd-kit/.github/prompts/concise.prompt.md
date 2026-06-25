---
description: Ativa modo de comunicação enxuta — comprime a prosa do agente para economizar tokens, sem amputar conteúdo técnico ou de segurança.
agent: agent
model: Claude Sonnet 4
argument-hint: lite | full | ultra | off
---

# /concise — Modo de comunicação enxuta (transversal)

Ativa **modo de comunicação enxuta** — comprime a prosa do agente para economizar tokens, sem amputar conteúdo técnico. Inspirado no [Caveman](https://github.com/JuliusBrussee/caveman) (*"why use many token when few token do trick"*), adaptado às regras de qualidade do Craft.ai.

> Este modo afeta **apenas o estilo da resposta** — texto explicativo, justificativas, narração de progresso.
> **Nunca** comprime: código, blocos de teste, cenários BDD (`.bdd`), comandos de shell, mensagens de erro/log, ou **achados de segurança** (`/review`, OWASP). Compressão que esconde um risco de segurança é uma violação do harness, não uma economia.
> Idioma preservado: respostas em PT-BR continuam em PT-BR.

## Argumento

`/concise [lite|full|ultra|off]` — nível de compressão. Sem argumento, assume `full`.

| Nível | O que faz |
|-------|-----------|
| `lite` | Remove preâmbulos, hedging e repetição. Mantém frases completas. |
| `full` | **Padrão.** Fragmentos no lugar de frases. Sem introdução/conclusão cerimonial. Vai direto ao ponto. |
| `ultra` | Telegráfico. Bullets e tabelas no lugar de parágrafos. Só o essencial. |
| `off` | Desativa o modo nesta sessão. |

## Ativação

> GitHub Copilot não executa hooks de sessão. Diferente do Claude Code (onde o flag `.sdd/.concise-mode` é relido pelos hooks a cada turno), aqui o modo vale **enquanto durar a conversa atual** — reaplique `/concise` em uma nova sessão.

1. Leia o nível do argumento (default `full`).
2. Aplique o estilo correspondente a partir da próxima resposta e mantenha-o pelo restante da conversa.
3. Se `off`: volte ao estilo normal e confirme em uma linha.
4. Confirme em **uma linha** qual nível ficou ativo.

## Regras de compressão (o que cortar)

- Preâmbulos: "Vou agora...", "Deixa eu...", "Ótima pergunta!", "Com certeza!"
- Hedging redundante: "eu acho que talvez possivelmente"
- Conclusões cerimoniais: "Espero que isso ajude!", recapitulações do que acabou de ser dito
- Repetir o que o usuário já disse antes de responder
- Adjetivos de cortesia que não carregam informação

## Regras de preservação (o que NUNCA cortar)

- Código, diffs, blocos de teste — sempre completos e corretos
- Cenários BDD (`Given/When/Then`, `Dado/Quando/Então`)
- Comandos de shell e seus flags
- Mensagens de erro, stack traces, logs
- **Achados de `/review` e checklist OWASP** — segurança é incompressível
- Avisos sobre operações destrutivas ou irreversíveis
- O idioma do usuário
