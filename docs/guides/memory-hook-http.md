# 기억 확인 훅을 HTTPS 접속으로 설정하기 (다른 기기용 작업 명세)

다른 기기의 에이전트(Claude Code·Codex)가 이 문서만 보고 그 기기의 기억 확인 훅을 설정·전환하도록 쓴 작업 명세다.
훅이 SSH로 원격 MCP를 띄우는 대신, 기기 토큰으로 서버의 HTTPS MCP에 바로 접속하게 한다.

- 근거 커밋: `6860cf0` (2026-12-15). `mcp_url`·`mcp_token_file` 설정을 처음 지원한다.
- 2026-12-15 Mac mini(기기 `mac-mini`)에서 실제 훅 실행 COMPLETE, 약 0.6초를 확인했다. 다른 기기는 이 절차를 실행한 뒤에만 됐다고 말한다.
- 훅 자체 설명(왜 매 요청 실행하는지, 감사 기록)은 [기억 확인 훅](required-memory-hook.md)을 본다.

## 1. 바뀌는 것

| 항목 | 전 (SSH) | 후 (HTTPS) |
|---|---|---|
| 훅 설정 `prompt-hook.json` | `mcp_command`: SSH launcher 명령 | `mcp_url` + `mcp_token_file` |
| 그 기기에 필요한 것 | 서버 접속 SSH 키 | 기기 토큰 파일 하나 (권한 600) |
| 서버 쪽 프로세스 | 요청마다 MCP 프로세스가 원격에 생김 | 서버에 상시 떠 있는 기기별 MCP 서비스 |

`mcp_url`이 있으면 `mcp_command`는 쓰지 않는다. `scope_roots` 등 나머지 키는 그대로 둔다.

## 2. 시작 전 확인 (하나라도 아니면 멈추고 사용자에게 알린다)

1. 운영체제가 macOS 또는 Linux다. **Windows는 이 훅을 지원하지 않는다** — 훅이 `os.killpg`·프로세스 그룹을 쓴다. Windows에서는 MCP 연결만 쓰고 이 문서를 적용하지 않는다.
2. 이 기기의 MCP 설정에 `vector_knowledge`가 HTTP로 등록돼 있고 연결된다.
   - Claude: `claude mcp get vector_knowledge` → `Type: http`, `✔ Connected`
   - Codex: `~/.codex/config.toml`의 `[mcp_servers.vector_knowledge]`에 `url`이 있다.
   - 없으면 먼저 서버 관리자(사용자)에게 기기 토큰 발급을 요청한다. 서버에서 `~/services/knowledge-mcp-http/add-device.sh <기기이름> <82xx 포트>`로 발급한다. 남의 기기 토큰을 복사해 쓰지 않는다(출처 기록이 섞인다).
3. 이 저장소 체크아웃이 있다. 없으면 `git clone https://github.com/devmrko/adb-agent-knowledge.git`.

## 3. 절차

경로 예시는 macOS 기준이다. `<체크아웃>`은 저장소 절대 경로, `<설정폴더>`는 `~/.config/adb-agent-knowledge`를 권장한다.

### 3-1. 코드 갱신

```sh
cd <체크아웃>
git status --short          # 로컬 변경이 있으면 보존 방법을 사용자에게 묻는다
git pull --ff-only
git log --oneline | grep -q 6860cf0 && echo ok
./uvw sync --locked --python 3.12 --extra knowledge --extra mcp   # .venv가 없거나 mcp 패키지가 없을 때
```

### 3-2. 토큰 파일 만들기

토큰 값을 화면·채팅·셸 기록·Git에 남기지 않는다. 이 기기 MCP 설정에 이미 있는 토큰을 그대로 옮긴다.

Claude 설정에서 옮기는 경우:

```sh
mkdir -p <설정폴더>
python3 - <<'EOF'
import json, os
d = json.load(open(os.path.expanduser("~/.claude.json")))
h = d["mcpServers"]["vector_knowledge"]["headers"]["Authorization"]
assert h.startswith("Bearer ")
p = os.path.expanduser("~/.config/adb-agent-knowledge/mcp-token")
fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, (h[7:].strip() + "\n").encode()); os.close(fd); os.chmod(p, 0o600)
print("written, prefix", h[7:10])   # km- 이 나와야 한다
EOF
ls -l <설정폴더>/mcp-token          # -rw------- 이어야 한다
```

Codex만 쓰는 기기는 `config.toml`의 `bearer_token_env_var`가 가리키는 환경변수 값, 또는 `http_headers`의 값을 같은 방식으로 파일에 쓴다.

### 3-3. 훅 설정 파일

- 이미 `<설정폴더>/prompt-hook.json`이 있으면 먼저 백업한다: `cp -p prompt-hook.json prompt-hook.json.bak-ssh-$(date +%Y%m%d)`.
  그다음 `mcp_command` 키를 지우고 아래 두 키를 넣는다. `scope_roots`는 건드리지 않는다.
- 없으면 `cp config/prompt-hook.http.example.json <설정폴더>/prompt-hook.json` 후 값을 채운다.
  `scope_roots`에는 사용자가 확인한 프로젝트 폴더 → scope만 넣는다. 폴더 이름으로 scope를 추측하지 않는다.

```json
"mcp_url": "https://ai.cloud-handson.com/knowledge-mcp",
"mcp_token_file": "/Users/<사용자>/.config/adb-agent-knowledge/mcp-token",
```

`mcp_url`은 그 기기 MCP 설정의 주소와 같아야 한다. `mcp_token_file`은 절대 경로로 쓴다.

### 3-4. 훅 등록 (처음 설치하는 기기만)

이미 훅이 등록돼 있고 같은 `prompt-hook.json`을 가리키면 이 단계는 건너뛴다(설정 파일만 바뀌면 된다).

```sh
./.venv/bin/python scripts/install_memory_hook.py claude --config <설정폴더>/prompt-hook.json
./.venv/bin/python scripts/install_memory_hook.py codex  --config <설정폴더>/prompt-hook.json
```

- 기존 다른 훅은 유지되고, 수정 전 설정은 옆에 `.memory-hook-시각.bak`으로 백업된다.
- Codex는 `/hooks`에서 새 명령을 사용자가 직접 신뢰해야 실행된다. 신뢰 전에는 활성화됐다고 보고하지 않는다.

## 4. 확인 (완료 기준)

1. 훅 단독 실행 — 출력에 `hookSpecificOutput`이 있어야 한다.
   ```sh
   printf '%s' '{"hook_event_name":"UserPromptSubmit","prompt":"확인","cwd":"'"$HOME"'"}' \
     | ./.venv/bin/python scripts/memory_prompt_hook.py --config <설정폴더>/prompt-hook.json | head -c 200
   ```
2. 감사 기록 마지막 줄이 `"status": "COMPLETE"`, `"tools": ["knowledge_principles"]`다.
   ```sh
   tail -1 ~/.local/state/adb-agent-knowledge/*.jsonl
   ```
3. 새 Claude/Codex 세션에서 아무 메시지를 보내면 응답 컨텍스트에 "User-approved response/work principles"가 들어온다.
   훅이 실패하면 요청 자체가 막히므로 바로 드러난다. 막힐 때 메시지는
   `Principle check failed. Fix the MCP connection ...`(접속 실패) 또는 `Memory hook failed to start.`(훅 실행 실패)다.
   원인은 감사 기록의 `failure`에 있다(아래 표).

에이전트 샌드박스에서 1번을 실행하면 네트워크나 `~/.local/state` 쓰기가 막혀 BLOCKED가 날 수 있다. 그 경우 샌드박스 밖에서 다시 확인하고, 샌드박스 때문인지 보고한다.

## 5. 실패 시

| 증상 (감사 기록 `failure`) | 원인 | 조치 |
|---|---|---|
| `token file must not be readable by group or others` | 토큰 파일 권한이 600이 아님 | `chmod 600 <설정폴더>/mcp-token` |
| `invalid token file` | 빈 파일이거나 공백 포함 | 3-2 다시 |
| `FileNotFoundError` | `mcp_token_file` 경로 오타·상대 경로 | 절대 경로로 수정 |
| `invalid mcp_url` | `https://`로 시작하지 않음 | 주소 수정 |
| `HTTPStatusError: ... 401 Unauthorized` (2026-12-15 잘못된 토큰으로 확인) | 토큰이 서버에 없음(회수됨·오타) | 사용자에게 토큰 재발급 요청 |
| `timeout` | 서버·네트워크 지연, 45초 초과 | 서버 상태 확인: `systemctl --user status knowledge-mcp@<기기이름>` |
| `KeyError: 'mcp_command'` | 3-1 코드 갱신 안 됨(옛 훅) | `git pull` 후 `6860cf0` 포함 확인 |

되돌리기: `cp -p prompt-hook.json.bak-ssh-<날짜> prompt-hook.json`. 훅 등록 자체는 바꾸지 않았으므로 이것으로 충분하다.

## 6. 하지 않는 것

- 토큰 값을 출력·채팅·커밋하지 않는다. `prompt-hook.json`에 토큰을 넣지 않는다.
- 다른 기기의 토큰·`.env`·SSH 키·Wallet을 복사하지 않는다. 훅과 MCP 클라이언트에는 Wallet이 필요 없다.
- 이 작업으로 서버 설정, 사용자 원칙, DB 지식을 바꾸지 않는다.
- 커밋·push는 사용자가 요청할 때만 한다.
