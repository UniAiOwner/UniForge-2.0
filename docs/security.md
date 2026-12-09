# Security model and operational boundaries

## Security posture

UniForge's security design emphasizes explicit authorization, fail-closed execution, scoped file access, evidence integrity and human control over sensitive actions.

## UniExec

The hardened Linux backend uses Bubblewrap and capability-based execution. Its documented goals include:

- Default-deny access for filesystem, network, process, environment and host integration capabilities.
- Workload resource controls through cgroup v2 and `RLIMIT_*`.
- Tamper-evident SQLite WAL HMAC hash-chain audit records with checkpoints.
- Failure closed when required Linux isolation or delegated cgroup v2 is unavailable.

### Host prerequisites

A Linux host must provide Bubblewrap, libseccomp and a delegated cgroup v2 parent with required controllers. UniExec does not alter systemd or host delegation to create these prerequisites.

### Known limitations

The package README documents:
- No Windows isolation backend; execution fails closed.
- No enforced cgroup `io.max` bandwidth/IOPS controls.
- The configured seccomp profile uses a strict syscall allowlist.
- Required Linux isolation may be unavailable on restricted/containerized environments.

## UniVerify attestation gate

The UV-C5 independent release audit reports technical hardening and clean-room independent verification, but the overall verdict is:

`CONDITIONAL / PENDING_C4_AC_03_PROD_KEY`

Production Ed25519 private-key provisioning was not executed. Explicit authorization, approved filesystem provisioning and subsequent verification remain required. Do not create or use production signing keys merely to make a demonstration pass.

## Threat-model discipline

Before deploying against sensitive code or data, assess:
- Host kernel and Bubblewrap trust.
- cgroup delegation and resource exhaustion.
- Workspace path, symlink and hardlink handling.
- Credential exposure and environment inheritance.
- Audit-store integrity, backup and restore.
- Operations requiring approval outside the sandbox.

This document is not a claim of formal certification for every deployment configuration.
