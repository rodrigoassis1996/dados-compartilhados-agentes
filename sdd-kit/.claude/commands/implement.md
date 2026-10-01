---
description: >
  TDD cenário a cenário a partir da spec BDD aprovada, com sync automático ao final (sensor). Use quando a spec estiver aprovada e faltar código, ou quando disserem "implementar a story" ou "rodar o TDD".
---

## /implement

TDD a partir da spec BDD + sync automático ao final (sensor).

> O harness do Craft.ai opera em duas camadas:
> - **Guia** (spec) — define o comportamento esperado
> - **Sensor** (sync) — garante que spec e código andam juntos
>
> O `/implement` integra ambas: consome a spec como guia e executa sync como sensor ao final.

### Contexto

1. `.sdd/CONSTITUTION.md`
2. `.sdd/PROJECT-CONSTITUTION.md`
3. `.sdd/PLAYBOOK.md` — consulte patterns de teste no RED, refactorings no REFACTOR
4. `.sdd/memory/PROJECT.md`
5. `specs/{story-id}/` — todos os artefatos (spec.bdd.md, blueprint, prototype se existir)
6. Observe o código existente

### Ciclo para CADA cenário

```
🔴 RED      — teste baseado no Given/When/Then. DEVE falhar.
🟢 GREEN    — mínimo para passar. KISS. Sem antecipar.
🔄 REFACTOR — SOLID + DRY. Todos os testes DEVEM passar.
```

Ordem: happy path → edge cases → error cases. Não avance sem o anterior verde.

Se a spec não cobre algo: PARE, informe, proponha cenários.

Se `specs/{story-id}/prototype/index.html` existir: use como referência visual para componentes e estados — mas o código de produção é a verdade final.

### Sensor — Sync automático (pós-TDD)

> Ao concluir todos os cenários, o sensor é ativado automaticamente.

1. Compare `specs/{story-id}/spec.bdd.md` com os testes implementados
2. Verifique mapeamento: cada cenário BDD → pelo menos um teste
3. Se blueprint existe: valide que o fluxo implementado corresponde
4. Se houve divergência:
   - Cenário implementado diferente da spec → atualize `spec.bdd.md`
   - Cenário adicionado durante TDD (edge case descoberto) → adicione à spec
   - Cenário da spec não implementado → alerte e pergunte se deve implementar ou remover da spec
   - Blueprint desatualizado → atualize `blueprint.mermaid`

Apresente o resultado do sensor:

```
Sensor sync — {story-id}

✅ Cenários alinhados: N/N
📝 Ajustes na spec: [lista se houver]
🔄 Blueprint atualizado: sim/não

Status: spec e código sincronizados ✓
Próximo passo: /review para validação contra spec + OWASP Top 10
```

### Fluxo "Jira/Azure" (spec ausente)

Se `specs/{story-id}/spec.bdd.md` não existe (story já refinada externamente):

1. Avise: *"Fluxo Jira/Azure: spec BDD ausente. Implementação seguirá a partir dos critérios de aceite."*
2. Aplique TDD normalmente baseado nos ACs da story
3. Ao final, o sensor **gera** a `spec.bdd.md` a partir do código implementado (modo Código → Spec)
4. Apresente a spec gerada para aprovação
5. Se `.sdd/.pending-sync` existir, **remova o arquivo agora** — o sync que ele aguardava acabou de rodar (passo 3). É este passo que libera o `/review`, já que não existe mais um comando `/sync` manual para o usuário digitar.

> Neste fluxo, o sensor cria a spec retroativamente — garantindo que a documentação existe para futuras iterações.
