import asyncio
import sys

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.fastmcp import FastMCP

from knowledge_app import mcp_server


@pytest.fixture
def launch(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "ROOT", tmp_path)
    monkeypatch.setenv("KNOWLEDGE_API_TOKEN", "synthetic")
    monkeypatch.delenv("MCP_HTTP_PORT", raising=False)
    monkeypatch.delenv("MCP_TOOL_PROFILE", raising=False)
    captured = []
    monkeypatch.setattr(FastMCP, "run", lambda self, transport: captured.append((self, transport)))

    def start(*args):
        monkeypatch.setattr(sys, "argv", ["mcp", *args])
        mcp_server.main()
        return captured[-1]

    return start


def test_transport_defaults_and_precedence(launch, tmp_path, monkeypatch):
    server, transport = launch()
    assert transport == "stdio"
    assert {t.name for t in asyncio.run(server.list_tools())} == mcp_server.CORE_TOOLS
    http = ("--transport", "streamable-http")
    for args in [http, (*http, "--http-port", "0"), (*http, "--http-port", "65536"), ("--http-port", "8080")]:
        with pytest.raises(SystemExit):
            launch(*args)
    (tmp_path / ".env").write_text("MCP_TOOL_PROFILE=memory\nMCP_HTTP_PORT=8200\n")
    monkeypatch.setenv("MCP_TOOL_PROFILE", "graph")
    monkeypatch.setenv("MCP_HTTP_PORT", "8201")
    server, _ = launch(*http)
    assert server.settings.port == 8201
    assert "knowledge_graph_assert" in {t.name for t in asyncio.run(server.list_tools())}
    server, _ = launch(*http, "--http-port", "8202", "--tool-profile", "core")
    assert server.settings.port == 8202
    assert {t.name for t in asyncio.run(server.list_tools())} == mcp_server.CORE_TOOLS


def test_http_handshake_and_origin_checks(launch, tmp_path):
    (tmp_path / ".env").write_text("MCP_TOOL_PROFILE=memory\nMCP_HTTP_PORT=8200\n")
    server, transport = launch("--transport", "streamable-http")
    assert transport == "streamable-http" and server.settings.host == "127.0.0.1"
    app = server.streamable_http_app()

    async def check():
        url = "http://127.0.0.1:8200/mcp"
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client,
        ):
            assert (await client.post(url, json={}, headers={"Host": "wrong.invalid"})).status_code == 421
            assert (
                await client.post(url, json={}, headers={"Origin": "https://example.org"})
            ).status_code == 403
            async with (
                streamable_http_client(url, http_client=client) as (r, w, _),
                ClientSession(r, w) as session,
            ):
                await session.initialize()
                tools = {t.name: t for t in (await session.list_tools()).tools}
                assert "memory_link" in tools
                assert "diagnostics" in tools["knowledge_recall"].inputSchema["properties"]

    asyncio.run(asyncio.wait_for(check(), timeout=8))
