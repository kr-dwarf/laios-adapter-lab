# P0 독립 어댑터 키트 제품화 설계 (후속 통합용)
목표: 18개 합성 어댑터를 하나의 일관된 독립 개발·검증 키트로 제공한다. **제품화 범위는 Lab 자체**. 실제 LAIOS 운영 부품, 모델·장치·실계정·외부 I/O는 검증하지 않는다. 공식 본체 contract 미대조, E1/C1/F2 이후 Owner의 승인 하에서 실제 통합 검토. 비용 0원 목표: 표준 공개 GitHub Actions, Python stdlib, 모델/API 호출 없음. 라이선스·배포 승인 별도.

## 1. 현재 상태와 목표 구조
기준 commit fa8af75a5368215b210959d006168be94846ae9a, CI run #3: Linux 3.10 / Windows 3.12 각 75 methods, 90 fault vectors, 18 adapters, 4 golden files.
권위의 순서: Owner/Core(미연결) -> future bridge -> lab Host(scope only) -> fixed registry -> fixture input -> handler -> envelope validator -> receipt/evidence viewer. Host 정책·등록/활성/작업권한은 Lab 모델이며 실제 승인과 무관. 외부 결과는 불신 데이터.
제품 요구사항: PRD-01 고정 범위 18; PRD-02 정규화 입력 메타와 중첩 schema; PRD-03 신뢰되지 않은 결과/오류; PRD-04 manifest와 fixture 버전 바인딩; PRD-05 만료/취소/재활성/동시 호출 경쟁; PRD-06 deterministic evidence; PRD-07 회귀 ID와 음성 테스트; PRD-08 CLI/오프라인 배포; PRD-09 명확한 문서/API/진단/버전; PRD-10 실제 연동 승인과 독립 테스트.

## 2. 단계별 빌드업 및 진입/완료 기준
| 단계 | 구현 | 검증 | 다음 단계 조건 |
|---|---|---|---|
| B0 | 현 main 확인, 공식 자료 연구, 위험/범위/ID 고정 | 기존 CI 로그와 75 ID, P0 목록 | 기준 검증, no Gate 변화 |
| B1 | 입력/output 계약 및 중첩 schema, 타입·제약·버전·검증 오류, manifest fixture digest | 형식 오류, 중첩 필드 위조, 상호 schema 동치, 18 정상 + 90 fault | 정상 결과 일치, 실패 fail-closed |
| B2 | 구체적인 scope 개정/비활성·재활성·취소, 경쟁 시 한도 예약, receipt chain | 같은 키 replay·scope mutation·동시 호출 1회·공격성 메타데이터·chain 손상 | 새 실행 차단·이전 receipt 유지, 테스트 항목 모두 통과 |
| B3 | 18개별 정상/비정상/경계 fixture, 요구사항-시험 ID 대응, conformance report | AD36 빠진 ID, AD79 missing/mismatch, AD88 permission 확장, parsing edge, MCP false claims | 75 기존 ID 유지 + 신설 검증, 결정론 결과 |
| B4 | 제품 수준 사용성: 표준 CLI commands, machine readable error/result, 버전, help, conformance, offline portable package, build manifest SHA | clean dir zipapp 실행, 동일 source 재빌드, 파일 digest, Linux/Windows CI | 재현 가능한 무의존 빌드, 원격 CI 2/2 |
| B5 | 문서/릴리스 후보: README/SECURITY/운영 가이드, CHANGELOG, 알려진 한계, 실제 통합 checklist | 18 어댑터 기능/실험 구분, repo 파일 일치, CI 로그/commit 검증 | Lab release candidate, 별도 라이선스/게시 결정 |
| B6 | 실제 LAIOS 계약·실제 데이터 연동, 실보안(별도 과제) | Core Gateway 독립 read/write/egress 강제, 승인 인증, revocation 지속, crash recovery, 외부 서비스 부하/권한/QA | **현재 보류**; 실제 Core/서비스 접근 및 Owner 결정 |

B1/B2/B3는 상호 의존하여 한 검증 커밋 가능. B4/B5는 별도 CI로 검증. 각 커밋은 추가된 테스트뿐 아니라 과거 75개 테스트 ID를 보존하고 기대값 완화를 금지한다. 결과를 기록할 때 NOT_RUN, FAILED, BLOCKED, fixture success, real integration success를 구분. 전체 88 후보 중 이 18 외 나머지는 현재 구현하지 않는다.

## 3. 어댑터별 제품 요구와 테스트
| ID | 계약/성공 | 실패/경계 | 실제 통합 전 확인 |
|---|---|---|---|
| AD87 | 5 모드의 고장 결과와 source digest | timeout/unknown/false source/taint/malformed | 실제 transport fault injection 별도 |
| AD36 | test id 단위, counts, missing, unexpected | duplicate/invalid status/빈 ID, gate false | 실제 JUnit/CI 출처, 실패와 skip |
| AD79 | expected/actual SHA256, matched/missing/mismatch | 비정상 hex, 중복, missing, 복구 false | 실제 backup custody/restore drill |
| AD88 | 버전+capability added/removed, review flag | 중복/빈 capability, 같은 판과 다른 판 | 실제 artifact signature, 정책 차이 |
| AD15 | heading level,line,text | non-heading, 빈 문서, 한글/CRLF | 실제 encoding 문서 parser |
| AD16 | literal search + source line | empty query, none found, mixed Unicode | 대규모 문서 chunk ownership |
| AD17 | SHA256 UTF8 byte encoding | empty, Unicode normalization 차이 | 파일 byte streaming 및 보호 경로 |
| AD18 | CSV headers, missing cells/duplicate ID | extra cols, repeated/missing headers | dialect/encoding/file cap |
| AD19 | strict JSON top-level kind/keys | invalid/duplicate/NaN/deep data | 실제 JSON source limits |
| AD27 | unified text diff | same/no diff, CRLF, missing final newline | diff engine large file and binary |
| AD13 | synthetic file logical ID/text | traversal-like ID, wrong arg | 실제 canonical path/links/lease |
| AD28 | Git snapshot facts | malformed staged list, false write | real repo root/object ref/version |
| AD32 | GitHub issue snapshot | wrong ID/body type, injection text | account/repo token scope + READ egress |
| AD41 | MCP unsafe tool hints untrusted | fake invokable, forged annotations | real server allowlist/conformance |
| AD46 | Notion snapshot with blocks/revision | wrong block structure, stale scope | exact page ID/read lease/version |
| AD50 | Drive receipt id,size,SHA | malformed size/digest; remote/restore false | remote auth/checksum coverage |
| AD60 | GridLock synthetic diagnostic | fake real-contract claim | actual project protocol review |
| AD61 | PRIVON synthetic diagnostic | fake device/contract verified | actual project and real-device test |

## 4. 시험 및 증거 표준
- Normal: 모든 18개 fixture ID별 (여러 변형 포함) 합성 payload로 handler 검증. AD87의 timeout과 unknown은 예상 실패이지 제품의 실 실행이 아님.
- Fault: 모든 어댑터에 5개 기본 고장(정상과 별도) 총 90 vectors; malformed 및 forged source 실패, taint는 UNTRUSTED, unknown 자동 재시도 없음.
- Qualification: strict input/output schema, nested list element validation; 허위 verification flags false-only; hostile text not interpreted. No live reads/network/exec endpoint.
- State: register disabled→active(no grant)→grant→invoke; disable revokes old grant; replay historical only; policy bump invalidates; schema/fixture change mismatch; concurrent invocation quota bounded; request ID conflicting arguments deny.
- Audit: receipt SHA + sequence/prev digest chain. Tamper detection for given ordered list, not cryptographic signature or durable audit; truncation needs separately retained anchor, deletion detection only if expected head/count provided. All payload remains UNTRUSTED.
- Reproducibility: explicit code/fixture manifest, versioned schema, stable UTF8 JSON (lab-specific, not RFC8785); ZIP entry ordering/fixed metadata/ZIP_STORED, no caches/private files. Compare two builds and archive member digests on CI.
- Gate local: unittest methods by ID (original 39/65/75); fault vectors count independent. Golden artifacts exact. CLI smoke checks actual exit code. Remote: pinned actions, two standard runners, no secrets, actual CI job/log IDs, package smoke. In-process tests do not prove production sandbox security.
- Stop: tests missing or failure, unexpected network/scope, provenance mismatch, no real API call allowed. No automatic bypass.

## 5. 제품 후보 handoff/종료 기준
Portable zipapp: fixed source allowlist (all adapter_lab Python modules), selected docs + embedded build manifest, no caches, logs, private inputs or CLI credentials. Fixed archive timestamp/mode, sorted unique members, uncompressed ZIP bytes, text UTF8/LF normalization. Runtime uses Python 3.10+ installed by user. The exact archive is copied outside source checkout and run with isolated Python (-I -X utf8). No dependency install or source PYTHONPATH. Verification compares 5 golden outputs plus successful/denied/failed inspect. CI asserts source checkout commit equals GITHUB_SHA, logs exact SHA256 and member count; compare Linux vs Windows hash. This is build provenance evidence without a signature, and does not prove a verified installed wheel or real Core compatibility. Source remains public; no release/tag/license action implied.
