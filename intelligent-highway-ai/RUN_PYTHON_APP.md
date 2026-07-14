# Python AI + Robotics Highway Demo

This is a laptop-friendly Python version of the intelligent highway project.

## Run

```bash
python highway_ai_robotics.py
```

It uses only Python's standard `tkinter` library, so no extra packages are required on most Python installations.

## Features

- Live highway digital twin drawn on a Python canvas.
- AI-style crash risk score from traffic density, weather, speed drop and anomaly inputs.
- Autonomous rover simulation with patrol, risk-zone mission and return-to-base commands.
- AI vision confidence for pavement defect, stopped object and waterlogging.
- Simulated robot camera feed with moving scan line and detection boxes.
- Auto-scan mode that triggers rover inspection when risk is elevated.
- Risk-zone controls that move the incident circle by KM and lane.
- Direct drag support: click or drag inside the highway lanes to move the circle anywhere across the road.
- Incident log and operator actions for dispatch, VMS warning and lane control.

## Code explanation

Read `CODE_EXPLANATION.md` for a simple explanation of how the Python code is organized.
