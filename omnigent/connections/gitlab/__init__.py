"""Per-user GitLab connection store."""

from __future__ import annotations

from typing import Any, ClassVar

from omnigent.connections import ConnectionStore
from omnigent.entities import GitLabConnection, ProviderConnection


class GitLabConnectionStore(ConnectionStore[GitLabConnection]):
    """GitLab-typed façade over the shared credential store."""

    _PROVIDER: ClassVar[str] = "gitlab"

    @staticmethod
    def _to_entity(conn: ProviderConnection) -> GitLabConnection:
        secret = conn.secret or {}
        meta = conn.metadata
        return GitLabConnection(
            user_id=conn.user_id,
            gitlab_username=str(meta.get("gitlab_username") or ""),
            gitlab_name=str(meta.get("gitlab_name") or ""),
            gitlab_email=str(meta.get("gitlab_email") or ""),
            gitlab_user_id=int(meta.get("gitlab_user_id") or 0),
            host=str(meta.get("host") or ""),
            access_token=secret.get("token") if conn.secret is not None else None,
            created_at=conn.created_at,
            updated_at=conn.updated_at,
        )

    def upsert(
        self,
        user_id: str,
        *,
        host: str,
        gitlab_user_id: int,
        gitlab_username: str,
        gitlab_name: str,
        token: str,
        gitlab_email: str = "",
    ) -> GitLabConnection:
        """Create or replace a user's GitLab connection."""
        conn = self._store.upsert(
            user_id,
            self._PROVIDER,
            secret={"token": token},
            metadata={
                "host": host,
                "gitlab_user_id": gitlab_user_id,
                "gitlab_username": gitlab_username,
                "gitlab_name": gitlab_name,
                "gitlab_email": gitlab_email,
            },
        )
        return self._to_entity(conn)
