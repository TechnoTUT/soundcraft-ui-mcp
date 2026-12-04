"""End-to-end through the MCP protocol: MCP client -> MCP server -> soundcraft-api -> fake mixer."""

import json

import httpx
from mcp.client import Client
from soundcraft_api.client import AsyncClient
from soundcraft_api.core import converters as cv

from soundcraft_ui_mcp.config import Settings
from soundcraft_ui_mcp.server import build_server


def payload(result):
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


async def test_tools_via_mcp(api, mixer):
    async with Client(build_server(Settings(), api=api)) as client:
        tools = {t.name for t in (await client.list_tools()).tools}
        assert {"get_mixer_overview", "set_fader", "set_aux_send", "set_eq_band", "set_compressor"} <= tools

        ov = payload(await client.call_tool("get_mixer_overview", {}))
        assert ov["model"] == "ui12"

        res = await client.call_tool("set_fader", {"channel_type": "input", "channel": 1, "db": -20})
        assert not res.is_error
        assert payload(res)["after_db"] == -20

        res = await client.call_tool("set_fader", {"channel_type": "master", "db": 6})
        assert res.is_error
        assert "confirm" in res.content[0].text

        res = await client.call_tool("set_fader", {"channel_type": "input", "channel": 12, "db": -20})
        assert res.is_error

        res = await client.call_tool("set_fader", {"channel_type": "input", "db": -20})
        assert res.is_error and "channel" in res.content[0].text


async def test_graphic_eq_by_frequency(api, mixer):
    async with Client(build_server(Settings(), api=api)) as client:
        args = {"target": "aux", "aux": 2, "frequency_hz": 2600, "gain_db": -6}
        res = await client.call_tool("set_graphic_eq_band", args)
        assert not res.is_error
        assert mixer.get("a.1.eq.peak.21") == cv.geq_db_to_value(-6)  # 2.5 kHz

        res = await client.call_tool("set_graphic_eq_band", {"target": "aux", "gain_db": -6, "band": 3})
        assert res.is_error and "aux" in res.content[0].text

        res = await client.call_tool("reset_graphic_eq", {"target": "aux", "aux": 2})
        assert res.is_error and "confirm" in res.content[0].text


async def test_dynamics_and_mute(api, mixer):
    async with Client(build_server(Settings(), api=api)) as client:
        res = await client.call_tool("set_compressor", {"channel_type": "input", "channel": 1, "softknee": True})
        assert not res.is_error
        res = await client.call_tool("set_mute", {"channel_type": "input", "channel": 7, "muted": True})
        assert not res.is_error
        assert mixer.get("i.6.mute") == 1


async def test_api_unreachable_is_a_tool_error():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    api = AsyncClient("http://soundcraft-api", transport=httpx.MockTransport(refuse))
    async with Client(build_server(Settings(), api=api)) as client:
        res = await client.call_tool("get_mixer_overview", {})
        assert res.is_error and "soundcraft-api" in res.content[0].text
