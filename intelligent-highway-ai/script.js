const canvas = document.getElementById("simCanvas");
const ctx = canvas.getContext("2d");

const ui = {
  clock: document.getElementById("clock"),
  runState: document.getElementById("runState"),
  autoLiveBtn: document.getElementById("autoLiveBtn"),
  playPauseBtn: document.getElementById("playPauseBtn"),
  riskCard: document.getElementById("riskCard"),
  riskState: document.getElementById("riskState"),
  stateReason: document.getElementById("stateReason"),
  ttcValue: document.getElementById("ttcValue"),
  dynamicTtc: document.getElementById("dynamicTtc"),
  distanceValue: document.getElementById("distanceValue"),
  fusionConfidence: document.getElementById("fusionConfidence"),
  latencyValue: document.getElementById("latencyValue"),
  packetRate: document.getElementById("packetRate"),
  frameValue: document.getElementById("frameValue"),
  scenarioValue: document.getElementById("scenarioValue"),
  leadVelocity: document.getElementById("leadVelocity"),
  brakePressure: document.getElementById("brakePressure"),
  sensorFeed: document.getElementById("sensorFeed"),
  alertJson: document.getElementById("alertJson"),
  componentStack: document.getElementById("componentStack"),
  layerViewerTitle: document.getElementById("layerViewerTitle"),
  layerOutput: document.getElementById("layerOutput"),
  layerExplainText: document.getElementById("layerExplainText"),
  nextLayerBtn: document.getElementById("nextLayerBtn"),
  egoSpeed: document.getElementById("egoSpeed"),
  adhesion: document.getElementById("adhesion"),
  brakeFactor: document.getElementById("brakeFactor"),
  egoSpeedOut: document.getElementById("egoSpeedOut"),
  adhesionOut: document.getElementById("adhesionOut"),
  brakeOut: document.getElementById("brakeOut"),
  pipeline: document.getElementById("pipeline"),
  agentGrid: document.getElementById("agentGrid"),
  eventLog: document.getElementById("eventLog")
};

const layerCanvas = document.getElementById("layerCanvas");
const layerCtx = layerCanvas.getContext("2d");

const scenarios = {
  clear: {
    label: "Clear highway",
    weather: "Clear visibility, dry pavement",
    leadType: "vehicle",
    leadDistance: 88,
    leadSpeed: 74,
    lateral: 0,
    visibility: 0.96,
    lidar: 0.94,
    radar: 0.9,
    color: "#50d890"
  },
  fog: {
    label: "Fog and rain",
    weather: "Low visibility, wet road surface",
    leadType: "truck",
    leadDistance: 64,
    leadSpeed: 58,
    lateral: -0.2,
    visibility: 0.45,
    lidar: 0.68,
    radar: 0.92,
    color: "#f2bf5e"
  },
  cutin: {
    label: "Cut-in vehicle",
    weather: "Moderate traffic with sudden lane change",
    leadType: "vehicle",
    leadDistance: 44,
    leadSpeed: 46,
    lateral: 1.1,
    visibility: 0.83,
    lidar: 0.86,
    radar: 0.88,
    color: "#ff945f"
  },
  pedestrian: {
    label: "Pedestrian hazard",
    weather: "Night shoulder activity near lane edge",
    leadType: "pedestrian",
    leadDistance: 24,
    leadSpeed: 5,
    lateral: -1.25,
    visibility: 0.58,
    lidar: 0.9,
    radar: 0.66,
    color: "#ff625d"
  }
};

const states = [
  { name: "SAFE", max: Infinity, min: 5, color: "#50d890", action: "NONE" },
  { name: "WARNING", max: 5, min: 3, color: "#f2bf5e", action: "VISUAL_ALERT" },
  { name: "PREPARE", max: 3, min: 1.5, color: "#ff945f", action: "BRAKE_PRECHARGE" },
  { name: "AEB", max: 1.5, min: 0, color: "#ff625d", action: "AUTOMATIC_BRAKING" }
];

const pipelineSteps = [
  ["Layer 1", "Multi-sensor input", "Camera image, LiDAR point cloud, and 4D radar detections enter the ego frame."],
  ["Layer 2", "SVEFusion", "Voxel features are weighted where LiDAR geometry and radar Doppler agree."],
  ["Layer 3", "Perception", "Objects receive type, distance, confidence, velocity, and predicted position."],
  ["Layer 4", "TTC risk", "Dynamic TTC is mapped to SAFE, WARNING, PREPARE, or AEB with hysteresis."],
  ["Layer 5", "Agentic output", "Vision, distance, weather, LLM, and TTS agents produce the alert."]
];

const agentNames = ["Vision", "Distance", "Weather", "LLM", "TTS"];

const sim = {
  scenario: "clear",
  running: true,
  time: 0,
  riskState: "SAFE",
  leadDistance: scenarios.clear.leadDistance,
  lastFrame: performance.now(),
  frame: 0,
  activeStage: 0,
  lastPacketAt: 0,
  lastEventAt: 0,
  nextScenarioAt: 10,
  autoLive: true,
  selectedLayer: 0,
  viewMode: "real",
  scenarioStartedAt: 0,
  roadOffset: 0,
  brakePressure: 0,
  packets: []
};

const layerDetails = [
  {
    title: "Layer 1: Multi-sensor input",
    output: "Raw camera image + LiDAR point cloud + 4D radar detections",
    explain: "This is the real-life sensing stage. The camera gives visual texture, LiDAR gives precise 3D geometry, and radar gives closing velocity even in rain or fog."
  },
  {
    title: "Layer 2: SVEFusion",
    output: "Unified 3D voxel feature tensor",
    explain: "The raw LiDAR and radar points are aligned into the same ego-vehicle coordinate system. Voxels with both geometry and Doppler returns become more salient."
  },
  {
    title: "Layer 3: Perception and tracking",
    output: "Objects with class, distance, velocity, confidence, and predicted position",
    explain: "The system now understands what is on the road. It draws 3D boxes, assigns a class, tracks motion, and predicts where the object will be next."
  },
  {
    title: "Layer 4: TTC risk assessment",
    output: "SAFE, WARNING, PREPARE, or AEB state",
    explain: "The distance and relative velocity become Time-to-Collision. Road adhesion and brake capability adjust the value before the state machine decides the response."
  },
  {
    title: "Layer 5: Agentic output",
    output: "Explainable dashboard, voice alert, and V2X-style warning",
    explain: "The agents convert sensor evidence into a clear driver instruction, so the warning explains what is happening and what action is needed."
  }
];

const componentLayers = [
  ["Layer 1", "Input acquisition", ["Camera", "LiDAR", "4D Radar", "Timestamp sync"]],
  ["Layer 2", "SVEFusion", ["Calibration", "Voxelization", "VFE", "RFE", "Salient weights"]],
  ["Layer 3", "Perception", ["3D box", "Class label", "Confidence", "Tracking", "Prediction"]],
  ["Layer 4", "Risk assessment", ["Relative speed", "TTC", "Road factor", "Hysteresis", "State machine"]],
  ["Layer 5", "Agentic output", ["Vision agent", "Distance agent", "Weather agent", "LLM agent", "TTS/V2X"]]
];

const traffic = Array.from({ length: 18 }, (_, index) => ({
  distance: 12 + Math.random() * 120,
  lateral: [-1.7, -0.75, 0.8, 1.7][index % 4],
  speed: 28 + Math.random() * 24,
  color: ["#edf5f4", "#55c7e8", "#50d890", "#f2bf5e"][index % 4],
  length: 0.8 + Math.random() * 0.4
}));

const rainDrops = Array.from({ length: 90 }, () => ({
  x: Math.random() * canvas.width,
  y: Math.random() * canvas.height,
  speed: 6 + Math.random() * 9
}));

function kmhToMs(speed) {
  return speed / 3.6;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function round(value, places = 1) {
  return Number(value.toFixed(places));
}

function scenarioData() {
  return scenarios[sim.scenario];
}

function scenarioAge() {
  return Math.max(0, sim.time - sim.scenarioStartedAt);
}

function hazardLateral() {
  const data = scenarioData();
  const age = scenarioAge();
  if (sim.scenario === "cutin") {
    const progress = clamp((age - 1.2) / 4.2, 0, 1);
    const eased = progress * progress * (3 - 2 * progress);
    return 1.65 + (0.18 - 1.65) * eased + Math.sin(sim.time * 3) * 0.03;
  }
  if (sim.scenario === "pedestrian") {
    const progress = clamp((age - 1.5) / 5.2, 0, 1);
    return -2.15 + progress * 1.65 + Math.sin(sim.time * 2.2) * 0.04;
  }
  return data.lateral + Math.sin(sim.time * 0.9) * 0.08;
}

function calculateMetrics() {
  const data = scenarioData();
  const egoSpeed = Number(ui.egoSpeed.value);
  const leadSpeed = dynamicLeadSpeed(data);
  const relativeVelocity = Math.max(0.2, kmhToMs(egoSpeed - leadSpeed));
  const ttc = sim.leadDistance / relativeVelocity;
  const adhesion = Number(ui.adhesion.value) / 100;
  const brake = Number(ui.brakeFactor.value) / 100;
  const dynamicTtc = ttc * adhesion * brake;
  const sensorConfidence = (data.visibility * 0.32 + data.lidar * 0.36 + data.radar * 0.32) * 100;
  const fusedConfidence = clamp(sensorConfidence + (data.lidar > 0.75 && data.radar > 0.75 ? 5 : 0), 30, 99);

  return {
    egoSpeed,
    leadSpeed,
    relativeVelocity,
    ttc,
    dynamicTtc,
    adhesion,
    brake,
    fusedConfidence,
    latency: Math.round(68 + (100 - fusedConfidence) * 1.8 + Math.abs(Math.sin(sim.time * 1.7)) * 26),
    packetRate: Math.round(42 + fusedConfidence * 0.42 + Math.abs(Math.cos(sim.time * 0.9)) * 12),
    object: data.leadType,
    weather: data.weather
  };
}

function desiredRiskState(dynamicTtc) {
  if (dynamicTtc < 1.5) return "AEB";
  if (dynamicTtc < 3) return "PREPARE";
  if (dynamicTtc < 5) return "WARNING";
  return "SAFE";
}

function dynamicLeadSpeed(data) {
  const wave = Math.sin(sim.time * 1.15) * 4;
  if (sim.scenario === "cutin") return clamp(data.leadSpeed + wave - Math.max(0, 7 - (sim.time % 10)) * 2.2, 22, 78);
  if (sim.scenario === "pedestrian") return data.leadSpeed + Math.sin(sim.time * 2) * 1.5;
  if (sim.scenario === "fog") return clamp(data.leadSpeed + wave * 0.6, 38, 70);
  return clamp(data.leadSpeed + wave, 55, 84);
}

function applyHysteresis(nextState, dynamicTtc) {
  const order = ["SAFE", "WARNING", "PREPARE", "AEB"];
  const currentIndex = order.indexOf(sim.riskState);
  const nextIndex = order.indexOf(nextState);

  if (nextIndex > currentIndex) {
    sim.riskState = nextState;
    return;
  }

  const releaseMargins = {
    AEB: 1.85,
    PREPARE: 3.35,
    WARNING: 5.4,
    SAFE: Infinity
  };

  if (nextIndex < currentIndex && dynamicTtc > releaseMargins[sim.riskState]) {
    sim.riskState = nextState;
  }
}

function stateInfo() {
  return states.find((item) => item.name === sim.riskState) || states[0];
}

function updateSimulation(dt) {
  if (!sim.running) return;

  const data = scenarioData();
  const metrics = calculateMetrics();
  const closing = Math.max(0.1, metrics.relativeVelocity);
  sim.time += dt;
  sim.roadOffset = (sim.roadOffset + metrics.egoSpeed * dt * 0.78) % 64;
  sim.leadDistance -= closing * dt * 0.28;

  const resetDistance = data.leadDistance + 18 + Math.sin(sim.time * 0.7) * 8;
  if (sim.leadDistance < 12 || sim.riskState === "AEB") {
    sim.leadDistance += dt * 12;
    if (sim.leadDistance > resetDistance) sim.leadDistance = resetDistance;
  }

  const nextState = desiredRiskState(metrics.dynamicTtc);
  applyHysteresis(nextState, metrics.dynamicTtc);
  sim.brakePressure = sim.riskState === "AEB"
    ? clamp(sim.brakePressure + dt * 90, 0, 100)
    : sim.riskState === "PREPARE"
      ? clamp(sim.brakePressure + dt * 22, 0, 45)
      : clamp(sim.brakePressure - dt * 38, 0, 100);

  traffic.forEach((car) => {
    car.distance -= (kmhToMs(car.speed) - kmhToMs(metrics.egoSpeed) * 0.18) * dt * 0.42;
    if (car.distance < -6) {
      car.distance = 118 + Math.random() * 42;
      car.lateral = [-1.7, -0.75, 0.8, 1.7][Math.floor(Math.random() * 4)];
    }
  });

  sim.frame += 1;
  sim.activeStage = Math.floor(sim.time * 5.2) % 5;
  if (sim.autoLive && sim.time > sim.nextScenarioAt) {
    autoSwitchScenario();
  }
  if (sim.time - sim.lastPacketAt > 0.55) {
    pushPacket(metrics);
    sim.lastPacketAt = sim.time;
  }
  if (sim.time - sim.lastEventAt > 2.4) {
    pushEvent(metrics);
    sim.lastEventAt = sim.time;
  }
}

function autoSwitchScenario() {
  const order = ["clear", "fog", "cutin", "pedestrian"];
  const current = order.indexOf(sim.scenario);
  const next = order[(current + 1) % order.length];
  setScenario(next, true);
  sim.nextScenarioAt = sim.time + (next === "clear" ? 9 : 12);
}

function drawHighway(metrics) {
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  ctx.fillStyle = "#101719";
  ctx.fillRect(0, 0, w, h);

  drawSkyline();
  drawRoad();
  drawLiveTraffic();
  if (sim.viewMode !== "real") drawSensors(metrics);
  drawObjects(metrics);
  drawWeather();
  if (sim.viewMode !== "real") drawFusionInset(metrics);
  if (sim.viewMode === "explain") drawStateMachine(metrics);
  drawHud(metrics);
  drawMiniMap(metrics);
  if (sim.viewMode === "explain") drawExplainOverlay(metrics);
  drawBrakeFlash();
  drawLayerViewer(metrics);
}

function drawLayerViewer(metrics) {
  const detail = layerDetails[sim.selectedLayer];
  ui.layerViewerTitle.textContent = detail.title;
  ui.layerOutput.textContent = detail.output;
  ui.layerExplainText.textContent = detail.explain;
  document.querySelectorAll(".layer-tabs button").forEach((button) => {
    button.classList.toggle("active", Number(button.dataset.layer) === sim.selectedLayer);
  });

  layerCtx.clearRect(0, 0, layerCanvas.width, layerCanvas.height);
  drawLayerCameraBase();

  if (sim.selectedLayer === 0) drawLayerOneRawSensors(metrics);
  if (sim.selectedLayer === 1) drawLayerTwoFusion(metrics);
  if (sim.selectedLayer === 2) drawLayerThreePerception(metrics);
  if (sim.selectedLayer === 3) drawLayerFourRisk(metrics);
  if (sim.selectedLayer === 4) drawLayerFiveAgents(metrics);
}

function drawLayerCameraBase() {
  const w = layerCanvas.width;
  const h = layerCanvas.height;
  const sky = layerCtx.createLinearGradient(0, 0, 0, h * 0.48);
  sky.addColorStop(0, "#5f7f90");
  sky.addColorStop(1, "#c9d6d1");
  layerCtx.fillStyle = sky;
  layerCtx.fillRect(0, 0, w, h);

  if (sim.scenario === "pedestrian") {
    layerCtx.fillStyle = "rgba(16, 28, 42, 0.5)";
    layerCtx.fillRect(0, 0, w, h);
  }

  layerCtx.fillStyle = "#758a62";
  layerCtx.fillRect(0, h * 0.44, w, h * 0.16);
  for (let x = 30; x < w; x += 86) {
    layerCtx.fillStyle = "#405542";
    layerCtx.fillRect(x, h * 0.34, 18, 70);
    layerCtx.beginPath();
    layerCtx.arc(x + 9, h * 0.32, 30, 0, Math.PI * 2);
    layerCtx.fill();
  }

  layerCtx.fillStyle = "#30383b";
  layerCtx.beginPath();
  layerCtx.moveTo(120, h);
  layerCtx.lineTo(365, h * 0.47);
  layerCtx.lineTo(535, h * 0.47);
  layerCtx.lineTo(790, h);
  layerCtx.closePath();
  layerCtx.fill();

  layerCtx.strokeStyle = "#f4f0db";
  layerCtx.lineWidth = 4;
  layerCtx.setLineDash([30, 28]);
  layerCtx.lineDashOffset = -sim.roadOffset;
  [-1, 0, 1].forEach((lane) => {
    layerCtx.beginPath();
    layerCtx.moveTo(450 + lane * 42, h * 0.49);
    layerCtx.lineTo(450 + lane * 128, h);
    layerCtx.stroke();
  });
  layerCtx.setLineDash([]);
  layerCtx.lineDashOffset = 0;

  const target = layerRoadPoint(sim.leadDistance, hazardLateral());
  if (scenarioData().leadType === "pedestrian") {
    drawLayerPerson(target.x, target.y, target.scale);
  } else {
    drawLayerCar(target.x, target.y, target.scale, scenarioData().color);
  }

  traffic.slice(0, 8).forEach((car) => {
    const p = layerRoadPoint(car.distance, car.lateral);
    if (p.y > h * 0.48 && Math.abs(car.distance - sim.leadDistance) > 8) {
      drawLayerCar(p.x, p.y, p.scale * 0.75, car.color);
    }
  });

  if (sim.scenario === "fog") {
    layerCtx.fillStyle = "rgba(225, 232, 230, 0.27)";
    layerCtx.fillRect(0, 0, w, h);
  }
}

function layerRoadPoint(distance, lateral) {
  const y = clamp(430 - distance * 3.4, 222, 440);
  const perspective = (y - 220) / 220;
  return {
    x: 450 + lateral * 78 * perspective,
    y,
    scale: clamp(0.36 + perspective * 1.25, 0.34, 1.55)
  };
}

function drawLayerCar(x, y, scale, color) {
  const width = 58 * scale;
  const height = 34 * scale;
  layerCtx.fillStyle = color;
  layerCtx.beginPath();
  layerCtx.roundRect(x - width / 2, y - height / 2, width, height, 7 * scale);
  layerCtx.fill();
  layerCtx.fillStyle = "rgba(0,0,0,0.38)";
  layerCtx.fillRect(x - width * 0.22, y - height * 0.25, width * 0.44, height * 0.22);
  layerCtx.fillStyle = "#111";
  layerCtx.beginPath();
  layerCtx.arc(x - width * 0.28, y + height * 0.38, 5 * scale, 0, Math.PI * 2);
  layerCtx.arc(x + width * 0.28, y + height * 0.38, 5 * scale, 0, Math.PI * 2);
  layerCtx.fill();
}

function drawLayerPerson(x, y, scale) {
  layerCtx.strokeStyle = "#ff625d";
  layerCtx.fillStyle = "#ff625d";
  layerCtx.lineWidth = 5 * scale;
  layerCtx.beginPath();
  layerCtx.arc(x, y - 24 * scale, 8 * scale, 0, Math.PI * 2);
  layerCtx.fill();
  layerCtx.beginPath();
  layerCtx.moveTo(x, y - 15 * scale);
  layerCtx.lineTo(x, y + 20 * scale);
  layerCtx.moveTo(x, y);
  layerCtx.lineTo(x - 17 * scale, y + 7 * scale);
  layerCtx.moveTo(x, y);
  layerCtx.lineTo(x + 17 * scale, y + 8 * scale);
  layerCtx.moveTo(x, y + 20 * scale);
  layerCtx.lineTo(x - 12 * scale, y + 42 * scale);
  layerCtx.moveTo(x, y + 20 * scale);
  layerCtx.lineTo(x + 13 * scale, y + 42 * scale);
  layerCtx.stroke();
}

function drawLayerOneRawSensors(metrics) {
  drawCameraFrameLabel("Layer 1 raw input", "Camera frame with LiDAR points and radar Doppler overlay");

  layerCtx.save();
  layerCtx.globalCompositeOperation = "lighter";
  for (let i = 0; i < 120; i += 1) {
    const d = 8 + (i % 24) * 4.2;
    const l = ((i * 47) % 90 - 45) / 15;
    const p = layerRoadPoint(d, l);
    layerCtx.fillStyle = i % 3 === 0 ? "rgba(80,216,144,0.9)" : "rgba(85,199,232,0.72)";
    layerCtx.beginPath();
    layerCtx.arc(p.x, p.y, 2.2, 0, Math.PI * 2);
    layerCtx.fill();
  }

  const egoX = 450;
  const egoY = 445;
  layerCtx.strokeStyle = "rgba(242,191,94,0.65)";
  layerCtx.lineWidth = 2;
  for (let r = 68; r <= 250; r += 44) {
    layerCtx.beginPath();
    layerCtx.arc(egoX, egoY, r, Math.PI * 1.08, Math.PI * 1.92);
    layerCtx.stroke();
  }
  layerCtx.restore();

  drawMiniSensorPanel(metrics);
}

function drawLayerTwoFusion(metrics) {
  drawCameraFrameLabel("Layer 2 fusion", "SVEFusion aligns raw points into salient 3D voxels");
  layerCtx.fillStyle = "rgba(8, 14, 18, 0.56)";
  layerCtx.fillRect(0, 0, layerCanvas.width, layerCanvas.height);
  for (let row = 0; row < 8; row += 1) {
    for (let col = 0; col < 14; col += 1) {
      const x = 135 + col * 46;
      const y = 94 + row * 32;
      const centerHot = Math.abs(col - 7) + Math.abs(row - 4) < 4;
      const alpha = centerHot ? 0.32 + metrics.fusedConfidence / 180 : 0.13;
      layerCtx.fillStyle = centerHot ? `rgba(85,199,232,${alpha})` : "rgba(164,182,180,0.16)";
      layerCtx.fillRect(x, y, 36, 22);
    }
  }
  drawArrowLabel(450, 382, "Radar Doppler + LiDAR geometry agree here");
}

function drawLayerThreePerception(metrics) {
  drawCameraFrameLabel("Layer 3 perception", "Object detection, classification, tracking, prediction");
  const target = layerRoadPoint(sim.leadDistance, scenarioData().lateral);
  layerCtx.strokeStyle = "#55c7e8";
  layerCtx.lineWidth = 4;
  layerCtx.strokeRect(target.x - 58 * target.scale, target.y - 52 * target.scale, 116 * target.scale, 74 * target.scale);
  layerCtx.fillStyle = "rgba(12,17,20,0.78)";
  layerCtx.fillRect(target.x - 110, target.y - 102, 220, 56);
  layerCtx.fillStyle = "#edf5f4";
  layerCtx.font = "800 16px Segoe UI";
  layerCtx.textAlign = "center";
  layerCtx.fillText(`${scenarioData().leadType.toUpperCase()} ${Math.round(metrics.fusedConfidence)}%`, target.x, target.y - 80);
  layerCtx.fillStyle = "#a4b6b4";
  layerCtx.font = "13px Segoe UI";
  layerCtx.fillText(`Track obj_001 | v=${Math.round(metrics.leadSpeed)} km/h`, target.x, target.y - 60);
  drawPredictionGhost(target, metrics);
}

function drawLayerFourRisk(metrics) {
  drawCameraFrameLabel("Layer 4 risk assessment", "TTC state machine with road and braking factors");
  const target = layerRoadPoint(sim.leadDistance, scenarioData().lateral);
  const ego = layerRoadPoint(0, 0);
  const color = stateInfo().color;
  layerCtx.strokeStyle = color;
  layerCtx.lineWidth = 5;
  layerCtx.beginPath();
  layerCtx.moveTo(ego.x, ego.y - 22);
  layerCtx.lineTo(target.x, target.y);
  layerCtx.stroke();
  layerCtx.fillStyle = "rgba(12,17,20,0.82)";
  layerCtx.fillRect(280, 40, 340, 118);
  layerCtx.fillStyle = color;
  layerCtx.font = "900 38px Segoe UI";
  layerCtx.textAlign = "center";
  layerCtx.fillText(sim.riskState, 450, 92);
  layerCtx.fillStyle = "#edf5f4";
  layerCtx.font = "18px Segoe UI";
  layerCtx.fillText(`TTC ${round(metrics.ttc)}s  |  Dynamic ${round(metrics.dynamicTtc)}s`, 450, 126);
}

function drawLayerFiveAgents(metrics) {
  drawCameraFrameLabel("Layer 5 agentic output", "Agents explain why the alert is being issued");
  layerCtx.fillStyle = "rgba(8, 14, 18, 0.66)";
  layerCtx.fillRect(0, 0, layerCanvas.width, layerCanvas.height);
  const alert = buildAlert(metrics);
  const agents = [
    ["Vision", `${metrics.object} at ${round(sim.leadDistance)}m`],
    ["Distance", `${round(metrics.dynamicTtc)}s TTC`],
    ["Weather", metrics.weather],
    ["LLM", alert.recommended_action],
    ["TTS", sim.riskState === "SAFE" ? "silent" : "speaking alert"]
  ];
  agents.forEach((agent, index) => {
    const x = 54 + index * 166;
    layerCtx.fillStyle = index === 3 ? "#1d2118" : "#11191d";
    layerCtx.strokeStyle = index === 3 ? "#f2bf5e" : "#31434b";
    layerCtx.lineWidth = 2;
    layerCtx.beginPath();
    layerCtx.roundRect(x, 112, 142, 128, 8);
    layerCtx.fill();
    layerCtx.stroke();
    layerCtx.fillStyle = "#55c7e8";
    layerCtx.font = "800 15px Segoe UI";
    layerCtx.textAlign = "center";
    layerCtx.fillText(agent[0], x + 71, 145);
    layerCtx.fillStyle = "#edf5f4";
    layerCtx.font = "13px Segoe UI";
    wrapLayerText(agent[1], x + 18, 176, 106, 18);
  });
  layerCtx.fillStyle = "rgba(12,17,20,0.86)";
  layerCtx.fillRect(118, 304, 664, 92);
  layerCtx.fillStyle = "#edf5f4";
  layerCtx.font = "700 18px Segoe UI";
  layerCtx.textAlign = "center";
  layerCtx.fillText(alert.alert, 450, 338);
  layerCtx.fillStyle = "#a4b6b4";
  layerCtx.font = "15px Segoe UI";
  layerCtx.fillText(alert.recommended_action, 450, 368);
}

function drawCameraFrameLabel(title, subtitle) {
  layerCtx.fillStyle = "rgba(12,17,20,0.78)";
  layerCtx.fillRect(18, 18, 372, 66);
  layerCtx.fillStyle = "#edf5f4";
  layerCtx.font = "800 18px Segoe UI";
  layerCtx.textAlign = "left";
  layerCtx.fillText(title, 34, 46);
  layerCtx.fillStyle = "#a4b6b4";
  layerCtx.font = "13px Segoe UI";
  layerCtx.fillText(subtitle, 34, 68);
}

function drawMiniSensorPanel(metrics) {
  const sensors = [
    ["Camera", Math.round(scenarioData().visibility * 100)],
    ["LiDAR", Math.round(scenarioData().lidar * 100)],
    ["Radar", Math.round(scenarioData().radar * 100)]
  ];
  sensors.forEach((sensor, index) => {
    const x = 634;
    const y = 24 + index * 58;
    layerCtx.fillStyle = "rgba(12,17,20,0.82)";
    layerCtx.strokeStyle = "#31434b";
    layerCtx.beginPath();
    layerCtx.roundRect(x, y, 214, 46, 8);
    layerCtx.fill();
    layerCtx.stroke();
    layerCtx.fillStyle = "#edf5f4";
    layerCtx.font = "700 14px Segoe UI";
    layerCtx.textAlign = "left";
    layerCtx.fillText(sensor[0], x + 14, y + 28);
    layerCtx.fillStyle = sensor[1] > 70 ? "#50d890" : sensor[1] > 50 ? "#f2bf5e" : "#ff625d";
    layerCtx.textAlign = "right";
    layerCtx.fillText(`${sensor[1]}%`, x + 194, y + 28);
  });
  layerCtx.fillStyle = "#a4b6b4";
  layerCtx.font = "12px Segoe UI";
  layerCtx.textAlign = "right";
  layerCtx.fillText(`Fusion confidence ${Math.round(metrics.fusedConfidence)}%`, 848, 214);
}

function drawPredictionGhost(target, metrics) {
  const future = layerRoadPoint(Math.max(0, sim.leadDistance - metrics.relativeVelocity * 2), scenarioData().lateral);
  layerCtx.strokeStyle = "rgba(242,191,94,0.82)";
  layerCtx.lineWidth = 2;
  layerCtx.setLineDash([8, 8]);
  layerCtx.beginPath();
  layerCtx.moveTo(target.x, target.y);
  layerCtx.lineTo(future.x, future.y);
  layerCtx.stroke();
  layerCtx.strokeRect(future.x - 45 * future.scale, future.y - 38 * future.scale, 90 * future.scale, 58 * future.scale);
  layerCtx.setLineDash([]);
}

function drawArrowLabel(x, y, text) {
  layerCtx.fillStyle = "rgba(12,17,20,0.82)";
  layerCtx.fillRect(x - 196, y - 28, 392, 56);
  layerCtx.fillStyle = "#edf5f4";
  layerCtx.font = "700 16px Segoe UI";
  layerCtx.textAlign = "center";
  layerCtx.fillText(text, x, y + 5);
}

function wrapLayerText(text, x, y, maxWidth, lineHeight) {
  const words = text.split(" ");
  let line = "";
  words.forEach((word, index) => {
    const testLine = `${line}${word} `;
    if (layerCtx.measureText(testLine).width > maxWidth && index > 0) {
      layerCtx.fillText(line, x + maxWidth / 2, y);
      line = `${word} `;
      y += lineHeight;
    } else {
      line = testLine;
    }
  });
  layerCtx.fillText(line, x + maxWidth / 2, y);
}

function drawSkyline() {
  const sky = ctx.createLinearGradient(0, 0, 0, 260);
  sky.addColorStop(0, sim.scenario === "pedestrian" ? "#111923" : "#6f93a5");
  sky.addColorStop(0.58, sim.scenario === "pedestrian" ? "#1d2a35" : "#c4d7d3");
  sky.addColorStop(1, "#d8d7c5");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, canvas.width, 260);

  ctx.fillStyle = sim.scenario === "pedestrian" ? "#162532" : "#7c8c73";
  ctx.beginPath();
  ctx.moveTo(0, 164);
  ctx.lineTo(130, 112);
  ctx.lineTo(260, 158);
  ctx.lineTo(420, 96);
  ctx.lineTo(620, 160);
  ctx.lineTo(830, 104);
  ctx.lineTo(1000, 154);
  ctx.lineTo(canvas.width, 116);
  ctx.lineTo(canvas.width, 260);
  ctx.lineTo(0, 260);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = "#405542";
  for (let x = -20; x < canvas.width; x += 92) {
    const sway = Math.sin(sim.time * 0.7 + x) * 5;
    ctx.fillRect(x + sway, 172, 12, 78);
    ctx.beginPath();
    ctx.arc(x + 6 + sway, 156, 34, 0, Math.PI * 2);
    ctx.fill();
  }

  const data = scenarioData();
  if (sim.scenario === "fog" || sim.scenario === "pedestrian") {
    ctx.fillStyle = sim.scenario === "fog" ? "rgba(190, 205, 205, 0.18)" : "rgba(40, 58, 70, 0.45)";
    ctx.fillRect(0, 0, canvas.width, 620);
  }

  ctx.fillStyle = "#a4b6b4";
  ctx.font = "16px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText(data.label, 26, 38);
  ctx.fillText(data.weather, 26, 64);
}

function drawRoad() {
  ctx.fillStyle = "#5f704d";
  ctx.fillRect(0, 240, canvas.width, 380);
  drawRoadsideDetails();

  const road = ctx.createLinearGradient(0, 180, 0, canvas.height);
  road.addColorStop(0, "#52595a");
  road.addColorStop(1, "#24292b");
  ctx.fillStyle = road;
  ctx.beginPath();
  ctx.moveTo(86, 620);
  ctx.lineTo(480, 210);
  ctx.lineTo(720, 210);
  ctx.lineTo(1114, 620);
  ctx.closePath();
  ctx.fill();

  ctx.strokeStyle = "rgba(245, 245, 230, 0.78)";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(120, 620);
  ctx.lineTo(492, 210);
  ctx.moveTo(1080, 620);
  ctx.lineTo(708, 210);
  ctx.stroke();

  ctx.strokeStyle = "#d9dfdc";
  ctx.lineWidth = 5;
  ctx.setLineDash([34, 30]);
  ctx.lineDashOffset = -sim.roadOffset;
  for (let i = -1; i <= 1; i += 1) {
    const topX = 600 + i * 56;
    const bottomX = 600 + i * 150;
    ctx.beginPath();
    ctx.moveTo(topX, 218);
    ctx.lineTo(bottomX, 620);
    ctx.stroke();
  }
  ctx.setLineDash([]);
  ctx.lineDashOffset = 0;

  drawRoadTexture();
  drawGuardRails();
}

function drawRoadsideDetails() {
  const offset = (sim.roadOffset * 0.9) % 120;
  ctx.fillStyle = "#d7d1a7";
  for (let i = -1; i < 8; i += 1) {
    const y = 250 + i * 80 + offset;
    const scale = clamp((y - 210) / 410, 0.2, 1);
    ctx.fillRect(128 - scale * 55, y, 38 * scale, 6 * scale);
    ctx.fillRect(1030 + scale * 55, y, 38 * scale, 6 * scale);
  }

  ctx.fillStyle = "#17313b";
  ctx.fillRect(928, 238, 82, 44);
  ctx.fillStyle = "#edf5f4";
  ctx.font = "700 12px Segoe UI";
  ctx.textAlign = "center";
  ctx.fillText("AI", 969, 258);
  ctx.fillText("CORRIDOR", 969, 274);
}

function drawRoadTexture() {
  ctx.strokeStyle = "rgba(255, 255, 255, 0.06)";
  ctx.lineWidth = 1;
  for (let i = 0; i < 26; i += 1) {
    const y = 240 + ((i * 37 + sim.roadOffset * 2.3) % 380);
    const perspective = (y - 210) / 410;
    ctx.beginPath();
    ctx.moveTo(600 - 250 * perspective, y);
    ctx.lineTo(600 + 250 * perspective, y + 8 * perspective);
    ctx.stroke();
  }
}

function drawGuardRails() {
  ctx.strokeStyle = "rgba(210, 216, 206, 0.62)";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(28, 470);
  ctx.lineTo(420, 244);
  ctx.moveTo(1172, 470);
  ctx.lineTo(780, 244);
  ctx.stroke();

  ctx.strokeStyle = "rgba(40, 48, 50, 0.75)";
  ctx.lineWidth = 3;
  for (let i = 0; i < 12; i += 1) {
    const t = i / 11;
    ctx.beginPath();
    ctx.moveTo(40 + t * 370, 500 - t * 244);
    ctx.lineTo(40 + t * 370, 534 - t * 254);
    ctx.moveTo(1160 - t * 370, 500 - t * 244);
    ctx.lineTo(1160 - t * 370, 534 - t * 254);
    ctx.stroke();
  }
}

function drawLiveTraffic() {
  traffic
    .slice()
    .sort((a, b) => b.distance - a.distance)
    .forEach((car, index) => {
      if (Math.abs(car.distance - sim.leadDistance) < 6 && Math.abs(car.lateral - scenarioData().lateral) < 0.7) return;
      const p = roadPoint(car.distance, car.lateral + Math.sin(sim.time + index) * 0.03);
      drawVehicle3D(p.x, p.y, p.scale * car.length, car.color, "");
    });
}

function roadPoint(distance, lateral = 0) {
  const y = clamp(584 - distance * 4.5, 226, 590);
  const perspective = (y - 210) / 410;
  const curve = Math.sin(sim.time * 0.35) * 12 * (1 - perspective);
  const x = 600 + curve + lateral * 108 * perspective;
  const scale = clamp(0.28 + perspective * 1.8, 0.3, 2.1);
  return { x, y, scale };
}

function drawSensors(metrics) {
  const ego = roadPoint(0, 0);

  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.fillStyle = `rgba(85, 199, 232, ${0.12 * scenarioData().visibility})`;
  ctx.beginPath();
  ctx.moveTo(ego.x, ego.y - 34);
  ctx.lineTo(480, 155);
  ctx.lineTo(720, 155);
  ctx.closePath();
  ctx.fill();

  ctx.strokeStyle = "rgba(80, 216, 144, 0.48)";
  ctx.lineWidth = 2;
  for (let i = 0; i < 70; i += 1) {
    const d = 10 + (i % 14) * 5.4;
    const l = ((i * 37) % 70 - 35) / 16;
    const p = roadPoint(d, l);
    ctx.beginPath();
    ctx.arc(p.x, p.y, 2.4, 0, Math.PI * 2);
    ctx.stroke();
  }

  ctx.strokeStyle = "rgba(242, 191, 94, 0.58)";
  ctx.lineWidth = 2;
  for (let r = 72; r <= 230; r += 44) {
    ctx.beginPath();
    ctx.arc(ego.x, ego.y - 22, r, Math.PI * 1.12, Math.PI * 1.88);
    ctx.stroke();
  }
  ctx.restore();

  drawSensorBadge("Camera", 70, 110, metrics.fusedConfidence * scenarioData().visibility);
  drawSensorBadge("LiDAR", 176, 110, scenarioData().lidar * 100);
  drawSensorBadge("4D Radar", 282, 110, scenarioData().radar * 100);
}

function drawWeather() {
  if (sim.scenario !== "fog" && sim.scenario !== "pedestrian") return;

  if (sim.scenario === "fog") {
    ctx.fillStyle = "rgba(210, 225, 225, 0.1)";
    for (let i = 0; i < 6; i += 1) {
      const y = 170 + i * 58 + Math.sin(sim.time * 0.6 + i) * 8;
      ctx.fillRect(0, y, canvas.width, 22);
    }
  }

  if (sim.scenario === "fog") {
    ctx.strokeStyle = "rgba(160, 205, 220, 0.35)";
    ctx.lineWidth = 1.4;
    rainDrops.forEach((drop) => {
      drop.y += drop.speed;
      drop.x += 1.8;
      if (drop.y > canvas.height) {
        drop.y = -20;
        drop.x = Math.random() * canvas.width;
      }
      ctx.beginPath();
      ctx.moveTo(drop.x, drop.y);
      ctx.lineTo(drop.x - 9, drop.y + 18);
      ctx.stroke();
    });
  }
}

function drawSensorBadge(label, x, y, confidence) {
  const value = clamp(Math.round(confidence), 0, 99);
  ctx.fillStyle = "#11191d";
  ctx.strokeStyle = "#31434b";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.roundRect(x, y, 88, 52, 8);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#edf5f4";
  ctx.font = "13px Segoe UI";
  ctx.textAlign = "center";
  ctx.fillText(label, x + 44, y + 21);
  ctx.fillStyle = value > 70 ? "#50d890" : value > 48 ? "#f2bf5e" : "#ff625d";
  ctx.font = "700 14px Segoe UI";
  ctx.fillText(`${value}%`, x + 44, y + 41);
}

function drawObjects(metrics) {
  const data = scenarioData();
  const ego = roadPoint(0, 0);
  const lead = roadPoint(sim.leadDistance, hazardLateral());
  const state = stateInfo();

  drawEgoVehicle(ego.x, ego.y + 14, 2.15, metrics);

  if (data.leadType === "pedestrian") {
    drawPedestrian(lead.x, lead.y, lead.scale, state.color);
    drawCrossingIntent(lead, state.color);
  } else {
    drawVehicle3D(lead.x, lead.y, lead.scale, data.color, data.leadType.toUpperCase(), sim.scenario === "cutin", metrics.leadSpeed < metrics.egoSpeed - 25);
  }

  ctx.strokeStyle = state.color;
  ctx.lineWidth = 3;
  ctx.setLineDash([12, 8]);
  ctx.beginPath();
  ctx.moveTo(ego.x, ego.y - 52);
  ctx.lineTo(lead.x, lead.y + 20);
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.fillStyle = "#0c1114";
  ctx.strokeStyle = state.color;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(lead.x - 92, lead.y - 94, 184, 58, 8);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#edf5f4";
  ctx.font = "700 14px Segoe UI";
  ctx.textAlign = "center";
  ctx.fillText(`${data.leadType} detected`, lead.x, lead.y - 70);
  ctx.fillStyle = "#a4b6b4";
  ctx.font = "13px Segoe UI";
  ctx.fillText(`${round(sim.leadDistance)}m | closing ${round(metrics.relativeVelocity)}m/s`, lead.x, lead.y - 50);
}

function drawVehicle(x, y, scale, color, label) {
  const width = 62 * scale;
  const height = 34 * scale;
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.roundRect(x - width / 2, y - height / 2, width, height, 7 * scale);
  ctx.fill();
  ctx.fillStyle = "rgba(0, 0, 0, 0.36)";
  ctx.fillRect(x - width * 0.25, y - height * 0.25, width * 0.5, height * 0.22);
  ctx.fillStyle = "#0c1114";
  ctx.font = `${Math.max(10, 10 * scale)}px Segoe UI`;
  ctx.textAlign = "center";
  ctx.fillText(label, x, y + 4 * scale);
}

function drawVehicle3D(x, y, scale, color, label, signaling = false, braking = false) {
  const width = 70 * scale;
  const height = 40 * scale;
  ctx.save();
  ctx.translate(x, y);
  ctx.fillStyle = "rgba(0, 0, 0, 0.28)";
  ctx.beginPath();
  ctx.ellipse(0, height * 0.55, width * 0.58, height * 0.22, 0, 0, Math.PI * 2);
  ctx.fill();

  const body = ctx.createLinearGradient(0, -height * 0.7, 0, height * 0.55);
  body.addColorStop(0, lighten(color, 26));
  body.addColorStop(0.55, color);
  body.addColorStop(1, darken(color, 26));
  ctx.fillStyle = body;
  ctx.beginPath();
  ctx.roundRect(-width / 2, -height / 2, width, height, 9 * scale);
  ctx.fill();

  ctx.fillStyle = "rgba(10, 18, 22, 0.58)";
  ctx.beginPath();
  ctx.roundRect(-width * 0.28, -height * 0.42, width * 0.56, height * 0.24, 5 * scale);
  ctx.fill();

  ctx.fillStyle = signaling && Math.floor(sim.time * 3) % 2 === 0 ? "#ffb347" : "#ffe9b2";
  ctx.fillRect(-width * 0.38, -height * 0.48, width * 0.16, height * 0.09);
  ctx.fillRect(width * 0.22, -height * 0.48, width * 0.16, height * 0.09);
  if (braking) {
    ctx.fillStyle = "#ff625d";
    ctx.fillRect(-width * 0.4, height * 0.3, width * 0.18, height * 0.08);
    ctx.fillRect(width * 0.22, height * 0.3, width * 0.18, height * 0.08);
  }
  ctx.fillStyle = "#121719";
  ctx.fillRect(-width * 0.48, height * 0.16, width * 0.16, height * 0.24);
  ctx.fillRect(width * 0.32, height * 0.16, width * 0.16, height * 0.24);

  if (label) {
    ctx.fillStyle = "#0c1114";
    ctx.font = `${Math.max(10, 9 * scale)}px Segoe UI`;
    ctx.textAlign = "center";
    ctx.fillText(label, 0, 3 * scale);
  }
  ctx.restore();
}

function drawCrossingIntent(point, color) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.setLineDash([8, 7]);
  ctx.beginPath();
  ctx.moveTo(point.x - 80 * point.scale, point.y + 38 * point.scale);
  ctx.lineTo(point.x + 160 * point.scale, point.y + 22 * point.scale);
  ctx.stroke();
  ctx.setLineDash([]);
}

function drawEgoVehicle(x, y, scale, metrics) {
  const width = 120 * scale;
  const height = 70 * scale;
  ctx.save();
  ctx.translate(x, y);
  ctx.fillStyle = "rgba(0,0,0,0.36)";
  ctx.beginPath();
  ctx.ellipse(0, height * 0.42, width * 0.48, height * 0.2, 0, 0, Math.PI * 2);
  ctx.fill();

  const body = ctx.createLinearGradient(0, -height * 0.65, 0, height * 0.58);
  body.addColorStop(0, "#89e2f3");
  body.addColorStop(0.45, "#55c7e8");
  body.addColorStop(1, "#236b83");
  ctx.fillStyle = body;
  ctx.beginPath();
  ctx.roundRect(-width / 2, -height / 2, width, height, 18 * scale);
  ctx.fill();

  ctx.fillStyle = "rgba(6, 15, 20, 0.72)";
  ctx.beginPath();
  ctx.roundRect(-width * 0.28, -height * 0.48, width * 0.56, height * 0.22, 8 * scale);
  ctx.fill();

  ctx.fillStyle = sim.brakePressure > 10 ? "#ff625d" : "#b11d28";
  ctx.fillRect(-width * 0.42, height * 0.22, width * 0.2, height * 0.11);
  ctx.fillRect(width * 0.22, height * 0.22, width * 0.2, height * 0.11);
  ctx.fillStyle = "#0b1012";
  ctx.fillRect(-width * 0.49, height * 0.06, width * 0.16, height * 0.28);
  ctx.fillRect(width * 0.33, height * 0.06, width * 0.16, height * 0.28);

  ctx.fillStyle = "#06202a";
  ctx.font = `${Math.max(18, 13 * scale)}px Segoe UI`;
  ctx.textAlign = "center";
  ctx.fillText(`${Math.round(metrics.egoSpeed)} km/h`, 0, 5 * scale);
  ctx.restore();
}

function lighten(hex, amount) {
  return shiftColor(hex, amount);
}

function darken(hex, amount) {
  return shiftColor(hex, -amount);
}

function shiftColor(hex, amount) {
  const clean = hex.replace("#", "");
  const number = parseInt(clean.length === 3 ? clean.split("").map((c) => c + c).join("") : clean, 16);
  const r = clamp((number >> 16) + amount, 0, 255);
  const g = clamp(((number >> 8) & 255) + amount, 0, 255);
  const b = clamp((number & 255) + amount, 0, 255);
  return `rgb(${r}, ${g}, ${b})`;
}

function drawPedestrian(x, y, scale, color) {
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 5 * scale;
  ctx.beginPath();
  ctx.arc(x, y - 24 * scale, 9 * scale, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(x, y - 14 * scale);
  ctx.lineTo(x, y + 20 * scale);
  ctx.moveTo(x, y);
  ctx.lineTo(x - 18 * scale, y + 10 * scale);
  ctx.moveTo(x, y);
  ctx.lineTo(x + 18 * scale, y + 8 * scale);
  ctx.moveTo(x, y + 20 * scale);
  ctx.lineTo(x - 14 * scale, y + 42 * scale);
  ctx.moveTo(x, y + 20 * scale);
  ctx.lineTo(x + 12 * scale, y + 42 * scale);
  ctx.stroke();
}

function drawFusionInset(metrics) {
  const x = 846;
  const y = 26;
  ctx.fillStyle = "rgba(17, 25, 29, 0.94)";
  ctx.strokeStyle = "#31434b";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.roundRect(x, y, 320, 170, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#edf5f4";
  ctx.font = "700 15px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText("SVEFusion voxel space", x + 16, y + 27);

  for (let row = 0; row < 4; row += 1) {
    for (let col = 0; col < 8; col += 1) {
      const hot = Math.abs(col - 4) + Math.abs(row - 2) < 3;
      const alpha = hot ? 0.25 + metrics.fusedConfidence / 180 : 0.12;
      ctx.fillStyle = hot ? `rgba(85, 199, 232, ${alpha})` : "rgba(164, 182, 180, 0.12)";
      ctx.fillRect(x + 18 + col * 34, y + 48 + row * 24, 26, 16);
    }
  }

  ctx.fillStyle = "#a4b6b4";
  ctx.font = "13px Segoe UI";
  ctx.fillText("LiDAR geometry + radar Doppler", x + 16, y + 156);
}

function drawHud(metrics) {
  const x = 26;
  const y = 198;
  ctx.fillStyle = "rgba(12, 17, 20, 0.64)";
  ctx.strokeStyle = "rgba(85, 199, 232, 0.42)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.roundRect(x, y, 238, 112, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#55c7e8";
  ctx.font = "800 13px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText("LIVE CAMERA + SENSOR HUD", x + 12, y + 24);
  ctx.fillStyle = "#edf5f4";
  ctx.font = "26px Segoe UI";
  ctx.fillText(`${Math.round(metrics.egoSpeed)} km/h`, x + 12, y + 60);
  ctx.fillStyle = "#a4b6b4";
  ctx.font = "13px Segoe UI";
  ctx.fillText(`Frame ${String(sim.frame).padStart(6, "0")}`, x + 12, y + 86);
  ctx.fillText(`Pipeline ${metrics.latency}ms | ${metrics.packetRate} pkt/s`, x + 12, y + 104);

  const scan = (sim.time * 90) % canvas.width;
  ctx.strokeStyle = "rgba(85, 199, 232, 0.45)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(scan, 148);
  ctx.lineTo(scan - 120, 620);
  ctx.stroke();
}

function drawMiniMap(metrics) {
  const x = 956;
  const y = 426;
  const w = 210;
  const h = 158;
  ctx.fillStyle = "rgba(12, 17, 20, 0.72)";
  ctx.strokeStyle = "rgba(237, 245, 244, 0.18)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, 8);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#55c7e8";
  ctx.font = "800 12px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText("BIRD'S-EYE TRACK", x + 12, y + 22);

  ctx.strokeStyle = "rgba(237,245,244,0.36)";
  ctx.lineWidth = 2;
  for (let lane = 0; lane < 3; lane += 1) {
    const lx = x + 48 + lane * 42;
    ctx.beginPath();
    ctx.moveTo(lx, y + 36);
    ctx.lineTo(lx, y + h - 18);
    ctx.stroke();
  }

  const egoY = y + h - 30;
  ctx.fillStyle = "#55c7e8";
  ctx.fillRect(x + 96, egoY, 18, 24);

  const hazardY = clamp(egoY - sim.leadDistance * 1.1, y + 38, egoY - 8);
  const hazardX = x + 105 + hazardLateral() * 18;
  ctx.fillStyle = stateInfo().color;
  ctx.fillRect(hazardX - 8, hazardY, 16, 18);

  ctx.fillStyle = "#a4b6b4";
  ctx.font = "11px Segoe UI";
  ctx.fillText(`${round(metrics.dynamicTtc)}s TTC`, x + 12, y + h - 16);
}

function drawExplainOverlay(metrics) {
  const steps = [
    ["1 Sensors", "Camera + LiDAR + Radar", 314, 286],
    ["2 Fusion", `${Math.round(metrics.fusedConfidence)}% SVE match`, 836, 218],
    ["3 Object", `${metrics.object} tracked`, 714, 368],
    ["4 Risk", `${sim.riskState} (${round(metrics.dynamicTtc)}s)`, 348, 440],
    ["5 Alert", stateInfo().action, 750, 92]
  ];

  steps.forEach((step, index) => {
    const active = index === sim.activeStage;
    ctx.fillStyle = active ? "rgba(85,199,232,0.92)" : "rgba(12,17,20,0.76)";
    ctx.strokeStyle = active ? "#ffffff" : "rgba(237,245,244,0.22)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(step[2] - 86, step[3] - 28, 172, 56, 8);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = active ? "#071114" : "#edf5f4";
    ctx.font = "800 13px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(step[0], step[2], step[3] - 5);
    ctx.font = "12px Segoe UI";
    ctx.fillText(step[1], step[2], step[3] + 15);
  });
}

function drawBrakeFlash() {
  if (sim.brakePressure < 8) return;
  const alpha = clamp(sim.brakePressure / 180, 0, 0.48);
  ctx.fillStyle = `rgba(255, 98, 93, ${alpha})`;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#fff4f2";
  ctx.font = "900 44px Segoe UI";
  ctx.textAlign = "center";
  const label = sim.riskState === "AEB" ? "AUTOMATIC EMERGENCY BRAKING" : "BRAKE PRE-CHARGE";
  ctx.fillText(label, canvas.width / 2, 118);
}

function drawStateMachine(metrics) {
  const x = 26;
  const y = 500;
  const labels = ["SAFE", "WARNING", "PREPARE", "AEB"];
  labels.forEach((label, index) => {
    const state = states.find((item) => item.name === label);
    const active = sim.riskState === label;
    ctx.fillStyle = active ? state.color : "#11191d";
    ctx.strokeStyle = active ? state.color : "#31434b";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(x + index * 136, y, 120, 54, 8);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = active ? "#071114" : "#edf5f4";
    ctx.font = "800 14px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(label, x + index * 136 + 60, y + 32);
  });

  ctx.fillStyle = "#a4b6b4";
  ctx.font = "13px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText(`TTC = distance / relative velocity | dynamic TTC = TTC x ${round(metrics.adhesion, 2)} x ${round(metrics.brake, 2)}`, x, y + 82);
}

function updateUi(metrics) {
  const state = stateInfo();
  const alert = buildAlert(metrics);

  ui.clock.textContent = `${Math.floor(sim.time / 60).toString().padStart(2, "0")}:${Math.floor(sim.time % 60).toString().padStart(2, "0")}`;
  ui.runState.textContent = sim.running ? "Running" : "Paused";
  ui.playPauseBtn.textContent = sim.running ? "Pause" : "Play";
  ui.riskState.textContent = sim.riskState;
  ui.riskCard.style.borderLeftColor = state.color;
  ui.stateReason.textContent = alert.risk_analysis;
  ui.ttcValue.textContent = round(metrics.ttc);
  ui.dynamicTtc.textContent = round(metrics.dynamicTtc);
  ui.distanceValue.textContent = round(sim.leadDistance);
  ui.fusionConfidence.textContent = Math.round(metrics.fusedConfidence);
  ui.latencyValue.textContent = metrics.latency;
  ui.packetRate.textContent = metrics.packetRate;
  ui.frameValue.textContent = String(sim.frame).padStart(6, "0");
  ui.scenarioValue.textContent = scenarioData().label;
  ui.leadVelocity.textContent = Math.round(metrics.leadSpeed);
  ui.brakePressure.textContent = Math.round(sim.brakePressure);
  ui.egoSpeedOut.textContent = `${ui.egoSpeed.value} km/h`;
  ui.adhesionOut.textContent = round(metrics.adhesion, 2);
  ui.brakeOut.textContent = round(metrics.brake, 2);
  ui.alertJson.textContent = JSON.stringify(alert, null, 2);
  updateSensorFeed();

  updatePipeline();
  updateAgents(metrics, alert);
  updateComponentStack(metrics);
}

function buildAlert(metrics) {
  const state = stateInfo();
  const actionText = {
    SAFE: "Maintain speed and continue monitoring.",
    WARNING: "Look ahead and prepare for a possible slowdown.",
    PREPARE: "Cover the brake. Prepare to stop.",
    AEB: "Emergency braking active. Hold steering steady."
  };

  return {
    alert: `${sim.riskState}: ${metrics.object} ahead at ${round(sim.leadDistance)} meters.`,
    risk_level: sim.riskState,
    environmental_summary: metrics.weather,
    risk_analysis: `Dynamic TTC is ${round(metrics.dynamicTtc)} seconds with ${Math.round(metrics.fusedConfidence)}% fusion confidence.`,
    recommended_action: actionText[sim.riskState],
    system_action: state.action
  };
}

function updatePipeline() {
  ui.pipeline.innerHTML = pipelineSteps.map((step, index) => `
    <div class="layer-step ${index <= 4 ? "active" : ""} ${index === sim.activeStage ? "pulse-step" : ""}">
      <span>${step[0]}</span>
      <strong>${step[1]}</strong>
      <p>${step[2]}</p>
    </div>
  `).join("");
}

function updateComponentStack(metrics) {
  const hotByLayer = [
    ["Camera", "LiDAR", "4D Radar"],
    ["Voxelization", "VFE", "RFE", "Salient weights"],
    ["3D box", "Class label", "Tracking", "Prediction"],
    sim.riskState === "SAFE" ? ["TTC", "State machine"] : ["Relative speed", "TTC", "Road factor", "Hysteresis", "State machine"],
    sim.riskState === "SAFE" ? ["Vision agent", "Distance agent", "Weather agent"] : ["Vision agent", "Distance agent", "Weather agent", "LLM agent", "TTS/V2X"]
  ];

  const liveText = [
    `${Math.round(metrics.packetRate)} pkt/s`,
    `${Math.round(metrics.fusedConfidence)}% fusion`,
    `${metrics.object} tracked`,
    `${round(metrics.dynamicTtc)}s TTC`,
    sim.riskState === "SAFE" ? "monitoring" : "alerting"
  ];

  ui.componentStack.innerHTML = componentLayers.map((layer, index) => `
    <section class="component-layer ${index === sim.activeStage ? "active" : ""}">
      <header>
        <strong>${layer[0]}: ${layer[1]}</strong>
        <small>${liveText[index]}</small>
      </header>
      <div class="component-pills">
        ${layer[2].map((component) => `
          <span class="${hotByLayer[index].includes(component) ? "hot" : ""}">${component}</span>
        `).join("")}
      </div>
    </section>
  `).join("");
}

function updateAgents(metrics, alert) {
  const details = [
    `${metrics.object} at ${round(sim.leadDistance)}m`,
    `${round(metrics.dynamicTtc)}s dynamic TTC`,
    metrics.weather,
    alert.recommended_action,
    sim.riskState === "SAFE" ? "Voice idle" : "Voice alert queued"
  ];

  ui.agentGrid.innerHTML = agentNames.map((name, index) => `
    <div class="agent-card ready ${name === "TTS" && sim.riskState !== "SAFE" ? "speaking" : ""}">
      <span>${name} Agent</span>
      <strong>${details[index]}</strong>
      <p>${agentDescription(name)}</p>
    </div>
  `).join("");
}

function pushPacket(metrics) {
  const packets = [
    ["CAM", `${scenarioData().visibility > 0.65 ? "object-lock" : "low-vis"} frame_${sim.frame}`],
    ["LiDAR", `${Math.round(94000 * scenarioData().lidar)} pts voxelized`],
    ["RADAR", `${round(metrics.relativeVelocity)}m/s Doppler return`],
    ["FUSION", `${Math.round(metrics.fusedConfidence)}% salient voxel match`],
    ["RISK", `${sim.riskState} dynamic_ttc=${round(metrics.dynamicTtc)}s`]
  ];
  const packet = packets[Math.floor(sim.time * 7) % packets.length];
  sim.packets.unshift({
    type: packet[0],
    text: packet[1],
    latency: `${metrics.latency}ms`
  });
  sim.packets = sim.packets.slice(0, 6);
}

function updateSensorFeed() {
  if (!sim.packets.length) return;
  ui.sensorFeed.innerHTML = sim.packets.map((packet) => `
    <div class="packet">
      <strong>${packet.type}</strong>
      <span>${packet.text}</span>
      <em>${packet.latency}</em>
    </div>
  `).join("");
}

function pushEvent(metrics, customTitle = null) {
  const eventText = customTitle
    ? [customTitle, "Live simulator changed the active driving condition."]
    : {
    SAFE: ["Fusion cycle complete", "All tracked objects remain outside warning TTC range."],
    WARNING: ["Driver warning issued", "Visual alert published because TTC entered the warning band."],
    PREPARE: ["Brake pre-charge", "Distance and Weather agents recommend immediate brake readiness."],
    AEB: ["Automatic braking", "Risk state crossed the emergency threshold."]
  }[sim.riskState];

  const item = document.createElement("li");
  item.innerHTML = `<strong>${eventText[0]}</strong>${eventText[1]} TTC ${round(metrics.dynamicTtc)}s, confidence ${Math.round(metrics.fusedConfidence)}%.`;
  ui.eventLog.prepend(item);
  while (ui.eventLog.children.length > 9) {
    ui.eventLog.removeChild(ui.eventLog.lastChild);
  }
}

function agentDescription(name) {
  return {
    Vision: "Summarizes object class and scene context.",
    Distance: "Computes range, closing speed, and TTC.",
    Weather: "Adjusts risk using visibility and adhesion.",
    LLM: "Turns evidence into an explainable instruction.",
    TTS: "Speaks urgent alerts without requiring reading."
  }[name];
}

function setScenario(name, automatic = false) {
  sim.scenario = name;
  sim.leadDistance = scenarios[name].leadDistance;
  sim.riskState = "SAFE";
  sim.brakePressure = 0;
  document.querySelectorAll(".scenario-tabs button").forEach((button) => {
    button.classList.toggle("active", button.dataset.scenario === name);
  });

  if (name === "fog") {
    ui.adhesion.value = 70;
  } else if (name === "pedestrian") {
    ui.adhesion.value = 82;
  } else {
    ui.adhesion.value = 92;
  }
  pushEvent({
    dynamicTtc: calculateMetrics().dynamicTtc,
    fusedConfidence: calculateMetrics().fusedConfidence
  }, automatic ? `Auto scenario: ${scenarios[name].label}` : `Manual scenario: ${scenarios[name].label}`);
}

function resetSimulation() {
  sim.time = 0;
  sim.riskState = "SAFE";
  sim.leadDistance = scenarioData().leadDistance;
  sim.running = true;
  sim.nextScenarioAt = 10;
  sim.brakePressure = 0;
  sim.packets = [];
  ui.eventLog.innerHTML = "";
}

function frame(now) {
  const dt = clamp((now - sim.lastFrame) / 1000, 0, 0.05);
  sim.lastFrame = now;
  updateSimulation(dt);
  const metrics = calculateMetrics();
  drawHighway(metrics);
  updateUi(metrics);
  requestAnimationFrame(frame);
}

if (!CanvasRenderingContext2D.prototype.roundRect) {
  CanvasRenderingContext2D.prototype.roundRect = function roundRect(x, y, width, height, radius) {
    this.beginPath();
    this.moveTo(x + radius, y);
    this.lineTo(x + width - radius, y);
    this.quadraticCurveTo(x + width, y, x + width, y + radius);
    this.lineTo(x + width, y + height - radius);
    this.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
    this.lineTo(x + radius, y + height);
    this.quadraticCurveTo(x, y + height, x, y + height - radius);
    this.lineTo(x, y + radius);
    this.quadraticCurveTo(x, y, x + radius, y);
    this.closePath();
  };
}

document.querySelectorAll(".scenario-tabs button").forEach((button) => {
  button.addEventListener("click", () => {
    sim.autoLive = false;
    ui.autoLiveBtn.classList.remove("live-on");
    ui.autoLiveBtn.textContent = "Manual";
    ui.autoLiveBtn.setAttribute("aria-pressed", "false");
    setScenario(button.dataset.scenario);
  });
});

document.querySelectorAll(".view-tabs button").forEach((button) => {
  button.addEventListener("click", () => {
    sim.viewMode = button.dataset.view;
    document.querySelectorAll(".view-tabs button").forEach((item) => {
      item.classList.toggle("active", item.dataset.view === sim.viewMode);
    });
  });
});

document.querySelectorAll(".layer-tabs button").forEach((button) => {
  button.addEventListener("click", () => {
    sim.selectedLayer = Number(button.dataset.layer);
  });
});

ui.nextLayerBtn.addEventListener("click", () => {
  sim.selectedLayer = (sim.selectedLayer + 1) % layerDetails.length;
});

ui.autoLiveBtn.addEventListener("click", () => {
  sim.autoLive = !sim.autoLive;
  ui.autoLiveBtn.classList.toggle("live-on", sim.autoLive);
  ui.autoLiveBtn.setAttribute("aria-pressed", String(sim.autoLive));
  ui.autoLiveBtn.textContent = sim.autoLive ? "Auto live" : "Manual";
  sim.nextScenarioAt = sim.time + 3;
});

ui.playPauseBtn.addEventListener("click", () => {
  sim.running = !sim.running;
});

document.getElementById("resetBtn").addEventListener("click", resetSimulation);

[ui.egoSpeed, ui.adhesion, ui.brakeFactor].forEach((input) => {
  input.addEventListener("input", () => updateUi(calculateMetrics()));
});

setScenario("clear");
ui.autoLiveBtn.setAttribute("aria-pressed", String(sim.autoLive));
requestAnimationFrame(frame);
