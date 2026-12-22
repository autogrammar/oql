"""HID.OnMyKey Hardware-in-Loop (HIL) qualification runner with dry-run fixture mode (TEST-002 / STARTER-007)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable

HIL_RECEIPT_SCHEMA = "autogrammar.oql.hid-hil-qualification/v1"
VALID_MODES = ("dry-run", "hardware")
REQUIRED_STAGES = (
    "usb_identify",
    "segmented_flash_nvs_guard",
    "post_flash_mac_reconnect",
    "ble_hogp_10s_selection",
    "usb_unplug_release_no_stuck_keys",
)


@dataclass(frozen=True)
class HilStageResult:
    stage: str
    passed: bool
    latency_ms: float
    detail: str


def compute_receipt_sha256(receipt: dict[str, Any]) -> str:
    body = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def run_hid_qualification(
    *,
    mode: str = "dry-run",
    board: str = "esp32-s3-zero",
    hardware_id: str | None = None,
    stage_runner: Callable[[str], HilStageResult] | None = None,
    max_input_p95_ms: float = 30.0,
) -> dict[str, Any]:
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported qualification mode: {mode!r}")
    if mode == "hardware" and (not hardware_id or len(hardware_id.replace(":", "")) != 12):
        raise ValueError("Hardware mode requires a full 12-hex hardware_id (factory MAC)")
    if mode == "hardware" and stage_runner is None:
        raise ValueError("Hardware mode requires an explicit hardware stage_runner")

    def _default_dry_run(stage: str) -> HilStageResult:
        return HilStageResult(stage=stage, passed=True, latency_ms=4.5, detail="synthetic dry-run fixture")

    runner = stage_runner or _default_dry_run
    results: list[dict[str, Any]] = []
    all_passed = True
    for stage in REQUIRED_STAGES:
        res = runner(stage)
        within_sla = res.passed and res.latency_ms <= max_input_p95_ms
        if not within_sla:
            all_passed = False
        results.append({
            "stage": stage,
            "passed": bool(res.passed),
            "within_latency_sla": bool(within_sla),
            "latency_ms": round(float(res.latency_ms), 3),
            "detail": str(res.detail),
        })

    receipt: dict[str, Any] = {
        "schema": HIL_RECEIPT_SCHEMA,
        "mode": mode,
        "hardware_qualified": bool(mode == "hardware" and all_passed),
        "board": board,
        "hardware_id": hardware_id if mode == "hardware" else None,
        "max_input_p95_ms": max_input_p95_ms,
        "passed": all_passed,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stages": results,
    }
    receipt["receipt_sha256"] = compute_receipt_sha256(receipt)
    return receipt
