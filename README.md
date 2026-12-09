# AuraShield Inspector Core

A Docker-independent inspection core. Native Local is the default backend for safe, read-only checks; Docker and future isolated workers are optional adapters.

## Current scope

- Deterministic backend selection from declared task capabilities.
- Conservative Native Local workspace inventory (no project code execution).
- Symlink rejection and bounded file/byte inventory.
- Append-only JSONL evidence records with a SHA-256 hash chain.
- Explicit PASS/BLOCKED semantics; a missing Docker daemon cannot be reported as a successful container test.

## Run the authored tests

Requires Node.js 20 or newer:

```sh
npm test
```

No dependencies are required.

## Safety boundary

Native Local is not a security sandbox. This initial backend inventories files only; it does not run arbitrary build scripts or generated code. Project-code execution requires explicit task approval and a suitable isolated backend. Docker is not VM-grade isolation and privileged Docker must not be used for untrusted workloads.

## Current verification status

The initial modules and tests have been committed on `feature/native-execution-backend`. Tests are authored but have **not yet been executed in a trusted runtime**. No Docker daemon/container test, deployment, paid service, or CI pipeline has been run.

See [the execution backend architecture](docs/architecture/execution-backend-manager.md) for the selection contract, evidence schema, safety requirements, and delivery gates.


## Integrated Python LocalCI baseline

The Android/Termux-friendly integrated Inspector release is maintained as the Python standard-library package documented in [the integration baseline](docs/architecture/python-localci-integration.md). The JavaScript backend-manager modules in this branch remain an experimental parallel contract and are not yet the full Inspector implementation. The integrated Python v0.2.1 package has 14 passing unit tests and successful synthetic CLI smoke tests in the development workspace; actual Termux device verification remains pending.
