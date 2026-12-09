# Getting started

## Requirements

The root project metadata declares Python `>=3.11`. The hardened UniExec backend is Linux-specific and requires Bubblewrap, libseccomp and delegated cgroup v2 controllers. Read the [Security model](security.md) before running untrusted code.

## Clone and create an environment

```bash
git clone https://github.com/UniAiOwner/UniForge-2.0.git
cd UniForge-2.0

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all]"
```

The root project's `[all]` extra declares optional packages; it does not provision OS-level sandbox dependencies. For development against local source packages, inspect each package's `pyproject.toml` and install local package directories editable as appropriate.

## Check the installation

```bash
uniforge --help
uniforge doctor
uniforge status
```

Use `uniforge doctor` to inspect runtime readiness. Do not infer that sandbox execution is available merely because the CLI installed successfully.

## Run tests

```bash
uniforge test
```

For direct repository validation, use the package-specific commands and CI workflows. Full UniExec live-kernel tests require correctly delegated cgroup v2; portable CI may gate those tests when the host cannot provide the required kernel facilities.

## Activate a workspace carefully

```bash
uniforge activate
```

Review the target workspace, active task state and policy constraints before allowing agent writes. Keep credentials and production data outside disposable test workspaces.

## Installation notes

- Root project versioning is independent from component package versions.
- The root `[all]` extra is not a substitute for OS-level dependencies.
- Offline wheelhouse commands should be checked against current package metadata before air-gapped deployment.

Next: [Architecture](architecture.md) · [Workflow](workflow.md) · [Security](security.md)
