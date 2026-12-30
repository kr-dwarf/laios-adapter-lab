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
