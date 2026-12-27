"""Serve the Pulse MCP server over Streamable HTTP with bearer-token auth."""

import os

from fastmcp.server.auth.providers.jwt import StaticTokenVerifier

from pulse.mcp_server import mcp

# Development only: real deployments verify JWTs (see JWTVerifier below).
mcp.auth = StaticTokenVerifier(
    tokens={
        os.environ["PULSE_MCP_TOKEN"]: {
            "client_id": "atlas-ai",
            "scopes": ["pulse:read"],
        }
    },
    required_scopes=["pulse:read"],
)

app = mcp.http_app(path="/mcp")
