/**
 * Client for the GitLab PAT integration endpoints
 * (``/v1/connections/gitlab/*``).
 */

import { authenticatedFetch } from "./identity";

/** Shape of ``GET /v1/connections/gitlab/status``. */
export interface GitlabConnectionStatus {
  /** Whether a GitLab instance is configured on the server. */
  enabled: boolean;
  /** Whether the current user has connected a personal access token. */
  connected: boolean;
  /** Connected GitLab username, or null. */
  username: string | null;
  /** Connected GitLab display name, or null. */
  name: string | null;
  /** GitLab host, or null. */
  host: string | null;
  /** Unix epoch seconds the account was connected, or null. */
  connected_at: number | null;
}

/** Fetch the current user's GitLab connection status. */
export async function fetchGitlabStatus(): Promise<GitlabConnectionStatus> {
  const res = await authenticatedFetch("/v1/connections/gitlab/status");
  if (!res.ok) {
    throw new Error(`GitLab status failed: ${res.status}`);
  }
  return (await res.json()) as GitlabConnectionStatus;
}

/** Validate and store a GitLab personal access token. */
export async function connectGitlab(token: string): Promise<GitlabConnectionStatus> {
  const res = await authenticatedFetch("/v1/connections/gitlab/connect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  if (!res.ok) {
    let detail = `GitLab connect failed: ${res.status}`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // Keep the status-based fallback message.
    }
    throw new Error(detail);
  }
  return (await res.json()) as GitlabConnectionStatus;
}

/** Disconnect the current user's GitLab account. */
export async function disconnectGitlab(): Promise<void> {
  const res = await authenticatedFetch("/v1/connections/gitlab/disconnect", {
    method: "POST",
  });
  if (!res.ok) {
    throw new Error(`GitLab disconnect failed: ${res.status}`);
  }
}
