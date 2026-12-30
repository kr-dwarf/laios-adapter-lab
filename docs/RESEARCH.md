# 공식 자료 조사 및 적용 결정
공식 자료를 읽고 설계로 매핑한 기록. 외부 프로젝트 코드를 복제하지 않았다; 실제 연결/라이선스/호환성은 별도 검토.

| 자료 | 관찰 · 적용 | 적용하지 않는 것 |
|---|---|---|
| [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12/) / [Validation vocabulary](https://json-schema.org/draft/2020-12/json-schema-validation) | 요구 필드, 추가 필드 금지, 문자열/배열/객체 조건을 계약 문서화; validator subset을 명시하고 중첩 데이터 검사 | 모든 vocabulary/dialect 및 공식 meta-schema 완전 지원 주장 |
| [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785.html) | 일정한 JSON 표현과 해시 비교 필요; hash profile 명시. Python 기반 실험 canonical JSON의 Unicode 정렬/숫자 표기는 JCS와 다를 수 있음 | RFC8785 완전 호환/디지털 서명 주장 |
| [Python json](https://docs.python.org/3/library/json.html) | nonfinite, 중복 키, 크기와 중첩 제한, strict input. Python int와 bool 구분 | JSON parse success=semantic validation |
| [Python unittest](https://docs.python.org/3.12/library/unittest.html) | test discovery, IDs/subTest를 활용하되 method 수와 vectors 분리 | 테스트 개수만으로 release 판정 |
| [Python zipapp](https://docs.python.org/3/library/zipapp.html) | stdlib-only app을 Python 설치된 Windows/Linux에서 독립 실행 | EXE/설치 프로그램, native binary, PyPI 공개 |
| [Reproducible Builds](https://reproducible-builds.org/docs/archives/) | 아카이브 순서/타임스탬프 및 메타데이터 통제; 같은 source 두 빌드 비교 | 서명/출처 보안 보장 |
| [Python Packaging version specs](https://packaging.python.org/en/latest/specifications/version-specifiers/) / [SemVer](https://semver.org/) | CLI release 후보와 wire schema version 분리, manifest 변경시 fingerprint 변동. 0.x 내부 실험으로 표시 | 안정 public API 1.0 또는 실제 LAIOS 호환성 |
| [MCP protocol spec](https://modelcontextprotocol.io/specification/2026-07-28) | tool annotation은 신뢰/권한 근거가 아님; 사용자의 실제 승인 및 외부 I/O 통제 필요 | real MCP transport, 실제 도구 호출 |
| [OWASP LLM risks](https://owasp.org/projects/top-10-for-Large-Language-Model-Applications/) | injection/실행 권한 오남용/잘못된 output 처리를 분리; 불신 envelope, 가짜 성공 flag, allowlist, 범위 검증 | 모델의 자체 안전 판정, 모든 production attack 차단 보장 |
| [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) | read-only token, SHA pin, no secret, fork PR safe event; 실행 로그 검증 | 자동 release·privileged PR workflow |
| [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) | 공개 repo 표준 hosted runner만 사용. 제한된 timeout; 두 OS | larger/paid runner, 스케줄 상시 구동 |

조사 기준 2026-12-30. 위 문서는 설계 근거이며 레포의 CI는 오직 합성 P0 실험을 검증한다.
