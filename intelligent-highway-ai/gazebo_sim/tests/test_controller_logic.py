"""Logic smoke test that runs without a Gazebo installation."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path


class StubPose3d:
    def __init__(self, *values):
        self.values = values


class StubModel:
    def __init__(self, entity=None):
        self.entity = entity


class StubWorld:
    def __init__(self, entity=None):
        self.entity = entity


gz_module = types.ModuleType("gz")
gz_math_module = types.ModuleType("gz.math")
gz_sim_module = types.ModuleType("gz.sim")
gz_math_module.Pose3d = StubPose3d
gz_sim_module.Model = StubModel
gz_sim_module.World = StubWorld
sys.modules.setdefault("gz", gz_module)
sys.modules.setdefault("gz.math", gz_math_module)
sys.modules.setdefault("gz.sim", gz_sim_module)

plugin_path = Path(__file__).resolve().parents[1] / "plugins" / "highway_controller.py"
spec = importlib.util.spec_from_file_location("highway_controller", plugin_path)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


def run_scenario(name: str) -> set[str]:
    system = module.HighwaySafetySystem()
    system._reset_scenario(name)
    states = set()

    for _ in range(int(12.0 / system.step_size)):
        system.scenario_elapsed += system.step_size
        system._advance_scenario()
        system._assess_risk()
        system._apply_vehicle_response()
        states.add(system.risk_state)

    return states


def main() -> None:
    results = {name: run_scenario(name) for name in module.SCENARIOS}

    assert results["clear"] == {"SAFE"}, results["clear"]
    assert "PREPARE" in results["fog"], results["fog"]
    for scenario in ("cutin", "pedestrian"):
        assert "AEB" in results[scenario], (scenario, results[scenario])

    stopped_at_contact = module.HighwaySafetySystem()
    stopped_at_contact._reset_scenario("cutin")
    stopped_at_contact.cutin_y = 0.0
    stopped_at_contact.cutin_x = 4.0
    stopped_at_contact.ego_speed = stopped_at_contact.cutin_speed
    stopped_at_contact._assess_risk()
    assert stopped_at_contact.risk_state == "AEB"
    assert stopped_at_contact.dynamic_ttc == 0.0

    passenger_system = module.HighwaySafetySystem()
    expected_titles = {
        "SAFE": "SYSTEM MONITORING",
        "WARNING": "CAUTION AHEAD",
        "PREPARE": "BRAKE NOW",
        "AEB": "EMERGENCY BRAKING ACTIVE",
    }
    for state, expected_title in expected_titles.items():
        passenger_system.risk_state = state
        passenger_system.hazard = "lead_vehicle"
        output = passenger_system._passenger_output()
        assert output["title"] == expected_title, (state, output)
        assert output["message"], state
        assert output["channel"], state

    class ScenarioMessage:
        data = "cutin"

    restart_system = module.HighwaySafetySystem()
    restart_system._reset_scenario("cutin")
    restart_system.scenario_elapsed = 6.0
    restart_system._scenario_command(ScenarioMessage())
    assert restart_system.pending_scenario_reset is True
    assert restart_system._selected_scenario() == "cutin"

    restart_system.scenario_elapsed = 1.0
    assert restart_system._scenario_phase() == "Adjacent vehicle detected"
    restart_system.scenario_elapsed = 6.0
    assert "TTC" in restart_system._scenario_phase()

    early_cutin = module.HighwaySafetySystem()
    early_cutin._reset_scenario("cutin")
    early_cutin.scenario_elapsed = 0.5
    early_cutin._advance_scenario()
    early_cutin._assess_risk()
    assert early_cutin.tracked_object == "cutin_vehicle"
    assert early_cutin.tracked_lane_relation == "adjacent right lane"
    assert early_cutin.hazard == "none"
    assert early_cutin.detection_confidence > 0.8
    assert early_cutin.relative_speed > 0.0
    assert early_cutin.stopping_distance > 0.0

    fog_confidence = module.HighwaySafetySystem()
    fog_confidence._reset_scenario("fog")
    fog_confidence._update_tracked_object()
    initial_confidence = fog_confidence.fusion_confidence
    fog_confidence.scenario_elapsed = 8.0
    fog_confidence._update_tracked_object()
    assert fog_confidence.fusion_confidence > initial_confidence

    brake_system = module.HighwaySafetySystem()
    brake_system.risk_state = "AEB"
    brake_system._apply_vehicle_response()
    assert brake_system.brake_command == 100
    assert brake_system.longitudinal_acceleration == -7.5
    assert brake_system._vehicle_command() == "FULL AEB"

    for scenario, states in results.items():
        print(f"{scenario}: {', '.join(sorted(states))}")


if __name__ == "__main__":
    main()
