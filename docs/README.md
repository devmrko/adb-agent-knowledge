# adb-agent-knowledge 매뉴얼

## 목적에 따라 시작하기

| 목적 | 출발점 |
|---|---|
| 무엇을 위한 프로젝트인지 이해 | [프로젝트 소개](../README.md) |
| 처음 따라 해보기 | [빠른 시작](guides/quickstart.md), [v3 설치](guides/v3-primary-store.md) |
| 특정 작업 수행 | [훅 연결](guides/required-memory-hook.md), [그래프 실습](guides/oracle-graph-examples.md), [변경 이력](guides/change-history.md) |
| 설정·계약 확인 | [모델 설정](guides/local-models.md), [스크립트](../scripts/README.md), [저장소 구조](guides/repository-layout.md) |
| 구조와 이유 이해 | [저장·조회 흐름](guides/storage-retrieval-flow.md), [Agent Memory 비교](guides/storage-backends.md) |
| 알파 검증과 한계 확인 | [v0.3.0-alpha.1](releases/v0.3.0-alpha.1.md) |

## 현재 상태와 최근 기능

[현재 구성·배포·검증 범위](reference/current-status.md) · [매 요청 기억 확인 훅](guides/required-memory-hook.md) · [웹 사용자 원칙](guides/user-principles.md) · [에이전트 메모리](guides/agent-memory.md) · [MCP 도구 묶음](guides/mcp-tool-profiles.md)

[English documentation](en/README.md) · [English README](../README.en.md)

제품명: **Agent Knowledge for Oracle ADB**. 저장소·체크아웃 폴더는 `adb-agent-knowledge`이며,
MCP 기본 등록명은 `adb_agent_knowledge`이고 설치 시 선택할 수 있습니다. 스킬명은 `adb-agent-knowledge`입니다.

## 처음 사용하는 분

| 하려는 일 | 문서 |
|---|---|
| v2 기본 구성·v1 전환·Kev 역할 | [에이전트 추출](guides/v2-agent-extraction.md) |
| 구성 선택과 Oracle 필수 조건 | [설치·모델 선택](guides/portable-setup.md) |
| 단기·장기·의미·일화·절차 기억과 이 프로젝트의 사용 범위 | [기억 유형과 선택 이유](guides/memory-types.md) |
| 저장·조회 아키텍처 이해하기 | [저장·조회 흐름](guides/storage-retrieval-flow.md) |
| 선택적 service 모드: OpenRouter 없이 무인 관계 추출 | [Oracle·Kev·로컬 Gemma 설치](guides/local-full-setup.md) |
| OS·모델 통합 설치·Oracle 검증 | [설치와 검증](guides/runtime-installation.md) |
| 설치하고 실행하기 | [빠른 시작](guides/quickstart.md) |
| 브라우저에서 검색하기 | [검색 화면](guides/search-ui.md) |
| 다른 머신의 메모리 정책 적용 | [여러 머신 설정](guides/multi-machine-memory.md) |
| Codex / Claude에 연결하기 | [에이전트 설치](guides/agent-installation.md) |
| RDF·Property Graph 생성·관계 등록·조회 실습 | [Oracle 그래프 예제](guides/oracle-graph-examples.md) |
| 개체 식별과 원문별 검토 상태 | [식별·검토 흐름](guides/graph-identity-review.md) |
| 관계·프로젝트·시점별 조회 | [공통 RDF 그래프](guides/shared-graph.md) |
| 요약·인덱스·근거 탐색 | [인덱스 탐색](guides/index-navigation.md) |
| 머신과 출처 위치 기록 | [출처 관리](guides/provenance.md) |
| MCP 서비스의 LLM API·SDK 인터페이스 | [LLM 호출 구조와 확장](guides/llm-providers.md) |
| Kev·한국어 임베딩·추출 LLM 이해 | [모델 구성](guides/local-models.md) |

[현재 문서·배포 상태](reference/current-status.md) · [2026-10-30 과거 문서 점검](reference/documentation-audit.md)

## 운영하거나 개선하는 분

| 하려는 일 | 문서 |
|---|---|
| 변경 감사·후속 이벤트·재검토 | [변경 이력](guides/change-history.md) |
| API·인증·작업 복구 확인 | [개발과 운영](guides/knowledge-development.md) |
| 검색 품질 측정 | [검색 평가](guides/search-evaluation.md) |
| 리랭커 비교 실험 | [리랭커](guides/search-reranking.md) |
| 설치·운영·평가 명령 찾기 | [스크립트 안내](../scripts/README.md) |
| 폴더 구조·테스트·패키징 확인 | [저장소 구조](guides/repository-layout.md) |
| 실제 Oracle·설치 스크립트 검증 | [2026-10-30 실검증](reference/oracle-installation-validation.md) |
| 공개 preview 검증과 남은 범위 | [공개 검증 결과](reference/public-release-validation.md) |
| 과거 검색 실측 기록 | [검색 실측](reference/knowledge-validation.md) |
| Codex 연결 문제 해결 | [Codex 연결](guides/codex-knowledge.md) |
| Claude 연결 문제 해결 | [Claude 연결](guides/claude-knowledge.md) |

## 최근 설계

- [에이전트 메모리](design/0034-agent-memory-integration/design.md)
- [기억 근거와 관계](design/0035-memory-evidence-graph/design.md)
- [필수 기억 확인 훅](design/0038-required-memory-hook/design.md)
- [사용자 원칙](design/0039-user-principles/design.md)

## 설계 자료

아래 문서는 작성 당시 설계와 검증 기록입니다. 변경된 기본값이나 과거의 미구현 목록을 현재 상태로 해석하지 마세요. 현재 사용 계약은 위 사용·운영 가이드와 소스·migration을 따릅니다.

1. [지식 API](design/0001-knowledge-api/design.md)
2. [MCP 연결](design/0002-codex-mcp/design.md)
3. [기억 수정·폐기·복원](design/0003-memory-lifecycle/design.md)
4. [Kev 판단](design/0004-kev-routing/design.md)
5. [설치와 배포 준비](design/0005-portable-setup/design.md)
6. [검색 평가](design/0006-search-evaluation/design.md)
7. [리랭커](design/0007-reranker/design.md)
8. [검색 화면](design/0008-search-ui/design.md)
9. [저장소 구조 정리](design/0009-repository-layout/design.md)
10. [머신과 출처 위치](design/0010-provenance/design.md)
11. [로컬 화면 자동 연결](design/0011-local-ui-connection/design.md)

12. [노트 편집](design/0012-note-editor/design.md)
13. [업무 흐름 RDF 설계](design/0013-workflow-rdf/design.md)

14. [공통 RDF와 시점별 조회 · 목표 설계](design/0014-shared-temporal-graph/design.md)

15. [요약·인덱스·RDF 참조](design/0015-index-navigation/design.md)

[Oracle 스키마](reference/knowledge-schema.sql) · [향후 기억 기능](design/0002-codex-mcp/memory-roadmap.md)

Foundation 자체 자료는 [내부 패키지](../packages/python-foundation/README.md)에 모았습니다.
서비스 설치와 무관한 예제 앱·템플릿 개발 자료는 그쪽에서 확인하세요.

- [자동 그래프 추출·검토](guides/automatic-graph.md)

- [Oracle 통합 그래프 검색](guides/unified-graph-retrieval.md)

- [새 사용자 설치·모델 선택](guides/portable-setup.md)
- [유사 프로젝트와 그래프 검색 비교](reference/project-comparison.md)

- [관계·경로·근거 통합 검색](guides/related-retrieval.md)


[Required pre-response memory MCP hook / 답변 전 기억 확인 훅](guides/required-memory-hook.md) — optional client-side installation; Codex requires hook trust.

- [v3 source transfer / 원문 이관](guides/v3-source-transfer.md)

- [v3 원문·검색 주 저장소와 이력](guides/v3-primary-store.md)

- [검색 누락 점검과 인용 구간 검증](guides/retrieval-evidence.md)
