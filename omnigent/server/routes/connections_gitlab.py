"""GitLab PAT connection routes.

Mounted under ``/v1`` when a GitLab instance is configured. Users paste a
personal access token; the server validates it against ``/api/v4/user`` and
stores it encrypted for the sandbox credential broker.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from omnigent.connections.gitlab import GitLabConnectionStore
from omnigent.server.auth import RESERVED_USER_LOCAL, AuthProvider
from omnigent.server.gitlab_app import GitLabConfig
from omnigent.server.gitlab_app_client import GitLabClient, GitLabError
from omnigent.server.routes._auth_helpers import require_user

_logger = logging.getLogger(__name__)


class GitLabConnectRequest(BaseModel):
    token: str


def _status_payload(
    config: GitLabConfig, connection: Any | None
) -> dict[str, object]:
    if connection is None:
        return {
            "enabled": True,
            "connected": False,
            "connected_at": None,
            "host": config.host,
            "username": None,
            "name": None,
        }
    return {
        "enabled": True,
        "connected": True,
        "connected_at": connection.created_at,
        "host": connection.host or config.host,
        "username": connection.gitlab_username,
        "name": connection.gitlab_name,
    }


def create_connections_gitlab_router(
    config: GitLabConfig,
    store: GitLabConnectionStore,
    *,
    auth_provider: AuthProvider | None = None,
    client: GitLabClient | None = None,
) -> APIRouter:
    """Build the GitLab PAT connection router."""
    api = client if client is not None else GitLabClient(config)
    router = APIRouter()

    def _current_user(request: Request) -> str:
        user_id = require_user(request, auth_provider)
        return user_id if user_id is not None else RESERVED_USER_LOCAL

    @router.get("/connections/gitlab/status")
    async def status(request: Request) -> dict[str, object]:
        user_id = _current_user(request)
        connection = await asyncio.to_thread(store.get, user_id)
        return _status_payload(config, connection)

    @router.post("/connections/gitlab/connect")
    async def connect(request: Request, payload: GitLabConnectRequest) -> dict[str, object]:
        user_id = _current_user(request)
        token = payload.token.strip()
        if not token:
            raise HTTPException(status_code=400, detail="GitLab token is required")
        try:
            user = await api.fetch_user(token)
        except (GitLabError, httpx.HTTPError, ValueError) as exc:
            _logger.warning("GitLab token validation failed for %s: %s", user_id, exc)
            raise HTTPException(status_code=400, detail="GitLab rejected the token") from exc
        connection = await asyncio.to_thread(
            store.upsert,
            user_id,
            host=config.host,
            gitlab_user_id=int(user["id"]),
            gitlab_username=str(user.get("username") or ""),
            gitlab_name=str(user.get("name") or user.get("username") or ""),
            gitlab_email=str(user.get("commit_email") or user.get("email") or ""),
            token=token,
        )
        _logger.info("GitLab account %s connected for %s", connection.gitlab_username, user_id)
        return _status_payload(config, connection)

    @router.post("/connections/gitlab/disconnect")
    async def disconnect(request: Request) -> dict[str, bool]:
        user_id = _current_user(request)
        removed = await asyncio.to_thread(store.delete, user_id)
        return {"disconnected": removed}

    return router
