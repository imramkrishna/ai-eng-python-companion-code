"""Serve the triage MCP server over Streamable HTTP (run with uvicorn)."""

import httpx
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware.rate_limiting import RateLimitingMiddleware

from prtriage.audit import AuditLog
from prtriage.fake_github import FakeGitHub
from prtriage.github import GitHubClient
from prtriage.mcp_server import build_server
from prtriage.settings import get_settings

settings = get_settings()
transport = httpx.MockTransport(FakeGitHub().handler) if settings.fake_github else None
gh = GitHubClient(
    settings.github_token.get_secret_value(),
    base_url=settings.github_api_url,
    api_version=settings.github_api_version,
    transport=transport,
)
mcp = build_server(gh, AuditLog(settings.database_url), settings.allowed_repos)

# Development tokens. In production, verify JWTs from your identity provider.
mcp.auth = StaticTokenVerifier(
    tokens={
        settings.mcp_read_token.get_secret_value(): {
            "client_id": "triage-agent",
            "scopes": ["github:read"],
        },
        settings.mcp_write_token.get_secret_value(): {
            "client_id": "triage-applier",
            "scopes": ["github:read", "github:write"],
        },
    },
    required_scopes=["github:read"],
)


def client_id(context) -> str:
    token = get_access_token()
    return token.client_id if token else "anonymous"


# One token bucket per client: a looping agent cannot burn the GitHub quota.
mcp.add_middleware(
    RateLimitingMiddleware(
        max_requests_per_second=5, burst_capacity=20, get_client_id=client_id
    )
)

app = mcp.http_app(path="/mcp")
