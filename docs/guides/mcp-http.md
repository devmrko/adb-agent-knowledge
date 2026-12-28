# 다른 기기에서 HTTPS로 MCP 연결하기

API와 워커를 준비한 서버에서 실행합니다. 기존 stdio 실행 명령은 그대로 사용할 수 있습니다.
아래 예시는 8200번 포트에서 기기 하나를 담당합니다.

```sh
./scripts/run_knowledge_mcp.sh --transport streamable-http --http-port 8200 --tool-profile memory
```

매번 옵션을 쓰지 않으려면 서버 체크아웃의 .env에 두 값을 넣습니다.

```dotenv
MCP_HTTP_PORT=8200
MCP_TOOL_PROFILE=memory
```

이후 `./scripts/run_knowledge_mcp.sh --transport streamable-http`로 실행합니다.
포트와 프로필은 각각 명령행 옵션 → 프로세스 환경 변수 → .env 순서로 정합니다.
프로필을 생략하면 core입니다. HTTP 포트는 1~65535 사이에서 지정합니다.
기존 MCP와 동일한 KNOWLEDGE_API_URL 및 KNOWLEDGE_API_TOKEN 설정을 사용합니다.
로컬 개발 토큰은 서버의 .env에서만 사용합니다.

## 원격 접속 구성

이 실행기는 127.0.0.1의 /mcp에서만 수신합니다. 로컬 포트 자체에는 클라이언트 인증이
없으며 같은 호스트의 프로세스가 서버 계정의 도구를 사용할 수 있으므로 신뢰할 수 있는 호스트에서 실행합니다.
한 프로세스는 API 계정과 도구 프로필을 공유합니다. 기기마다 별도 프로세스·포트와
KNOWLEDGE_MACHINE_ID, KNOWLEDGE_MACHINE_LABEL을 사용하세요. 프로필은 접근 권한을 구분하지 않습니다.

1. HTTPS 프록시가 기기 토큰을 검증하고 잘못된 요청을 거절하도록 설정합니다. 인증된 기기만 전용 포트로 전달합니다.
2. 외부 경로를 내부 `http://127.0.0.1:8200/mcp`로 연결합니다. upstream Host를 `127.0.0.1:8200`으로 지정합니다.
   기기용 Authorization은 프록시에서 소비합니다. MCP 세션과 프로토콜 헤더를 유지하고 SSE 버퍼링을 끕니다.
   브라우저 Origin을 허용하지 않습니다. POST, GET, DELETE에 동일한 인증을 적용합니다.
3. 외부에서 무인증 요청이 401 또는 403인지 먼저 확인합니다. 기기 전용 토큰으로 새 MCP 연결을 열고
   initialize 후 tools/list에서 memory_link와 knowledge_recall의 diagnostics를 확인합니다.
   [검색 진단과 근거 확인](retrieval-evidence.md)으로 실제 호출까지 시험할 수 있습니다.
4. 훅도 같은 HTTPS 경로를 사용하려면 [기억 확인 훅 설정](memory-hook-http.md)의 예시 주소를 자신의 주소로 바꿉니다.
   클라이언트에는 서버의 DB Wallet이나 API 토큰을 복사하지 않습니다.

421이면 upstream Host와 포트를, 403이면 프록시 인증과 Origin을 확인합니다.
memory_link가 보이지 않으면 환경 변수와 시작 옵션이 .env보다 우선하는지 확인합니다.
설정은 시작할 때 읽습니다. 실행 중인 서비스의 변경은 운영자와 재시작 시점을 조율합니다.

## English

Run the command above from a configured checkout with the Knowledge API and worker available.
The default transport is stdio. For Streamable HTTP, set a port explicitly. Flags override
environment variables and then .env. The fallback profile is core. Use memory for memory_link.
This is an unauthenticated loopback backend for a trusted host. Each process shares one API identity
and tool selection. Run one process per device with its own port and machine identity.
Terminate TLS and authenticate every method at a reverse proxy before routing to the assigned
loopback port. Set the upstream Host to 127.0.0.1:8200 for this example, forward to /mcp,
consume the device token at the proxy, preserve MCP headers and disable SSE buffering.
Browser origins are rejected. Verify unauthenticated requests fail, then check initialize,
tools/list and a read-only recall. The launcher does not install a proxy or issue credentials.
