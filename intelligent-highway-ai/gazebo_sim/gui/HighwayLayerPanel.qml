import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Dialogs
import QtQuick.Layouts 1.15

Rectangle {
  id: root
  anchors.fill: parent
  color: "#F3F6F9"
  property int activePipelineLayer: 1
  property string selectedScenario: "auto"
  readonly property var pipelineSteps: [
    "Pixels and sensor samples enter Layer 1",
    "Detections are associated into one track",
    "The track is classified, ranged and placed in a lane",
    "Range and closing speed become TTC and risk",
    "Risk becomes a vehicle command and passenger message"
  ]
  readonly property string pipelineStepText: pipelineSteps[activePipelineLayer - 1]

  FileDialog {
    id: videoFileDialog
    title: "Select a real road video"
    nameFilters: ["Video files (*.mp4 *.avi *.mov *.mkv *.m4v)", "All files (*)"]
    onAccepted: _HighwayLayerPanel.StartVideoAnalysis(selectedFile.toString())
  }

  Timer {
    interval: 240
    running: !(_HighwayLayerPanel.inputMode === "VIDEO" && _HighwayLayerPanel.videoPaused)
    repeat: true
    onTriggered: root.activePipelineLayer = (root.activePipelineLayer % 5) + 1
  }

  component TelemetryCell: Rectangle {
    property string metricLabel
    property string metricValue

    Layout.fillWidth: true
    height: 27
    radius: 4
    color: "#EEF3F7"
    border.width: 1
    border.color: "#D8E1E8"

    Column {
      anchors.centerIn: parent
      spacing: 0
      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: metricLabel
        color: "#667482"
        font.pixelSize: 7
        font.bold: true
      }
      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: metricValue
        color: "#172A3A"
        font.pixelSize: 10
        font.bold: true
      }
    }
  }

  component StageChip: Rectangle {
    property int layerIndex
    property string shortLabel
    property color stageColor
    property bool active: root.activePipelineLayer === layerIndex

    Layout.fillWidth: true
    height: 27
    radius: 4
    color: active ? stageColor : "#E8EDF2"
    border.width: active ? 2 : 1
    border.color: active ? "#FFFFFF" : "#D5DDE5"

    Text {
      anchors.centerIn: parent
      text: layerIndex + " " + shortLabel
      color: active ? "white" : "#5C6875"
      font.bold: true
      font.pixelSize: 8
    }
  }

  component PipelineTrace: Rectangle {
    id: traceRoot
    Layout.fillWidth: true
    height: 50
    radius: 5
    color: "#172A36"
    border.width: 1
    border.color: "#29414F"

    Rectangle {
      x: 26
      y: 14
      width: parent.width - 52
      height: 2
      color: "#607683"
    }

    Repeater {
      model: [
        {label: "SENSE", color: "#008CA8"},
        {label: "FUSE", color: "#3267C8"},
        {label: "DETECT", color: "#8C4FB3"},
        {label: "RISK", color: "#E27818"},
        {label: "DECIDE", color: "#159447"}
      ]
      Rectangle {
        required property int index
        required property var modelData
        width: 58
        height: 22
        x: 4 + index * ((traceRoot.width - 66) / 4)
        y: 4
        radius: 4
        color: root.activePipelineLayer === index + 1 ? modelData.color : "#324652"
        border.width: root.activePipelineLayer === index + 1 ? 2 : 1
        border.color: root.activePipelineLayer === index + 1 ? "#FFFFFF" : "#59707D"
        Text {
          anchors.centerIn: parent
          text: (index + 1) + " " + modelData.label
          color: "white"
          font.bold: true
          font.pixelSize: 7
        }
      }
    }

    Rectangle {
      width: 8
      height: 8
      radius: 4
      y: 11
      x: 27 + (root.activePipelineLayer - 1) * ((traceRoot.width - 60) / 4)
      color: "#FFFFFF"
      border.width: 1
      border.color: "#10212A"
      Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.InOutQuad } }
    }

    Text {
      anchors.left: parent.left
      anchors.right: parent.right
      anchors.bottom: parent.bottom
      anchors.bottomMargin: 5
      text: (_HighwayLayerPanel.videoPaused ? "PAUSED | " : "") + root.pipelineStepText
      color: "#D7E5EC"
      font.pixelSize: 8
      horizontalAlignment: Text.AlignHCenter
      elide: Text.ElideRight
    }
  }

  component LayerBlock: Rectangle {
    property int layerIndex
    property string titleText
    property string detailText
    property color accentColor
    property bool active: root.activePipelineLayer === layerIndex
    property bool compact: false

    Layout.fillWidth: true
    Layout.minimumHeight: compact ? 62 : 96
    implicitHeight: layerContent.implicitHeight + (compact ? 14 : 24)
    radius: 6
    color: "#FFFFFF"
    border.width: active ? 2 : 1
    border.color: active ? accentColor : "#DDE3EA"

    Rectangle {
      width: 6
      radius: 3
      color: accentColor
      anchors.left: parent.left
      anchors.top: parent.top
      anchors.bottom: parent.bottom
    }

    ColumnLayout {
      id: layerContent
      anchors.left: parent.left
      anchors.right: parent.right
      anchors.top: parent.top
      anchors.margins: compact ? 7 : 12
      anchors.leftMargin: compact ? 14 : 18
      spacing: compact ? 2 : 5

      RowLayout {
        Layout.fillWidth: true
        spacing: 8

        Rectangle {
          width: 26
          height: 26
          radius: 4
          color: accentColor
          Text {
            anchors.centerIn: parent
            text: layerIndex
            color: "white"
            font.bold: true
            font.pixelSize: 13
          }
        }

        Text {
          Layout.fillWidth: true
          text: titleText
          color: "#17212B"
          font.bold: true
          font.pixelSize: compact ? 11 : 13
          wrapMode: Text.WordWrap
        }

        Rectangle {
          width: frameStatus.implicitWidth + 14
          height: 24
          radius: 4
          color: active ? accentColor : "#EDF1F5"
          Text {
            id: frameStatus
            anchors.centerIn: parent
            text: "F" + _HighwayLayerPanel.frameId + (active ? " WORKING" : " READY")
            color: active ? "white" : "#5C6875"
            font.bold: true
            font.pixelSize: 9
          }
        }
      }

      Text {
        Layout.fillWidth: true
        text: detailText
        color: "#435160"
        font.pixelSize: 11
        lineHeight: 1.18
        wrapMode: Text.WordWrap
        maximumLineCount: compact ? 1 : 4
        elide: compact ? Text.ElideRight : Text.ElideNone
      }
    }
  }

  component SensorFrame: Rectangle {
    Layout.fillWidth: true
    Layout.minimumHeight: 152
    radius: 6
    color: "#13212B"
    border.width: root.activePipelineLayer === 1 ? 2 : 1
    border.color: root.activePipelineLayer === 1 ? "#00A9C7" : "#2A3D49"

    ColumnLayout {
      anchors.fill: parent
      anchors.margins: 6
      spacing: 3

      RowLayout {
        Layout.fillWidth: true
        Text {
          Layout.fillWidth: true
          text: "LAYER 1 FRAME  |  RAW SENSOR SCENE"
          color: "#EAF8FB"
          font.bold: true
          font.pixelSize: 9
        }
        Text {
          text: _HighwayLayerPanel.inputMode === "VIDEO" ? "YOLO11 ONNX" : "CAM 20  LIDAR 15  RADAR 20 Hz"
          color: "#76DCEB"
          font.pixelSize: 8
        }
      }

      Rectangle {
        id: cameraViewport
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 96
        clip: true
        color: "#26343D"

        Image {
          id: cameraImage
          anchors.fill: parent
          source: _HighwayLayerPanel.cameraFrameSource
          fillMode: Image.PreserveAspectCrop
          cache: false
          asynchronous: true
          smooth: true
        }

        Canvas {
          id: sensorCanvas
          anchors.fill: parent
          property int observedFrame: _HighwayLayerPanel.frameId
          property bool cameraReady: cameraImage.status === Image.Ready
          onObservedFrameChanged: requestPaint()
          onCameraReadyChanged: requestPaint()

          onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)

            if (!cameraReady) {
              ctx.fillStyle = "#26343D"
              ctx.fillRect(0, 9, width, height - 18)

              ctx.strokeStyle = "#E9ECEF"
              ctx.lineWidth = 1
              ctx.setLineDash([10, 8])
              ctx.beginPath()
              ctx.moveTo(0, height * 0.36)
              ctx.lineTo(width, height * 0.36)
              ctx.moveTo(0, height * 0.66)
              ctx.lineTo(width, height * 0.66)
              ctx.stroke()
              ctx.setLineDash([])

              var egoX = 38
              var egoY = height * 0.50

              ctx.fillStyle = "rgba(0, 186, 220, 0.18)"
              ctx.beginPath()
              ctx.moveTo(egoX + 12, egoY)
              ctx.lineTo(width - 12, 18)
              ctx.lineTo(width - 12, height - 18)
              ctx.closePath()
              ctx.fill()

              ctx.strokeStyle = "rgba(93, 231, 255, 0.72)"
              ctx.lineWidth = 2
              for (var radius = 22; radius < width * 0.62; radius += 22) {
                ctx.beginPath()
                ctx.arc(egoX, egoY, radius, -0.58, 0.58)
                ctx.stroke()
              }

              ctx.fillStyle = "#19A7CE"
              ctx.fillRect(egoX - 13, egoY - 8, 26, 16)
              ctx.fillStyle = "#FFFFFF"
              ctx.font = "bold 8px sans-serif"
              ctx.fillText("EGO", egoX - 9, egoY + 3)
            }

            if (_HighwayLayerPanel.inputMode !== "VIDEO" && _HighwayLayerPanel.trackedObject !== "none") {
              var normalizedDistance = Math.max(0, Math.min(1, _HighwayLayerPanel.trackedDistance / 100.0))
              var laneX = width * 0.52
              if (_HighwayLayerPanel.trackedLane.indexOf("right") >= 0)
                laneX = width * 0.72
              else if (_HighwayLayerPanel.trackedLane.indexOf("roadside") >= 0)
                laneX = width * 0.82
              var boxWidth = 18 + (1.0 - normalizedDistance) * 38
              var boxHeight = 13 + (1.0 - normalizedDistance) * 27
              var boxY = height * (0.52 + (1.0 - normalizedDistance) * 0.18)
              var trackColor = _HighwayLayerPanel.hazardText === "none" ? "#F2B544" : _HighwayLayerPanel.stateColor

              ctx.strokeStyle = trackColor
              ctx.lineWidth = 2
              ctx.strokeRect(laneX - boxWidth / 2, boxY - boxHeight, boxWidth, boxHeight)
              ctx.fillStyle = trackColor
              ctx.fillRect(laneX - boxWidth / 2, boxY - boxHeight - 12, Math.min(150, boxWidth + 88), 12)
              ctx.fillStyle = "#FFFFFF"
              ctx.font = "bold 8px sans-serif"
              ctx.fillText(
                  _HighwayLayerPanel.trackedObject.replace("_", " ").toUpperCase() +
                  "  " + Math.round(_HighwayLayerPanel.detectionConfidence * 100) + "%",
                  laneX - boxWidth / 2 + 3, boxY - boxHeight - 3)
            }

            if (_HighwayLayerPanel.sensorQuality.indexOf("degraded") >= 0) {
              ctx.fillStyle = "rgba(205, 214, 216, 0.20)"
              ctx.fillRect(0, 0, width, height)
            }
          }
        }

        Rectangle {
          visible: _HighwayLayerPanel.inputMode === "VIDEO"
          anchors.left: parent.left
          anchors.top: parent.top
          anchors.margins: 5
          width: bridgeLabel.implicitWidth + 14
          height: 20
          radius: 3
          color: "#D9141F2A"
          border.width: 1
          border.color: "#6A8A9A"
          Text {
            id: bridgeLabel
            anchors.centerIn: parent
            text: "GAZEBO VIDEO BRIDGE"
            color: "white"
            font.bold: true
            font.pixelSize: 8
          }
        }

        Rectangle {
          visible: _HighwayLayerPanel.inputMode === "VIDEO"
          anchors.right: parent.right
          anchors.top: parent.top
          anchors.margins: 5
          width: videoStateLabel.implicitWidth + 14
          height: 20
          radius: 3
          color: _HighwayLayerPanel.videoPaused ? "#607D8B" : "#D62828"
          Text {
            id: videoStateLabel
            anchors.centerIn: parent
            text: _HighwayLayerPanel.videoPaused ? "PAUSED" : "LIVE AI"
            color: "white"
            font.bold: true
            font.pixelSize: 8
          }
        }

        Row {
          visible: _HighwayLayerPanel.inputMode === "VIDEO"
          anchors.right: parent.right
          anchors.bottom: parent.bottom
          anchors.margins: 5
          spacing: 4
          Button {
            width: 64
            height: 26
            text: _HighwayLayerPanel.videoPaused ? "RESUME" : "PAUSE"
            enabled: _HighwayLayerPanel.videoRunning
            font.pixelSize: 8
            onClicked: _HighwayLayerPanel.ToggleVideoPause()
          }
          Button {
            width: 50
            height: 26
            text: "STOP"
            font.pixelSize: 8
            onClicked: _HighwayLayerPanel.StopVideoAnalysis()
          }
        }

        Rectangle {
          visible: _HighwayLayerPanel.inputMode === "VIDEO"
          anchors.left: parent.left
          anchors.bottom: parent.bottom
          anchors.margins: 5
          width: Math.min(parent.width - 132, videoSourceLabel.implicitWidth + 12)
          height: 20
          radius: 3
          color: "#D9141F2A"
          Text {
            id: videoSourceLabel
            anchors.centerIn: parent
            width: parent.width - 8
            text: "VIDEO SENSOR | " + _HighwayLayerPanel.modelMode
            color: "#DCE7ED"
            font.pixelSize: 7
            elide: Text.ElideRight
          }
        }
      }

      RowLayout {
        Layout.fillWidth: true
        Text {
          Layout.fillWidth: true
          text: (_HighwayLayerPanel.inputMode === "VIDEO" ? "VIDEO AI" : (cameraImage.status === Image.Ready ? "LIVE RGB" : "SCENE")) + ": " + _HighwayLayerPanel.trackedObject.replace("_", " ")
          color: "#DCE7ED"
          font.pixelSize: 9
        }
        Text {
          text: "Range " + _HighwayLayerPanel.trackedDistance.toFixed(1) + " m | " + Math.round(_HighwayLayerPanel.detectionConfidence * 100) + "%"
          color: "#76DCEB"
          font.bold: true
          font.pixelSize: 9
        }
      }
    }
  }

  component FusionFrame: Rectangle {
    Layout.fillWidth: true
    Layout.minimumHeight: 115
    radius: 6
    color: "#FFFFFF"
    border.width: root.activePipelineLayer === 2 ? 2 : 1
    border.color: root.activePipelineLayer === 2 ? "#3267C8" : "#D8E0E8"

    ColumnLayout {
      anchors.fill: parent
      anchors.margins: 6
      spacing: 3

      RowLayout {
        Layout.fillWidth: true
        Text {
          Layout.fillWidth: true
          text: _HighwayLayerPanel.inputMode === "VIDEO" ? "LAYER 2 FRAME  |  TEMPORAL VIDEO TRACK" : "LAYER 2 FRAME  |  SENSOR ASSOCIATION"
          color: "#20334A"
          font.bold: true
          font.pixelSize: 9
        }
        Text {
          text: Math.round(_HighwayLayerPanel.fusionConfidence * 100) + "% CONFIDENCE"
          color: "#3267C8"
          font.bold: true
          font.pixelSize: 9
        }
      }

      RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
          model: [
            {name: "CAMERA", color: "#00A0B8"},
            {name: "LIDAR", color: _HighwayLayerPanel.inputMode === "VIDEO" ? "#78838C" : "#8C4FB3"},
            {name: "RADAR", color: _HighwayLayerPanel.inputMode === "VIDEO" ? "#78838C" : "#E27818"}
          ]
          Rectangle {
            Layout.fillWidth: true
            height: 22
            radius: 4
            color: modelData.color
            opacity: root.activePipelineLayer === 2 ? 1.0 : 0.82
            Text {
              anchors.centerIn: parent
              text: modelData.name + (_HighwayLayerPanel.inputMode === "VIDEO" && modelData.name !== "CAMERA" ? "  N/A" : "  OK")
              color: "white"
              font.bold: true
              font.pixelSize: 8
              horizontalAlignment: Text.AlignHCenter
            }
          }
        }
      }

      Rectangle {
        id: fusionTrack
        Layout.fillWidth: true
        height: 10
        radius: 4
        color: "#E8EDF4"

        Rectangle {
          width: 12
          height: 8
          radius: 4
          y: 1
          color: "#3267C8"
          SequentialAnimation on x {
            running: root.activePipelineLayer === 2 &&
                !(_HighwayLayerPanel.inputMode === "VIDEO" && _HighwayLayerPanel.videoPaused)
            loops: Animation.Infinite
            NumberAnimation { from: 6; to: Math.max(6, fusionTrack.width - 18); duration: 700 }
            PauseAnimation { duration: 120 }
          }
        }
      }

      ProgressBar {
        Layout.fillWidth: true
        Layout.preferredHeight: 7
        from: 0
        to: 1
        value: _HighwayLayerPanel.fusionConfidence
      }

      Rectangle {
        Layout.fillWidth: true
        height: 25
        radius: 4
        color: "#EAF0FA"
        border.width: 1
        border.color: "#B9CAE7"
        Text {
          anchors.centerIn: parent
          width: parent.width - 16
          text: "FUSED TRACK: " + _HighwayLayerPanel.trackedObject.replace("_", " ") + " | " + _HighwayLayerPanel.trackedDistance.toFixed(1) + " m | " + _HighwayLayerPanel.trackedLane
          color: "#264A80"
          font.bold: true
          font.pixelSize: 8
          horizontalAlignment: Text.AlignHCenter
          wrapMode: Text.WordWrap
        }
      }
    }
  }

  component PerceptionFrame: Rectangle {
    Layout.fillWidth: true
    Layout.minimumHeight: 108
    radius: 6
    color: "#FFFFFF"
    border.width: root.activePipelineLayer === 3 ? 2 : 1
    border.color: root.activePipelineLayer === 3 ? "#8C4FB3" : "#D8E0E8"

    ColumnLayout {
      anchors.fill: parent
      anchors.margins: 7
      spacing: 4

      RowLayout {
        Layout.fillWidth: true
        Text {
          Layout.fillWidth: true
          text: "LAYER 3 FRAME  |  OBJECT + LANE MODEL"
          color: "#362143"
          font.bold: true
          font.pixelSize: 9
        }
        Text {
          text: Math.round(_HighwayLayerPanel.detectionConfidence * 100) + "%"
          color: "#8C4FB3"
          font.bold: true
          font.pixelSize: 10
        }
      }

      RowLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: 8

        Rectangle {
          id: laneModel
          Layout.preferredWidth: 160
          Layout.fillHeight: true
          Layout.minimumHeight: 70
          radius: 4
          color: "#252B32"
          clip: true

          Repeater {
            model: 2
            Rectangle {
              required property int index
              width: 1
              height: laneModel.height
              x: (index + 1) * laneModel.width / 3
              color: "#C8CDD2"
              opacity: 0.65
            }
          }

          Repeater {
            model: ["LEFT", "CENTRE", "RIGHT"]
            Text {
              required property int index
              required property string modelData
              width: laneModel.width / 3
              x: index * width
              y: 4
              text: modelData
              color: "#BFC7CD"
              font.pixelSize: 7
              horizontalAlignment: Text.AlignHCenter
            }
          }

          Rectangle {
            property int laneIndex: _HighwayLayerPanel.trackedLane.toLowerCase().indexOf("left") >= 0 ? 0
                                    : (_HighwayLayerPanel.trackedLane.toLowerCase().indexOf("right") >= 0 ? 2 : 1)
            width: 42
            height: 27
            x: laneIndex * laneModel.width / 3 + (laneModel.width / 3 - width) / 2
            y: laneModel.height - height - 7
            radius: 3
            color: "#8C4FB3"
            border.width: root.activePipelineLayer === 3 ? 2 : 1
            border.color: "#FFFFFF"
            Behavior on x { NumberAnimation { duration: 220 } }
            Text {
              anchors.centerIn: parent
              width: parent.width - 4
              text: _HighwayLayerPanel.trackedObject.replace("_", " ").toUpperCase()
              color: "white"
              font.bold: true
              font.pixelSize: 6
              elide: Text.ElideRight
              horizontalAlignment: Text.AlignHCenter
            }
          }
        }

        ColumnLayout {
          Layout.fillWidth: true
          spacing: 4
          Text {
            Layout.fillWidth: true
            text: _HighwayLayerPanel.trackedObject.replace("_", " ").toUpperCase()
            color: "#2D1B38"
            font.bold: true
            font.pixelSize: 13
            elide: Text.ElideRight
          }
          Text {
            Layout.fillWidth: true
            text: "Range  " + _HighwayLayerPanel.trackedDistance.toFixed(1) + " m"
            color: "#4F5B66"
            font.pixelSize: 10
          }
          Text {
            Layout.fillWidth: true
            text: "Lane  " + _HighwayLayerPanel.trackedLane
            color: "#4F5B66"
            font.pixelSize: 10
            elide: Text.ElideRight
          }
          ProgressBar {
            Layout.fillWidth: true
            Layout.preferredHeight: 7
            from: 0
            to: 1
            value: _HighwayLayerPanel.detectionConfidence
          }
        }
      }
    }
  }

  component RiskFrame: Rectangle {
    Layout.fillWidth: true
    Layout.minimumHeight: 108
    radius: 6
    color: "#FFFFFF"
    border.width: root.activePipelineLayer === 4 ? 2 : 1
    border.color: root.activePipelineLayer === 4 ? "#E27818" : "#D8E0E8"

    ColumnLayout {
      anchors.fill: parent
      anchors.margins: 7
      spacing: 4

      RowLayout {
        Layout.fillWidth: true
        Text {
          Layout.fillWidth: true
          text: "LAYER 4 FRAME  |  TTC DECISION GATE"
          color: "#442B16"
          font.bold: true
          font.pixelSize: 9
        }
        Text {
          text: _HighwayLayerPanel.dynamicTtc >= 98 ? "TTC INF" : "TTC " + _HighwayLayerPanel.dynamicTtc.toFixed(1) + " s"
          color: _HighwayLayerPanel.stateColor
          font.bold: true
          font.pixelSize: 10
        }
      }

      Rectangle {
        id: riskGauge
        Layout.fillWidth: true
        height: 35
        radius: 4
        color: "#EEF1F4"
        clip: true

        Row {
          anchors.fill: parent
          Repeater {
            model: [
              {label: "AEB", color: "#C83D32"},
              {label: "PREPARE", color: "#E27818"},
              {label: "WARNING", color: "#E6B63E"},
              {label: "SAFE", color: "#159447"}
            ]
            Rectangle {
              required property var modelData
              width: riskGauge.width / 4
              height: riskGauge.height
              color: modelData.color
              opacity: 0.88
              Text {
                anchors.centerIn: parent
                text: modelData.label
                color: "white"
                font.bold: true
                font.pixelSize: 8
              }
            }
          }
        }

        Rectangle {
          property real normalizedTtc: Math.max(0, Math.min(1, _HighwayLayerPanel.dynamicTtc / 8.0))
          width: 5
          height: riskGauge.height
          x: 2 + normalizedTtc * (riskGauge.width - width - 4)
          color: "#FFFFFF"
          border.width: 1
          border.color: "#17212B"
          Behavior on x { NumberAnimation { duration: 180 } }
        }
      }

      RowLayout {
        Layout.fillWidth: true
        spacing: 4
        TelemetryCell {
          metricLabel: "RANGE"
          metricValue: _HighwayLayerPanel.trackedDistance.toFixed(1) + " m"
        }
        TelemetryCell {
          metricLabel: "CLOSING"
          metricValue: _HighwayLayerPanel.closingSpeed.toFixed(0) + " km/h"
        }
        TelemetryCell {
          metricLabel: "STOP DISTANCE"
          metricValue: _HighwayLayerPanel.stoppingDistance.toFixed(1) + " m"
        }
      }
    }
  }

  component DecisionFrame: Rectangle {
    Layout.fillWidth: true
    Layout.minimumHeight: 142
    radius: 6
    color: "#FFFFFF"
    border.width: root.activePipelineLayer === 5 ? 2 : 1
    border.color: root.activePipelineLayer === 5 ? "#159447" : "#D8E0E8"

    ColumnLayout {
      anchors.fill: parent
      anchors.margins: 7
      spacing: 5

      Text {
        Layout.fillWidth: true
        text: "LAYER 5 FRAME  |  DUAL AI OUTPUT"
        color: "#183A2B"
        font.bold: true
        font.pixelSize: 9
      }

      RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Rectangle {
          Layout.fillWidth: true
          height: 48
          radius: 4
          color: "#E9F5EF"
          border.width: 1
          border.color: "#8AC5A7"
          Column {
            anchors.centerIn: parent
            width: parent.width - 12
            spacing: 2
            Text { text: "TO VEHICLE"; color: "#547064"; font.bold: true; font.pixelSize: 7 }
            Text {
              width: parent.width
              text: _HighwayLayerPanel.vehicleCommand + "  |  " + Math.round(_HighwayLayerPanel.brakeCommand) + "% BRAKE"
              color: "#11683D"
              font.bold: true
              font.pixelSize: 9
              elide: Text.ElideRight
            }
          }
        }
        Rectangle {
          Layout.fillWidth: true
          height: 48
          radius: 4
          color: _HighwayLayerPanel.stateColor
          Column {
            anchors.centerIn: parent
            width: parent.width - 12
            spacing: 2
            Text { text: "TO PASSENGER"; color: "white"; opacity: 0.78; font.bold: true; font.pixelSize: 7 }
            Text {
              width: parent.width
              text: _HighwayLayerPanel.passengerTitle
              color: "white"
              font.bold: true
              font.pixelSize: 9
              elide: Text.ElideRight
            }
          }
        }
      }

      Text {
        Layout.fillWidth: true
        text: _HighwayLayerPanel.passengerMessage
        color: "#30404A"
        font.pixelSize: 10
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        elide: Text.ElideRight
      }
      Text {
        Layout.fillWidth: true
        text: "Passenger channel: " + _HighwayLayerPanel.passengerChannel
        color: "#60707B"
        font.pixelSize: 8
        elide: Text.ElideRight
      }
    }
  }

  Flickable {
    id: panelFlick
    anchors.fill: parent
    clip: true
    contentWidth: width
    contentHeight: panelColumn.implicitHeight
    flickableDirection: Flickable.VerticalFlick
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}

    Column {
      id: panelColumn
      width: panelFlick.width
      spacing: 10

      Rectangle {
        width: panelColumn.width
        height: 208
        color: "#FFFFFF"

        ColumnLayout {
          anchors.fill: parent
          anchors.margins: 8
          spacing: 4

          RowLayout {
            Layout.fillWidth: true
            Text {
              Layout.fillWidth: true
              text: _HighwayLayerPanel.inputMode === "VIDEO" ? "REAL VIDEO AI WORKSPACE" : "LIVE AI SCENARIO WORKSPACE"
              color: "#17212B"
              font.bold: true
              font.pixelSize: 13
            }
            Rectangle {
              width: stateLabel.implicitWidth + 18
              height: 24
              radius: 4
              color: _HighwayLayerPanel.stateColor
              Text {
                id: stateLabel
                anchors.centerIn: parent
                text: _HighwayLayerPanel.stateText
                color: "white"
                font.bold: true
                font.pixelSize: 9
              }
            }
          }

          RowLayout {
            Layout.fillWidth: true
            ComboBox {
              id: scenarioPicker
              visible: _HighwayLayerPanel.inputMode !== "VIDEO"
              Layout.fillWidth: true
              model: ["Automatic cycle", "Clear road", "Fog", "Vehicle cut-in", "Pedestrian crossing"]
              property var scenarioValues: ["auto", "clear", "fog", "cutin", "pedestrian"]
              font.pixelSize: 10
              Layout.preferredHeight: 30
            }
            Button {
              visible: _HighwayLayerPanel.inputMode !== "VIDEO"
              text: "RUN"
              highlighted: true
              font.pixelSize: 9
              Layout.preferredWidth: 52
              Layout.preferredHeight: 30
              onClicked: {
                root.selectedScenario = scenarioPicker.scenarioValues[scenarioPicker.currentIndex]
                _HighwayLayerPanel.SetScenario(root.selectedScenario)
              }
              ToolTip.visible: hovered
              ToolTip.text: "Restart and run the selected scenario"
            }
            Button {
              visible: _HighwayLayerPanel.inputMode !== "VIDEO"
              text: "VIDEO FILE"
              font.pixelSize: 8
              Layout.preferredWidth: 86
              Layout.preferredHeight: 30
              onClicked: videoFileDialog.open()
              ToolTip.visible: hovered
              ToolTip.text: "Analyze an uploaded real-life road video"
            }
            Text {
              visible: _HighwayLayerPanel.inputMode === "VIDEO"
              Layout.fillWidth: true
              text: _HighwayLayerPanel.videoFileName.length > 0 ? _HighwayLayerPanel.videoFileName : "Uploaded video"
              color: "#425466"
              font.bold: true
              font.pixelSize: 9
              elide: Text.ElideMiddle
            }
            Button {
              visible: _HighwayLayerPanel.inputMode === "VIDEO" && _HighwayLayerPanel.videoRunning
              text: _HighwayLayerPanel.videoPaused ? "RESUME" : "PAUSE"
              font.pixelSize: 8
              Layout.preferredWidth: 72
              Layout.preferredHeight: 30
              onClicked: _HighwayLayerPanel.ToggleVideoPause()
              ToolTip.visible: hovered
              ToolTip.text: _HighwayLayerPanel.videoPaused ? "Resume video analysis" : "Pause on the current processed frame"
            }
            Button {
              visible: _HighwayLayerPanel.inputMode === "VIDEO"
              text: _HighwayLayerPanel.videoRunning ? "STOP" : "CLOSE"
              font.pixelSize: 8
              Layout.preferredWidth: 54
              Layout.preferredHeight: 30
              onClicked: _HighwayLayerPanel.StopVideoAnalysis()
              ToolTip.visible: hovered
              ToolTip.text: "Stop video analysis and return to Gazebo"
            }
          }

          RowLayout {
            Layout.fillWidth: true
            Text {
              Layout.fillWidth: true
              text: _HighwayLayerPanel.scenarioText + "  |  " + _HighwayLayerPanel.scenarioPhase
              color: "#425466"
              font.bold: true
              font.pixelSize: 9
              elide: Text.ElideRight
            }
            Text {
              text: Math.round(_HighwayLayerPanel.scenarioProgress * 100) + "%"
              color: "#3267C8"
              font.bold: true
              font.pixelSize: 9
            }
          }

          ProgressBar {
            Layout.fillWidth: true
            Layout.preferredHeight: 6
            from: 0
            to: 1
            value: _HighwayLayerPanel.scenarioProgress
          }

          PipelineTrace {}

          RowLayout {
            Layout.fillWidth: true
            spacing: 4
            TelemetryCell {
              metricLabel: _HighwayLayerPanel.inputMode === "VIDEO" ? "ASSUMED SPEED" : "EGO SPEED"
              metricValue: _HighwayLayerPanel.egoSpeed.toFixed(0) + " km/h"
            }
            TelemetryCell {
              metricLabel: "CLOSING SPEED"
              metricValue: _HighwayLayerPanel.closingSpeed.toFixed(0) + " km/h"
            }
            TelemetryCell {
              metricLabel: "BRAKE COMMAND"
              metricValue: Math.round(_HighwayLayerPanel.brakeCommand) + "%"
            }
          }

          Text {
            Layout.fillWidth: true
            text: _HighwayLayerPanel.frameText + "  |  Layer " + root.activePipelineLayer + " processing"
            color: "#6B7785"
            font.pixelSize: 8
          }
        }
      }

      ColumnLayout {
        width: panelColumn.width - 20
        x: 10
        spacing: 8

        LayerBlock {
          layerIndex: 1
          compact: true
          titleText: "SENSING - What the vehicle measures"
          detailText: _HighwayLayerPanel.sensorText
          accentColor: "#008CA8"
        }
        SensorFrame {}

        LayerBlock {
          layerIndex: 2
          compact: true
          titleText: "FUSION - One reliable scene model"
          detailText: _HighwayLayerPanel.fusionText
          accentColor: "#3267C8"
        }
        FusionFrame {}

        LayerBlock {
          layerIndex: 3
          compact: true
          titleText: "PERCEPTION - Classify and localize the tracked object"
          detailText: _HighwayLayerPanel.perceptionText
          accentColor: "#8C4FB3"
        }
        PerceptionFrame {}
        LayerBlock {
          layerIndex: 4
          compact: true
          titleText: "RISK - Compare dynamic TTC with stopping distance"
          detailText: _HighwayLayerPanel.riskText
          accentColor: "#E27818"
        }
        RiskFrame {}
        LayerBlock {
          layerIndex: 5
          compact: true
          titleText: "AGENT DECISION - Vehicle command and passenger message"
          detailText: _HighwayLayerPanel.decisionText
          accentColor: "#159447"
        }
        DecisionFrame {}

        Text {
          Layout.fillWidth: true
          Layout.bottomMargin: 10
          text: "Dynamic TTC = (range / closing speed) x road adhesion x braking factor  |  stopping distance = v^2 / 2a"
          color: "#667382"
          font.pixelSize: 11
          horizontalAlignment: Text.AlignHCenter
          wrapMode: Text.WordWrap
        }
      }
    }
  }
}
