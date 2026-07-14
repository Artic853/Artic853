"""Gazebo system for the agentic highway-safety demonstration.

The plugin uses ground-truth model poses for the educational TTC controller.
Camera and lidar topics remain available for replacing this logic with a real
perception model later.
"""

from __future__ import annotations

import importlib
import json
import math
from typing import Any

from gz.math import Pose3d
from gz.sim import Model, World


SCENARIOS = ("clear", "fog", "cutin", "pedestrian")
VALID_COMMANDS = set(SCENARIOS) | {"auto"}


class HighwaySafetySystem:
    def __init__(self) -> None:
        self.world = None
        self.models: dict[str, Model] = {}
        self.step_size = 0.01
        self.scenario_duration = 12.0
        self.elapsed = 0.0
        self.scenario_elapsed = 0.0
        self.scenario = "clear"
        self.manual_scenario: str | None = None
        self.pending_scenario_reset = False
        self.last_state = ""
        self.last_scenario = ""
        self.last_publish = -1.0
        self.frame_id = 0

        self.ego_speed = 23.0
        self.ego_target_speed = 23.0
        self.lead_x = 72.0
        self.lead_speed = 21.5
        self.cutin_x = 92.0
        self.cutin_y = -3.5
        self.cutin_speed = 18.0
        self.left_x = 105.0
        self.right_x = -25.0
        self.pedestrian_x = 120.0
        self.pedestrian_y = 9.0

        self.risk_state = "SAFE"
        self.distance = math.inf
        self.ttc = math.inf
        self.dynamic_ttc = math.inf
        self.relative_speed = 0.0
        self.tracked_relative_speed = 0.0
        self.stopping_distance = 0.0
        self.brake_command = 0
        self.longitudinal_acceleration = 0.0
        self.tracked_object = "lead_vehicle"
        self.tracked_distance = math.inf
        self.tracked_lane_relation = "ego lane"
        self.fusion_confidence = 0.97
        self.detection_confidence = 0.95
        self.road_adhesion = 0.92
        self.braking_factor = 0.96
        self.hazard = "none"
        self.reason = "No immediate collision risk"
        self.action = "Maintain monitoring"

        self.transport_node = None
        self.alert_publisher = None
        self.passenger_publisher = None
        self.string_message_type = None

    def configure(self, entity: int, sdf: Any, ecm: Any, event_mgr: Any) -> None:
        del event_mgr
        self.world = World(entity)

        if sdf.has_element("step_size"):
            self.step_size = sdf.get_double("step_size")
        if sdf.has_element("scenario_duration"):
            self.scenario_duration = sdf.get_double("scenario_duration")

        model_names = (
            "ego_vehicle",
            "lead_vehicle",
            "cutin_vehicle",
            "traffic_left",
            "traffic_right",
            "pedestrian",
            "beacon_safe",
            "beacon_warning",
            "beacon_prepare",
            "beacon_aeb",
            "risk_zone_safe",
            "risk_zone_warning",
            "risk_zone_prepare",
            "risk_zone_aeb",
            "ego_brake_left",
            "ego_brake_right",
            "fog_bank_near",
            "fog_bank_mid",
            "fog_bank_far",
        )

        for name in model_names:
            model_entity = self.world.model_by_name(ecm, name)
            model = Model(model_entity)
            if not model.valid(ecm):
                raise RuntimeError(f"Required Gazebo model was not found: {name}")
            self.models[name] = model

        self._setup_transport()
        self._reset_scenario("clear")
        self._write_poses(ecm)
        print("[HIGHWAY] Agentic highway controller configured.", flush=True)
        print("[HIGHWAY] Command topic: /highway/scenario (auto, clear, fog, cutin, pedestrian)", flush=True)
        print("[HIGHWAY] Alert topic: /highway/agent_alert", flush=True)
        print("[HIGHWAY] Passenger topic: /highway/passenger_display", flush=True)

    def _setup_transport(self) -> None:
        """Load Jetty bindings first, with fallbacks for older Gazebo releases."""
        try:
            transport = importlib.import_module("gz.transport")
            messages = importlib.import_module("gz.msgs.stringmsg_pb2")
            self.string_message_type = messages.StringMsg
            self.transport_node = transport.Node()
            self.alert_publisher = self.transport_node.advertise(
                "/highway/agent_alert", self.string_message_type
            )
            self.passenger_publisher = self.transport_node.advertise(
                "/highway/passenger_display", self.string_message_type
            )
            self.transport_node.subscribe(
                self.string_message_type,
                "/highway/scenario",
                self._scenario_command,
            )
            print("[HIGHWAY] Gazebo Jetty transport connected.", flush=True)
            return
        except (ImportError, AttributeError, RuntimeError):
            pass

        for transport_version, message_version in ((15, 12), (14, 11), (13, 10)):
            try:
                transport = importlib.import_module(f"gz.transport{transport_version}")
                messages = importlib.import_module(
                    f"gz.msgs{message_version}.stringmsg_pb2"
                )
                self.string_message_type = messages.StringMsg
                self.transport_node = transport.Node()
                self.alert_publisher = self.transport_node.advertise(
                    "/highway/agent_alert", self.string_message_type
                )
                self.passenger_publisher = self.transport_node.advertise(
                    "/highway/passenger_display", self.string_message_type
                )
                self.transport_node.subscribe(
                    self.string_message_type,
                    "/highway/scenario",
                    self._scenario_command,
                )
                print(
                    f"[HIGHWAY] Gazebo Transport {transport_version} connected.",
                    flush=True,
                )
                return
            except (ImportError, AttributeError, RuntimeError):
                continue

        print(
            "[HIGHWAY] Gazebo Transport Python bindings unavailable; console output remains active.",
            flush=True,
        )

    def _scenario_command(self, message: Any) -> None:
        requested = message.data.strip().lower()
        if requested not in VALID_COMMANDS:
            print(
                f"[HIGHWAY] Ignoring unknown scenario '{requested}'. Valid values: {sorted(VALID_COMMANDS)}",
                flush=True,
            )
            return

        self.manual_scenario = None if requested == "auto" else requested
        self.pending_scenario_reset = True
        print(f"[HIGHWAY] Scenario command accepted: {requested}", flush=True)

    def pre_update(self, info: Any, ecm: Any) -> None:
        if info.paused:
            return

        self.elapsed += self.step_size
        self.scenario_elapsed += self.step_size

        if (
            self.manual_scenario is not None
            and self.scenario_elapsed >= self.scenario_duration
        ):
            self.pending_scenario_reset = True

        scenario = self._selected_scenario()
        if scenario != self.last_scenario or self.pending_scenario_reset:
            self._reset_scenario(scenario)
            self.pending_scenario_reset = False

        self._advance_scenario()
        self._assess_risk()
        self._apply_vehicle_response()
        self._write_poses(ecm)
        self._publish_status()

    def _selected_scenario(self) -> str:
        if self.manual_scenario is not None:
            return self.manual_scenario
        index = int(self.elapsed / self.scenario_duration) % len(SCENARIOS)
        return SCENARIOS[index]

    def _reset_scenario(self, scenario: str) -> None:
        self.scenario = scenario
        self.last_scenario = scenario
        self.scenario_elapsed = 0.0
        self.ego_speed = 23.0
        self.ego_target_speed = 23.0
        self.left_x = 102.0
        self.right_x = -28.0
        self.pedestrian_x = 120.0
        self.pedestrian_y = 9.0
        self.cutin_y = -3.5

        if scenario == "clear":
            self.lead_x = 78.0
            self.lead_speed = 21.5
            self.cutin_x = 115.0
            self.cutin_speed = 20.0
            self.road_adhesion = 0.94
            self.braking_factor = 0.97
        elif scenario == "fog":
            self.lead_x = 52.0
            self.lead_speed = 16.5
            self.cutin_x = 110.0
            self.cutin_speed = 19.0
            self.road_adhesion = 0.62
            self.braking_factor = 0.78
        elif scenario == "cutin":
            self.lead_x = 82.0
            self.lead_speed = 20.0
            self.cutin_x = 41.0
            self.cutin_speed = 15.5
            self.road_adhesion = 0.88
            self.braking_factor = 0.92
        else:
            self.lead_x = 90.0
            self.lead_speed = 20.5
            self.cutin_x = 112.0
            self.cutin_speed = 19.5
            self.pedestrian_x = 47.0
            self.pedestrian_y = 7.0
            self.road_adhesion = 0.90
            self.braking_factor = 0.94

        self.last_state = ""
        self.risk_state = "SAFE"
        print(f"\n[HIGHWAY] Scenario: {scenario.upper()}", flush=True)

    def _advance_scenario(self) -> None:
        dt = self.step_size
        self.lead_x += (self.lead_speed - self.ego_speed) * dt
        self.cutin_x += (self.cutin_speed - self.ego_speed) * dt
        self.left_x += (25.0 - self.ego_speed) * dt
        self.right_x += (20.0 - self.ego_speed) * dt

        if self.left_x < -45.0:
            self.left_x = 145.0
        if self.right_x < -45.0:
            self.right_x = 125.0

        if self.scenario == "cutin":
            progress = min(1.0, self.scenario_elapsed / 5.0)
            smooth = progress * progress * (3.0 - 2.0 * progress)
            self.cutin_y = -3.5 * (1.0 - smooth)
        else:
            self.cutin_y = -3.5

        if self.scenario == "pedestrian":
            progress = min(1.0, self.scenario_elapsed / 4.5)
            self.pedestrian_y = 7.0 - 10.0 * progress
            self.pedestrian_x -= self.ego_speed * 0.60 * dt

    def _assess_risk(self) -> None:
        self._update_tracked_object()
        self.hazard = "none"
        self.distance = math.inf
        relative_speed = 0.0

        if self.scenario in ("clear", "fog"):
            self.hazard = "lead_vehicle"
            self.distance = max(0.0, self.lead_x - 4.6)
            relative_speed = max(0.0, self.ego_speed - self.lead_speed)
        elif self.scenario == "cutin" and abs(self.cutin_y) < 1.35:
            self.hazard = "cutin_vehicle"
            self.distance = max(0.0, self.cutin_x - 4.6)
            relative_speed = max(0.0, self.ego_speed - self.cutin_speed)
        elif self.scenario == "pedestrian" and abs(self.pedestrian_y) < 2.3:
            self.hazard = "pedestrian"
            self.distance = max(0.0, self.pedestrian_x - 2.3)
            relative_speed = max(0.1, self.ego_speed * 0.60)

        if self.hazard == "none":
            self.ttc = math.inf
            self.dynamic_ttc = math.inf
        elif self.distance <= 0.05:
            self.ttc = 0.0
            self.dynamic_ttc = 0.0
        elif relative_speed <= 0.05:
            self.ttc = math.inf
            self.dynamic_ttc = math.inf
        else:
            self.ttc = self.distance / relative_speed
            self.dynamic_ttc = self.ttc * self.road_adhesion * self.braking_factor

        self.relative_speed = self.tracked_relative_speed
        effective_deceleration = max(
            0.1, 7.5 * self.road_adhesion * self.braking_factor
        )
        self.stopping_distance = (self.ego_speed * self.ego_speed) / (
            2.0 * effective_deceleration
        )

        if self.dynamic_ttc > 6.0:
            desired_state = "SAFE"
        elif self.dynamic_ttc > 4.0:
            desired_state = "WARNING"
        elif self.dynamic_ttc > 2.5:
            desired_state = "PREPARE"
        else:
            desired_state = "AEB"

        self.risk_state = self._state_with_hysteresis(desired_state)

        if self.risk_state == "SAFE":
            self.reason = "No immediate collision risk"
            self.action = "Maintain speed and continue monitoring"
        elif self.risk_state == "WARNING":
            self.reason = f"Closing gap to {self.hazard}"
            self.action = "Warn driver and increase following distance"
        elif self.risk_state == "PREPARE":
            self.reason = f"Low dynamic TTC for {self.hazard}"
            self.action = "Pre-charge brakes and request driver takeover"
        else:
            self.reason = f"Critical collision risk from {self.hazard}"
            self.action = "Apply autonomous emergency braking"

    def _update_tracked_object(self) -> None:
        """Create the fused primary track before it becomes an active hazard."""
        progress = min(1.0, self.scenario_elapsed / self.scenario_duration)

        if self.scenario in ("clear", "fog"):
            self.tracked_object = "lead_vehicle"
            self.tracked_distance = max(0.0, self.lead_x - 4.6)
            self.tracked_lane_relation = "ego lane"
            tracked_relative_speed = max(0.0, self.ego_speed - self.lead_speed)
        elif self.scenario == "cutin":
            self.tracked_object = "cutin_vehicle"
            self.tracked_distance = max(0.0, self.cutin_x - 4.6)
            if abs(self.cutin_y) < 1.35:
                self.tracked_lane_relation = "ego lane"
            elif abs(self.cutin_y) < 3.0:
                self.tracked_lane_relation = "merging from right"
            else:
                self.tracked_lane_relation = "adjacent right lane"
            tracked_relative_speed = max(0.0, self.ego_speed - self.cutin_speed)
        else:
            self.tracked_object = "pedestrian"
            self.tracked_distance = max(0.0, self.pedestrian_x - 2.3)
            self.tracked_lane_relation = (
                "crossing ego lane" if abs(self.pedestrian_y) < 2.3 else "roadside"
            )
            tracked_relative_speed = max(0.1, self.ego_speed * 0.60)

        if self.scenario == "fog":
            self.fusion_confidence = 0.68 + 0.13 * min(1.0, progress / 0.62)
        elif self.scenario == "cutin":
            merge_evidence = 1.0 - min(1.0, abs(self.cutin_y) / 3.5)
            self.fusion_confidence = 0.84 + 0.12 * merge_evidence
        elif self.scenario == "pedestrian":
            crossing_evidence = 1.0 - min(1.0, abs(self.pedestrian_y) / 7.0)
            self.fusion_confidence = 0.87 + 0.09 * crossing_evidence
        else:
            self.fusion_confidence = 0.97

        range_penalty = min(0.08, self.tracked_distance / 1800.0)
        motion_bonus = min(0.03, tracked_relative_speed / 120.0)
        self.tracked_relative_speed = tracked_relative_speed
        self.detection_confidence = max(
            0.55, min(0.99, self.fusion_confidence - range_penalty + motion_bonus)
        )

    def _state_with_hysteresis(self, desired_state: str) -> str:
        """Escalate immediately, but require a clear recovery margin to step down."""
        rank = {"SAFE": 0, "WARNING": 1, "PREPARE": 2, "AEB": 3}
        if rank[desired_state] >= rank[self.risk_state]:
            return desired_state

        if self.risk_state == "AEB" and self.dynamic_ttc > 3.2:
            return "PREPARE"
        if self.risk_state == "PREPARE" and self.dynamic_ttc > 4.5:
            return "WARNING"
        if self.risk_state == "WARNING" and self.dynamic_ttc > 6.5:
            return "SAFE"
        return self.risk_state

    def _apply_vehicle_response(self) -> None:
        dt = self.step_size
        if self.risk_state == "AEB":
            self.brake_command = 100
            self.longitudinal_acceleration = -7.5
            self.ego_speed = max(0.0, self.ego_speed - 7.5 * dt)
        elif self.risk_state == "PREPARE":
            self.brake_command = 45
            self.longitudinal_acceleration = -2.5
            self.ego_speed = max(12.0, self.ego_speed - 2.5 * dt)
        elif self.risk_state == "WARNING":
            self.brake_command = 15
            self.longitudinal_acceleration = -0.9
            self.ego_speed = max(17.0, self.ego_speed - 0.9 * dt)
        else:
            self.brake_command = 0
            delta = self.ego_target_speed - self.ego_speed
            speed_change = max(-1.2 * dt, min(1.2 * dt, delta))
            self.longitudinal_acceleration = speed_change / dt
            self.ego_speed += speed_change

    def _set_pose(
        self,
        ecm: Any,
        name: str,
        x: float,
        y: float,
        z: float = 0.0,
        yaw: float = 0.0,
    ) -> None:
        self.models[name].set_world_pose_cmd(ecm, Pose3d(x, y, z, 0.0, 0.0, yaw))

    def _write_poses(self, ecm: Any) -> None:
        self._set_pose(ecm, "ego_vehicle", 0.0, 0.0)
        self._set_pose(ecm, "lead_vehicle", self.lead_x, 0.0)
        self._set_pose(ecm, "cutin_vehicle", self.cutin_x, self.cutin_y)
        self._set_pose(ecm, "traffic_left", self.left_x, 3.5)
        self._set_pose(ecm, "traffic_right", self.right_x, -3.5)
        self._set_pose(ecm, "pedestrian", self.pedestrian_x, self.pedestrian_y)

        beacon_height = {
            "SAFE": "beacon_safe",
            "WARNING": "beacon_warning",
            "PREPARE": "beacon_prepare",
            "AEB": "beacon_aeb",
        }
        for state, name in beacon_height.items():
            z = 1.2 if state == self.risk_state else -3.0
            self._set_pose(ecm, name, 12.0, -8.4, z)

        risk_zone_names = {
            "SAFE": "risk_zone_safe",
            "WARNING": "risk_zone_warning",
            "PREPARE": "risk_zone_prepare",
            "AEB": "risk_zone_aeb",
        }
        for state, name in risk_zone_names.items():
            z = 0.22 if state == self.risk_state else -3.0
            self._set_pose(ecm, name, 21.0, 0.0, z)

        brake_lamp_z = 0.0 if self.brake_command >= 45 else -3.0
        self._set_pose(ecm, "ego_brake_left", -2.31, 0.67, brake_lamp_z)
        self._set_pose(ecm, "ego_brake_right", -2.31, -0.67, brake_lamp_z)

        fog_z = 0.0 if self.scenario == "fog" else -12.0
        self._set_pose(ecm, "fog_bank_near", 18.0, 0.0, fog_z)
        self._set_pose(ecm, "fog_bank_mid", 38.0, 0.0, fog_z)
        self._set_pose(ecm, "fog_bank_far", 64.0, 0.0, fog_z)

    @staticmethod
    def _display_number(value: float) -> float | str:
        return "inf" if not math.isfinite(value) else round(value, 2)

    def _publish_status(self) -> None:
        state_changed = self.risk_state != self.last_state
        publish_due = self.elapsed - self.last_publish >= 0.25
        if not state_changed and not publish_due:
            return

        self.frame_id += 1
        passenger = self._passenger_output()
        sensor_quality = "degraded by fog" if self.scenario == "fog" else "nominal"
        lane_relation = {
            "lead_vehicle": "ego lane",
            "cutin_vehicle": "ego lane" if abs(self.cutin_y) < 1.35 else "adjacent lane",
            "pedestrian": "crossing ego lane" if abs(self.pedestrian_y) < 2.3 else "roadside",
            "none": "clear",
        }[self.hazard]

        alert = {
            "frame_id": self.frame_id,
            "simulation_time_s": round(self.elapsed, 2),
            "scenario": self.scenario,
            "scenario_progress": round(
                min(1.0, self.scenario_elapsed / self.scenario_duration), 3
            ),
            "scenario_phase": self._scenario_phase(),
            "sensor_layer": {
                "camera": {"status": sensor_quality, "rate_hz": 20, "topic": "/highway/camera"},
                "lidar": {"status": "active", "rate_hz": 15, "topic": "/highway/lidar"},
                "radar_proxy": {"status": "active", "rate_hz": 20, "topic": "/highway/radar_proxy"},
            },
            "fusion_layer": {
                "method": "camera + LiDAR + radar track association",
                "current_mode": "Gazebo ground-truth validation; YOLO/PyTorch adapter ready",
                "confidence": round(self.fusion_confidence, 3),
                "output": "unified tracked-object state",
            },
            "perception_layer": {
                "hazard": self.hazard,
                "distance_m": self._display_number(self.distance),
                "lane_relation": lane_relation,
                "tracked_object": self.tracked_object,
                "tracked_distance_m": self._display_number(self.tracked_distance),
                "tracked_lane_relation": self.tracked_lane_relation,
                "detection_confidence": round(self.detection_confidence, 3),
                "output": "hazard class, range and lane position",
            },
            "risk_layer": {
                "ttc_s": self._display_number(self.ttc),
                "dynamic_ttc_s": self._display_number(self.dynamic_ttc),
                "road_adhesion": self.road_adhesion,
                "braking_factor": self.braking_factor,
                "state": self.risk_state,
                "formula": "dynamic TTC = (distance / relative speed) x adhesion x braking factor",
            },
            "agentic_output": {
                "reason": self.reason,
                "action": self.action,
                "ego_speed_kmh": round(self.ego_speed * 3.6, 1),
                "relative_speed_kmh": round(self.relative_speed * 3.6, 1),
                "stopping_distance_m": round(self.stopping_distance, 1),
                "brake_command_pct": self.brake_command,
                "longitudinal_acceleration_mps2": round(
                    self.longitudinal_acceleration, 2
                ),
                "vehicle_command": self._vehicle_command(),
                "decision_route": "risk state -> policy rule -> vehicle command + passenger message",
            },
            "passenger_output": passenger,
        }
        payload = json.dumps(alert, separators=(",", ":"))

        if self.alert_publisher is not None and self.string_message_type is not None:
            message = self.string_message_type()
            message.data = payload
            self.alert_publisher.publish(message)

        if self.passenger_publisher is not None and self.string_message_type is not None:
            passenger_message = self.string_message_type()
            passenger_message.data = json.dumps(passenger, separators=(",", ":"))
            self.passenger_publisher.publish(passenger_message)

        if state_changed:
            print(
                "[HIGHWAY] "
                f"state={self.risk_state} scenario={self.scenario} "
                f"hazard={self.hazard} distance={self._display_number(self.distance)}m "
                f"dynamic_ttc={self._display_number(self.dynamic_ttc)}s "
                f"action='{self.action}'",
                flush=True,
            )

        self.last_state = self.risk_state
        self.last_publish = self.elapsed

    def _vehicle_command(self) -> str:
        return {
            "SAFE": "HOLD SPEED",
            "WARNING": "INCREASE GAP",
            "PREPARE": "BRAKES READY",
            "AEB": "FULL AEB",
        }[self.risk_state]

    def _scenario_phase(self) -> str:
        progress = min(1.0, self.scenario_elapsed / self.scenario_duration)
        if self.scenario == "cutin":
            if progress < 0.20:
                return "Adjacent vehicle detected"
            if progress < 0.42:
                return "Vehicle entering ego lane"
            if progress < 0.70:
                return "TTC falling - intervention evaluated"
            return "Braking response and recovery"
        if self.scenario == "pedestrian":
            if progress < 0.20:
                return "Pedestrian detected at roadside"
            if progress < 0.42:
                return "Pedestrian crossing ego path"
            if progress < 0.70:
                return "Collision risk evaluated"
            return "Emergency response and recovery"
        if self.scenario == "fog":
            if progress < 0.30:
                return "Visibility degradation detected"
            if progress < 0.62:
                return "Radar and LiDAR confidence increased"
            return "Following distance controlled"
        if progress < 0.35:
            return "Road scene monitored"
        if progress < 0.70:
            return "Safe following state confirmed"
        return "Continuous safety monitoring"

    def _passenger_output(self) -> dict[str, str]:
        hazard_name = self.hazard.replace("_", " ")
        if self.risk_state == "SAFE":
            return {
                "title": "SYSTEM MONITORING",
                "message": "Road conditions are stable. Maintain attention and keep your seat belt fastened.",
                "urgency": "informational",
                "channel": "green dashboard visual",
            }
        if self.risk_state == "WARNING":
            return {
                "title": "CAUTION AHEAD",
                "message": f"Closing distance to {hazard_name}. Increase the following gap and prepare to slow down.",
                "urgency": "caution",
                "channel": "amber dashboard visual and chime request",
            }
        if self.risk_state == "PREPARE":
            return {
                "title": "BRAKE NOW",
                "message": f"Collision risk is increasing for {hazard_name}. Brake now; assisted braking is ready.",
                "urgency": "urgent",
                "channel": "orange visual, voice request and brake pre-charge",
            }
        return {
            "title": "EMERGENCY BRAKING ACTIVE",
            "message": f"The system is braking for {hazard_name}. Remain seated and keep your seat belt fastened.",
            "urgency": "critical",
            "channel": "red visual, urgent tone request and AEB command",
        }


def get_system() -> HighwaySafetySystem:
    return HighwaySafetySystem()
