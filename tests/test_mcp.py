"""The MCP server must import and register every tool (no network needed)."""
import asyncio

import pytest

mcp_mod = pytest.importorskip("surfaceo.mcp_server")

EXPECTED = {"audit_site", "get_findings", "audit_page", "ai_crawler_access", "validate_schema", "generate_schema",
            "core_web_vitals", "draft_llms_txt", "track_ai_visibility", "search_data_opportunities", "plan_fixes",
            "apply_fixes", "monitor_changes", "build_report", "build_proposal"}


def test_tools_registered():
    tools = asyncio.run(mcp_mod.mcp.list_tools())
    names = {t.name for t in tools}
    assert EXPECTED <= names, EXPECTED - names


def test_audit_tool_roundtrip(bad_site, tmp_path, monkeypatch):
    monkeypatch.setenv("SURFACEO_DATA_DIR", str(tmp_path))
    out = mcp_mod.audit_site(bad_site + "/", max_pages=5)
    assert out["scores"]["overall"] < 90 and out["findings"]
    assert mcp_mod.get_findings(category="geo")
    plan = mcp_mod.plan_fixes()
    assert plan["changes"]
