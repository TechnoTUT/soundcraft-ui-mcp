"""An in-process soundcraft-api (ASGI transport) in front of a fake mixer."""

from __future__ import annotations

import httpx
import pytest
from soundcraft_api.client import AsyncClient
from soundcraft_api.core.config import Settings as ApiSettings
from soundcraft_api.core.mixer import MixerClient
from soundcraft_api.server import build_app
from soundcraft_ui_mock import default_state


class FakeMixer(MixerClient):
    """MixerClient that records outgoing messages instead of using a socket."""

    def __init__(self) -> None:
        super().__init__("test", tick_sec=0.01)
        self.sent: list[str] = []
        self.state.update(default_state("ui12"))
        self.status = "open"
        self.synced.set()

    def _send(self, message: str) -> None:
        self.sent.append(message)


@pytest.fixture
def mixer() -> FakeMixer:
    return FakeMixer()


@pytest.fixture
async def api(mixer: FakeMixer):
    settings = ApiSettings(raise_rate_db_per_sec=100.0, dyn_raise_rate_per_sec=10.0, ramp_tick_sec=0.01)
    app = build_app(settings, mixer)
    async with AsyncClient("http://soundcraft-api", transport=httpx.ASGITransport(app=app)) as client:
        yield client
