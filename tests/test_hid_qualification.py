#!/usr/bin/env python3
"""Tests for HID hardware-in-loop qualification runner (TEST-002 / STARTER-007)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from hil.hid_qualification import (  # noqa: E402
    HIL_RECEIPT_SCHEMA,
    HilStageResult,
    compute_receipt_sha256,
    run_hid_qualification,
)


def test_dry_run_never_claims_hardware_qualified() -> None:
    receipt = run_hid_qualification(mode="dry-run")
    assert receipt["schema"] == HIL_RECEIPT_SCHEMA
    assert receipt["passed"] is True
    assert receipt["hardware_qualified"] is False
    assert receipt["hardware_id"] is None
    assert len(receipt["stages"]) == 5
    assert receipt["receipt_sha256"] == compute_receipt_sha256(receipt)


def test_hardware_mode_requires_full_mac_and_runner() -> None:
    for kwargs in (
        {"mode": "hardware"},
        {"mode": "hardware", "hardware_id": "aabbcc"},
        {"mode": "hardware", "hardware_id": "aa:bb:cc:dd:ee:ff"},
    ):
        try:
            run_hid_qualification(**kwargs)
            raise AssertionError(f"Expected ValueError for {kwargs}")
        except ValueError:
            pass


def test_hardware_mode_enforces_latency_sla_and_qualifies_when_green() -> None:
    ok = run_hid_qualification(
        mode="hardware",
        hardware_id="aa:bb:cc:dd:ee:ff",
        stage_runner=lambda s: HilStageResult(stage=s, passed=True, latency_ms=12.4, detail="measured"),
    )
    assert ok["passed"] is True
    assert ok["hardware_qualified"] is True

    slow = run_hid_qualification(
        mode="hardware",
        hardware_id="aa:bb:cc:dd:ee:ff",
        stage_runner=lambda s: HilStageResult(stage=s, passed=True, latency_ms=45.0, detail="too slow"),
        max_input_p95_ms=30.0,
    )
    assert slow["passed"] is False
    assert slow["hardware_qualified"] is False


if __name__ == "__main__":
    test_dry_run_never_claims_hardware_qualified()
    test_hardware_mode_requires_full_mac_and_runner()
    test_hardware_mode_enforces_latency_sla_and_qualifies_when_green()
    print("PASS autogrammar/oql HID HIL qualification runner (dry-run & hardware SLA separation)")
