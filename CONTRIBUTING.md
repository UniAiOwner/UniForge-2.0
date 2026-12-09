# Contributing to UniForge

Thanks for your interest in UniForge. Contributions should improve correctness, safety, clarity or maintainability without expanding the system unnecessarily.

## Before opening a change

1. Read the [architecture guide](docs/architecture.md) and [security model](docs/security.md).
2. Search existing issues and code before creating a new abstraction or subsystem.
3. State the problem, expected behavior, acceptance criteria and affected boundaries.
4. Prefer a small reproducible fix over a broad rewrite.

## Engineering expectations

- Preserve package boundaries and Clean Architecture.
- Keep UniVerify evidence decisions, UniGov policy decisions and UniReview quality assessments separate.
- Fail closed when a required security boundary cannot be established.
- Avoid host fallbacks that bypass sandbox guarantees.
- Add adversarial tests for security-sensitive path, permission, replay, concurrency and rollback changes.
- Reuse trusted shared analyzers instead of introducing duplicate parsers.
- Treat unknown or unmeasured behavior as unknown; never invent confidence or benchmarks.
- Avoid score-chasing changes, cosmetic wrappers and unnecessary abstractions.

## Local checks

From an activated development environment:

```bash
ruff check .
pytest packages -q --tb=short
uniforge doctor
```

The full UniExec live-kernel tests require privileged Linux cgroup v2 delegation. Record environment-dependent skips accurately; do not weaken production fail-closed behavior to satisfy restricted CI runners.

## Pull request checklist

- [ ] Problem and acceptance criteria are clear.
- [ ] Change is scoped and does not alter unrelated state.
- [ ] Relevant unit, integration and adversarial tests are included.
- [ ] Ruff and `git diff --check` pass.
- [ ] Security and rollback implications are documented.
- [ ] User-facing docs reflect actual behavior.
- [ ] Evidence includes exact commands, environment and result.
- [ ] No credentials, private data or production database contents are included.

## Review and release

Passing tests are necessary evidence, not automatic release approval. Sensitive operations and production key provisioning require explicit authorization.
