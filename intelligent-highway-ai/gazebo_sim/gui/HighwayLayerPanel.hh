#ifndef HIGHWAY_LAYER_PANEL_HH_
#define HIGHWAY_LAYER_PANEL_HH_

#include <atomic>

#include <QByteArray>
#include <QProcess>
#include <QString>

#include <gz/gui/Plugin.hh>
#include <gz/msgs/image.pb.h>
#include <gz/msgs/stringmsg.pb.h>
#include <gz/transport/Node.hh>

class HighwayLayerPanel : public gz::gui::Plugin
{
  Q_OBJECT
  Q_PROPERTY(QString frameText READ FrameText NOTIFY DataChanged)
  Q_PROPERTY(QString scenarioText READ ScenarioText NOTIFY DataChanged)
  Q_PROPERTY(QString stateText READ StateText NOTIFY DataChanged)
  Q_PROPERTY(QString stateColor READ StateColor NOTIFY DataChanged)
  Q_PROPERTY(QString sensorText READ SensorText NOTIFY DataChanged)
  Q_PROPERTY(QString fusionText READ FusionText NOTIFY DataChanged)
  Q_PROPERTY(QString perceptionText READ PerceptionText NOTIFY DataChanged)
  Q_PROPERTY(QString riskText READ RiskText NOTIFY DataChanged)
  Q_PROPERTY(QString decisionText READ DecisionText NOTIFY DataChanged)
  Q_PROPERTY(QString passengerTitle READ PassengerTitle NOTIFY DataChanged)
  Q_PROPERTY(QString passengerMessage READ PassengerMessage NOTIFY DataChanged)
  Q_PROPERTY(QString passengerChannel READ PassengerChannel NOTIFY DataChanged)
  Q_PROPERTY(int frameId READ FrameId NOTIFY DataChanged)
  Q_PROPERTY(double scenarioProgress READ ScenarioProgress NOTIFY DataChanged)
  Q_PROPERTY(QString scenarioPhase READ ScenarioPhase NOTIFY DataChanged)
  Q_PROPERTY(double fusionConfidence READ FusionConfidence NOTIFY DataChanged)
  Q_PROPERTY(double hazardDistance READ HazardDistance NOTIFY DataChanged)
  Q_PROPERTY(QString hazardText READ HazardText NOTIFY DataChanged)
  Q_PROPERTY(QString laneText READ LaneText NOTIFY DataChanged)
  Q_PROPERTY(double dynamicTtc READ DynamicTtc NOTIFY DataChanged)
  Q_PROPERTY(double egoSpeed READ EgoSpeed NOTIFY DataChanged)
  Q_PROPERTY(QString sensorQuality READ SensorQuality NOTIFY DataChanged)
  Q_PROPERTY(QString trackedObject READ TrackedObject NOTIFY DataChanged)
  Q_PROPERTY(double trackedDistance READ TrackedDistance NOTIFY DataChanged)
  Q_PROPERTY(QString trackedLane READ TrackedLane NOTIFY DataChanged)
  Q_PROPERTY(double detectionConfidence READ DetectionConfidence NOTIFY DataChanged)
  Q_PROPERTY(double closingSpeed READ ClosingSpeed NOTIFY DataChanged)
  Q_PROPERTY(double brakeCommand READ BrakeCommand NOTIFY DataChanged)
  Q_PROPERTY(double stoppingDistance READ StoppingDistance NOTIFY DataChanged)
  Q_PROPERTY(double acceleration READ Acceleration NOTIFY DataChanged)
  Q_PROPERTY(QString vehicleCommand READ VehicleCommand NOTIFY DataChanged)
  Q_PROPERTY(QString modelMode READ ModelMode NOTIFY DataChanged)
  Q_PROPERTY(QString cameraFrameSource READ CameraFrameSource NOTIFY CameraFrameChanged)
  Q_PROPERTY(QString inputMode READ InputMode NOTIFY ModeChanged)
  Q_PROPERTY(bool videoRunning READ VideoRunning NOTIFY ModeChanged)
  Q_PROPERTY(bool videoPaused READ VideoPaused NOTIFY ModeChanged)
  Q_PROPERTY(QString videoFileName READ VideoFileName NOTIFY ModeChanged)

  public: HighwayLayerPanel();
  public: ~HighwayLayerPanel() override;
  public: void LoadConfig(const tinyxml2::XMLElement *_pluginElem) override;

  public: QString FrameText() const;
  public: QString ScenarioText() const;
  public: QString StateText() const;
  public: QString StateColor() const;
  public: QString SensorText() const;
  public: QString FusionText() const;
  public: QString PerceptionText() const;
  public: QString RiskText() const;
  public: QString DecisionText() const;
  public: QString PassengerTitle() const;
  public: QString PassengerMessage() const;
  public: QString PassengerChannel() const;
  public: int FrameId() const;
  public: double ScenarioProgress() const;
  public: QString ScenarioPhase() const;
  public: double FusionConfidence() const;
  public: double HazardDistance() const;
  public: QString HazardText() const;
  public: QString LaneText() const;
  public: double DynamicTtc() const;
  public: double EgoSpeed() const;
  public: QString SensorQuality() const;
  public: QString TrackedObject() const;
  public: double TrackedDistance() const;
  public: QString TrackedLane() const;
  public: double DetectionConfidence() const;
  public: double ClosingSpeed() const;
  public: double BrakeCommand() const;
  public: double StoppingDistance() const;
  public: double Acceleration() const;
  public: QString VehicleCommand() const;
  public: QString ModelMode() const;
  public: QString CameraFrameSource() const;
  public: QString InputMode() const;
  public: bool VideoRunning() const;
  public: bool VideoPaused() const;
  public: QString VideoFileName() const;

  public slots: void SetScenario(const QString &_scenario);
  public slots: void StartVideoAnalysis(const QString &_fileUrl);
  public slots: void StopVideoAnalysis();
  public slots: void ToggleVideoPause();

  signals: void DataChanged();
  signals: void CameraFrameChanged();
  signals: void ModeChanged();

  private: void OnAlert(const gz::msgs::StringMsg &_message);
  private: void OnCamera(const gz::msgs::Image &_message);
  private: void ProcessAlert(const QByteArray &_payload, bool _videoFrame);
  private: void ReadVideoOutput();
  private: void ReadVideoError();
  private: void SetVideoFailure(const QString &_message);

  private: gz::transport::Node node;
  private: gz::transport::Node::Publisher scenarioPublisher;
  private: QString frameText{"Waiting for live framework frames..."};
  private: QString scenarioText{"AUTO"};
  private: QString stateText{"CONNECTING"};
  private: QString stateColor{"#607D8B"};
  private: QString sensorText{"Camera, LiDAR and radar proxy are starting."};
  private: QString fusionText{"Waiting for synchronized sensor state."};
  private: QString perceptionText{"Waiting for object and lane assessment."};
  private: QString riskText{"Waiting for TTC calculation."};
  private: QString decisionText{"Waiting for the agent policy."};
  private: QString passengerTitle{"SYSTEM STARTING"};
  private: QString passengerMessage{"The safety agent is connecting to the simulation."};
  private: QString passengerChannel{"Dashboard visual"};
  private: int frameId{0};
  private: double scenarioProgress{0.0};
  private: QString scenarioPhase{"Initializing scenario"};
  private: double fusionConfidence{0.0};
  private: double hazardDistance{180.0};
  private: QString hazardText{"none"};
  private: QString laneText{"clear"};
  private: double dynamicTtc{99.0};
  private: double egoSpeed{0.0};
  private: QString sensorQuality{"starting"};
  private: QString trackedObject{"none"};
  private: double trackedDistance{180.0};
  private: QString trackedLane{"clear"};
  private: double detectionConfidence{0.0};
  private: double closingSpeed{0.0};
  private: double brakeCommand{0.0};
  private: double stoppingDistance{0.0};
  private: double acceleration{0.0};
  private: QString vehicleCommand{"CONNECTING"};
  private: QString modelMode{"Gazebo validation mode"};
  private: QString cameraFrameSource;
  private: int cameraFrameCounter{0};
  private: QProcess videoProcess;
  private: QByteArray videoOutputBuffer;
  private: QByteArray videoErrorBuffer;
  private: std::atomic_bool videoMode{false};
  private: bool videoRunning{false};
  private: bool videoPaused{false};
  private: QString videoFileName;
  private: QString videoFrameDirectory;
};

#endif
