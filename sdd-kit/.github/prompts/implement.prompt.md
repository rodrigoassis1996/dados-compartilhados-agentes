---
description: TDD a partir da spec BDD aprovada + sync automático (sensor) — RED → GREEN → REFACTOR por cenário.
agent: agent
model: Claude Sonnet 4
argument-hint: story-id
---

# /implement — TDD + Sensor sync (Engineer & QA)

TDD a partir da spec BDD + sync automático ao final (sensor).

> O harness do Craft.ai opera em duas camadas:
> - **Guia** (spec) — define o comportamento esperado
> - **Sensor** (sync) — garante que spec e código andam juntos
>
> O `/implement` integra ambas: consome a spec como guia e executa sync como sensor ao final.

## Pré-condições

Antes de qualquer ação, leia (silenciosamente, só comente se ausente):

- [.sdd/CONSTITUTION.md](../../.sdd/CONSTITUTION.md)
- [.sdd/PROJECT-CONSTITUTION.md](../../.sdd/PROJECT-CONSTITUTION.md)
- [.sdd/PLAYBOOK.md](../../.sdd/PLAYBOOK.md) — consulte patterns de teste no RED, refactorings no REFACTOR
- [.sdd/memory/PROJECT.md](../../.sdd/memory/PROJECT.md)
- `specs/{story-id}/` — todos os artefatos (spec.bdd.md, blueprint, prototype se existir)
- Observe o código existente

### Process guard: spec BDD obrigatória

Identifique a `{story-id}` a partir do prompt do usuário ou do nome da branch atual (padrões: `STORY-NNN`, `US-NNN`, `ISSUE-NNN`, `[A-Z]+-NNN`).

Cheque se `specs/{story-id}/spec.bdd.md` existe **e contém pelo menos um `Scenario:`**:

- **Spec presente**: fluxo padrão — prossiga com TDD.
- **Spec ausente** (fluxo "Jira/Azure story"): permitido — avise ao usuário:

  > ⚠️ Fluxo Jira/Azure detectado: spec BDD ausente para `{story-id}`. Implementação seguirá a partir dos critérios de aceite. Ao concluir, o sensor sync gerará a `spec.bdd.md` automaticamente a partir do código.

  Aplique TDD normalmente. O sensor criará a spec retroativamente no final.

Aplique também as regras de [implementation.instructions.md](../instructions/implementation.instructions.md), que dispara em `src/**` e `tests/**`.

---

## Ciclo para CADA cenário

```
🔴 RED      — teste baseado no Given/When/Then. DEVE falhar.
🟢 GREEN    — mínimo para passar. KISS. Sem antecipar.
🔄 REFACTOR — SOLID + DRY. Todos os testes DEVEM passar.
```

Ordem: happy path → edge cases → error cases. **Não avance sem o anterior verde.**

Se a spec não cobre algo: PARE, informe, proponha cenários (não os escreva sozinho — isso é Three Amigos).

Se `specs/{story-id}/prototype/index.html` existir: use como referência visual.

### Fixtures de teste

Para cada fixture nova, inclua bloco `_meta` rastreando a spec:

```json
{
  "_meta": {
    "story": "STORY-NNN",
    "scenario": "Nome do cenário Gherkin"
  },
  "...": "dados da fixture"
}
```

---

## Sensor — Sync automático (pós-TDD)

> Ao concluir todos os cenários, o sensor é ativado automaticamente. Não precisa de invocação manual.

### Fluxo padrão (spec existia):

1. Compare `specs/{story-id}/spec.bdd.md` com os testes implementados
2. Verifique mapeamento: cada cenário BDD → pelo menos um teste
3. Se blueprint existe: valide que o fluxo implementado corresponde
4. Se houve divergência:
   - Cenário implementado diferente da spec → atualize `spec.bdd.md`
   - Cenário adicionado durante TDD → adicione à spec
   - Blueprint desatualizado → atualize `blueprint.mermaid`

### Fluxo "Jira/Azure" (spec ausente):

1. Analise os testes implementados e o código produzido
2. **Gere** `specs/{story-id}/spec.bdd.md` com cenários derivados do código
3. Gere `specs/{story-id}/story.md` se não existir
4. Apresente a spec gerada para aprovação

### Resultado do sensor:

```
Sensor sync — {story-id}

✅ Cenários alinhados: N/N
📝 Ajustes na spec: [lista se houver]
🔄 Blueprint atualizado: sim/não

Status: spec e código sincronizados ✓
Próximo passo: /review para validação contra spec + OWASP Top 10
```

---

## Pós-execução

Se decisão arquitetural surgir durante o ciclo (mudança de padrão, nova dependência, breaking change): proponha `docs/adr/ADR-{NNN}.md` antes de encerrar.
