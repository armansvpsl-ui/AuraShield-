# Task result contract

The Inspector uses exactly five terminal task states:

- **PASS** — the task ran and its result was explicitly verified. A PASS input must include `verified: true`.
- **FAIL** — the task ran and verification found a failure.
- **BLOCKED** — the task could not run because a capability, permission, dependency, or approved backend was unavailable. A reason is mandatory.
- **NOT_RUN** — the task was planned but did not execute.
- **CANCELLED** — execution was deliberately stopped.

## Aggregate rules

The run summary is conservative and deterministic:

1. Any FAIL makes the aggregate FAIL.
2. Otherwise any BLOCKED makes it BLOCKED.
3. Otherwise any CANCELLED makes it CANCELLED.
4. Otherwise any NOT_RUN (or an empty task list) makes it NOT_RUN.
5. Only an all-PASS non-empty set can produce aggregate PASS.

An aggregate PASS is therefore impossible when any task was skipped, blocked, cancelled, failed, or absent. These states must be preserved in the evidence library and final report.
