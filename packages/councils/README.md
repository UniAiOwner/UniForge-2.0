# Councils (`packages/councils`)

Unified Sovereign Councils Pillar for UniForge 2.0, consolidating:
- **Specialists & Structural Scanners** (`councils.specialists`): Python AST, Kotlin/Multi-language structural rules (`ast-grep`/`tree-sitter` adapter + offline fallback), Semgrep OSS local taint, Secret & OSV-Scanner supply-chain checks, Z3 formal invariants, and Opengrep inter-file taint (zero JVM).
- **Deliberation & MCTS** (`councils.deliberation`): The 5 Living Councils, Monte Carlo Tree Search (UCT) trajectory planner, and `UniCortexFrontalLobe` executive coordinator.
- **Sandbox PoC Verifier** (`councils.verifier`): Adversarial `UniExec` Bubblewrap PoC verification to filter false positives and prove reproducibility.

## Standalone Verification

```bash
PYTHONPATH=packages/councils/src pytest packages/councils/tests -q
ruff check --select E9,F63,F7,F82 packages/councils/src packages/councils/tests
```
