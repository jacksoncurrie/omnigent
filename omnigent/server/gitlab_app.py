"""GitLab self-hosted PAT integration configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class GitLabConfig:
    """A GitLab instance origin for personal-access-token connections."""

    host: str

    @property
    def api_base(self) -> str:
        return f"https://{self.host}/api/v4"

    @classmethod
    def from_env(cls) -> GitLabConfig | None:
        raw = (os.environ.get("OMNIGENT_GITLAB_HOST") or os.environ.get("GITLAB_HOST") or "").strip()
        if not raw:
            return None
        host = raw.split("://", 1)[-1].split("/", 1)[0].strip()
        if not host or any(ch.isspace() for ch in host):
            return None
        return cls(host=host)
