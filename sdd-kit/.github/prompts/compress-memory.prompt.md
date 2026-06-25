---
description: Compacta os arquivos de memória do projeto (.sdd/memory/*.md) preservando todos os fatos e decisões — remove apenas redundância e prosa.
agent: agent
model: Claude Sonnet 4
argument-hint: arquivo (opcional, default: todos)
---

# /compress-memory — Compactação de memória (transversal)

Compacta os arquivos de memória do projeto (`.sdd/memory/*.md`) quando crescem, preservando **todos os fatos, decisões e fronteiras** — apenas removendo redundância e prosa. Inspirado no `/caveman-compress` do [Caveman](https://github.com/JuliusBrussee/caveman), adaptado para não perder contexto de domínio.

> A memória do Craft.ai é o que mantém o agente alinhado entre sessões. Memória inchada = contexto caro a cada injeção. Memória que perde um fato = drift de domínio.
> Este comando resolve o primeiro problema **sem causar** o segundo.

## Argumento

`/compress-memory [arquivo]` — caminho de um arquivo específico em `.sdd/memory/`. Sem argumento, analisa todos: `PROJECT.md`, `DOMAIN.md`, `DECISIONS.md`.

## Contexto

1. `.sdd/memory/PROJECT.md` — contexto do projeto
2. `.sdd/memory/DOMAIN.md` — entidades, fluxos, fronteiras
3. `.sdd/memory/DECISIONS.md` — decisões existentes

## Processo

Para cada arquivo alvo:

1. **Mede.** Conte linhas e caracteres antes (`wc -lc`).
2. **Inventaria fatos.** Liste internamente todo fato atômico: cada entidade, fluxo, fronteira, decisão, constraint, número, nome próprio. Esta é a lista que **não pode encolher**.
3. **Compacta a prosa.** Reescreva: parágrafos → bullets/tabelas, frases redundantes removidas, hedging cortado, listas longas em tabelas. Junte fatos relacionados.
4. **Verifica a integridade.** Confirme que cada fato do inventário (passo 2) ainda está presente. Se algum sumiu, **restaure**. Compressão nunca remove informação — só forma.
5. **Mede de novo** e mostre o ganho: `antes → depois (−N%)`.

## Regras

- **Nunca** remova: uma decisão, uma fronteira de domínio, um número, um nome de entidade, um link `[[...]]` ou referência a ADR/spec.
- **Pode** remover: introduções, transições, adjetivos, repetição, frases que só recontextualizam.
- Se um arquivo já está enxuto (< 50 linhas e sem redundância óbvia), **pule** e diga isso — não comprima por comprimir.
- Mostre o diff antes de gravar. Confirme com o usuário se a redução for > 40% (sinal de que pode ter cortado demais).

## Saída

Tabela final:

| Arquivo | Antes | Depois | Economia |
|---------|-------|--------|----------|
| DOMAIN.md | 180 linhas | 95 linhas | −47% |
