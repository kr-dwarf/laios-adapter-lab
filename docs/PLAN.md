# P0 implementation plan / local completion evidence
| Step | Scope | Status |
|---|---|---|
| 0 | Shared input/source/output/error schema, conversion seam and fixed registry | Local implementation complete |
| 1 | AD87 malformed/timeout/unknown/tainted/forged source | Local implementation complete |
| 2a | AD36 test ID report, AD79 backup manifest, AD88 version change | Local implementation complete |
| 2b | AD15 outline, AD16 text search, AD17 hash, AD18 CSV, AD19 JSON, AD27 diff | Local implementation complete |
| 3 | AD13 file fixture, AD28 Git, AD32 GitHub, AD41 MCP, AD46 Notion, AD50 Drive, AD60 GridLock, AD61 PRIVON | Local implementation complete |
| 4 | 18 happy paths, 90 fault vectors, scope/budget/replay/taint/fixture audit | Local test suite complete |
| 5 | Public repository publication | Separate from local testing; verify on GitHub |

No further features beyond listed P0. AD01, AD02 and AD25 excluded. All nine prior HOLD candidates remain untouched (terminal runner, CI dispatch, mail reader, PostgreSQL read, agent bridge, external CLI runner, browser/computer use, remote SSH, webhook intake). No implementation or test integration with LAIOS Core/GUI. Actual application/source/remote/device verification NOT_RUN.

Validation in examples/test-run.txt: 39 unittest methods (including 18 happy-path subcases and 90 fault subcases; these are not 147 independent unittest methods). 90 fault results: 54 expected FAILED, 18 expected UNKNOWN, 18 expected UNTRUSTED_FIXTURE_RESULT. An expected simulated failure is a test pass, not a real operation success. Never equate test suite with project gate.

## Hardening checkpoint
- 39 original unittest IDs retained; 26 new tests, total 65 local. Exact 18 paths and 90 fault cases fixed.
- First CI on source commit 6a2db3e3d7ad05eabdc3f75502fb0b2aea96d8cf ran both Linux/Python 3.10 and Windows/Python 3.12 successfully ([run #1](https://github.com/kr-dwarf/laios-adapter-lab/actions/runs/52677762312)).
- Strengthened exact result shape, invalid JSON, source and error validation, synthetic receipt binding, scope rejection, test ID comparison and deterministic example reconciliation. Review can rerun without API calls. New remote revision is checked through CI separately; do not infer its status from run #1.

## Schema checkpoint
- Second CI on e81cc386c0c7faa29920f3c43bfc2741bf106d64 succeeded on Linux and Windows ([run #2](https://github.com/kr-dwarf/laios-adapter-lab/actions/runs/52677980261)).
- 65 hardened IDs retained plus original 39; 10 additional schema/manifest checks, total 75 local unittest methods. 18 adapters and 90 fault vectors unchanged.
- Added schema definitions and hash binding to manifest, fail closed if schema changes under an active fixture registration, and fourth checked example (schemas.json). No actual adapter, provider, package install, user data, write or egress functionality.
- CI remains a lab check, not an official LAIOS gate. Additional work beyond this fixed P0 scope requires a new decision.

## B0–B3 productization
See PRODUCTIZATION.md and RESEARCH.md for the complete planned stages. This increment implements nested fixture result validation, known schema subset checks, fixture digest binding, deterministic logical expiry/revocation, serialized mock quota handling, receipt hash chain, 29 authored alternate fixtures, 137 conformance vectors (18 normal + 90 fault + 29 alternates), and fixed 75 ID floor. Local tests: 109 methods; all passed; 5 deterministic example files reconciled. No package launch claim yet. Runtime/CI result for this revision must be checked independently.

## B4–B5 portable candidate
- 109 product contract test IDs retained; 7 package tests added, total 116. All release candidate IDs are pinned. CI and tools/verify.py reject missing IDs.
- tools/build.py produces a deterministic, standard-library portable zipapp with per-file SHA-256. tools/verify_package.py builds twice, verifies members and runs exact copy outside source tree with Python isolated mode. The CI checkout revision must match its supplied SHA. No paid API or package upload.
- Security policy, changelog, productization design, explicit limits, CLI documentation. No signed release, PyPI installation, real provider/core integration or OS isolation claim.
- Final candidate remote CI job/logs and its matching artifact digest are reported separately; source checks are not a real LAIOS gate.
