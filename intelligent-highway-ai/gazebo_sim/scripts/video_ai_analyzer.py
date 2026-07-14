#!/usr/bin/env python3
"""Analyze an uploaded road video and stream five-layer JSON frames to Gazebo GUI."""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

try:
    import cv2
    import numpy as np
    import onnxruntime as ort
except ImportError as exc:  # Handled as a structured panel error in main().
    cv2 = None
    np = None
    IMPORT_ERROR = str(exc)
else:
    IMPORT_ERROR = ""


ROAD_CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
    9: "traffic_light",
    11: "stop_sign",
}
VEHICLE_CLASSES = {"bicycle", "car", "motorcycle", "bus", "truck"}
STATE_COLORS = {
    "SAFE": (42, 160, 64),
    "WARNING": (0, 184, 230),
    "PREPARE": (20, 112, 245),
    "AEB": (34, 34, 218),
}


@dataclass
class Detection:
    label: str
    confidence: float
    box: tuple[int, int, int, int]
    distance_m: float
    lane: str


class PlaybackControl:
    """Receive playback commands without suspending the analyzer process."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._paused = False
        self._stopped = False
        threading.Thread(target=self._read_commands, daemon=True).start()

    def _read_commands(self) -> None:
        for line in sys.stdin:
            command = line.strip().upper()
            with self._condition:
                if command == "PAUSE":
                    self._paused = True
                elif command == "RESUME":
                    self._paused = False
                    self._condition.notify_all()
                elif command == "STOP":
                    self._stopped = True
                    self._paused = False
                    self._condition.notify_all()
                    return

    def wait_until_running(self) -> bool:
        with self._condition:
            while self._paused and not self._stopped:
                self._condition.wait(timeout=0.2)
            return not self._stopped


class YoloOnnxDetector:
    def __init__(self, model_path: Path, confidence: float = 0.36) -> None:
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        self.session = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name
        self.confidence = confidence
        self.input_size = 640

    def detect(self, frame: np.ndarray) -> list[Detection]:
        height, width = frame.shape[:2]
        scale = min(self.input_size / width, self.input_size / height)
        resized_width = max(1, int(round(width * scale)))
        resized_height = max(1, int(round(height * scale)))
        resized = cv2.resize(frame, (resized_width, resized_height))
        canvas = np.full(
            (self.input_size, self.input_size, 3), 114, dtype=np.uint8
        )
        pad_x = (self.input_size - resized_width) // 2
        pad_y = (self.input_size - resized_height) // 2
        canvas[
            pad_y : pad_y + resized_height, pad_x : pad_x + resized_width
        ] = resized

        blob = cv2.dnn.blobFromImage(
            canvas, 1.0 / 255.0, (self.input_size, self.input_size), swapRB=True
        )
        output = self.session.run(None, {self.input_name: blob})[0]
        predictions = output[0] if output.ndim == 3 else output
        if predictions.shape[0] < predictions.shape[1]:
            predictions = predictions.T

        boxes: list[list[int]] = []
        scores: list[float] = []
        labels: list[str] = []
        for row in predictions:
            if len(row) < 6:
                continue
            class_scores = row[4:]
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])
            if confidence < self.confidence or class_id not in ROAD_CLASSES:
                continue

            center_x, center_y, box_width, box_height = map(float, row[:4])
            left = int((center_x - box_width / 2.0 - pad_x) / scale)
            top = int((center_y - box_height / 2.0 - pad_y) / scale)
            box_width = int(box_width / scale)
            box_height = int(box_height / scale)
            left = max(0, min(width - 1, left))
            top = max(0, min(height - 1, top))
            box_width = max(1, min(width - left, box_width))
            box_height = max(1, min(height - top, box_height))
            boxes.append([left, top, box_width, box_height])
            scores.append(confidence)
            labels.append(ROAD_CLASSES[class_id])

        if not boxes:
            return []

        indices = cv2.dnn.NMSBoxes(boxes, scores, self.confidence, 0.46)
        detections: list[Detection] = []
        for raw_index in indices:
            index = int(raw_index.item()) if hasattr(raw_index, "item") else int(raw_index)
            left, top, box_width, box_height = boxes[index]
            label = labels[index]
            center_ratio = (left + box_width / 2.0) / width
            if center_ratio < 0.34:
                lane = "adjacent left"
            elif center_ratio > 0.66:
                lane = "adjacent right"
            else:
                lane = "ego path"

            focal_pixels = width * 0.92
            if label == "person":
                distance = 1.70 * focal_pixels / max(1, box_height)
            else:
                real_width = 2.45 if label in {"bus", "truck"} else 1.85
                distance = real_width * focal_pixels / max(1, box_width)
            distance = max(1.0, min(180.0, distance))
            detections.append(
                Detection(
                    label=label,
                    confidence=scores[index],
                    box=(left, top, box_width, box_height),
                    distance_m=distance,
                    lane=lane,
                )
            )
        return detections


def primary_detection(
    detections: list[Detection], frame_width: int, frame_height: int
) -> Detection | None:
    if not detections:
        return None

    def risk_score(detection: Detection) -> float:
        left, top, width, height = detection.box
        center_x = left + width / 2.0
        bottom = top + height
        lane_score = 1.0 - min(1.0, abs(center_x - frame_width / 2.0) / (frame_width / 2.0))
        proximity = bottom / max(1.0, frame_height)
        size = (width * height) / max(1.0, frame_width * frame_height)
        person_bonus = 0.20 if detection.label == "person" else 0.0
        return lane_score * 0.45 + proximity * 0.30 + min(0.25, size * 3.0) + person_bonus

    return max(detections, key=risk_score)


def risk_state(
    primary: Detection | None, dynamic_ttc: float
) -> str:
    if primary is None or primary.lane != "ego path":
        return "SAFE"
    if primary.label == "person" and primary.distance_m < 12.0:
        return "AEB"
    if primary.label == "person" and primary.distance_m < 24.0:
        return "PREPARE"
    if primary.label in VEHICLE_CLASSES and primary.distance_m < 8.0:
        return "AEB"
    if dynamic_ttc <= 2.5:
        return "AEB"
    if dynamic_ttc <= 4.0:
        return "PREPARE"
    if dynamic_ttc <= 6.0:
        return "WARNING"
    return "SAFE"


def state_output(state: str, label: str) -> tuple[str, str, str, int, dict[str, str]]:
    readable = label.replace("_", " ") if label != "none" else "road scene"
    if state == "SAFE":
        return (
            "No immediate collision risk in the uploaded frame",
            "Continue monitoring the detected road users",
            "HOLD SPEED",
            0,
            {
                "title": "VIDEO MONITORING ACTIVE",
                "message": "The uploaded road video is being analyzed. No immediate intervention is required.",
                "urgency": "informational",
                "channel": "green dashboard visual",
            },
        )
    if state == "WARNING":
        return (
            f"Closing trajectory detected for {readable}",
            "Increase the following gap and prepare to slow down",
            "INCREASE GAP",
            15,
            {
                "title": "CAUTION IN VIDEO",
                "message": f"The AI detects a closing path to {readable}. Increase distance and prepare to brake.",
                "urgency": "caution",
                "channel": "amber dashboard visual and chime request",
            },
        )
    if state == "PREPARE":
        return (
            f"Low estimated TTC for {readable}",
            "Pre-charge brakes and request driver intervention",
            "BRAKES READY",
            45,
            {
                "title": "BRAKE NOW",
                "message": f"The video indicates increasing collision risk from {readable}. Brake now.",
                "urgency": "urgent",
                "channel": "orange visual, voice request and brake pre-charge",
            },
        )
    return (
        f"Critical estimated collision risk from {readable}",
        "Apply autonomous emergency braking",
        "FULL AEB",
        100,
        {
            "title": "EMERGENCY BRAKING DECISION",
            "message": f"The AI would apply emergency braking for {readable} in this video frame.",
            "urgency": "critical",
            "channel": "red visual, urgent tone request and AEB command",
        },
    )


def display_number(value: float) -> float | str:
    return round(value, 2) if math.isfinite(value) else "inf"


def annotate_frame(
    frame: np.ndarray,
    detections: list[Detection],
    primary: Detection | None,
    state: str,
    command: str,
    dynamic_ttc: float,
) -> bytes:
    for detection in detections:
        left, top, width, height = detection.box
        is_primary = detection is primary
        color = STATE_COLORS[state] if is_primary else (210, 170, 30)
        thickness = 3 if is_primary else 1
        cv2.rectangle(frame, (left, top), (left + width, top + height), color, thickness)
        label = f"{detection.label} {detection.confidence * 100:.0f}% {detection.distance_m:.1f}m"
        cv2.rectangle(
            frame,
            (left, max(0, top - 21)),
            (min(frame.shape[1] - 1, left + max(130, len(label) * 7)), top),
            color,
            -1,
        )
        cv2.putText(
            frame,
            label,
            (left + 3, max(13, top - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.43,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    cv2.rectangle(frame, (0, 0), (frame.shape[1], 38), (20, 30, 38), -1)
    ttc_text = "INF" if not math.isfinite(dynamic_ttc) else f"{dynamic_ttc:.1f}s"
    cv2.putText(
        frame,
        f"YOLO11 VIDEO AI | {state} | {command} | dynamic TTC {ttc_text}",
        (12, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.60,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    output = frame
    if frame.shape[1] > 720:
        scale = 720.0 / frame.shape[1]
        output = cv2.resize(frame, (720, int(frame.shape[0] * scale)))
    success, encoded = cv2.imencode(".jpg", output, [cv2.IMWRITE_JPEG_QUALITY, 75])
    if not success:
        return b""
    return encoded.tobytes()


def write_preview(frame_dir: Path, frame_number: int, jpeg: bytes) -> str:
    """Atomically rotate previews so QML never reads a partial JPEG."""
    if not jpeg:
        return ""
    frame_dir.mkdir(parents=True, exist_ok=True)
    destination = frame_dir / f"gazebo_video_{frame_number % 3}.jpg"
    temporary = frame_dir / f".{destination.name}.tmp"
    temporary.write_bytes(jpeg)
    os.replace(temporary, destination)
    return str(destination)


def error_payload(message: str) -> dict[str, object]:
    return {
        "frame_id": 0,
        "simulation_time_s": 0.0,
        "scenario": "real_video",
        "scenario_progress": 0.0,
        "scenario_phase": message,
        "sensor_layer": {
            "camera": {"status": "video error", "rate_hz": 0},
            "lidar": {"status": "not available", "rate_hz": 0},
            "radar_proxy": {"status": "not available", "rate_hz": 0},
        },
        "fusion_layer": {
            "method": "video analysis unavailable",
            "current_mode": "YOLO11n ONNX via ONNX Runtime",
            "confidence": 0.0,
            "output": "no track",
        },
        "perception_layer": {
            "hazard": "none",
            "distance_m": "inf",
            "lane_relation": "clear",
            "tracked_object": "none",
            "tracked_distance_m": 180.0,
            "tracked_lane_relation": "clear",
            "detection_confidence": 0.0,
        },
        "risk_layer": {
            "ttc_s": "inf",
            "dynamic_ttc_s": "inf",
            "road_adhesion": 0.9,
            "braking_factor": 0.94,
            "state": "ERROR",
        },
        "agentic_output": {
            "reason": message,
            "action": "Check the selected video and video AI installation",
            "ego_speed_kmh": 0.0,
            "relative_speed_kmh": 0.0,
            "stopping_distance_m": 0.0,
            "brake_command_pct": 0,
            "longitudinal_acceleration_mps2": 0.0,
            "vehicle_command": "NO COMMAND",
        },
        "passenger_output": {
            "title": "VIDEO ANALYSIS ERROR",
            "message": message,
            "urgency": "error",
            "channel": "framework panel",
        },
    }


def analyze(args: argparse.Namespace) -> int:
    video_path = Path(args.input).expanduser().resolve()
    model_path = Path(args.model).expanduser().resolve()
    if not video_path.is_file():
        raise RuntimeError(f"Video file was not found: {video_path}")
    if not model_path.is_file():
        raise RuntimeError(f"YOLO model was not found: {model_path}")

    playback = PlaybackControl()
    detector = YoloOnnxDetector(model_path, args.confidence)
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"OpenCV could not open: {video_path.name}")

    source_fps = capture.get(cv2.CAP_PROP_FPS)
    source_fps = source_fps if source_fps > 0.1 else 25.0
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    stride = max(1, int(round(source_fps / args.analysis_fps)))
    output_rate = source_fps / stride
    frame_index = 0
    output_frame = 0
    previous_label = ""
    previous_distance = 0.0
    smoothed_closing_speed = 0.0
    frame_duration = stride / source_fps
    frame_dir = Path(args.frame_dir).expanduser().resolve() if args.frame_dir else None
    while True:
        if not playback.wait_until_running():
            break
        started = time.monotonic()
        ok, frame = capture.read()
        if not ok:
            break
        frame_index += 1
        if (frame_index - 1) % stride != 0:
            continue

        output_frame += 1
        detections = detector.detect(frame)
        primary = primary_detection(detections, frame.shape[1], frame.shape[0])
        tracked_label = primary.label if primary else "none"
        tracked_distance = primary.distance_m if primary else 180.0
        tracked_lane = primary.lane if primary else "clear"
        detection_confidence = primary.confidence if primary else 0.0

        closing_speed_mps = 0.0
        if primary and primary.label == previous_label and previous_distance > 0.0:
            measured = max(0.0, (previous_distance - primary.distance_m) / frame_duration)
            smoothed_closing_speed = 0.68 * smoothed_closing_speed + 0.32 * measured
            closing_speed_mps = smoothed_closing_speed
        elif primary:
            smoothed_closing_speed = 0.0
        if primary:
            previous_label = primary.label
            previous_distance = primary.distance_m
        else:
            previous_label = ""
            previous_distance = 0.0
            smoothed_closing_speed = 0.0

        ttc = math.inf
        if primary and primary.lane == "ego path" and closing_speed_mps > 0.35:
            ttc = primary.distance_m / closing_speed_mps
        dynamic_ttc = ttc * 0.90 * 0.94 if math.isfinite(ttc) else math.inf
        state = risk_state(primary, dynamic_ttc)
        reason, action, command, brake_command, passenger = state_output(
            state, tracked_label
        )
        ego_speed_mps = args.ego_speed_kmh / 3.6
        deceleration = 7.5 * 0.90 * 0.94
        stopping_distance = ego_speed_mps * ego_speed_mps / (2.0 * deceleration)
        fusion_confidence = min(
            0.99, detection_confidence + (0.05 if closing_speed_mps > 0.0 else 0.0)
        )
        hazard = tracked_label if state != "SAFE" else "none"
        hazard_distance = tracked_distance if hazard != "none" else "inf"
        frame_jpeg = annotate_frame(
            frame, detections, primary, state, command, dynamic_ttc
        )
        frame_file = (
            write_preview(frame_dir, output_frame, frame_jpeg) if frame_dir else ""
        )
        progress = (
            min(1.0, frame_index / total_frames) if total_frames > 0 else 0.0
        )

        payload = {
            "frame_id": output_frame,
            "simulation_time_s": round(frame_index / source_fps, 2),
            "scenario": "real_video",
            "scenario_progress": round(progress, 4),
            "scenario_phase": f"{video_path.name} | frame {frame_index} / {total_frames or '?'}",
            "sensor_layer": {
                "camera": {
                    "status": "uploaded video active",
                    "rate_hz": round(output_rate, 1),
                    "topic": str(video_path),
                },
                "lidar": {"status": "not available", "rate_hz": 0, "topic": "none"},
                "radar_proxy": {"status": "not available", "rate_hz": 0, "topic": "none"},
            },
            "fusion_layer": {
                "method": "YOLO11 detections + temporal track association",
                "current_mode": "YOLO11n ONNX via ONNX Runtime",
                "confidence": round(fusion_confidence, 3),
                "output": "video tracked-object state",
            },
            "perception_layer": {
                "hazard": hazard,
                "distance_m": display_number(hazard_distance) if hazard != "none" else "inf",
                "lane_relation": tracked_lane if hazard != "none" else "clear",
                "tracked_object": tracked_label,
                "tracked_distance_m": round(tracked_distance, 2),
                "tracked_lane_relation": tracked_lane,
                "detection_confidence": round(detection_confidence, 3),
                "detections_count": len(detections),
            },
            "risk_layer": {
                "ttc_s": display_number(ttc),
                "dynamic_ttc_s": display_number(dynamic_ttc),
                "road_adhesion": 0.90,
                "braking_factor": 0.94,
                "state": state,
                "formula": "estimated dynamic TTC = range / visual closing speed x road factors",
            },
            "agentic_output": {
                "reason": reason,
                "action": action,
                "ego_speed_kmh": round(args.ego_speed_kmh, 1),
                "relative_speed_kmh": round(closing_speed_mps * 3.6, 1),
                "stopping_distance_m": round(stopping_distance, 1),
                "brake_command_pct": brake_command,
                "longitudinal_acceleration_mps2": -7.5 if state == "AEB" else (-2.5 if state == "PREPARE" else (-0.9 if state == "WARNING" else 0.0)),
                "vehicle_command": command,
                "decision_route": "video -> YOLO11 -> temporal track -> TTC policy -> decision",
            },
            "passenger_output": passenger,
            "frame_file": frame_file,
            "frame_jpeg_base64": (
                "" if frame_file else base64.b64encode(frame_jpeg).decode("ascii")
            ),
        }
        print(json.dumps(payload, separators=(",", ":")), flush=True)
        remaining = frame_duration - (time.monotonic() - started)
        if remaining > 0:
            time.sleep(remaining)

    capture.release()
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--analysis-fps", type=float, default=4.0)
    parser.add_argument("--frame-dir", default="")
    parser.add_argument("--confidence", type=float, default=0.36)
    parser.add_argument("--ego-speed-kmh", type=float, default=60.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if IMPORT_ERROR:
        print(
            json.dumps(
                error_payload(
                    "The video AI runtime is not installed. Run scripts/install_video_ai.sh first."
                ),
                separators=(",", ":"),
            ),
            flush=True,
        )
        print(IMPORT_ERROR, file=sys.stderr, flush=True)
        return 2
    try:
        return analyze(args)
    except Exception as exc:  # Keep failures visible inside the Gazebo panel.
        print(json.dumps(error_payload(str(exc)), separators=(",", ":")), flush=True)
        print(f"video analyzer error: {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
