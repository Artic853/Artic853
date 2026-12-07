# Agentic AI Highway Safety Simulation

An interactive highway-safety prototype that demonstrates how an agentic AI system can move from sensor input to explainable driver alerts. The project uses a browser-based live simulation to visualize camera, LiDAR, and 4D radar concepts, sensor fusion, perception, Time-to-Collision risk assessment, and multi-agent alert generation.

Author: Shreya Kumari

## Run the browser demo

Open `index.html` alongside `script.js` and `styles.css`. Choose a scenario to switch to manual control. Use the automatic mode button to resume cycling. This is an educational simulation with synthetic inputs and simplified logic. It has no vehicle interface and has not been validated for driving.

From the `intelligent-highway-ai` directory, run `python gazebo_sim/tests/test_controller_logic.py` to exercise four controller scenarios with Gazebo interfaces stubbed. Run `node --check script.js` to check the browser script syntax. These checks do not exercise the Gazebo renderer or video model.

## Public Links

- Complete project: <https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai>
- Gazebo simulation and launch instructions: <https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai/gazebo_sim>

## Preview

![Third-person simulation](latex_report_template/figures/simulation_third_person.png)

![Sensor-layer simulation](latex_report_template/figures/simulation_sensor_view.png)

![Gazebo 3D highway world](latex_report_template/figures/gazebo_highway_world.png)

![Gazebo live cut-in framework](latex_report_template/figures/gazebo_cutin_framework.png)

## Why This Project

Highway accidents often happen because risk is recognized too late. A driver may have limited visibility, a vehicle may suddenly cut in, road friction may change due to rain, or a pedestrian may appear near the shoulder. This project explores how a layered AI safety framework can detect these situations earlier and explain the reason for an alert.

The system is inspired by intelligent transportation systems, autonomous driving perception, LiDAR-radar fusion research, TTC-based emergency braking, and multi-agent road-situation reasoning.

## What Is Implemented

- Live browser simulation with moving highway traffic and hazards.
- Third-person vehicle-follow view for a more realistic presentation.
- Scenario controls for clear road, fog/rain, cut-in vehicle, and pedestrian hazard.
- Real, Sensor, and Explain modes for different demonstration styles.
- Simulated camera, LiDAR, and radar overlays.
- SVEFusion-inspired layer for LiDAR-radar fusion visualization.
- Perception boxes and object tracking behavior.
- TTC and dynamic TTC calculation.
- Finite-state risk machine: SAFE, WARNING, PREPARE, and AEB.
- Side architecture monitor showing each layer and component working live.
- Agentic output layer with Vision, Distance, Weather, Explanation, and Alert agents.
- Python Tkinter companion demo for a control-room and robotics-style view.
- LaTeX report and PowerPoint presentation assets.
- Gazebo Jetty package with a 3D highway, ego sensors, live hazard scenarios, TTC/AEB logic, and an explainable agent topic.

## Important Technical Note

This repository is a visual and educational prototype rather than a certified automotive controller. The browser simulation uses synthetic traffic objects and rule-based risk logic. The Gazebo scenario controller currently uses known model geometry to validate TTC, hysteresis, braking, and explainable output.

Uploaded-video mode runs YOLO11n through ONNX Runtime and uses temporal camera tracking with approximate monocular range. PyTorch is not required at runtime; it remains a future training path for highway-specific model fine-tuning. Full SVEFusion, calibrated LiDAR/4D-radar input, and real vehicle actuation are future work.

## Framework

The project is organized as a five-layer safety framework:

1. Sensor input layer: camera, LiDAR, and 4D radar concepts.
2. Sensor fusion layer: SVEFusion-inspired voxel fusion and confidence weighting.
3. Perception and tracking layer: object boxes, class labels, distance, and velocity.
4. Risk assessment layer: TTC, dynamic TTC, braking state, and hysteresis.
5. Agentic output layer: explainable warning message and recommended action.

Core formulas:

```text
TTC = distance / relative_velocity

Dynamic_TTC = TTC * road_adhesion * braking_factor
```

## Tech Stack

- HTML5
- CSS3
- JavaScript Canvas
- Python Tkinter
- LaTeX
- PowerPoint

No package installation is required for the main browser simulation.

## Run The Browser Simulation

Open `index.html` directly in any modern browser.

Optional local server:

```bash
python -m http.server 8000
```

Then open:

```text
http://localhost:8000
```

## Run The Python Demo

```bash
python highway_ai_robotics.py
```

The Python demo uses only standard-library modules, including `tkinter`, `math`, `random`, and `time`.

## Run The Gazebo Simulation

The Gazebo version is located in `gazebo_sim/`. It targets Gazebo Jetty / Gazebo Sim 10 on Ubuntu 24.04 or Windows through WSL2.

```bash
cd gazebo_sim
./scripts/run_gazebo.sh
```

See `gazebo_sim/README.md` for installation, scenario controls, sensor topics, and agent-output commands.

## Repository Structure

```text
intelligent-highway-ai/
  index.html                         Browser app entry point
  styles.css                         Browser app styling
  script.js                          Live simulation logic
  highway_ai_robotics.py             Python Tkinter demo
  CODE_EXPLANATION.md                Python-code explanation
  RUN_PYTHON_APP.md                  Python demo run notes
  agentic_highway_safety_report.tex  Report source
  build_report_pdf.py                Report-building helper
  latex_report_template/             Final LaTeX report and figures
  output/pdf/                        Generated PDF output
  presentation/                      Project presentation files
  gazebo_sim/                        Gazebo Jetty 3D simulation package
```

## Research Inspiration

The project draws from these research directions:

- Multi-modal datasets for camera, LiDAR, and radar perception, such as View-of-Delft.
- LiDAR-radar feature alignment and robust 3D object detection.
- SVEFusion-style salient voxel enhancement for sensor fusion.
- TTC-based adaptive emergency braking and risk-state design.
- Multi-agent and C-ITS approaches for explainable road-situation alerts.

## Current Limitations

- The simulation uses synthetic objects instead of live camera or sensor input.
- YOLO and PyTorch are not connected in the current implementation.
- Risk thresholds are rule-based and need validation on real driving data.
- Vehicle physics are simplified.
- The Gazebo package is implemented, but Gazebo must be installed separately to execute it.

## Future Work

- Connect a real-time YOLO or transformer-based detector.
- Add PyTorch-based perception or fusion models.
- Test with datasets such as View-of-Delft.
- Replace the current kinematic Gazebo traffic motion with full vehicle dynamics and tire models.
- Add V2X or C-ITS alert generation.
- Add real TTS voice alerts.
- Improve weather, braking, and road-friction modeling.

## License

This project is currently prepared as an academic demonstration. Add a formal open-source license before public reuse or redistribution.
