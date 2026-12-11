"""B10 REEV support: variant detection/override, pack matching, REEV ranges."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from leapmotor_api.models import (
    BatteryStatus,
    DrivingStatus,
    Vehicle,
    VehicleStatus,
)

from leapconnect.domain.maintenance.packs import factory_items_for_model
from leapconnect.domain.maintenance.resolver import resolve_model

VIN = "LTESTB10REEV00001"


def _vehicle(car_type="B10", allocation_code=None, abilities=()):
    return SimpleNamespace(
        vin=VIN,
        car_type=car_type,
        allocation_code=allocation_code,
        abilities=list(abilities),
        seat_layout=None,
        rudder=None,
    )


def _reev_status(fuel=420, combined=610, max_fuel=650, max_combined=850):
    return VehicleStatus(
        battery=BatteryStatus(
            soc=80,
            expected_mileage=190,
            expected_fuel_mileage=fuel,
            expected_combined_mileage=combined,
        ),
        driving=DrivingStatus(
            max_range=240, max_fuel_range=max_fuel, max_combined_range=max_combined
        ),
    )


# -- resolver ------------------------------------------------------------------


class TestB10VariantDetection:
    def test_b10_without_hints_stays_bev_schedule(self):
        result = resolve_model(_vehicle())
        assert result["model_key"] == "B10"
        assert result["base_model"] == "B10"
        assert result["confidence"] == "high"
        assert result["needs_confirmation"] is False

    def test_b10_bev_status_without_reev_ranges(self):
        status = VehicleStatus(battery=BatteryStatus(soc=50, expected_mileage=200))
        assert resolve_model(_vehicle(), status)["model_key"] == "B10"

    def test_b10_zero_reev_ranges_are_not_a_signal(self):
        status = _reev_status(fuel=0, combined=0, max_fuel=0, max_combined=0)
        assert resolve_model(_vehicle(), status)["model_key"] == "B10"

    def test_b10_reev_by_status_ranges(self):
        result = resolve_model(_vehicle(), _reev_status())
        assert result["model_key"] == "B10_REEV"
        assert result["display_name"] == "Leapmotor B10 REEV"
        assert result["variant"] == "reev"
        assert result["needs_confirmation"] is False
        assert "reev_range_signals" in result["detection_reason"]

    def test_b10_reev_by_fuel_heating_ability(self):
        result = resolve_model(_vehicle(abilities=["40"]))
        assert result["model_key"] == "B10_REEV"
        assert result["base_model"] == "B10"

    def test_b10_reev_by_allocation_code(self):
        result = resolve_model(_vehicle(allocation_code="B10_REEV"))
        assert result["model_key"] == "B10_REEV"

    def test_b10_explicit_bev_allocation(self):
        result = resolve_model(_vehicle(allocation_code="B10_BEV"))
        assert result["model_key"] == "B10"
        assert result["variant"] == "bev"

    def test_b10_conflicting_signals_ask_user(self):
        result = resolve_model(_vehicle(allocation_code="B10_BEV", abilities=["40"]))
        assert result["model_key"] == "B10"
        assert result["needs_confirmation"] is True

    def test_c10_unchanged_without_status(self):
        result = resolve_model(_vehicle(car_type="C10"))
        assert result["model_key"] == "C10"
        assert result["needs_confirmation"] is True
        result = resolve_model(_vehicle(car_type="C10", abilities=["40"]))
        assert result["model_key"] == "C10_REEV"
        assert result["display_name"] == "Leapmotor C10 REEV"

    def test_c10_reev_by_status_ranges(self):
        result = resolve_model(_vehicle(car_type="C10"), _reev_status())
        assert result["model_key"] == "C10_REEV"


# -- official pack matching ------------------------------------------------------


class TestB10PackMatching:
    def _packs(self):
        from leapconnect.domain.maintenance.models import MaintenancePack

        def mk(model, sts):
            return MaintenancePack(
                slug=f"official-{model.lower()}",
                model_compat=[model],
                payload={
                    "model_compat": [model],
                    "items": [{"service_type": s, "label": s} for s in sts],
                },
            )

        return [
            mk("B10", ["brake_fluid_replace", "cabin_filter_replace"]),
            mk(
                "B10_REEV",
                ["brake_fluid_replace", "engine_oil_replace", "spark_plugs_replace"],
            ),
            mk("C10_REEV", ["engine_oil_replace"]),
        ]

    def test_b10_bev_does_not_pull_engine_items(self):
        sts = {i["service_type"] for i in factory_items_for_model(self._packs(), "B10")}
        assert "brake_fluid_replace" in sts
        assert "engine_oil_replace" not in sts

    def test_b10_reev_gets_engine_items(self):
        items = factory_items_for_model(self._packs(), "B10_REEV")
        sts = {i["service_type"] for i in items}
        assert {"engine_oil_replace", "spark_plugs_replace"} <= sts


# -- override endpoints ----------------------------------------------------------


@pytest.fixture
def b10_client(auth_client):
    from leapconnect.container import container

    saved = container.vehicles
    container.vehicles = [
        Vehicle.from_dict({"vin": VIN, "carType": "B10"}, is_shared=False)
    ]
    yield auth_client
    container.vehicles = saved


def test_b10_override_to_reev_and_back(b10_client):
    url = f"/api/vehicles/{VIN}/maintenance/model"
    assert b10_client.get(url).json()["model_key"] == "B10"

    resp = b10_client.post(url, json={"variant": "reev"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_key"] == "B10_REEV"
    assert body["display_name"] == "Leapmotor B10 REEV"
    assert body["confidence"] == "manual"

    # Persisted: the GET applies the override
    body = b10_client.get(url).json()
    assert body["model_key"] == "B10_REEV"
    assert body["variant"] == "reev"

    body = b10_client.post(url, json={"variant": "bev"}).json()
    assert body["model_key"] == "B10"
    assert b10_client.get(url).json()["variant"] == "bev"


# -- API status DTO ---------------------------------------------------------------


def test_status_schema_maps_reev_ranges():
    from leapconnect.api.schemas.vehicle import VehicleStatusSchema

    dto = VehicleStatusSchema.from_model(_reev_status())
    assert dto.battery.expected_fuel_mileage == 420
    assert dto.battery.expected_combined_mileage == 610
    assert dto.driving.max_fuel_range == 650
    assert dto.driving.max_combined_range == 850


def test_status_schema_bev_has_no_reev_ranges():
    from leapconnect.api.schemas.vehicle import VehicleStatusSchema

    dto = VehicleStatusSchema.from_model(VehicleStatus())
    assert dto.battery.expected_fuel_mileage is None
    assert dto.driving.max_combined_range is None


# -- Home Assistant MQTT ----------------------------------------------------------


def _mqtt_service():
    from leapconnect.domain.settings.models import MqttSettings
    from leapconnect.infrastructure.mqtt.home_assistant import (
        HomeAssistantMqttService,
    )

    svc = HomeAssistantMqttService()
    svc._settings = MqttSettings(enabled=True)
    svc._connected = True
    svc._publish = AsyncMock()
    svc._publish_config = AsyncMock()
    return svc


def _config_topics(svc):
    return [c.args[0] for c in svc._publish_config.await_args_list]


def _published(svc):
    return {c.args[0]: c.args[1] for c in svc._publish.await_args_list}


async def test_ha_discovers_reev_sensors_for_reev_status():
    svc = _mqtt_service()
    vehicle = Vehicle.from_dict({"vin": VIN, "carType": "B10"}, is_shared=False)
    await svc.publish_vehicle_status(vehicle, _reev_status())

    device = f"leapconnect_{VIN.lower()}"
    topics = _config_topics(svc)
    assert f"homeassistant/sensor/{device}/fuel_range/config" in topics
    assert f"homeassistant/sensor/{device}/combined_range/config" in topics
    cfg = next(
        c.args[1]
        for c in svc._publish_config.await_args_list
        if c.args[0].endswith("/fuel_range/config")
    )
    assert cfg["state_topic"] == f"leapconnect/{VIN}/fuel_range"
    assert cfg["unit_of_measurement"] == "km"

    published = _published(svc)
    assert published[f"leapconnect/{VIN}/fuel_range"] == "420"
    assert published[f"leapconnect/{VIN}/combined_range"] == "610"


async def test_ha_skips_reev_sensors_for_bev():
    svc = _mqtt_service()
    vehicle = Vehicle.from_dict({"vin": VIN, "carType": "B10"}, is_shared=False)
    status = VehicleStatus(battery=BatteryStatus(soc=50, expected_mileage=200))
    await svc.publish_vehicle_status(vehicle, status)

    assert not any("fuel_range" in t for t in _config_topics(svc))
    assert f"leapconnect/{VIN}/fuel_range" not in _published(svc)
