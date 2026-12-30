# Security boundary
This repository is a synthetic P0 lab and a reviewable standalone CLI, not an official LAIOS component or security sandbox.

Do not submit credentials, account data, real logs, Notion contents, production endpoints or actual device data. The CLI accepts only built-in fixture IDs and limited arguments. No external provider calls, model calls, arbitrary plugins, OS-command tools, actual write/egress adapters, or real Core authority.

The documented schema subset, fixture lifecycle, logical expiry, serialized quota, receipt chain and negative tests demonstrate only local fixture semantics. Hashes are consistency checks, not signatures. A tamper-evident chain with supplied anchor detects changes in that snapshot, not arbitrary forgery or durable state. The Python process is trusted and not sandboxed. A source file changed by someone with repo access can change code.

Report an issue with synthetic steps, expected/actual result, commit hash and relevant test IDs. Do not post sensitive data in a public issue. The owner has not granted a license or authorized a production release. Actual Core integration, independent security review, real leases, process isolation, credential handling, and live connection permissions remain NOT_RUN.
