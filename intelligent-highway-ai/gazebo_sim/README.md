# Gazebo Agentic Highway Safety Simulation

This package converts the browser demonstration into a Gazebo Jetty simulation. It contains a self-contained three-lane highway, an ego vehicle, moving traffic, a cut-in hazard, a pedestrian hazard, real Gazebo camera and GPU-LiDAR sensors, a sparse radar-range proxy, TTC risk logic, AEB response, and an explainable agent output topic.

Public source and reproduction link:
<https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai/gazebo_sim>

![Gazebo live cut-in framework](../latex_report_template/figures/gazebo_cutin_framework.png)

## What Runs Live

- Automatic cycle: clear road, fog/rain risk, cut-in vehicle, and pedestrian crossing.
- Camera topic: `/highway/camera`.
- LiDAR topic: `/highway/lidar`.
- Radar-range proxy topic: `/highway/radar_proxy`.
- Agent explanation topic: `/highway/agent_alert`.
- Passenger-facing decision topic: `/highway/passenger_display`.
- Scenario command topic: `/highway/scenario`.
- Live framework side panel: five processing layers, TTC, reason, vehicle command, and passenger message.
- Scenario workspace: selectable and restartable scenarios with progress and phase tracking.
- Every layer has a live visual frame: raw camera input, temporal fusion, object-and-lane perception, TTC risk gating, and dual vehicle/passenger decisions.
- Real-video mode: select a road video and run YOLO11 detection, temporal tracking, risk assessment, and passenger decisions through the same five layers.
- Live ego speed, closing speed, stopping distance, brake percentage, and longitudinal acceleration.
- Visible road risk corridor, roadside state beacon, AEB brake lamps, fog banks, and pedestrian crossing.
- TTC states: SAFE, WARNING, PREPARE, and AEB.

The controller currently uses Gazebo ground-truth poses for risk assessment. This isolates and validates the scenario, TTC, braking, and agent logic before a trained perception model is connected.

## Requirements

- Ubuntu 24.04, either native or through WSL2 on Windows 11.
- Gazebo Jetty / Gazebo Sim 10.
- Gazebo Python bindings for Sim 10, Transport 15, and Msgs 12.
- GNU C++ build tools (`build-essential` and `pkg-config`) for the live GUI panel.

Gazebo Jetty is the current long-term-support release targeted by this package. The official installation page is `https://gazebosim.org/docs/latest/install_ubuntu/`.

## Windows Setup

Open PowerShell as Administrator and install WSL:

```powershell
wsl --install -d Ubuntu-24.04
```

Restart Windows when requested. Open the Ubuntu terminal, then run:

```bash
cd "/mnt/c/Users/shrey/OneDrive/Documents/New project/intelligent-highway-ai/gazebo_sim"
chmod +x scripts/*.sh
./scripts/install_gazebo_ubuntu.sh
```

For better file-system performance, you may copy the package into the Linux home directory first:

```bash
cp -r "/mnt/c/Users/shrey/OneDrive/Documents/New project/intelligent-highway-ai/gazebo_sim" ~/gazebo_sim
cd ~/gazebo_sim
```

## Run

From Ubuntu / WSL:

```bash
./scripts/run_gazebo.sh
```

From Windows PowerShell after WSL is installed:

```powershell
.\scripts\run_gazebo_wsl.ps1
```

The simulation starts immediately and cycles scenarios every 12 seconds. The launcher builds the Gazebo GUI panel in WSL's native cache on first run, then loads it beside the third-person scene. Keeping generated compiler files out of the OneDrive mount makes startup considerably faster.

The launcher selects Qt's XCB backend and disables DRI3 by default. These are Gazebo's recommended workarounds for WSL/Wayland rendering-window errors.

## Select A Scenario

Open a second Ubuntu / WSL terminal in this folder and run:

```bash
./scripts/set_scenario.sh clear
./scripts/set_scenario.sh fog
./scripts/set_scenario.sh cutin
./scripts/set_scenario.sh pedestrian
./scripts/set_scenario.sh auto
```

## Analyze A Real Video

Install the lightweight video runtime once:

```bash
./scripts/install_video_ai.sh
```

Start Gazebo, click `VIDEO FILE` in the AI framework panel, and select an MP4, AVI, MOV, MKV, or M4V file. The panel then:

1. Replays annotated frames in Layer 1.
2. Runs YOLO11n ONNX object detection and temporal association in Layer 2.
3. Selects and localizes the primary road user in Layer 3.
4. Estimates visual range, closing speed, TTC, and stopping distance in Layer 4.
5. Produces the vehicle command and passenger message in Layer 5.

The animated trace at the top follows each frame through `SENSE -> FUSE -> DETECT -> RISK -> DECIDE`. Use `PAUSE` to freeze the analyzer and trace on the current frame, `RESUME` to continue, or `STOP` to close the video run and return to the Gazebo sensor feed.

Uploaded footage is rendered inside the Layer 1 Gazebo camera viewport with a `GAZEBO VIDEO BRIDGE` HUD, YOLO annotations, risk state, and in-frame playback controls. Preview JPEGs are rotated atomically through the Linux temporary directory instead of being embedded in JSON; this keeps the Gazebo GUI responsive. Pause and Stop are cooperative analyzer commands, and ONNX inference is CPU-limited so the 3D renderer retains processing time.

Real-video mode uses a monocular camera, so LiDAR and radar are explicitly shown as unavailable. Distance, closing speed, and TTC are visual estimates rather than calibrated measurements. The current video analyzer assumes an ego speed of 60 km/h when calculating stopping distance.

## View Agent Output

```bash
gz topic --echo -t /highway/agent_alert
```

Each JSON message exposes the five layers: sensors, fusion confidence, tracked object and detection confidence, TTC risk, stopping distance, brake command, final agent reason/action, and the passenger-facing output.

View only the passenger message:

```bash
gz topic --echo -t /highway/passenger_display
```

List all highway topics:

```bash
gz topic --list | grep highway
```

The side panel displays `/highway/camera` directly in Layer 1. The standalone `Image Display` plugin can still be used for a larger camera view, and the LiDAR visualization plugin can inspect `/highway/lidar`.

## TTC Logic

```text
TTC = distance / relative_speed
Dynamic_TTC = TTC * road_adhesion * braking_factor
```

Risk thresholds:

- SAFE: dynamic TTC above 6.0 seconds.
- WARNING: 4.0 to 6.0 seconds.
- PREPARE: 2.5 to 4.0 seconds.
- AEB: below 2.5 seconds.

## Project Structure

```text
gazebo_sim/
  worlds/highway_safety.sdf       3D road, vehicles, pedestrian, and sensors
  plugins/highway_controller.py   scenarios, TTC, AEB, and agent output
  gui/HighwayLayerPanel.qml       live five-layer and passenger display
  gui/HighwayLayerPanel.cc        Gazebo transport-to-GUI bridge
  scripts/install_gazebo_ubuntu.sh
  scripts/run_gazebo.sh
  scripts/run_gazebo_wsl.ps1
  scripts/set_scenario.sh
  scripts/install_video_ai.sh     OpenCV, ONNX Runtime, and YOLO11n setup
  scripts/video_ai_analyzer.py    uploaded-video five-layer inference
  scripts/smoke_test_gazebo.sh      Headless runtime validation
  tests/test_controller_logic.py    TTC/AEB logic smoke test without Gazebo
  tests/test_video_ai_pipeline.py   uploaded-video protocol integration test
```

Run the local logic test with:

```bash
python3 tests/test_controller_logic.py
```

After Gazebo is installed, validate the complete world and plugin with:

```bash
./scripts/smoke_test_gazebo.sh
```

## Radar Note

Gazebo Jetty does not provide a native automotive 4D-radar sensor. The model therefore uses a sparse, long-range GPU LiDAR named `front_radar_proxy` to represent radar range sampling. A later implementation can replace this topic with a custom Doppler radar plugin or a ROS 2 radar simulator.

## Next Integration Step

The three Gazebo sensor topics can be bridged to ROS 2 and connected to a PyTorch/YOLO perception pipeline. The controller's ground-truth hazard selection can then be replaced with detected object distance and velocity while keeping the same TTC and agentic decision layers.
