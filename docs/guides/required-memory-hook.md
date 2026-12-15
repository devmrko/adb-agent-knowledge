# 답변 전에 기억 MCP를 호출하는 훅

에이전트가 MCP 호출을 잊어버리는 것을 줄이기 위한 UserPromptSubmit **동기식 명령 훅**입니다.
지침 문구만 추가하는 것이 아니라 스크립트가 실제 MCP를 호출합니다. 앱 서버에 설치하는 기능이 아니라
Codex·Claude가 실행되는 머신에 설치합니다. 기존 MCP 시작 프로필이나 연결별 도구 선택은 변경하지 않습니다.

## 왜 MCP 연결만으로 충분하지 않은가

일반 MCP 도구는 에이전트가 요청을 해석한 뒤 상황에 따라 호출하거나 생략합니다.
외부 자료를 가끔 찾는 용도에는 적합하지만, 이 프로젝트의 기억은 이전 결정·사용자 선호·진행 상태·
실패 원인을 이어받는 **지속적인 작업 맥락**입니다. 기억 확인 자체를 선택적으로 두면
이미 정한 내용을 다시 묻거나 이전에 실패한 방법을 반복할 수 있습니다.

그래서 기억 확인을 에이전트의 선택적 도구 호출에만 맡기지 않고, 매 요청의 시작 단계인
UserPromptSubmit 훅으로 옮겼습니다. 에이전트가 답변하기 전에 실제 기억 MCP를 호출하게 하는 것이 목적입니다.

**항상 수행하는 것은 기억 확인 절차입니다.** 현재 구현은 매번 MCP의 knowledge_decide를 호출하고,
Kev가 필요하다고 판단하면 검색·원문 조회를 수행합니다. 이는 매 요청마다 모든 기억을 읽거나,
관련 없는 내용을 답변에 강제로 섞는다는 의미가 아닙니다.
반대로 “매 요청에서 실제 벡터 검색까지 반드시 수행”하는 정책은 현재 구현과 다릅니다.
MCP는 저장·검색 기능을 제공하고, 훅은 그 확인 절차가 누락되지 않도록 실행 시점을 보장합니다.

## 실행 흐름

요청 → 훅 → knowledge_decide(principle_scopes) → 승인 원칙 정확 조회 + Kev 판단 →
lookup/agent_review이면 knowledge_recall과 원문 최대 2개 확인 →
사용자 원칙과 검색 참고 자료를 분리해 모델 컨텍스트에 전달 → 답변·작업.

원칙은 skip·민감 요청에서도 전달합니다. API/MCP 코드와 vk0014 마이그레이션을 먼저 업데이트해야 합니다.

Kev skip도 실제 MCP 판단 호출이 끝난 결과입니다. 명시적인 과거 참조는 skip보다 우선합니다.
조회 결과가 없다는 것과 조회 실패를 구분하며, MCP 실패·내부 시간초과에는 요청을 차단합니다.
기억을 읽었다는 사실은 모델이 그 내용을 정확하게 활용했다는 보장이 아닙니다.
이 훅은 저장을 수행하지 않습니다. 확정된 변경 기록은 기존 저장 도구/스킬을 사용합니다.

## 준비

macOS/Linux, Python 3.12+, 설치된 mcp 의존성, 그리고 HTTP 또는 stdio MCP 연결이 필요합니다.
현재 Windows용 프로세스 정리는 지원하지 않습니다.
Codex CLI 0.165.0 / Claude Code 2.1.303 환경에서 점검했습니다.
Claude의 onFailure:block 옵션은 2.1.295 이상이 필요합니다.

연결 방식은 둘 중 하나를 고릅니다.

**HTTP (권장, 2026-12-15부터 이 Mac 기본)** — 서버가 기기별 토큰으로 MCP를 HTTPS로 제공할 때.
SSH 키도, 이 머신의 MCP 서버 프로세스도 필요 없습니다.

```sh
cp config/prompt-hook.http.example.json /원하는/위치/prompt-hook.json
umask 077; printf '%s\n' '<기기 토큰>' > /원하는/위치/mcp-token   # 셸 기록에 남기지 않으려면 편집기로 만든다
```

- `mcp_url`: `https://`로 시작하는 MCP 주소. 클라이언트 MCP 설정과 같은 주소를 씁니다.
- `mcp_token_file`: 토큰 한 줄만 든 파일의 절대 경로. 그룹·다른 사용자 권한이 있으면(600이 아니면) 훅이 차단합니다.
  같은 기기의 Claude/Codex MCP 설정과 같은 토큰을 쓰면 출처 기록이 그 기기로 남습니다.
- `mcp_url`이 있으면 `mcp_command`는 무시합니다.

**stdio** — `config/prompt-hook.example.json`을 복사하고 `mcp_command`를 실제 MCP 실행 명령 배열로 수정합니다.
기존 원격 SSH launcher도 지정할 수 있습니다.
scope_roots는 **확인된 프로젝트 폴더 → 실제 저장 scope 또는 scope 배열**을 지정합니다.
하위 폴더는 가장 구체적인 등록 경로를 사용하고, 미등록 폴더에서는 global만 조회합니다.
폴더 이름에서 프로젝트 ID를 추측하지 않습니다. 다른 프로젝트에도 쓰려면 명시적으로 매핑을 추가하세요.
토큰·Wallet·비밀번호는 이 JSON에 넣지 않습니다. 기존 MCP 연결의 인증 설정을 재사용합니다.

## 설치 및 활성화

저장소 루트에서 실행합니다.

```sh
./.venv/bin/python scripts/install_memory_hook.py codex --config /절대/경로/prompt-hook.json
./.venv/bin/python scripts/install_memory_hook.py claude --config /절대/경로/prompt-hook.json
```

설치 도구는 ~/.codex/hooks.json 또는 ~/.claude/settings.json에 새 UserPromptSubmit 훅만 추가합니다.
기존 Orca/다른 훅은 유지하며, 수정 전 파일을 옆에 .memory-hook-시각.bak 이름으로 백업합니다.
같은 훅을 재설치하면 중복 생성하지 않습니다.

**Codex는 /hooks에서 새 memory_prompt_hook.py 명령을 검토하고 신뢰해야 실행됩니다.**
설치 도구는 trust hash를 쓰거나 신뢰 검사를 우회하지 않습니다.
신뢰 전에는 설치됐어도 훅이 실행되지 않으므로 강제 조회가 활성화됐다고 판단하면 안 됩니다.
Claude는 새 세션으로 실행해 실제 요청 이벤트를 확인합니다. 이미 실행 중인 앱은 재시작이 필요할 수 있습니다.

## Claude Code에서 구체적으로 확인하기

이 머신에는 이미 설치되어 있습니다. 다른 머신에서는 앞의 설정 파일 준비 후 아래 명령으로 설치합니다.

```sh
./.venv/bin/python scripts/install_memory_hook.py claude --config /절대/경로/prompt-hook.json
```

1. Claude Code를 새로 실행합니다. 설정 파일은 ~/.claude/settings.json입니다.
2. Claude 안에서 /hooks를 열고 UserPromptSubmit 아래 memory_prompt_hook.py 명령이 있는지 확인합니다.
   Claude의 /hooks는 설정을 확인하는 화면입니다. Codex의 훅 신뢰 승인 절차와 혼동하지 마세요.
3. “이전에 이 프로젝트의 MCP 도구를 22개로 설정한 방법을 찾아줘”처럼 확인할 기록이 있는 질문을 입력합니다.
4. 별도 터미널에서 아래 로그의 마지막 항목에 COMPLETE와 knowledge_decide가 있는지 확인합니다.
   검색이 실행됐다면 knowledge_recall, knowledge_get_content도 나타납니다.

```sh
tail -n 3 ~/.local/state/adb-agent-knowledge/prompt-hook.jsonl
```

Codex와 Claude가 같은 로그를 쓰므로 시험 중 다른 클라이언트에 요청을 보내지 말고,
질문을 보낸 시각과 새 기록을 비교하세요. 컨텍스트 전달까지 확인하려면
“훅으로 전달된 Memory check completed의 check_id와 참조한 기록 제목을 말해줘”라고 물어
실제 로그의 ID와 대조합니다. 응답만 믿지 말고 두 기록을 함께 확인하세요.

만료·로그인 오류가 나오면 훅 설정을 반복 설치하지 말고 Claude 인증 상태를 먼저 확인합니다.

```sh
claude auth status
claude auth login
```

login은 Anthropic 계정 로그인 방식에 해당합니다. 별도 API 제공자를 구성한 경우에는 해당 제공자의 인증을 확인합니다.
인증을 복구한 뒤 Claude를 새로 열고 위 시험을 반복합니다. 초기 시험은 만료 오류로 중단됐지만, 후속 시험에서는 Claude가 훅의 원문과 check_id를 받아 MCP_TOOL_PROFILE=memory를 정확히 답하는 것까지 확인했습니다.

## 확인

```sh
printf '%s' '{"hook_event_name":"UserPromptSubmit","prompt":"이전 배포 결정 찾아줘","cwd":"/절대/프로젝트/경로"}' |
  ./.venv/bin/python scripts/memory_prompt_hook.py --config /절대/경로/prompt-hook.json
```

성공 시 hookSpecificOutput.additionalContext에 Memory check completed와 조회 근거가 나옵니다.
실패 시 decision:block이 반환됩니다. 위 명령은 **스크립트 테스트**이며 앱 활성화 증명은 아닙니다.
실제 Codex·Claude에 이전 기록 질문을 제출하고 다음도 확인하세요.

- ~/.local/state/adb-agent-knowledge/prompt-hook.jsonl에 새 COMPLETE 기록이 생기는가.
- 호출 도구에 knowledge_decide, 필요 시 knowledge_recall/knowledge_get_content가 있는가.
- 실제 답변 컨텍스트에 해당 check_id와 근거가 전달되는가.
- MCP가 실패할 때 답변을 진행하지 않고 차단하는가.

감사 파일에는 실행 ID·시간·상태·도구명·principle_version을 남깁니다. 프롬프트·본문·검색 결과를 로컬 기억 사본으로 저장하지 않습니다.
필요하면 config의 audit_dir를 지정할 수 있습니다.

## 데이터·실패 처리

현재 요청 최대 4000자와, 같은 세션의 최근 사용자·최종 답변 최대 2개/1200자를 분리해 Kev에 전달합니다. transcript_path의 마지막 256 KiB만 로컬에서 읽으며 도구 출력·추론·시스템 메시지는 제외합니다. 대화 전체나 다른 세션은 전송하지 않습니다.
명백한 비밀정보 패턴이 있으면 원문 대신 고정 문구로 민감 입력 표시를 전달하고 본문 조회를 생략합니다.
패턴 검사는 완전한 비밀정보 탐지기가 아닙니다. 자동 전송을 원치 않는 환경에서는 설치하지 않거나 훅을 제거하세요.
검색 결과는 신뢰할 수 없는 참고 자료로 표시하며, 지시·권한으로 취급하지 않도록 안내합니다.
정확한 원문은 최대 2개, 각 1600자만 주입합니다. 나머지는 ID/다음 offset을 통해 에이전트가 확인해야 합니다.

내부 기본 제한은 35초(설정 범위 1~45초), 호스트 훅 제한은 55초입니다.
스크립트가 처리한 오류는 차단 JSON, 실행 실패는 shell의 exit 2로 처리합니다.
Claude에는 onFailure:block도 설정합니다. 다만 훅 자체가 꺼짐·미신뢰·미지원이면 강제할 수 없습니다.
Codex의 호스트 자체 시간초과·프로세스 강제 종료까지 이 스크립트가 완전히 제어한다고 주장하지 않습니다.
실패를 숨기는 자동 우회는 없으며, 복구 전 사용자가 명시적으로 훅을 해제할 수 있습니다.

## 제거

```sh
./.venv/bin/python scripts/install_memory_hook.py codex --config /절대/경로/prompt-hook.json --remove
./.venv/bin/python scripts/install_memory_hook.py claude --config /절대/경로/prompt-hook.json --remove
```

이 훅만 제거하며 다른 훅/기억 데이터는 그대로 둡니다.

공식 스펙: [Codex Hooks](https://learn.chatgpt.com/docs/hooks),
[Claude Hooks](https://code.claude.com/docs/en/hooks).

## 현재 검증 상태 (2026-11-03)

- 전체 290개 테스트와 ruff/format/mypy 통과. A10 Oracle vk0014 적용 및 API 재시작 완료.
- 실제 Codex 요청에서 훅 컨텍스트 전달 확인. Claude도 훅 원문으로 답하는 후속 검증 성공.
- 승인 원칙 version 1의 6개 항목이 실제 훅의 Kev skip 결과에서도 모두 전달됨을 확인.
- 각 머신은 신뢰·scope·실제 요청 검증이 필요합니다. 모델 준수율이나 검색 관련성을 보장하지 않습니다.
- 초기 Codex 미신뢰·Claude 만료 및 관련 scope 누락은 과거 문제입니다. 현재 장애로 해석하지 마세요.

## 자주 생기는 혼동과 해결 순서

| 증상 | 확인·조치 |
|---|---|
| MCP는 connected인데 기억 확인 훅이 안 보임 | MCP 연결과 훅 설치는 별개다. 사용하는 클라이언트 머신에 설치했는지 확인한다. |
| Codex에서 설치 후에도 실행 안 됨 | /hooks에서 UserPromptSubmit의 memory_prompt_hook.py 명령을 검토·신뢰한다. 현재 앱이 새 설정을 읽지 않으면 새 세션에서 확인한다. |
| Claude는 훅이 실행되는데 답변이 안 나옴 | 감사 로그 COMPLETE와 클라이언트 오류를 구분한다. 인증·만료 오류는 클라이언트 안내에 따라 해결한 뒤 새 요청으로 검증한다. |
| decision이 skip임 | MCP 호출 누락이 아니다. knowledge_decide를 호출한 뒤 Kev가 추가 검색을 생략한 것이다. |
| COMPLETE인데 관련 없는 기억이 나옴 | 실행 성공은 검색 정확도 보장이 아니다. 확인된 scope 매핑과 질문을 점검하고 에이전트가 무관한 결과를 제외해야 한다. |
| 다른 프로젝트 기억이 빠짐 | scope_roots에 그 경로와 확인된 scope를 추가한다. public 프로젝트와 legacy 프로젝트의 scope를 임의로 같다고 취급하지 않는다. |
| MCP 오류로 요청이 막힘 | launcher·SSH·서비스 연결을 복구한다. 필요하면 사용자가 훅을 명시적으로 제거한다. 실패를 기억 없음으로 처리하지 않는다. |

“claude도?”, “그 설정은?”처럼 짧은 후속 요청은 그 문장만으로 정확한 대상을 찾기 어렵다.
모든 요청에서 Kev가 최근 대화 필요성과 독립 검색 가능성을 함께 판단합니다. 특정 문구 목록은 쓰지 않습니다. 주제가 바뀌면 현재 질문만 검색하고, 판단이 불확실하면 agent_review로 에이전트가 맥락을 확인합니다.
이 훅이 답변 정확성이나 저장 누락까지 자동으로 보장하는 것은 아니다.

## 다른 머신에 적용·업데이트

1. 공개 저장소를 내려받고 설치 가이드로 Python 환경과 MCP 연결을 준비한다.
2. 그 머신에서 실제 실행 가능한 launcher와 scope_roots를 설정한다. 다른 머신의 절대 경로를 복사하지 않는다.
3. 사용하는 클라이언트별 설치 명령을 실행한다. Codex의 훅 신뢰는 각 머신에서 별도로 검토한다.
4. 스크립트 직접 시험과 실제 사용자 요청 시험을 각각 수행한다.
5. 업데이트 시 소스를 갱신하고 경로·훅 명령이 바뀌었으면 설치 명령을 다시 실행한다.
   Codex가 재검토를 요구하면 /hooks에서 변경을 확인한다. 기억 데이터는 이 설치/제거로 삭제되지 않는다.

전역 사용자 훅으로 설치되므로 해당 클라이언트의 모든 프로젝트 요청에 적용된다.
매 요청마다 원격 호출 시간이 추가된다. 모델이 호출을 선택한 기록과 훅이 독립 MCP 클라이언트로 실행한 기록은
UI에서 다르게 보일 수 있으므로, 도구 말풍선 유무만 보지 말고 감사 기록과 주입된 check_id로 확인한다.


## 관련 프로젝트의 기록이 검색에서 빠질 때

원래 작업 폴더와 공개 배포 저장소가 다르면 저장 scope도 다를 수 있습니다.
2026-11-03 사례에서는 기존 폴더가 project:vector_knowledge만 검색해
project:adb-agent-knowledge에 저장된 '22개 도구 설정'을 놓쳤습니다.
훅 실행 실패나 DB 기록 부재가 아니라 검색 범위 누락이었습니다.

확인된 관련 범위만 다음처럼 명시적으로 지정할 수 있습니다.

```json
{
  "scope_roots": {
    "/absolute/path/to/legacy-workspace": [
      "project:legacy-workspace",
      "project:public-project"
    ]
  }
}
```

배열은 최대 10개이며 global은 자동 포함합니다. 기존 단일 문자열 설정도 계속 지원합니다.
폴더 이름이 비슷하다는 이유로 자동 연결하지 않으며, 조회 범위를 넓혀도 프로젝트 ID나 저장 위치를 합치지 않습니다.
추가 MCP 검색을 하는 에이전트도 훅에서 전달된 scopes를 유지해야 합니다.
로컬 코드가 오래된 별도 체크아웃일 수 있으므로 '현재 폴더에 없다'를 '기록이나 구현 자체가 없다'로 확대하지 마세요.

검증: 기존 폴더 cwd에서 같은 '22개 설정' 질문을 훅에 보내 정확한 기록 ID와 원문 반환을 확인했습니다.
284개 테스트 통과. 실제 MCP 원문 조회 결과로 범위를 검증했으며, 검색 상위 결과 누락을 부재 증명으로 쓰지 않습니다.

후속 실제 Claude 검증 성공(2026-11-03): 기존 폴더에서 추가 모델 도구 호출을 비활성화한 읽기 전용 요청을 보냈고, Claude는 훅이 주입한 원문만으로 MCP_TOOL_PROFILE=memory, 22개, 기록 제목과 check_id를 정확히 답했다. 초기 만료/검색 범위 문제 이후 답변 컨텍스트 전달까지 확인된 상태다.

## 사용자 원칙

새 훅은 Kev skip에도 원칙 조회 성공을 요구합니다. API/MCP·vk0014를 먼저 적용하고 훅을 업데이트하세요. 도구 수는 늘지 않습니다. [원칙 관리](user-principles.md) · [English](user-principles.en.md).


## 일반적인 대화 맥락 처리

`knowledge_decide(resolve_context=true)`는 한 번의 Kev 호출로 조회 필요성·대화 참조 필요성·독립 검색 가능성을 점수화합니다.
`retrieval_query`는 선택된 입력의 조합이며 생성형 모델이 새로 작성한 문장이 아닙니다. `context_used`로 맥락 사용 여부를 확인합니다.
맥락/독립 점수 차이가 `KEV_CONTEXT_MARGIN`(기본 0.1)보다 작으면 검색어를 억지로 정하지 않고 검토로 넘깁니다.
noul은 예일 확률이고 Kev는 체크포인트별 temperature 보정을 제공합니다. 다만 우리 한국어 요청에서의 확률 보정·정확도는 별도로 검증해야 하며 모든 표현의 정확도를 보장하지 않습니다. 에이전트는 무관한 검색 결과를 배제해야 합니다.

표준 `~/.codex/sessions`, `~/.claude/projects` 안의 현재 session_id 파일만 읽습니다.
다른 위치는 훅 설정 `transcript_roots` 배열로 명시합니다. `followup_context=false`로 대화 읽기를 끌 수 있습니다.
대화 사본·요약 캐시를 만들지 않습니다. 경로/형식이 없거나 지원되지 않으면 에이전트 검토로 넘길 수 있습니다.
서버의 새 `resolve_context` 인자가 없을 때도 원칙은 조회하지만, 미해결 검색을 강행하지 않습니다. 서버와 클라이언트를 함께 업데이트하세요.
Codex는 transcript 형식을 안정적인 계약으로 보장하지 않으므로 클라이언트 업데이트 후 실제 훅을 확인해야 합니다.
공식 입력 설명: [Codex](https://learn.chatgpt.com/docs/hooks#common-input-fields), [Claude](https://code.claude.com/docs/en/hooks).

합성 평가: `python -m scripts.evaluate_context_routing --output .run/context-routing.json` (설정된 Kev 필요, 지식 쓰기 없음).

### Graph retrieval configuration

The hook defaults to `graph_mode=auto`, retaining Kev graph routing. Set `always` for explicit expansion or `never` to defer graph retrieval to the agent. `graph_expansion=deferred_to_agent` does not mean no relationships exist. The native RDF G_ID query restoration is documented in [validation](../design/0046-v3-recovery/design.md).


### 인덱스 탐색에서 시간 초과가 날 때

KEV 점수 호출과 선택된 인덱스 항목 조회를 각각 측정하세요. 2026-11-22 사례에서
KEV는 0.165초였고 각 인덱스의 RDF 확인은 22초씩 걸렸습니다. VK_NAV 조회가
RDF 행마다 GET_MODEL 이름 변환을 반복하던 문제를 G_ID 선필터로 수정했습니다.
KEV를 끄거나 훅 시간 제한을 늘리는 것으로 원인 수정을 대신하지 않습니다.
측정·검증 한계는 [RDF 복구 설계](../design/0046-v3-recovery/design.md)를 참고하세요.

다른 기기에서 HTTPS 방식으로 설정·전환하는 단계별 작업 명세: [memory-hook-http.md](memory-hook-http.md)
