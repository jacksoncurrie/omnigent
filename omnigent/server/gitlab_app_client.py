"""Minimal GitLab API client for validating personal access tokens."""

from __future__ import annotations

import httpx

from omnigent.server.gitlab_app import GitLabConfig


class GitLabError(Exception):
    """A GitLab API call failed or returned an unusable payload."""


class GitLabClient:
    """Stateless GitLab API client bound to one instance config."""

    def __init__(self, config: GitLabConfig) -> None:
        self.config = config

    async def fetch_user(self, token: str) -> dict[str, object]:
        """Return the authenticated GitLab user for *token*."""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    f"{self.config.api_base}/user",
                    headers={"PRIVATE-TOKEN": token},
                )
        except httpx.HTTPError as exc:
            raise GitLabError("GitLab request failed") from exc
        if response.status_code != 200:
            raise GitLabError(f"GitLab rejected token ({response.status_code})")
        try:
            data = response.json()
        except ValueError as exc:
            raise GitLabError("GitLab returned invalid JSON") from exc
        if not isinstance(data, dict) or "id" not in data or "username" not in data:
            raise GitLabError("GitLab user payload is incomplete")
        return data
