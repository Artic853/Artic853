from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)


OUTPUT = "output/pdf/agentic_highway_safety_report.pdf"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#58656a"))
    canvas.drawString(inch, 0.55 * inch, "Agentic AI Framework for Highway Safety")
    canvas.drawRightString(A4[0] - inch, 0.55 * inch, f"Page {doc.page}")
    canvas.restoreState()


def make_doc():
    doc = BaseDocTemplate(
        OUTPUT,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.8 * inch,
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=footer)])
    return doc


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleCenter", parent=styles["Title"], alignment=TA_CENTER, fontSize=21, leading=26, spaceAfter=14))
styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"], alignment=TA_CENTER, fontSize=11, textColor=colors.HexColor("#58656a"), spaceAfter=24))
styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"], fontSize=15, leading=19, spaceBefore=16, spaceAfter=8, textColor=colors.HexColor("#16313b")))
styles.add(ParagraphStyle(name="Subsection", parent=styles["Heading2"], fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1f4b5a")))
styles.add(ParagraphStyle(name="Body", parent=styles["BodyText"], fontSize=10.2, leading=14, spaceAfter=7))
styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8.8, leading=11.5))
styles.add(ParagraphStyle(name="Eq", parent=styles["BodyText"], fontName="Courier", fontSize=10.5, leading=14, alignment=TA_CENTER, spaceBefore=5, spaceAfter=8))
styles.add(ParagraphStyle(name="Caption", parent=styles["BodyText"], fontSize=9, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#58656a"), spaceAfter=5))
styles.add(ParagraphStyle(name="ReportCode", parent=styles["Code"], fontSize=8.5, leading=10.5, backColor=colors.HexColor("#f4f6f7"), borderColor=colors.HexColor("#ccd5d8"), borderWidth=0.5, borderPadding=6, spaceBefore=6, spaceAfter=8))


def p(text, style="Body"):
    return Paragraph(text, styles[style])


def bullets(items):
    return ListFlowable([ListItem(p(item), leftIndent=12) for item in items], bulletType="bullet", start="circle", leftIndent=18)


def numbered(items):
    return ListFlowable([ListItem(p(item), leftIndent=14) for item in items], bulletType="1", leftIndent=18)


def table(data, widths):
    tbl = Table(data, colWidths=widths, hAlign="CENTER", repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17313b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("LEADING", (0, 0), (-1, -1), 10.5),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b9c4c7")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f7f9fa")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


def section(story, title):
    story.append(p(title, "Section"))


def subsection(story, title):
    story.append(p(title, "Subsection"))


def build():
    story = []
    story.append(p("Agentic AI Framework for Highway Safety", "TitleCenter"))
    story.append(p("Multi-Sensor Fusion, TTC-Based Risk Assessment, and Explainable Driver Alerts", "Subtitle"))

    section(story, "Abstract")
    story.append(p("This report presents an agentic artificial intelligence framework for highway safety. The proposed system combines camera, LiDAR, and 4D radar inputs to improve perception under real-world driving conditions. The framework uses sensor fusion, object detection, Time-to-Collision (TTC) risk assessment, and multi-agent explainable alert generation. A browser-based visual simulation demonstrates the framework layer by layer, including raw sensor input, SVEFusion, perception, TTC state transitions, and agentic driver warnings."))

    section(story, "1. Introduction")
    story.append(p("Modern highway safety systems must operate in uncertain environments such as fog, rain, darkness, glare, dense traffic, sudden cut-ins, and pedestrian hazards. Traditional camera-only or single-model systems can fail when visibility is poor or when the system cannot explain why a warning is issued."))
    story.append(p("The objective of this project is to design and demonstrate an agentic AI framework for highway safety. The framework uses multiple specialized AI agents and multiple sensors to produce timely, explainable, and actionable safety alerts."))

    section(story, "2. Problem Statement")
    story.append(p("Traditional highway safety systems suffer from three major limitations."))
    story.append(table([
        ["Limitation", "Description", "Consequence"],
        ["Single-sensor dependency", "Camera-only systems fail in fog, rain, darkness, or glare.", "Reduced perception reliability."],
        ["Reactive response", "Hazards are detected only when they are already critical.", "Less time for preventive action."],
        ["Black-box decisions", "Alerts are generated without clear reasoning.", "Driver distrust and poor explainability."],
    ], [1.45 * inch, 2.55 * inch, 2.25 * inch]))
    story.append(Spacer(1, 8))
    story.append(p("The proposed framework addresses these limitations through multi-sensor fusion, predictive TTC-based risk assessment, and agentic explainable AI."))

    section(story, "3. Agentic AI Paradigm")
    story.append(p("An agentic AI system is composed of multiple autonomous agents, each responsible for a specialized task. Instead of using one monolithic black-box model, the system separates perception, distance estimation, weather reasoning, language generation, and alert delivery into different agents."))
    story.append(table([
        ["Aspect", "Traditional AI", "Agentic AI"],
        ["Architecture", "Single monolithic model", "Multiple specialized agents"],
        ["Decision-making", "End-to-end black box", "Explicit reasoning chain"],
        ["Adaptability", "Difficult to update independently", "Agents can be updated separately"],
        ["Explainability", "Often post-hoc", "Built into the workflow"],
    ], [1.7 * inch, 2.2 * inch, 2.35 * inch]))

    section(story, "4. Complete Framework Overview")
    story.append(p("The complete system is a five-layer pipeline:"))
    story.append(p("Raw Sensor Data -> Fusion -> Perception -> Risk Assessment -> Agentic Output", "Eq"))
    story.append(p("The overall system can be represented as:", "Body"))
    story.append(p("Alert = Agentic o Risk o Perception o Fusion o Sensors(Environment)", "Eq"))

    section(story, "5. Layer 1: Multi-Sensor Input Acquisition")
    subsection(story, "Purpose")
    story.append(p("Layer 1 captures real-world highway data from multiple complementary sensors. No single sensor is reliable in all driving conditions; therefore, camera, LiDAR, and radar are combined."))
    story.append(table([
        ["Sensor", "Principle", "Measures", "Failure Mode"],
        ["Camera", "Visible light", "Color, texture, shape", "Darkness, fog, glare"],
        ["LiDAR", "Time-of-flight laser pulses", "Accurate 3D geometry", "Heavy rain or snow"],
        ["4D Radar", "Doppler radio waves", "Range, velocity, angle", "Sparse, low-resolution data"],
    ], [1.0 * inch, 1.65 * inch, 1.75 * inch, 1.85 * inch]))
    story.append(p("S_t = {C_t, L_t, R_t}", "Eq"))
    story.append(p("In the visual simulation, Layer 1 is shown as a real-life-style highway camera feed with raw LiDAR points, radar arcs, and sensor confidence values."))

    section(story, "6. Layer 2: Sensor Fusion Using SVEFusion")
    story.append(p("Sensor fusion combines LiDAR and radar information into a unified 3D feature representation. Fusion requires coordinate alignment, voxelization, feature extraction, and salient enhancement."))
    story.append(p("F_fused = VFE(P_lidar) + RFE(R_radar)", "Eq"))
    story.append(p("w_ijk = sigmoid(alpha * v_lidar_ijk + beta * v_radar_ijk)", "Eq"))
    story.append(p("This suppresses background noise while preserving objects supported by multiple sensors."))

    section(story, "7. Layer 3: Perception and Object Detection")
    story.append(p("The perception layer converts fused features into semantic understanding. It identifies what objects are present, where they are located, and how they are moving."))
    story.append(p("O_i = {b_i, c_i, p_i, v_i}", "Eq"))
    story.append(numbered([
        "Object detection identifies the location of objects.",
        "Classification labels objects as vehicle, truck, pedestrian, and other classes.",
        "Tracking maintains object identity over time.",
        "Prediction estimates future object position."
    ]))

    section(story, "8. Layer 4: TTC-Based Risk Assessment")
    story.append(p("Safety is not binary. The system must quantify risk continuously and decide when to warn or intervene."))
    story.append(p("TTC = d / v_rel", "Eq"))
    story.append(p("TTC_dynamic = TTC * mu_road * gamma_brake", "Eq"))
    story.append(table([
        ["State", "TTC Range", "Driver Action", "System Action"],
        ["SAFE", "> 5.0 s", "Normal driving", "No alert"],
        ["WARNING", "3.0-5.0 s", "Prepare to brake", "Visual alert"],
        ["PREPARE", "1.5-3.0 s", "Cover brake pedal", "Voice alert and brake pre-charge"],
        ["AEB", "< 1.5 s", "Emergency situation", "Automatic braking"],
    ], [1.05 * inch, 1.2 * inch, 2.05 * inch, 1.95 * inch]))
    story.append(p("Hysteresis is used to prevent rapid oscillation between states when TTC is close to a threshold."))

    section(story, "9. Layer 5: Agentic Output Generation")
    story.append(p("The output layer converts risk assessment into explainable driver alerts. The alert must be timely, actionable, and understandable."))
    story.append(table([
        ["Agent", "Function", "Output"],
        ["Vision Agent", "Summarizes detected scene objects", "Vehicle ahead at 45 m"],
        ["Distance Agent", "Computes distance, speed, and TTC", "TTC = 2.9 s"],
        ["Weather Agent", "Interprets road and weather conditions", "Wet road, low visibility"],
        ["LLM Agent", "Generates explainable alert text", "Prepare to brake"],
        ["TTS Agent", "Converts alert to speech", "Voice warning"],
    ], [1.45 * inch, 3.0 * inch, 1.8 * inch]))
    story.append(Preformatted('''{
  "alert": "PREPARE: vehicle ahead at 42 meters.",
  "risk_level": "PREPARE",
  "environmental_summary": "Low visibility, wet road surface",
  "risk_analysis": "Dynamic TTC is 2.4 seconds with 84% fusion confidence.",
  "recommended_action": "Cover the brake. Prepare to stop.",
  "system_action": "BRAKE_PRECHARGE"
}''', styles["ReportCode"]))

    section(story, "10. Simulation Implementation")
    story.append(p("The framework was implemented as a browser-based visual simulation using HTML, CSS, and JavaScript Canvas."))
    story.append(bullets([
        "Third-person vehicle-follow highway view.",
        "Moving traffic and changing scenarios.",
        "Live camera, LiDAR, and radar visualization.",
        "Layer-by-layer teaching viewer.",
        "Right-side architecture monitor showing active components.",
        "TTC and dynamic TTC calculation.",
        "SAFE, WARNING, PREPARE, and AEB transitions.",
        "Agentic alert JSON output."
    ]))

    section(story, "11. Advantages of the Proposed Framework")
    story.append(table([
        ["Existing Approach", "Limitation", "Proposed Solution"],
        ["Camera-only detection", "Fails in fog and darkness", "LiDAR and radar provide complementary sensing"],
        ["Single black-box model", "Poor explainability", "Agentic reasoning chain"],
        ["Fixed alert thresholds", "False alarms and unstable alerts", "TTC state machine with hysteresis"],
        ["Text-only warnings", "Slow driver response", "Voice and dashboard alerts"],
        ["Driver-only alerts", "No V2X communication", "V2X-style output support"],
    ], [1.9 * inch, 2.05 * inch, 2.3 * inch]))

    section(story, "12. Conclusion")
    story.append(p("This project demonstrates a complete agentic AI framework for highway safety. By combining multi-sensor fusion, perception, TTC-based risk assessment, and explainable multi-agent output, the system improves reliability and interpretability compared with traditional black-box approaches. The visual simulation provides an educational demonstration of how each layer works and how data flows from raw sensor input to final driver alert."))

    section(story, "13. Future Work")
    story.append(bullets([
        "Integration with real camera or dashcam video.",
        "Use of real datasets such as View-of-Delft.",
        "Real-time object detection using YOLO or transformer-based models.",
        "More realistic vehicle physics.",
        "V2X DENM message generation.",
        "Voice alert output using a TTS engine."
    ]))

    section(story, "References")
    story.append(numbered([
        "ScienceDirect, Voxel-based LiDAR and 4D radar fusion with salient voxel enhancement, 2025.",
        "IEEE Transactions on Intelligent Vehicles, Adaptive autonomous emergency braking strategy based on TTC-ML and LSTM, 2025.",
        "arXiv, Multi-Agent AI Framework for Road Situation Detection and C-ITS Message Generation, 2025.",
        "ICCV, View-of-Delft: A multi-modal dataset for 3D object detection, 2023."
    ]))

    doc = make_doc()
    doc.build(story)


if __name__ == "__main__":
    import os
    os.makedirs("output/pdf", exist_ok=True)
    build()
