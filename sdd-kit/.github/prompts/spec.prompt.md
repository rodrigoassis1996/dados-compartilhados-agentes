---
description: Captura → análise → planejamento (/plan automático). Para na spec BDD aprovada — não implementa.
agent: agent
model: Claude Opus 4
argument-hint: story-id ou descrição da feature
---

# /spec — Especificação (Produto & Design)

Captura → análise estratégica (automática) → planejamento (`/plan` automático). Para na spec BDD aprovada — **não implementa**.

> O `/analyze` é executado automaticamente na Fase 2 — não precisa ser chamado separado.
> O `/plan` é invocado automaticamente na Fase 3 — materializa story + spec.bdd + blueprint + tasks.
> Implementação fica para o `/implement` (TDD + sensor sync), com a spec como contrato de entrada.

## Pré-condições

### Leituras obrigatórias

Antes de qualquer ação, leia (silenciosamente, só comente se ausente):

- [.sdd/CONSTITUTION.md](../../.sdd/CONSTITUTION.md)
- [.sdd/PROJECT-CONSTITUTION.md](../../.sdd/PROJECT-CONSTITUTION.md)
- [.sdd/STACK.md](../../.sdd/STACK.md)
- [.sdd/PLAYBOOK.md](../../.sdd/PLAYBOOK.md)
- [.sdd/memory/PROJECT.md](../../.sdd/memory/PROJECT.md)
- [.sdd/memory/DOMAIN.md](../../.sdd/memory/DOMAIN.md)
- [.sdd/memory/DECISIONS.md](../../.sdd/memory/DECISIONS.md)

Se a feature vem de uma discovery, leia também `.discovery/{DISC-ID}/`.

---

## Fase 1 — Captura

1. Crie `specs/{story-id}/story.md` com persona, ação, benefício (referencie o discovery se existir)
2. Liste critérios de aceite verificáveis
3. **PARE**: "Critérios OK? Posso avançar?"

## Fase 2 — Análise estratégica (auto-invocada)

> Equivale ao antigo `/analyze` — agora é parte integral do `/spec`.

A partir da descrição da feature e dos critérios de aceite:

1. **Scan de código relevante** — módulos, classes e funções afetadas; dependências; padrões em uso
2. **Análise de domínio** — conceitos existentes vs novos; regras de negócio
3. **Direção estratégica** — abordagem, pattern adequado, fronteiras de escopo
4. **Riscos e edge cases** — performance, concorrência, breaking changes; cenários de borda

Salve como `specs/{story-id}/analysis.md`.

> Se a feature é simples (1 módulo, sem dependências, área conhecida): resuma em 3-5 linhas no chat e avance direto sem gerar `analysis.md`.

**PARE**: "Análise OK? Riscos aceitáveis? Posso planejar a spec BDD?"

## Fase 3 — Planejamento (`/plan` automático)

> O `/plan` é invocado automaticamente — não precisa ser chamado à parte. A análise da Fase 2 alimenta o planejamento.

Execute o `/plan` para a story, materializando:

1. `specs/{story-id}/story.md` — persona, ação, benefício, critérios de aceite (consolida a Fase 1)
2. `specs/{story-id}/spec.bdd.md` — cenários happy path, edge cases, error cases (cada cenário independente, determinístico, verificável)
3. Se fluxo > 2 passos: `specs/{story-id}/blueprint.mermaid`
4. Se decisão arquitetural: `docs/adr/ADR-{NNN}.md`
5. `specs/{story-id}/tasks.md` — tasks ordenadas

**PARE**: "Spec e tasks OK? Posso passar para o `/implement`?"

> Se a spec tem cenários de UI: sugira `/prototype {story-id}` antes de implementar.

---

## Encerramento

A spec é o contrato de entrada do Engineer & QA. Ao aprovar:

```
Spec pronta — {story-id}

📄 Artefatos: story.md · spec.bdd.md · [blueprint.mermaid] · [analysis.md] · tasks.md
🧪 Cenários BDD: N (happy path · edge cases · error cases)

Próximo passo: /implement {story-id} (TDD + sensor sync)
```
