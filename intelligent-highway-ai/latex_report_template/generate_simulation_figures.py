from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math


OUT = Path("figures")
OUT.mkdir(exist_ok=True)


def font(size, bold=False):
    names = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


F12 = font(12)
F14 = font(14)
F16 = font(16, True)
F20 = font(20, True)
F28 = font(28, True)
F42 = font(42, True)


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def road_point(distance, lateral, w=1280, h=720):
    y = max(250, min(665, 642 - distance * 4.8))
    p = (y - 220) / 445
    x = w / 2 + lateral * 118 * p
    scale = max(0.32, min(2.0, 0.25 + p * 1.65))
    return x, y, scale


def draw_car(draw, x, y, scale, color, label="", brake=False):
    width = 74 * scale
    height = 42 * scale
    draw.ellipse([x - width * 0.58, y + height * 0.3, x + width * 0.58, y + height * 0.78], fill=(0, 0, 0, 70))
    rounded(draw, [x - width / 2, y - height / 2, x + width / 2, y + height / 2], int(9 * scale), fill=color)
    rounded(draw, [x - width * 0.28, y - height * 0.43, x + width * 0.28, y - height * 0.18], int(5 * scale), fill=(18, 32, 38))
    lamp = (255, 230, 170)
    draw.rectangle([x - width * 0.39, y - height * 0.48, x - width * 0.22, y - height * 0.39], fill=lamp)
    draw.rectangle([x + width * 0.22, y - height * 0.48, x + width * 0.39, y - height * 0.39], fill=lamp)
    if brake:
        draw.rectangle([x - width * 0.42, y + height * 0.3, x - width * 0.22, y + height * 0.39], fill=(255, 80, 80))
        draw.rectangle([x + width * 0.22, y + height * 0.3, x + width * 0.42, y + height * 0.39], fill=(255, 80, 80))
    if label:
        draw.text((x, y - 6 * scale), label, anchor="mm", fill=(8, 16, 18), font=font(max(10, int(10 * scale)), True))


def draw_scene_base(title, subtitle):
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (13, 18, 20))
    draw = ImageDraw.Draw(img, "RGBA")

    for y in range(0, 260):
        t = y / 260
        color = (
            int(105 * (1 - t) + 205 * t),
            int(145 * (1 - t) + 216 * t),
            int(165 * (1 - t) + 212 * t),
        )
        draw.line([(0, y), (w, y)], fill=color)

    hills = [(0, 176), (130, 116), (260, 164), (430, 102), (640, 168), (850, 110), (1040, 158), (1280, 122), (1280, 270), (0, 270)]
    draw.polygon(hills, fill=(118, 138, 100))
    draw.rectangle([0, 246, w, h], fill=(91, 111, 76))

    for x in range(-30, w, 95):
        draw.rectangle([x, 172, x + 12, 246], fill=(54, 82, 56))
        draw.ellipse([x - 28, 128, x + 40, 196], fill=(50, 86, 55))

    road = [(70, h), (500, 225), (780, 225), (1210, h)]
    draw.polygon(road, fill=(41, 47, 49))
    draw.line([(110, h), (510, 225)], fill=(245, 245, 226), width=6)
    draw.line([(1170, h), (770, 225)], fill=(245, 245, 226), width=6)
    for lane in [-1, 0, 1]:
        top_x = 640 + lane * 58
        bottom_x = 640 + lane * 160
        for i in range(9):
            t1 = i / 9
            t2 = min(1, t1 + 0.055)
            x1 = top_x * (1 - t1) + bottom_x * t1
            y1 = 230 * (1 - t1) + h * t1
            x2 = top_x * (1 - t2) + bottom_x * t2
            y2 = 230 * (1 - t2) + h * t2
            draw.line([(x1, y1), (x2, y2)], fill=(230, 235, 232), width=5)

    draw.line([(30, 530), (450, 260)], fill=(210, 216, 206), width=5)
    draw.line([(1250, 530), (830, 260)], fill=(210, 216, 206), width=5)

    rounded(draw, [28, 24, 480, 92], 10, fill=(12, 17, 20, 210), outline=(85, 199, 232, 150), width=2)
    draw.text((46, 42), title, fill=(237, 245, 244), font=F20)
    draw.text((46, 70), subtitle, fill=(180, 198, 198), font=F14)
    return img, draw


def fig_real_view():
    img, draw = draw_scene_base("Third-person live simulation", "Lifelike ego vehicle, traffic, hazards, and TTC state")
    for dist, lat, color in [(62, -1.4, (237, 245, 244)), (78, 1.25, (80, 216, 144)), (48, 1.6, (242, 191, 94)), (36, 0.2, (255, 148, 95))]:
        x, y, s = road_point(dist, lat)
        draw_car(draw, x, y, s, color, "CAR" if dist == 36 else "")
    x, y, s = road_point(0, 0)
    draw_car(draw, x, y + 22, 2.15, (85, 199, 232), "88 km/h", brake=True)
    rounded(draw, [880, 46, 1210, 164], 12, fill=(12, 17, 20, 210), outline=(255, 98, 93, 190), width=2)
    draw.text((902, 72), "RISK STATE: PREPARE", fill=(255, 148, 95), font=F20)
    draw.text((902, 106), "Dynamic TTC: 2.4 s", fill=(237, 245, 244), font=F16)
    draw.text((902, 132), "Action: Cover brake pedal", fill=(180, 198, 198), font=F14)
    img.save(OUT / "simulation_third_person.png")


def fig_sensor_view():
    img, draw = draw_scene_base("Sensor view", "Camera frame with LiDAR points, radar arcs, and object box")
    x, y, s = road_point(38, 0.2)
    draw_car(draw, x, y, s, (255, 148, 95), "VEHICLE")
    ex, ey, es = road_point(0, 0)
    draw_car(draw, ex, ey + 22, 2.15, (85, 199, 232), "EGO")
    for i in range(135):
        d = 8 + (i % 27) * 4.4
        l = ((i * 47) % 96 - 48) / 15
        px, py, ps = road_point(d, l)
        color = (80, 216, 144, 210) if i % 3 == 0 else (85, 199, 232, 180)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=color)
    for r in [85, 132, 180, 232, 286]:
        draw.arc([ex - r, ey - r, ex + r, ey + r], start=205, end=335, fill=(242, 191, 94, 190), width=3)
    draw.rectangle([x - 70 * s, y - 62 * s, x + 70 * s, y + 36 * s], outline=(85, 199, 232), width=5)
    rounded(draw, [x - 125, y - 122, x + 125, y - 64], 8, fill=(12, 17, 20, 220), outline=(85, 199, 232), width=2)
    draw.text((x, y - 100), "obj_001 vehicle 91%", anchor="mm", fill=(237, 245, 244), font=F16)
    draw.text((x, y - 76), "Range 38 m | closing 10.8 m/s", anchor="mm", fill=(180, 198, 198), font=F14)
    img.save(OUT / "simulation_sensor_view.png")


def fig_layer_flow():
    img = Image.new("RGB", (1280, 720), (13, 18, 20))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.text((640, 46), "Layer-by-layer Agentic AI Highway Safety Pipeline", anchor="mm", fill=(237, 245, 244), font=F28)
    layers = [
        ("Layer 1", "Multi-Sensor Input", "Camera\nLiDAR\n4D Radar"),
        ("Layer 2", "SVEFusion", "Calibration\nVoxelization\nSalient weights"),
        ("Layer 3", "Perception", "3D boxes\nClassification\nTracking"),
        ("Layer 4", "TTC Risk", "TTC\nDynamic TTC\nFSM"),
        ("Layer 5", "Agentic Output", "Vision\nDistance\nWeather\nLLM/TTS"),
    ]
    colors = [(85, 199, 232), (80, 216, 144), (242, 191, 94), (255, 148, 95), (255, 98, 93)]
    for i, (layer, title, comps) in enumerate(layers):
        x = 70 + i * 240
        y = 170
        rounded(draw, [x, y, x + 190, y + 320], 16, fill=(20, 31, 36), outline=colors[i], width=4)
        draw.text((x + 95, y + 36), layer, anchor="mm", fill=colors[i], font=F20)
        draw.text((x + 95, y + 74), title, anchor="mm", fill=(237, 245, 244), font=F16)
        yy = y + 126
        for comp in comps.split("\n"):
            rounded(draw, [x + 28, yy, x + 162, yy + 34], 16, fill=(15, 23, 26), outline=(55, 74, 82), width=1)
            draw.text((x + 95, yy + 18), comp, anchor="mm", fill=(190, 205, 205), font=F14)
            yy += 54
        if i < len(layers) - 1:
            draw.line([(x + 190, y + 160), (x + 235, y + 160)], fill=(237, 245, 244), width=4)
            draw.polygon([(x + 235, y + 160), (x + 220, y + 150), (x + 220, y + 170)], fill=(237, 245, 244))
    rounded(draw, [290, 560, 990, 640], 14, fill=(12, 17, 20), outline=(85, 199, 232), width=2)
    draw.text((640, 590), "Alert = Agentic o Risk o Perception o Fusion o Sensors(Environment)", anchor="mm", fill=(237, 245, 244), font=F16)
    draw.text((640, 618), "Every layer transforms the previous layer's output into safer driver action.", anchor="mm", fill=(180, 198, 198), font=F14)
    img.save(OUT / "simulation_layer_pipeline.png")


def fig_architecture_monitor():
    img = Image.new("RGB", (1280, 720), (12, 17, 20))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.text((640, 46), "Live Architecture Monitor", anchor="mm", fill=(237, 245, 244), font=F28)
    draw.text((640, 80), "Side panel showing active components while the simulation runs", anchor="mm", fill=(164, 182, 180), font=F16)
    layers = [
        ("Layer 1: Input acquisition", "84 pkt/s", ["Camera", "LiDAR", "4D Radar", "Timestamp sync"]),
        ("Layer 2: SVEFusion", "91% fusion", ["Calibration", "Voxelization", "VFE", "RFE", "Salient weights"]),
        ("Layer 3: Perception", "vehicle tracked", ["3D box", "Class label", "Confidence", "Tracking", "Prediction"]),
        ("Layer 4: Risk assessment", "2.4s TTC", ["Relative speed", "TTC", "Road factor", "Hysteresis", "State machine"]),
        ("Layer 5: Agentic output", "alerting", ["Vision agent", "Distance agent", "Weather agent", "LLM agent", "TTS/V2X"]),
    ]
    for i, (title, live, comps) in enumerate(layers):
        y = 122 + i * 108
        active = i in [2, 3, 4]
        fill = (20, 34, 40) if active else (16, 24, 28)
        outline = (85, 199, 232) if active else (49, 67, 75)
        rounded(draw, [120, y, 1160, y + 82], 12, fill=fill, outline=outline, width=3 if active else 1)
        draw.text((146, y + 24), title, fill=(237, 245, 244), font=F18 if False else F16)
        draw.text((1036, y + 24), live, fill=(80, 216, 144), font=F16)
        x = 146
        for comp in comps:
            hot = active or comp in ["Camera", "LiDAR", "4D Radar"]
            color = (80, 216, 144) if hot else (164, 182, 180)
            rounded(draw, [x, y + 44, x + len(comp) * 8 + 24, y + 70], 13, fill=(12, 17, 20), outline=color, width=1)
            draw.text((x + 12, y + 51), comp, fill=color, font=F12)
            x += len(comp) * 8 + 38
    img.save(OUT / "simulation_architecture_monitor.png")


if __name__ == "__main__":
    fig_real_view()
    fig_sensor_view()
    fig_layer_flow()
    fig_architecture_monitor()
