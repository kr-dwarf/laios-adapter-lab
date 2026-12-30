# LAIOS Adapter Lab — P0
**실험용, LAIOS 정식 부품 아님 / Experimental, not an official LAIOS component.**

A standalone, offline, synthetic-fixture laboratory for exploring a possible future adapter boundary. No connection to LAIOS Core, GUI, real database, provider, remote services, or device. Standard-library Python 3.10+ only. No paid API, credentials, real Notion data, model calls, or arbitrary plugin loading.

## Scope
Exactly **18 implemented fixture paths**: AD87 fault injector, nine PURE, eight READ.
AD01 (Ollama), AD02 (OpenAI), AD25 (patch proposal), all P1–P3 and all hold candidates are NOT implemented. 20 original P0 candidates included AD01 and AD25; this lab excludes both so the implemented total is 18. AD02 was separately excluded. This is a stopping boundary.
READ means reading supplied synthetic fixture payloads; it does not imply a real service integration. All results remain untrusted. GitHub, Notion, Drive, GridLock and PRIVON fixture structures are invented and are not their actual contracts.

## Quickstart
Run from this directory:

    python -m adapter_lab catalog
    python -m adapter_lab demo AD36
    python -m adapter_lab demo AD60
    python -m adapter_lab demo AD61
    python -m adapter_lab demo all
    python -m adapter_lab demo AD36 --fault unknown
    python -m adapter_lab fault-matrix
    python -m unittest discover -s tests -v

On Windows use py -3 if appropriate. No extra dependencies. The result includes source fixture digest, status, output or structured error and a synthetic receipt.

## Structure
- adapter_lab/contract.py: single provisional conversion seam; future official contract mapping belongs here, after source review.
- adapter_lab/faults.py: AD87 applied across all fixture handlers.
- adapter_lab/pure.py, read.py: nine deterministic and eight read-shaped handlers.
- adapter_lab/registry.py: fixed allowlist, fixture dispatch.
- adapter_lab/host.py: ephemeral mock scope enforcement and receipt; not an OS sandbox.
- docs/CONTRACT.md: boundary, limits, result semantics.
- docs/PLAN.md: completed local stages and stopping conditions.
- tests/test_p0.py: offline regression, per-adapter fault matrix and audit checks.
- examples/: generated outputs and actual local test result.

No implementation of model providers, write/egress, browser, command execution, external agent runners, or hold candidates. Not authorization, acceptance, production security or integration evidence. No license granted or inferred by publication; licensing can be decided separately by the owner.

## Hardened P0 revision
CI: standard public-repository Linux/Python 3.10 and Windows/Python 3.12, with read-only job token, SHA-pinned official actions, no API credentials or dependency installation. Push, pull request and manual run only. No scheduled jobs. See [CI runs](https://github.com/kr-dwarf/laios-adapter-lab/actions).

    python tools/verify.py

The verifier checks the exact 18-adapter scope, the original 39 and hardening baseline 65 test IDs, all 90 expected fault outcomes and the four deterministic example files. It detects lost original tests even if the total count grows. It is not a LAIOS Gate.

## Schema-bound revision
    python -m adapter_lab schemas
    python -m adapter_lab schemas AD36

Each of the 18 manifests now includes a digest of its provisional JSON Schema records. The common envelope and adapter input/normal-output shapes can be inspected without a running adapter. Changes to these records change the manifest fingerprint, invalidate old fixture grants/activation, and cannot silently activate a new version. Version lab-p0/2 remains only a fixture lab. The real integration contract is intentionally undecided.

## Productization candidate
- [상세 제품화 계획](docs/PRODUCTIZATION.md) / [공식 자료 조사](docs/RESEARCH.md)
- 18 mock adapters, 137 conformance vectors (18 default, 90 fault, 29 alternate). No real adapters.
- Fixed 75 historical test IDs, nested schema subset, fixture digest binding, logical expiry/revoke, serialized fixture quota, receipt chain.
- Example inspection: python -m adapter_lab inspect AD36 --fixture clean
- Expected negative: python -m adapter_lab inspect AD19 --fixture bad (exit 2)
- Full verification: python -m adapter_lab conformance (exit 1 if a vector mismatches)
- Version: python -m adapter_lab --version
- All data is built-in synthetic; inspect never accepts arbitrary file paths, endpoints, keys, or actual project data.

## Portable product candidate (no install)
Python 3.10+ runtime required; no third-party packages, no API key, no network. Build from the source checkout:

    python tools/verify_package.py --output dist/laios-adapter-lab.pyz
    python -I -X utf8 dist/laios-adapter-lab.pyz --version
    python -I -X utf8 dist/laios-adapter-lab.pyz conformance

The verifier builds twice, compares bytes, verifies archive member hashes, then copies the exact archive to a separate temp directory and launches it with Python isolated mode. Five golden CLI outputs and three inspect checks must match. CI binds the artifact to the exact checked-out commit and logs its SHA-256. Local builds without an explicit revision are marked UNBOUND. Output is a portable zipapp, not a native executable, installed wheel or official release. Public CI uses no artifact upload/storage.
