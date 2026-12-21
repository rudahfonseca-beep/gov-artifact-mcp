import base64
from urllib.parse import quote

from gov_artifact_mcp.vault import REDACTED, scrub_text


def test_scrubber_redacts_raw_urlencoded_and_base64(monkeypatch):
    secret = "s3cret/value+1"
    monkeypatch.setenv("GOV_SECRET_DATAROOM", secret)
    payload = " | ".join(
        [
            secret,
            quote(secret, safe=""),
            base64.b64encode(secret.encode()).decode(),
        ]
    )
    cleaned = scrub_text(payload)
    assert secret not in cleaned
    assert quote(secret, safe="") not in cleaned
    assert base64.b64encode(secret.encode()).decode() not in cleaned
    assert cleaned.count(REDACTED) >= 3
