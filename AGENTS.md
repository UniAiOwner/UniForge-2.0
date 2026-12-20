# UniForge 2.0 Repository Engineering Standards

## Mandatory README-After-Improvement Invariant
After **any** feature addition, architectural refactor, bug fix, or release gate closure in this repository:
1. **Update Root Documentation**: Update [README.md](README.md) with any changed metrics, CLI commands, capabilities, or release status.
2. **Update Affected Pillar & Sub-Module READMEs**: Every pillar package (`packages/*/README.md`), core orchestrator directory (`src/uniforge/`), and every Python sub-module directory containing `.py` sources must maintain an accurate, honest `README.md` describing:
   - What is **actually implemented and verified** (with exact symbol/file names and test suites),
   - Any **environment gates, external dependencies, or explicit limitations** (no marketing fluff or overclaiming),
   - Direct relative links to sibling/child modules and relevant test suites.
3. **Verify Before Push**: Run `uniforge evolve docs --strict` to confirm 100% README coverage and zero broken relative links, alongside `ruff check` and `pytest`.
