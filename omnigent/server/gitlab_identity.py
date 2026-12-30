"""Resolve a user's GitLab PAT for the credential broker."""

from __future__ import annotations

import asyncio

from omnigent.connections.gitlab import GitLabConnectionStore
from omnigent.server.gitlab_app_client import GitLabClient


async def resolve_gitlab_credential(
    user_id: str,
    *,
    store: GitLabConnectionStore,
    client: GitLabClient | None = None,
) -> dict[str, object] | None:
    """Return the broker payload for *user_id*, or ``None`` when not connected."""
    connection = await asyncio.to_thread(store.get, user_id, with_tokens=True)
    if connection is None or not connection.access_token:
        return None
    host = connection.host or (client.config.host if client is not None else "")
    return {
        "username": "oauth2",
        "token": connection.access_token,
        "login": connection.gitlab_username,
        "name": connection.gitlab_name,
        "email": connection.gitlab_email,
        "host": host,
    }
