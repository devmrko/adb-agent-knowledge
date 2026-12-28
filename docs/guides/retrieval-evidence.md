# 찾지 못한 지식 점검과 인용 구간 확인

기억이 있는데 검색되지 않으면 MCP에서 다음과 같이 요청합니다. 기존 요청에 최상위
`diagnostics`만 추가합니다. 일반 검색에서는 생략할 수 있습니다.

```json
{"request":{"text":"이전 배포 설정","scopes":["global","project:example"],"top_k":5},"diagnostics":true}
```

1. `knowledge_recall`의 diagnostics에서 scopes와 route를 확인합니다. navigation_model_called는 경로 선택 여부입니다. 앞선 knowledge_decide의 조회 결정은 해당 호출 결과에서 확인합니다.
2. direct_count가 null이면 직접 검색을 하지 않았고 0이면 검색 결과가 없습니다. more_pages는 카탈로그나 인덱스의 다음 페이지가 있다는 뜻입니다. 범위를 임의로 넓히지 말고 권한과 프로젝트를 확인합니다.
3. fallbacks, graph_status, memory_scopes를 확인합니다. 미반환이나 장애는 지식 부재의 증거가 아닙니다. 민감한 요청에는 진단 정보 대신 withheld가 표시됩니다.
4. `knowledge_get_content`에 원문과 버전 ID를 전달합니다. 답변에 실제 사용한 구간만 출처와 함께 표시합니다. read_receipt에는 두 ID, 시작 문자 위치 start, 끝 위치 end_exclusive(미포함), UTF-8 본문의 SHA-256이 있습니다. 같은 ID와 offset=start, max_chars=end_exclusive−start, expected_sha256=sha256을 보내면 해당 구간이 일치하는지 확인합니다. 빈 구간은 인용하지 않습니다.

조회 기록은 응답으로만 반환됩니다. 서버가 답변 내용을 관찰하거나 영구 저장하지 않습니다.
해시 일치는 해당 구간의 일치만 확인합니다. 내용의 진위나 모델의 인용 여부를 증명하지 않습니다.

## 평가 보고서 읽기

`scripts/evaluate_knowledge.py`와 `scripts/compare_search_backends.py`는 각 사례에 diagnosis를,
집계에 failure_cases를 제공합니다. 한 사례가 여러 유형에 포함될 수 있습니다.

| 값 | 관찰 결과 |
|---|---|
| below_top_5 | 정답이 6위 이후에 있음 |
| different_revision | 같은 지식의 다른 버전만 있음 |
| outside_returned_results | 결과는 있으나 정답 문서가 없음 |
| empty_result | 정답이 있는데 결과가 비어 있음 |
| unexpected_result | 정답이 없어야 하는 질의에 결과가 있음 |
| forbidden_hit | 제외 대상으로 지정한 버전이 노출됨 |

[기존 30개 질의 비교](storage-backends.md)의 저장된 순위와 정답 파일을 대조했습니다.
두 방식 모두 상위 5개 누락 8건 중 6건은 6~20위, 2건은 상위 20개 밖이거나 미검색입니다.
직접 검색 표본의 재분석이며 Kev·그래프·실시간 서비스 재시험은 포함하지 않습니다.
