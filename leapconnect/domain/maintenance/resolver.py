"""Vehicle model resolver — maps API vehicle metadata to maintenance catalog entries.

C10 and B10 are sold both as BEV and as REEV (range extender, same 1.5L
generator). For those models auto-detection of BEV vs REEV is attempted first;
users can override via a persisted per-VIN preference.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from leapmotor_api.models import Vehicle, VehicleStatus

_LOGGER = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Known model keys and their matching patterns
# ---------------------------------------------------------------------------
MODEL_PATTERNS: list[tuple[str, str, list[str]]] = [
    # (canonical_key, display_name, [case-insensitive patterns to match car_type])
    ("T03", "Leapmotor T03", [r"t03"]),
    ("B10", "Leapmotor B10", [r"b10"]),
    ("C10", "Leapmotor C10", [r"c10"]),
]

# Base models available both as BEV and REEV. The REEV variant uses the
# ``<BASE>_REEV`` model key (matched exactly against the official packs).
VARIANT_MODELS: dict[str, str] = {
    "C10": "Leapmotor C10",
    "B10": "Leapmotor B10",
}


def variant_model_info(base_model: str, variant: str) -> dict:
    """Return model_key/display_name/variant for a BEV/REEV choice of a base model."""
    display = VARIANT_MODELS[base_model]
    if variant == "reev":
        return {
            "model_key": f"{base_model}_REEV",
            "display_name": f"{display} REEV",
            "variant": "reev",
        }
    return {"model_key": base_model, "display_name": display, "variant": "bev"}


# ---------------------------------------------------------------------------
# REEV detection heuristics (C10 / B10)
# ---------------------------------------------------------------------------
def _has_reev_ranges(status: VehicleStatus | None) -> bool:
    """True when a live status reports a positive range-extender range."""
    if status is None:
        return False
    battery = getattr(status, "battery", None)
    driving = getattr(status, "driving", None)
    values = (
        getattr(battery, "expected_fuel_mileage", None),
        getattr(battery, "expected_combined_mileage", None),
        getattr(driving, "max_fuel_range", None),
        getattr(driving, "max_combined_range", None),
    )
    return any(isinstance(v, int | float) and v > 0 for v in values)


def _detect_reev(
    vehicle: Vehicle, status: VehicleStatus | None = None
) -> tuple[bool, float, str]:
    """Return (is_reev, confidence, reason)."""
    reasons: list[str] = []
    signals: list[bool] = []

    # Signal 1: allocation_code contains "REEV" or "HYBRID" or "EVR"
    if vehicle.allocation_code:
        ac = str(vehicle.allocation_code).upper()
        if "REEV" in ac or "HYBRID" in ac or "EVR" in ac:
            signals.append(True)
            reasons.append(f"allocation_code={vehicle.allocation_code}")
        elif "BEV" in ac or "PURE" in ac:
            signals.append(False)
            reasons.append(f"allocation_code={vehicle.allocation_code}")

    # Signal 2: abilities include fuel-related codes (engine, fuel heating etc.)
    # Ability codes: 40 = fuel heating (from DashboardTab.vue RIGHTS mapping)
    # 380 = fuel heating right in the rights system
    ability_ids = {int(a) for a in (vehicle.abilities or [])}
    has_fuel_ability = 40 in ability_ids
    if has_fuel_ability:
        signals.append(True)
        reasons.append("fuel_heating_ability=40")

    # Signal 3: car_type includes "REEV", "HYBRID", "EVR" or "BEV", "EV"
    ct = (vehicle.car_type or "").upper()
    if "REEV" in ct or "HYBRID" in ct or "EVR" in ct:
        signals.append(True)
        reasons.append(f"car_type={vehicle.car_type}")
    elif "BEV" in ct or ct in ("EV", "PURE EV", "PUREEV"):
        signals.append(False)
        reasons.append(f"car_type={vehicle.car_type}")

    # Signal 4: seat_layout or rudder clues (rare)
    seat = (vehicle.seat_layout or "").upper()
    if "REEV" in seat or "HYBRID" in seat:
        signals.append(True)
        reasons.append(f"seat_layout={vehicle.seat_layout}")

    # Signal 5: the live status reports fuel/combined ranges (signals
    # 3256/3258/3259/3261), which only range-extender cars populate.
    if _has_reev_ranges(status):
        signals.append(True)
        reasons.append("reev_range_signals")

    if not signals:
        return False, 0.0, "no_reev_signals"

    true_count = sum(1 for s in signals if s)
    false_count = sum(1 for s in signals if not s)
    total = len(signals)
    confidence = max(true_count, false_count) / total if total > 0 else 0.0

    is_reev = true_count > false_count
    reason = "; ".join(reasons) if reasons else "heuristic_default"

    return is_reev, confidence, reason


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def resolve_model(vehicle: Vehicle, status: VehicleStatus | None = None) -> dict:
    """Return resolved model info for a vehicle.

    ``status`` (optional) is the latest cached vehicle status; when it reports
    range-extender ranges it counts as an extra REEV signal.

    Returns a dict with:
      - model_key: canonical model key (T03, B10, B10_REEV, C10, C10_REEV)
      - base_model: model key without the variant suffix (T03, B10, C10)
      - display_name: human-readable model name
      - variant: None or "reev"/"bev"
      - confidence: "high" | "medium" | "low" | "manual"
      - needs_confirmation: bool (True if user should confirm C10 variant)
      - detection_reason: string explaining the detection
    """
    car_type = (vehicle.car_type or "").strip()

    # Match against known patterns
    for model_key, display_name, patterns in MODEL_PATTERNS:
        for pat in patterns:
            if re.search(pat, car_type, re.IGNORECASE):
                # Found base model
                if model_key in VARIANT_MODELS:
                    # Attempt REEV auto-detection
                    is_reev, conf, reason = _detect_reev(vehicle, status)
                    if conf >= 0.66:
                        return {
                            **variant_model_info(
                                model_key, "reev" if is_reev else "bev"
                            ),
                            "base_model": model_key,
                            "confidence": "high" if conf >= 0.9 else "medium",
                            "needs_confirmation": False,
                            "detection_reason": reason,
                        }
                    if model_key == "B10" and reason == "no_reev_signals":
                        # B10 without any variant hint: keep the historical
                        # BEV behaviour (no prompt); the user can still switch
                        # to REEV via the manual override.
                        return {
                            "model_key": "B10",
                            "base_model": "B10",
                            "display_name": display_name,
                            "variant": None,
                            "confidence": "high",
                            "needs_confirmation": False,
                            "detection_reason": f"matched_pattern={pat}",
                        }
                    # Ambiguous — ask user
                    return {
                        "model_key": model_key,
                        "base_model": model_key,
                        "display_name": display_name,
                        "variant": None,
                        "confidence": "low",
                        "needs_confirmation": True,
                        "detection_reason": reason
                        if reason
                        else f"ambiguous_{model_key.lower()}_variant",
                    }
                # Single-variant model — no variant resolution needed
                return {
                    "model_key": model_key,
                    "base_model": model_key,
                    "display_name": display_name,
                    "variant": None,
                    "confidence": "high",
                    "needs_confirmation": False,
                    "detection_reason": f"matched_pattern={pat}",
                }

    # Unknown model
    _LOGGER.warning("Unrecognised car_type=%r, VIN=%s", car_type, vehicle.vin)
    return {
        "model_key": "unknown",
        "base_model": "unknown",
        "display_name": car_type or "Unknown",
        "variant": None,
        "confidence": "low",
        "needs_confirmation": True,
        "detection_reason": "no_pattern_match",
    }
