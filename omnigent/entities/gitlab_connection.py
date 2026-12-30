"""Per-user GitLab PAT connection entity."""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class GitLabConnection:
    """A user's connected GitLab account.

    :param access_token: Decrypted personal access token, or ``None`` when the
        store returned a metadata-only view (status endpoints).
    """

    user_id: str
    gitlab_username: str
    gitlab_name: str
    gitlab_email: str
    gitlab_user_id: int
    host: str
    access_token: str | None = dataclasses.field(repr=False)
    created_at: int
    updated_at: int
