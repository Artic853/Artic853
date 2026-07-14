#include "HighwayLayerPanel.hh"

#include <QBuffer>
#include <QByteArray>
#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QImage>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonValue>
#include <QMetaObject>
#include <QTimer>
#include <QUrl>

#include <gz/plugin/Register.hh>

namespace
{
QString JsonText(const QJsonValue &_value)
{
  if (_value.isString())
    return _value.toString();
  if (_value.isDouble())
    return QString::number(_value.toDouble(), 'f', 2);
  return "--";
}

double JsonNumber(const QJsonValue &_value, double _fallback)
{
  return _value.isDouble() ? _value.toDouble() : _fallback;
}

QString RiskStateColor(const QString &_state)
{
  if (_state == "SAFE") return "#159447";
  if (_state == "WARNING") return "#D99A00";
  if (_state == "PREPARE") return "#E86A17";
  if (_state == "AEB") return "#D62828";
  if (_state == "ERROR") return "#B3261E";
  return "#607D8B";
}
}

HighwayLayerPanel::HighwayLayerPanel() : gz::gui::Plugin()
{
  this->title = "Agentic AI Safety Framework";
  this->videoProcess.setProcessChannelMode(QProcess::SeparateChannels);
  connect(&this->videoProcess, &QProcess::readyReadStandardOutput,
      this, &HighwayLayerPanel::ReadVideoOutput);
  connect(&this->videoProcess, &QProcess::readyReadStandardError,
      this, &HighwayLayerPanel::ReadVideoError);
  connect(&this->videoProcess,
      qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this,
      [this](int _exitCode, QProcess::ExitStatus _status)
      {
        this->videoRunning = false;
        this->videoPaused = false;
        if (this->videoMode.load())
        {
          if (_status == QProcess::NormalExit && _exitCode == 0)
            this->scenarioPhase = "Video analysis complete";
          else if (this->stateText != "ERROR")
            this->SetVideoFailure(this->videoErrorBuffer.isEmpty()
                ? "Video analyzer stopped unexpectedly."
                : QString::fromUtf8(this->videoErrorBuffer).trimmed());
        }
        emit this->ModeChanged();
        emit this->DataChanged();
      });
}

HighwayLayerPanel::~HighwayLayerPanel()
{
  if (this->videoProcess.state() != QProcess::NotRunning)
  {
    this->videoProcess.write("STOP\n");
    this->videoProcess.waitForBytesWritten(100);
    this->videoProcess.terminate();
    if (!this->videoProcess.waitForFinished(1000))
      this->videoProcess.kill();
  }
}

void HighwayLayerPanel::LoadConfig(const tinyxml2::XMLElement *)
{
  this->node.Subscribe("/highway/agent_alert", &HighwayLayerPanel::OnAlert, this);
  this->node.Subscribe("/highway/camera", &HighwayLayerPanel::OnCamera, this);
  this->scenarioPublisher =
      this->node.Advertise<gz::msgs::StringMsg>("/highway/scenario");
}

void HighwayLayerPanel::SetScenario(const QString &_scenario)
{
  this->StopVideoAnalysis();
  gz::msgs::StringMsg message;
  message.set_data(_scenario.toStdString());
  this->scenarioPublisher.Publish(message);
}

void HighwayLayerPanel::StartVideoAnalysis(const QString &_fileUrl)
{
  QUrl url(_fileUrl);
  const QString filePath = url.isLocalFile() ? url.toLocalFile() : _fileUrl;
  const QFileInfo videoInfo(filePath);
  const QString analyzerPath = qEnvironmentVariable("HIGHWAY_VIDEO_ANALYZER");
  const QString modelPath = qEnvironmentVariable("HIGHWAY_VIDEO_MODEL");
  const QString pythonPath = qEnvironmentVariable(
      "HIGHWAY_VIDEO_PYTHON", "python3");

  if (!videoInfo.isFile())
  {
    this->SetVideoFailure("The selected video file could not be opened.");
    return;
  }
  if (!QFileInfo::exists(analyzerPath) || !QFileInfo::exists(modelPath))
  {
    this->SetVideoFailure(
        "Video AI is not installed. Run scripts/install_video_ai.sh.");
    return;
  }

  if (this->videoProcess.state() != QProcess::NotRunning)
  {
    this->videoProcess.kill();
    this->videoProcess.waitForFinished(300);
  }

  this->videoFrameDirectory = QDir(QDir::tempPath()).filePath(
      QString("intelligent-highway-video-%1")
          .arg(QCoreApplication::applicationPid()));
  QDir frameDirectory(this->videoFrameDirectory);
  if (frameDirectory.exists())
    frameDirectory.removeRecursively();
  QDir().mkpath(this->videoFrameDirectory);

  this->videoMode.store(true);
  this->videoRunning = true;
  this->videoPaused = false;
  this->videoFileName = videoInfo.fileName();
  this->videoOutputBuffer.clear();
  this->videoErrorBuffer.clear();
  this->scenarioText = "REAL VIDEO";
  this->scenarioProgress = 0.0;
  this->scenarioPhase = "Loading " + this->videoFileName;
  this->stateText = "LOADING";
  this->stateColor = "#3267C8";
  this->sensorText = "Opening uploaded camera video.";
  this->fusionText = "Loading YOLO11n ONNX detector and temporal tracker.";
  this->perceptionText = "Waiting for the first video frame.";
  this->riskText = "Waiting for visual range and TTC estimates.";
  this->decisionText = "No video decision yet.";
  this->passengerTitle = "VIDEO ANALYSIS STARTING";
  this->passengerMessage = "The five-layer framework is loading the selected video.";
  this->passengerChannel = "Framework panel";
  this->cameraFrameSource.clear();
  emit this->ModeChanged();
  emit this->DataChanged();
  emit this->CameraFrameChanged();

  this->videoProcess.start(pythonPath,
      {analyzerPath, "--input", videoInfo.absoluteFilePath(),
       "--model", modelPath, "--frame-dir", this->videoFrameDirectory,
       "--analysis-fps", "4"});
  if (!this->videoProcess.waitForStarted(4000))
  {
    this->videoRunning = false;
    this->SetVideoFailure(
        "Could not start the video analyzer: " + this->videoProcess.errorString());
  }
}

void HighwayLayerPanel::StopVideoAnalysis()
{
  const bool wasVideoMode = this->videoMode.exchange(false);
  if (this->videoProcess.state() != QProcess::NotRunning)
  {
    this->videoProcess.write("STOP\n");
    QTimer::singleShot(900, this, [this]()
    {
      if (this->videoProcess.state() != QProcess::NotRunning)
        this->videoProcess.terminate();
    });
    QTimer::singleShot(1500, this, [this]()
    {
      if (this->videoProcess.state() != QProcess::NotRunning)
        this->videoProcess.kill();
    });
  }
  this->videoRunning = false;
  this->videoPaused = false;
  this->videoFileName.clear();
  this->cameraFrameSource.clear();
  if (wasVideoMode)
  {
    emit this->ModeChanged();
    emit this->CameraFrameChanged();
    emit this->DataChanged();
  }
}

void HighwayLayerPanel::ToggleVideoPause()
{
  if (!this->videoMode.load() || !this->videoRunning ||
      this->videoProcess.state() == QProcess::NotRunning)
    return;

  const QByteArray command = this->videoPaused ? "RESUME\n" : "PAUSE\n";
  if (this->videoProcess.write(command) < 0)
    return;

  this->videoPaused = !this->videoPaused;
  if (this->videoPaused)
  {
    this->scenarioPhase = "Paused | " + this->videoFileName;
    this->stateText = "PAUSED";
    this->stateColor = "#607D8B";
  }
  else
  {
    this->scenarioPhase = "Resuming | " + this->videoFileName;
    this->stateText = "ANALYZING";
    this->stateColor = "#3267C8";
  }
  emit this->ModeChanged();
  emit this->DataChanged();
}

void HighwayLayerPanel::OnAlert(const gz::msgs::StringMsg &_message)
{
  if (this->videoMode.load())
    return;
  this->ProcessAlert(QByteArray::fromStdString(_message.data()), false);
}

void HighwayLayerPanel::ProcessAlert(
    const QByteArray &_payload, bool _videoFrame)
{
  QJsonParseError error;
  const auto document = QJsonDocument::fromJson(_payload, &error);
  if (error.error != QJsonParseError::NoError || !document.isObject())
    return;

  const auto root = document.object();
  const auto sensor = root.value("sensor_layer").toObject();
  const auto camera = sensor.value("camera").toObject();
  const auto lidar = sensor.value("lidar").toObject();
  const auto radar = sensor.value("radar_proxy").toObject();
  const auto fusion = root.value("fusion_layer").toObject();
  const auto perception = root.value("perception_layer").toObject();
  const auto risk = root.value("risk_layer").toObject();
  const auto decision = root.value("agentic_output").toObject();
  const auto passenger = root.value("passenger_output").toObject();

  const QString state = risk.value("state").toString("CONNECTING");
  const QString nextFrame = QString("FRAME %1  |  t = %2 s")
      .arg(root.value("frame_id").toInt())
      .arg(JsonText(root.value("simulation_time_s")));
  const QString nextScenario = root.value("scenario").toString().toUpper();
  const QString nextSensor = QString(
      "Camera %1 @ %2 Hz  |  LiDAR %3 @ %4 Hz  |  Radar proxy %5 @ %6 Hz")
      .arg(camera.value("status").toString())
      .arg(camera.value("rate_hz").toInt())
      .arg(lidar.value("status").toString())
      .arg(lidar.value("rate_hz").toInt())
      .arg(radar.value("status").toString())
      .arg(radar.value("rate_hz").toInt());
  const QString nextFusion = QString("%1 | confidence %2% | output: %3")
      .arg(fusion.value("method").toString())
      .arg(qRound(fusion.value("confidence").toDouble() * 100.0))
      .arg(fusion.value("output").toString());
  const QString nextPerception = QString("Track: %1 | range: %2 m | %3 | detection %4%")
      .arg(perception.value("tracked_object").toString().replace('_', ' '))
      .arg(JsonText(perception.value("tracked_distance_m")))
      .arg(perception.value("tracked_lane_relation").toString())
      .arg(qRound(perception.value("detection_confidence").toDouble() * 100.0));
  const QString nextRisk = QString(
      "TTC %1 s -> dynamic TTC %2 s | adhesion %3 x braking %4 | state %5")
      .arg(JsonText(risk.value("ttc_s")))
      .arg(JsonText(risk.value("dynamic_ttc_s")))
      .arg(JsonText(risk.value("road_adhesion")))
      .arg(JsonText(risk.value("braking_factor")))
      .arg(state);
  const QString nextDecision = QString(
      "WHY: %1\nCOMMAND: %2 | brake %3%\nACTION: %4\nStopping distance: %5 m")
      .arg(decision.value("reason").toString())
      .arg(decision.value("vehicle_command").toString())
      .arg(qRound(decision.value("brake_command_pct").toDouble()))
      .arg(decision.value("action").toString())
      .arg(JsonText(decision.value("stopping_distance_m")));
  const QString nextPassengerTitle = passenger.value("title").toString();
  const QString nextPassengerMessage = passenger.value("message").toString();
  const QString nextPassengerChannel = passenger.value("channel").toString();
  const QString nextColor = RiskStateColor(state);
  const int nextFrameId = root.value("frame_id").toInt();
  const double nextScenarioProgress =
      JsonNumber(root.value("scenario_progress"), 0.0);
  const QString nextScenarioPhase = root.value("scenario_phase").toString();
  const double nextFusionConfidence =
      JsonNumber(fusion.value("confidence"), 0.0);
  const double nextHazardDistance =
      JsonNumber(perception.value("distance_m"), 180.0);
  const QString nextHazardText = perception.value("hazard").toString();
  const QString nextLaneText = perception.value("lane_relation").toString();
  const double nextDynamicTtc =
      JsonNumber(risk.value("dynamic_ttc_s"), 99.0);
  const double nextEgoSpeed =
      JsonNumber(decision.value("ego_speed_kmh"), 0.0);
  const QString nextSensorQuality = camera.value("status").toString();
  const QString nextTrackedObject =
      perception.value("tracked_object").toString("none");
  const double nextTrackedDistance =
      JsonNumber(perception.value("tracked_distance_m"), 180.0);
  const QString nextTrackedLane =
      perception.value("tracked_lane_relation").toString("clear");
  const double nextDetectionConfidence =
      JsonNumber(perception.value("detection_confidence"), 0.0);
  const double nextClosingSpeed =
      JsonNumber(decision.value("relative_speed_kmh"), 0.0);
  const double nextBrakeCommand =
      JsonNumber(decision.value("brake_command_pct"), 0.0);
  const double nextStoppingDistance =
      JsonNumber(decision.value("stopping_distance_m"), 0.0);
  const double nextAcceleration =
      JsonNumber(decision.value("longitudinal_acceleration_mps2"), 0.0);
  const QString nextVehicleCommand =
      decision.value("vehicle_command").toString("CONNECTING");
  const QString nextModelMode =
      fusion.value("current_mode").toString("Gazebo validation mode");
  QString nextCameraFrame;
  if (_videoFrame)
  {
    const QString frameFile = root.value("frame_file").toString();
    if (!frameFile.isEmpty() && QFileInfo::exists(frameFile))
      nextCameraFrame = QUrl::fromLocalFile(frameFile).toString() +
          QString("?frame=%1").arg(nextFrameId);
    else
    {
      const QString encodedFrame = root.value("frame_jpeg_base64").toString();
      if (!encodedFrame.isEmpty())
        nextCameraFrame = "data:image/jpeg;base64," + encodedFrame;
    }
  }

  QMetaObject::invokeMethod(this,
      [this, nextFrame, nextScenario, state, nextColor, nextSensor, nextFusion,
       nextPerception, nextRisk, nextDecision, nextPassengerTitle,
       nextPassengerMessage, nextPassengerChannel, nextFrameId,
       nextScenarioProgress, nextScenarioPhase, nextFusionConfidence,
       nextHazardDistance, nextHazardText, nextLaneText, nextDynamicTtc,
        nextEgoSpeed, nextSensorQuality, nextTrackedObject,
        nextTrackedDistance, nextTrackedLane, nextDetectionConfidence,
        nextClosingSpeed, nextBrakeCommand, nextStoppingDistance,
        nextAcceleration, nextVehicleCommand, nextModelMode,
        nextCameraFrame, _videoFrame]()
      {
        this->frameText = nextFrame;
        this->scenarioText = nextScenario;
        this->stateText = state;
        this->stateColor = nextColor;
        this->sensorText = nextSensor;
        this->fusionText = nextFusion;
        this->perceptionText = nextPerception;
        this->riskText = nextRisk;
        this->decisionText = nextDecision;
        this->passengerTitle = nextPassengerTitle;
        this->passengerMessage = nextPassengerMessage;
        this->passengerChannel = nextPassengerChannel;
        this->frameId = nextFrameId;
        this->scenarioProgress = nextScenarioProgress;
        this->scenarioPhase = nextScenarioPhase;
        this->fusionConfidence = nextFusionConfidence;
        this->hazardDistance = nextHazardDistance;
        this->hazardText = nextHazardText;
        this->laneText = nextLaneText;
        this->dynamicTtc = nextDynamicTtc;
        this->egoSpeed = nextEgoSpeed;
        this->sensorQuality = nextSensorQuality;
        this->trackedObject = nextTrackedObject;
        this->trackedDistance = nextTrackedDistance;
        this->trackedLane = nextTrackedLane;
        this->detectionConfidence = nextDetectionConfidence;
        this->closingSpeed = nextClosingSpeed;
        this->brakeCommand = nextBrakeCommand;
        this->stoppingDistance = nextStoppingDistance;
        this->acceleration = nextAcceleration;
        this->vehicleCommand = nextVehicleCommand;
        this->modelMode = nextModelMode;
        if (_videoFrame && !nextCameraFrame.isEmpty())
        {
          this->cameraFrameSource = nextCameraFrame;
          emit this->CameraFrameChanged();
        }
        emit this->DataChanged();
      }, Qt::QueuedConnection);
}

void HighwayLayerPanel::ReadVideoOutput()
{
  this->videoOutputBuffer.append(this->videoProcess.readAllStandardOutput());
  while (true)
  {
    const qsizetype newline = this->videoOutputBuffer.indexOf('\n');
    if (newline < 0)
      break;
    const QByteArray line = this->videoOutputBuffer.left(newline).trimmed();
    this->videoOutputBuffer.remove(0, newline + 1);
    if (!line.isEmpty())
      this->ProcessAlert(line, true);
  }
}

void HighwayLayerPanel::ReadVideoError()
{
  this->videoErrorBuffer.append(this->videoProcess.readAllStandardError());
  if (this->videoErrorBuffer.size() > 4096)
    this->videoErrorBuffer = this->videoErrorBuffer.right(4096);
}

void HighwayLayerPanel::SetVideoFailure(const QString &_message)
{
  this->videoMode.store(true);
  this->videoRunning = false;
  this->videoPaused = false;
  this->scenarioText = "REAL VIDEO";
  this->scenarioPhase = _message;
  this->stateText = "ERROR";
  this->stateColor = RiskStateColor("ERROR");
  this->sensorText = "Uploaded video could not be processed.";
  this->fusionText = "The video AI pipeline is unavailable.";
  this->perceptionText = "No video detection output.";
  this->riskText = "No video risk estimate.";
  this->decisionText = "No vehicle command was generated.";
  this->passengerTitle = "VIDEO ANALYSIS ERROR";
  this->passengerMessage = _message;
  this->passengerChannel = "Framework panel";
  emit this->ModeChanged();
  emit this->DataChanged();
}

void HighwayLayerPanel::OnCamera(const gz::msgs::Image &_message)
{
  if (this->videoMode.load())
    return;
  // Keep the panel responsive while still showing a genuinely live camera feed.
  if ((++this->cameraFrameCounter % 4) != 0)
    return;

  const int width = static_cast<int>(_message.width());
  const int height = static_cast<int>(_message.height());
  const int rowBytes = _message.step() > 0
      ? static_cast<int>(_message.step()) : width * 3;
  const auto &pixels = _message.data();
  if (width <= 0 || height <= 0 || rowBytes < width * 3 ||
      pixels.size() < static_cast<std::size_t>(rowBytes * height))
    return;

  const QImage view(
      reinterpret_cast<const uchar *>(pixels.data()), width, height, rowBytes,
      QImage::Format_RGB888);
  const QImage preview = view.copy().scaled(
      480, 270, Qt::KeepAspectRatio, Qt::SmoothTransformation);

  QByteArray encoded;
  QBuffer buffer(&encoded);
  buffer.open(QIODevice::WriteOnly);
  if (!preview.save(&buffer, "JPG", 72))
    return;

  const QString nextSource =
      "data:image/jpeg;base64," + QString::fromLatin1(encoded.toBase64());
  QMetaObject::invokeMethod(this,
      [this, nextSource]()
      {
        this->cameraFrameSource = nextSource;
        emit this->CameraFrameChanged();
      }, Qt::QueuedConnection);
}

QString HighwayLayerPanel::FrameText() const { return this->frameText; }
QString HighwayLayerPanel::ScenarioText() const { return this->scenarioText; }
QString HighwayLayerPanel::StateText() const { return this->stateText; }
QString HighwayLayerPanel::StateColor() const { return this->stateColor; }
QString HighwayLayerPanel::SensorText() const { return this->sensorText; }
QString HighwayLayerPanel::FusionText() const { return this->fusionText; }
QString HighwayLayerPanel::PerceptionText() const { return this->perceptionText; }
QString HighwayLayerPanel::RiskText() const { return this->riskText; }
QString HighwayLayerPanel::DecisionText() const { return this->decisionText; }
QString HighwayLayerPanel::PassengerTitle() const { return this->passengerTitle; }
QString HighwayLayerPanel::PassengerMessage() const { return this->passengerMessage; }
QString HighwayLayerPanel::PassengerChannel() const { return this->passengerChannel; }
int HighwayLayerPanel::FrameId() const { return this->frameId; }
double HighwayLayerPanel::ScenarioProgress() const { return this->scenarioProgress; }
QString HighwayLayerPanel::ScenarioPhase() const { return this->scenarioPhase; }
double HighwayLayerPanel::FusionConfidence() const { return this->fusionConfidence; }
double HighwayLayerPanel::HazardDistance() const { return this->hazardDistance; }
QString HighwayLayerPanel::HazardText() const { return this->hazardText; }
QString HighwayLayerPanel::LaneText() const { return this->laneText; }
double HighwayLayerPanel::DynamicTtc() const { return this->dynamicTtc; }
double HighwayLayerPanel::EgoSpeed() const { return this->egoSpeed; }
QString HighwayLayerPanel::SensorQuality() const { return this->sensorQuality; }
QString HighwayLayerPanel::TrackedObject() const { return this->trackedObject; }
double HighwayLayerPanel::TrackedDistance() const { return this->trackedDistance; }
QString HighwayLayerPanel::TrackedLane() const { return this->trackedLane; }
double HighwayLayerPanel::DetectionConfidence() const { return this->detectionConfidence; }
double HighwayLayerPanel::ClosingSpeed() const { return this->closingSpeed; }
double HighwayLayerPanel::BrakeCommand() const { return this->brakeCommand; }
double HighwayLayerPanel::StoppingDistance() const { return this->stoppingDistance; }
double HighwayLayerPanel::Acceleration() const { return this->acceleration; }
QString HighwayLayerPanel::VehicleCommand() const { return this->vehicleCommand; }
QString HighwayLayerPanel::ModelMode() const { return this->modelMode; }
QString HighwayLayerPanel::CameraFrameSource() const { return this->cameraFrameSource; }
QString HighwayLayerPanel::InputMode() const
{
  return this->videoMode.load() ? "VIDEO" : "GAZEBO";
}
bool HighwayLayerPanel::VideoRunning() const { return this->videoRunning; }
bool HighwayLayerPanel::VideoPaused() const { return this->videoPaused; }
QString HighwayLayerPanel::VideoFileName() const { return this->videoFileName; }

GZ_ADD_PLUGIN(HighwayLayerPanel, gz::gui::Plugin)
