"""The CLI entry decorator stays on ``main()``, not on the identity helper."""

from __future__ import annotations

import omnigent.cli as cli


def test_main_is_wrapped_by_capture_cli_entry() -> None:
    assert hasattr(cli.main, "__wrapped__")


def test_client_identity_helper_is_not_wrapped() -> None:
    assert not hasattr(cli._client_identity_headers, "__wrapped__")


def test_client_identity_headers_include_extra_request_headers(monkeypatch) -> None:
    monkeypatch.delenv("OMNIGENT_EXTRA_HEADERS", raising=False)
    monkeypatch.delenv("OMNIGENT_DATABRICKS_EXTRA_HEADERS", raising=False)
    assert "CF-Access-Client-Id" not in cli._client_identity_headers()

    monkeypatch.setenv(
        "OMNIGENT_EXTRA_HEADERS",
        '{"CF-Access-Client-Id":"cf-id","CF-Access-Client-Secret":"cf-secret"}',
    )
    headers = cli._client_identity_headers()
    assert headers["CF-Access-Client-Id"] == "cf-id"
    assert headers["CF-Access-Client-Secret"] == "cf-secret"
