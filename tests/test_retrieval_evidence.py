import asyncio
import hashlib
from uuid import uuid4

import httpx
import pytest
from mcp.server.fastmcp.exceptions import ToolError

from knowledge_app.mcp_server import KnowledgeAPI, create_server
from scripts.evaluate_knowledge import Case, Reference, aggregate, diagnose


def test_read_receipt_and_diagnostics():
    def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"text": "앞가나다끝"})
        import json

        body = json.loads(request.content)
        assert "diagnostics" not in body
        if body["contains_sensitive"]:
            return httpx.Response(200, json={"items": []})
        return httpx.Response(
            200,
            json={
                "items": [],
                "plan": {"route": "index"},
                "indexes": [{"items": [{}], "next_offset": 8}],
                "fallbacks": ["index_empty_use_direct"] if body["text"] == "fallback" else [],
            },
        )

    async def run():
        server = create_server(
            KnowledgeAPI("http://localhost", "test", transport=httpx.MockTransport(handler)), profile="core"
        )

        async def call(name, **args):
            return (await server.call_tool(name, args))[1]

        page = dict(knowledge_id=str(uuid4()), revision_id=str(uuid4()), offset=1, max_chars=3)
        result = await call("knowledge_get_content", **page)
        receipt = result["read_receipt"]
        assert receipt["sha256"] == hashlib.sha256("가나다".encode()).hexdigest()
        assert receipt["end_exclusive"] == result["next_offset"] == 4
        await call("knowledge_get_content", **page, expected_sha256=receipt["sha256"])
        with pytest.raises(ToolError, match="digest mismatch"):
            await call("knowledge_get_content", **(page | {"offset": 2}), expected_sha256=receipt["sha256"])
        assert "diagnostics" not in await call("knowledge_recall", request={"text": "index"})
        for text, count in [("index", None), ("fallback", 0)]:
            info = (await call("knowledge_recall", request={"text": text}, diagnostics=True))["diagnostics"]
            assert info["direct_count"] == count and info["more_pages"]
        assert (
            await call(
                "knowledge_recall", request={"text": "private", "contains_sensitive": True}, diagnostics=True
            )
        )["diagnostics"] == {"status": "withheld"}

    asyncio.run(run())


def test_misses_are_counted_per_case():
    refs = [Reference(knowledge_id=uuid4(), revision_id=uuid4()) for _ in range(8)]
    case = Case(
        id="one",
        search={"query": "설정"},
        expected=refs[:2],
        forbidden=[refs[2]],
        split="test",
        origin="fixture",
    )
    assert diagnose(case, []) == ["empty_result"]
    ranked = [r.key() for r in refs[2:]] + [refs[0].key(), (str(refs[1].knowledge_id), str(uuid4()))]
    issues = diagnose(case, ranked)
    assert issues == ["below_top_5", "different_revision", "forbidden_hit"]
    assert aggregate([{"metrics": {}, "diagnosis": issues}])["failure_cases"]["different_revision"] == 1
    assert diagnose(case, [refs[3].key()]) == ["outside_returned_results"]
    assert diagnose(case, [r.key() for r in refs[:2]]) == []
