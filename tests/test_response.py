import platform
import pytest
from src.response.engine import ResponseEngine
from src.response.nft import NftBackend, valid_ipv4

def eng(**kw):
    return ResponseEngine(dry_run=True, ttl_seconds=300, quarantine_after=2, **kw)

def test_decide_thresholds():
    e = eng()
    assert e.decide("normal", 1.0) == "none"
    assert e.decide("anomaly", 0.95) == "block"
    assert e.decide("anomaly", 0.75) == "rate_limit"
    assert e.decide("anomaly", 0.3) == "alert"

def test_block_generates_nft_command_and_is_not_duplicated():
    e = eng()
    assert e.apply("10.0.0.99", "block", 10.0) == "block"
    assert "nft add element inet iot_ids blocked { 10.0.0.99 timeout 300s }" in e.backend.commands
    assert e.apply("10.0.0.99", "block", 11.0) == "none"
    assert e.is_blocked("10.0.0.99", 12.0)

def test_block_expires_then_repeat_offender_is_quarantined():
    e = eng()
    e.apply("10.0.0.99", "block", 0.0)
    assert not e.is_blocked("10.0.0.99", 301.0)
    assert e.apply("10.0.0.99", "block", 400.0) == "quarantine"
    assert "nft add element inet iot_ids quarantined { 10.0.0.99 }" in e.backend.commands
    assert e.is_blocked("10.0.0.99", 99999.0)         # quarantine does not expire
    e.release("10.0.0.99")
    assert not e.is_blocked("10.0.0.99", 99999.0)

def test_rate_limit_then_escalates_to_block():
    e = eng()
    assert e.apply("10.0.0.5", "rate_limit", 1.0) == "rate_limit"
    assert not e.is_blocked("10.0.0.5", 2.0)
    assert e.apply("10.0.0.5", "block", 3.0) == "block"
    assert any("delete element inet iot_ids limited" in c for c in e.backend.commands)

def test_allowlisted_ip_is_never_blocked():
    e = eng(allowlist=["10.0.1.1"])
    assert e.apply("10.0.1.1", "block", 1.0) == "alert"
    assert not e.is_blocked("10.0.1.1", 2.0)

def test_bad_ip_cannot_inject_commands():
    with pytest.raises(ValueError):
        valid_ipv4("10.0.0.1; rm -rf /")
    with pytest.raises(ValueError):
        eng().apply("1.2.3.4 } ; flush ruleset", "block", 0.0)

def test_real_mode_refused_off_linux(monkeypatch):
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    with pytest.raises(RuntimeError):
        NftBackend(dry_run=False).setup()
