# Engineering workflow

This guide describes the intended governed workflow and separates it from the bounded demonstrations and tests that provide evidence.

## Lifecycle

1. **Task intake** — capture outcome, target repository, constraints and acceptance criteria.
2. **Context retrieval** — query UniMemory for relevant project facts and prior decisions.
3. **Capability routing** — use UniSkill discovery/trust/routing to identify suitable skills.
4. **Governance setup** — establish UniGov task state, ownership, dependency order and checkpoints.
5. **Plan and critique** — use Deliberation and specialist analysis to expose assumptions and risks.
6. **Bounded execution** — execute approved work through UniExec when isolation is required.
7. **Observe changes** — use UniWatch signals and UniBus coordination where integrated.
8. **Verify** — run applicable tests, static analysis, invariants and formal checks through UniVerify.
9. **Review quality** — assess engineering quality with UniReview; require approval before remediation.
10. **Human decision** — approve, hold, reject or authorize release according to policy.

## Failure path

```mermaid
flowchart TD
 A["Execute change"] --> B["Verify changed artifact"]
 B --> C{"Checks pass?"}
 C -->|No| D["Record findings and evidence"]
 D --> E{"Safe approved rollback/remediation?"}
 E -->|No| F["HOLD for human decision"]
 E -->|Yes| G["Apply minimal bounded action"]
 G --> B
 C -->|Yes| H["Quality review"]
 H --> I{"Policy and approval satisfied?"}
 I -->|No| F
 I -->|Yes| J["Complete / release"]
```

## UED-01 bounded demonstration

The UED-01 exercise was performed against an isolated temporary repository. It demonstrated a specific path through memory recall, skill routing, governance initialization, sandboxed execution, failed-edit rollback, a clean fix, multi-language static analysis, ephemeral test attestation and a human commit gate.

This is a bounded integration demonstration—not proof of arbitrary autonomous engineering across all project types.

## Operating principles

- Never turn an ambiguous task into an unbounded write operation.
- Bind verification to the exact artifact and relevant evidence.
- Keep rollback scoped to the task's own changes.
- Do not use a quality score as a substitute for tests or policy.
- Sensitive operations remain subject to explicit human authorization.
