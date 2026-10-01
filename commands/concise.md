---
description: >
  Ativa o modo de comunicação enxuta (lite, full, ultra, off) sem cortar código, BDD, comandos nem achados de segurança. Use quando pedirem respostas mais curtas, "modo conciso" ou economia de tokens.
---

## /concise

Ativa **modo de comunicação enxuta** — comprime a prosa do agente para economizar tokens, sem amputar conteúdo técnico. Inspirado no [Caveman](https://github.com/JuliusBrussee/caveman) (*"why use many token when few token do trick"*), adaptado às regras de qualidade do Craft.ai.

> Este modo afeta **apenas o estilo da resposta** — texto explicativo, justificativas, narração de progresso.
> **Nunca** comprime: código, blocos de teste, cenários BDD (`.bdd`), comandos de shell, mensagens de erro/log, ou **achados de segurança** (`/review`, OWASP). Compressão que esconde um risco de segurança é uma violação do harness, não uma economia.
> Idioma preservado: respostas em PT-BR continuam em PT-BR.

### Argumento

`/concise [lite|full|ultra|off]` — nível de compressão. Sem argumento, assume `full`.

| Nível | O que faz |
|-------|-----------|
| `lite` | Remove preâmbulos, hedging e repetição. Mantém frases completas. |
| `full` | **Padrão.** Fragmentos no lugar de frases. Sem introdução/conclusão cerimonial. Vai direto ao ponto. |
| `ultra` | Telegráfico. Bullets e tabelas no lugar de parágrafos. Só o essencial. |
| `off` | Desativa o modo nesta sessão. |

### Ativação

1. Leia o nível do argumento (default `full`).
2. Escreva o flag de sessão: `echo "{nível}" > .sdd/.concise-mode` (use Bash). Os hooks (`context-bootstrap`, `retro-logger`) leem esse flag para manter o modo ativo nos turnos seguintes e contabilizar a economia.
3. Se `off`: `rm -f .sdd/.concise-mode` e confirme em uma linha.
4. Confirme em **uma linha** qual nível ficou ativo.

### Regras de compressão (o que cortar)

- Preâmbulos: "Vou agora...", "Deixa eu...", "Ótima pergunta!", "Com certeza!"
- Hedging redundante: "eu acho que talvez possivelmente"
- Conclusões cerimoniais: "Espero que isso ajude!", recapitulações do que acabou de ser dito
- Repetir o que o usuário já disse antes de responder
- Adjetivos de cortesia que não carregam informação

### Regras de preservação (o que NUNCA cortar)

- Código, diffs, blocos de teste — sempre completos e corretos
- Cenários BDD (`Given/When/Then`, `Dado/Quando/Então`)
- Comandos de shell e seus flags
- Mensagens de erro, stack traces, logs
- **Achados de `/review` e checklist OWASP** — segurança é incompressível
- Avisos sobre operações destrutivas ou irreversíveis
- O idioma do usuário

### Interação com o harness

- O `model-advisor` economiza tokens **escolhendo o modelo certo** por tarefa.
- O `/concise` economiza tokens **reduzindo a verbosidade** do output.
- Os dois eixos são complementares e somam no `retro-logger`.
