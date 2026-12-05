"""Runtime configuration from environment variables."""

from __future__ import annotations

import os

from pydantic import BaseModel


class Settings(BaseModel):
    # soundcraft-api server; None means SOUNDCRAFT_API_URL or the client's default
    api_url: str | None = None
    api_token: str | None = None

    # Streamable HTTP transport of this MCP server
    http_host: str = "127.0.0.1"
    http_port: int = 8000
    auth_token: str | None = None
    # explicitly allow Streamable HTTP without authentication on a non-localhost address
    http_no_auth: bool = False

    @classmethod
    def from_env(cls) -> Settings:
        env = os.environ
        mapping = {
            "api_url": "SOUNDCRAFT_API_URL",
            "api_token": "SOUNDCRAFT_API_TOKEN",
            "http_host": "MCP_HTTP_HOST",
            "http_port": "MCP_HTTP_PORT",
            "auth_token": "MCP_AUTH_TOKEN",
            "http_no_auth": "MCP_HTTP_NO_AUTH",
        }
        values = {field: env[var] for field, var in mapping.items() if env.get(var)}
        return cls(**values)
