"""Integration smoke test for the uploaded-video analysis protocol."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    package_dir = Path(__file__).resolve().parents[1]
    analyzer = package_dir / "scripts" / "video_ai_analyzer.py"
    model = Path.home() / ".cache" / "intelligent-highway-ai-video" / "yolo11n.onnx"
    assert model.is_file(), model

    with tempfile.TemporaryDirectory() as temporary_dir:
        video_path = Path(temporary_dir) / "road-smoke-test.avi"
        writer = cv2.VideoWriter(
            str(video_path), cv2.VideoWriter_fourcc(*"MJPG"), 6.0, (320, 180)
        )
        assert writer.isOpened()
        for frame_index in range(6):
            frame = np.full((180, 320, 3), (182, 205, 220), dtype=np.uint8)
            cv2.rectangle(frame, (0, 95), (320, 180), (62, 66, 70), -1)
            cv2.line(frame, (145, 180), (158, 95), (240, 240, 240), 2)
            cv2.line(frame, (175, 180), (162, 95), (240, 240, 240), 2)
            left = 145 + frame_index * 2
            cv2.rectangle(frame, (left, 110), (left + 35, 138), (35, 55, 210), -1)
            writer.write(frame)
        writer.release()

        completed = subprocess.run(
            [
                sys.executable,
                str(analyzer),
                "--input",
                str(video_path),
                "--model",
                str(model),
                "--analysis-fps",
                "12",
                "--frame-dir",
                temporary_dir,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if completed.returncode != 0:
            print(completed.stdout)
            print(completed.stderr, file=sys.stderr)
        assert completed.returncode == 0
        payloads = [json.loads(line) for line in completed.stdout.splitlines() if line]
        assert payloads
        first = payloads[0]
        assert first["scenario"] == "real_video"
        assert first["sensor_layer"]["camera"]["status"] == "uploaded video active"
        assert first["fusion_layer"]["current_mode"] == "YOLO11n ONNX via ONNX Runtime"
        assert first["risk_layer"]["state"] in {"SAFE", "WARNING", "PREPARE", "AEB"}
        assert first["agentic_output"]["vehicle_command"]
        assert first["passenger_output"]["message"]
        frame_file = Path(first["frame_file"])
        assert frame_file.is_file()
        assert frame_file.stat().st_size > 100
        assert first["frame_jpeg_base64"] == ""
        print(f"video frames analyzed: {len(payloads)}")

        controlled = subprocess.Popen(
            [
                sys.executable,
                str(analyzer),
                "--input",
                str(video_path),
                "--model",
                str(model),
                "--analysis-fps",
                "12",
                "--frame-dir",
                temporary_dir,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert controlled.stdin is not None
        assert controlled.stdout is not None
        controlled.stdin.write("PAUSE\n")
        controlled.stdin.flush()
        time.sleep(0.4)
        assert controlled.poll() is None
        controlled.stdin.write("RESUME\n")
        controlled.stdin.flush()
        resumed_payload = json.loads(controlled.stdout.readline())
        assert resumed_payload["frame_id"] >= 1
        controlled.stdin.write("STOP\n")
        controlled.stdin.flush()
        assert controlled.wait(timeout=5) == 0
        print("video controls: pause, resume and stop passed")


if __name__ == "__main__":
    main()
