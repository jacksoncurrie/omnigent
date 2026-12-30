"""Export the session owner's GitLab PAT for git and the glab CLI.

GitLab uses a long-lived personal access token and the existing git
credential helper reads ``GITLAB_TOKEN`` directly, so the host sets that env
var from the server's host-credential broker at startup. The workspace-prep
init container calls :func:`write_clone_token` before cloning repositories.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
from pathlib import Path

import httpx

from omnigent.host.identity import HOST_TOKEN_ENV_VAR, MANAGED_HOST_TOKEN_HEADER
from omnigent.host.identity_env import in_managed_sandbox
from omnigent.telemetry.request_headers import client_identity_headers

_TIMEOUT_S = 15.0


def _fetch(server_url: str, host_id: str, host_token: str) -> dict[str, object] | None:
    url = f"{server_url.rstrip('/')}/v1/hosts/{host_id}/credentials/gitlab"
    try:
        resp = httpx.get(
            url,
            headers={**client_identity_headers(), MANAGED_HOST_TOKEN_HEADER: host_token},
            timeout=_TIMEOUT_S,
        )
    except httpx.HTTPError:
        return None
    if resp.status_code == 404:
        try:
            data = resp.json()
        except ValueError:
            return None
        if isinstance(data, dict) and data.get("detail") == "unknown credential provider":
            return {"connected": False}
        return None
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def configure_host_gitlab(server_url: str, host_id: str) -> bool:
    """Set ``GITLAB_TOKEN``/``GITLAB_HOST`` from the owner's broker connection."""
    if not in_managed_sandbox():
        return False
    token = (os.environ.get(HOST_TOKEN_ENV_VAR) or "").strip()
    if not token:
        return False
    data = _fetch(server_url, host_id, token)
    if data is None:
        return False
    if not data.get("connected") or not data.get("token"):
        os.environ.pop("GITLAB_TOKEN", None)
        return False
    os.environ["GITLAB_TOKEN"] = str(data["token"])
    host = str(data.get("host") or "").strip()
    if host:
        os.environ["GITLAB_HOST"] = host
        name = str(data.get("name") or data.get("login") or "").strip()
        email = str(data.get("email") or "").strip()
        _configure_host_git_identity(host, name, email)
    return True


def _configure_host_git_identity(host: str, name: str, email: str) -> None:
    """Set user.name/user.email for GitLab remotes without touching GitHub repos."""
    if not host or not email:
        return
    path = Path(os.path.expanduser("~")) / ".config" / "git" / "omnigent-gitlab.gitconfig"
    with contextlib.suppress(OSError):
        path.parent.mkdir(parents=True, exist_ok=True)
        for key, value in (("user.name", name), ("user.email", email)):
            if value:
                subprocess.run(
                    ["git", "config", "--file", str(path), key, value],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        include_key = f"includeIf.hasconfig:remote.*.url:https://{host}/**.path"
        current = subprocess.run(
            ["git", "config", "--global", "--get-all", include_key],
            capture_output=True,
            text=True,
            check=False,
        )
        if str(path) not in current.stdout.splitlines():
            subprocess.run(
                ["git", "config", "--global", "--add", include_key, str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )


def write_clone_token(server_url: str, host_id: str, host_token: str, path: str) -> None:
    """Write the owner's GitLab PAT to *path* for workspace-prep cloning."""
    target = Path(path)
    token = ""
    data = _fetch(server_url, host_id, host_token) if host_token else None
    if data and data.get("connected") and data.get("token"):
        token = str(data["token"])
    with contextlib.suppress(OSError):
        target.write_text(token, encoding="utf-8")
        target.chmod(0o600)
