import math
import random
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk


WIDTH = 1180
HEIGHT = 720


SCENARIOS = {
    "Normal": {
        "density": 44,
        "weather": 12,
        "anomaly": 16,
        "speed": 96,
        "incident": None,
        "action": "Maintain adaptive monitoring",
        "detail": "Traffic is stable. Keep standard speed limit and monitor merge zones.",
    },
    "Rain": {
        "density": 63,
        "weather": 72,
        "anomaly": 38,
        "speed": 78,
        "incident": "Waterlogging risk near KM 12",
        "action": "Reduce variable speed to 70 km/h",
        "detail": "Wet pavement and lower visibility increase crash probability.",
    },
    "Incident": {
        "density": 82,
        "weather": 28,
        "anomaly": 88,
        "speed": 42,
        "incident": "Stopped vehicle detected near KM 18",
        "action": "Close lane 2 and dispatch response",
        "detail": "Camera anomaly and speed collapse indicate a likely blockage.",
    },
}


class HighwayAIApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI + Robotics Highway Operations")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.minsize(980, 650)

        self.scenario = "Rain"
        self.tick = 0
        self.inspections = 0
        self.robot_returning = False
        self.robot_target = None
        self.autoscan_enabled = True
        self.last_autoscan_tick = 0
        self.risk_km = tk.DoubleVar(value=16.0)
        self.risk_lane = tk.DoubleVar(value=2.7)
        self.hazard_type = tk.StringVar(value="Waterlogging")
        self.dragging_risk_zone = False
        self.paused = False
        self.log_history = []
        self.response_active = False
        self.response_arrived = False
        self.response_x = 80.0
        self.response_y = 110.0

        self.robot = {
            "x": 80.0,
            "y": 420.0,
            "battery": 86.0,
            "vision": 71,
            "scan_pulse": 0,
        }
        self.vehicles = [
            {
                "x": random.randint(0, 980),
                "lane": index % 4,
                "speed": random.uniform(1.2, 2.8),
                "color": ["#62c8f2", "#55d691", "#f0bd58", "#eef5f4"][index % 4],
            }
            for index in range(24)
        ]

        self.setup_style()
        self.build_layout()
        self.add_log("System online", "AI risk model, highway sensors and rover simulation started.")
        self.update_scenario("Rain")
        self.animate()

    def setup_style(self):
        self.root.configure(bg="#111516")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=8, font=("Segoe UI", 10), background="#334145", foreground="#eef5f4")
        style.map("TButton", background=[("active", "#405157")])
        style.configure("Mode.TButton", padding=8, font=("Segoe UI", 10, "bold"))

    def build_layout(self):
        header = tk.Frame(self.root, bg="#111516")
        header.pack(fill="x", padx=18, pady=(14, 8))

        title_box = tk.Frame(header, bg="#111516")
        title_box.pack(side="left")
        tk.Label(
            title_box,
            text="INTELLIGENT HIGHWAY FRAMEWORK",
            bg="#111516",
            fg="#62c8f2",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="AI + Robotics Highway Operations",
            bg="#111516",
            fg="#eef5f4",
            font=("Segoe UI", 24, "bold"),
        ).pack(anchor="w")

        self.clock_label = tk.Label(
            header,
            bg="#1d2426",
            fg="#eef5f4",
            padx=12,
            pady=8,
            font=("Segoe UI", 11, "bold"),
        )
        self.clock_label.pack(side="right")

        self.kpi_frame = tk.Frame(self.root, bg="#111516")
        self.kpi_frame.pack(fill="x", padx=18, pady=6)
        self.kpis = {}
        for label in ["AI risk score", "Avg. speed", "Detection time", "Response ETA", "Robot inspections", "Robot battery"]:
            self.kpis[label] = self.create_kpi(self.kpi_frame, label)

        body = tk.Frame(self.root, bg="#111516")
        body.pack(fill="both", expand=True, padx=18, pady=6)

        left = tk.Frame(body, bg="#111516")
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(body, bg="#111516", width=340)
        right.pack(side="right", fill="y", padx=(12, 0))

        self.canvas = tk.Canvas(left, bg="#151819", highlightthickness=1, highlightbackground="#3b474a")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.start_risk_drag)
        self.canvas.bind("<B1-Motion>", self.drag_risk_zone)
        self.canvas.bind("<ButtonRelease-1>", self.stop_risk_drag)

        mode_bar = tk.Frame(left, bg="#111516")
        mode_bar.pack(fill="x", pady=(10, 0))
        for name in SCENARIOS:
            ttk.Button(mode_bar, text=name, style="Mode.TButton", command=lambda value=name: self.update_scenario(value)).pack(
                side="left", padx=(0, 8)
            )
        ttk.Button(mode_bar, text="Pause", command=self.toggle_pause).pack(side="left", padx=(8, 8))
        ttk.Button(mode_bar, text="Export report", command=self.export_report).pack(side="left", padx=(0, 8))
        tk.Label(mode_bar, text="Hazard", bg="#111516", fg="#9fb0ad", font=("Segoe UI", 10)).pack(side="left", padx=(8, 4))
        ttk.OptionMenu(
            mode_bar,
            self.hazard_type,
            self.hazard_type.get(),
            "Waterlogging",
            "Stopped vehicle",
            "Debris",
            "Pavement damage",
            "Work-zone intrusion",
            command=self.update_hazard_type,
        ).pack(side="left")

        self.status_bar = tk.Frame(left, bg="#111516")
        self.status_bar.pack(fill="x", pady=(8, 0))
        self.vms_preview = tk.Label(
            self.status_bar,
            bg="#1d2426",
            fg="#eef5f4",
            padx=10,
            pady=7,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.vms_preview.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.response_preview = tk.Label(
            self.status_bar,
            bg="#1d2426",
            fg="#55d691",
            padx=10,
            pady=7,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.response_preview.pack(side="right", fill="x", expand=True)

        self.recommendation = self.create_panel(right, "AI decision support")
        self.action_title = tk.Label(self.recommendation, bg="#263033", fg="#eef5f4", font=("Segoe UI", 13, "bold"), wraplength=285)
        self.action_title.pack(anchor="w", fill="x", padx=12, pady=(12, 4))
        self.action_detail = tk.Label(self.recommendation, bg="#263033", fg="#9fb0ad", font=("Segoe UI", 10), wraplength=285, justify="left")
        self.action_detail.pack(anchor="w", fill="x", padx=12, pady=(0, 12))

        button_box = tk.Frame(self.recommendation, bg="#1d2426")
        button_box.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(button_box, text="Dispatch response unit", command=self.dispatch_response).pack(fill="x", pady=3)
        ttk.Button(button_box, text="Publish VMS warning", command=self.publish_vms_warning).pack(fill="x", pady=3)
        ttk.Button(button_box, text="Apply lane control", command=self.apply_lane_control).pack(fill="x", pady=3)

        self.location_panel = self.create_panel(right, "Risk-zone location")
        self.risk_location_label = tk.Label(
            self.location_panel,
            bg="#1d2426",
            fg="#eef5f4",
            font=("Segoe UI", 10, "bold"),
        )
        self.risk_location_label.pack(anchor="w", padx=12, pady=(8, 2))
        tk.Scale(
            self.location_panel,
            from_=2,
            to=23,
            orient="horizontal",
            resolution=0.5,
            variable=self.risk_km,
            command=self.update_risk_location,
            bg="#1d2426",
            fg="#eef5f4",
            troughcolor="#334145",
            highlightthickness=0,
            length=290,
        ).pack(fill="x", padx=12, pady=(0, 12))
        tk.Label(
            self.location_panel,
            text="Lane position",
            bg="#1d2426",
            fg="#9fb0ad",
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=12, pady=(0, 0))
        tk.Scale(
            self.location_panel,
            from_=1,
            to=4,
            orient="horizontal",
            resolution=0.1,
            variable=self.risk_lane,
            command=self.update_risk_location,
            bg="#1d2426",
            fg="#eef5f4",
            troughcolor="#334145",
            highlightthickness=0,
            length=290,
        ).pack(fill="x", padx=12, pady=(0, 12))
        tk.Label(
            self.location_panel,
            text="Tip: click or drag inside the highway lanes to move the circle.",
            bg="#1d2426",
            fg="#9fb0ad",
            wraplength=290,
            justify="left",
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=12, pady=(0, 12))

        self.robot_panel = self.create_panel(right, "Autonomous inspection rover")
        self.robot_info = tk.Label(self.robot_panel, bg="#1d2426", fg="#eef5f4", justify="left", font=("Consolas", 10))
        self.robot_info.pack(fill="x", padx=12, pady=(8, 8))
        self.camera = tk.Canvas(self.robot_panel, height=120, bg="#121819", highlightthickness=1, highlightbackground="#3b474a")
        self.camera.pack(fill="x", padx=12, pady=(0, 8))
        ttk.Button(self.robot_panel, text="Run AI inspection scan", command=self.run_scan).pack(fill="x", padx=12, pady=3)
        ttk.Button(self.robot_panel, text="Send rover to risk zone", command=self.send_to_risk_zone).pack(fill="x", padx=12, pady=3)
        ttk.Button(self.robot_panel, text="Toggle auto-scan", command=self.toggle_autoscan).pack(fill="x", padx=12, pady=3)
        ttk.Button(self.robot_panel, text="Return rover to base", command=self.return_to_base).pack(fill="x", padx=12, pady=(3, 12))

        self.explain_panel = self.create_panel(right, "How the code works")
        explain_text = (
            "1. Sense: scenario data simulates sensors.\n"
            "2. Think: formulas calculate risk and hazard confidence.\n"
            "3. Act: rover mission and operator buttons update the log.\n"
            "4. Loop: Tkinter after() redraws everything every 33 ms."
        )
        tk.Label(
            self.explain_panel,
            text=explain_text,
            bg="#1d2426",
            fg="#9fb0ad",
            justify="left",
            wraplength=300,
            font=("Segoe UI", 9),
        ).pack(fill="x", padx=12, pady=(8, 12))

        self.log_panel = self.create_panel(right, "AI incident log")
        self.log_list = tk.Listbox(
            self.log_panel,
            bg="#171d1f",
            fg="#eef5f4",
            selectbackground="#334145",
            highlightthickness=0,
            height=9,
            font=("Segoe UI", 9),
        )
        self.log_list.pack(fill="both", expand=True, padx=12, pady=(8, 12))

    def create_kpi(self, parent, label):
        frame = tk.Frame(parent, bg="#1d2426", highlightthickness=1, highlightbackground="#3b474a")
        frame.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Label(frame, text=label, bg="#1d2426", fg="#9fb0ad", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(8, 0))
        value = tk.Label(frame, text="--", bg="#1d2426", fg="#eef5f4", font=("Segoe UI", 19, "bold"))
        value.pack(anchor="w", padx=12, pady=(2, 8))
        return value

    def create_panel(self, parent, title):
        panel = tk.Frame(parent, bg="#1d2426", highlightthickness=1, highlightbackground="#3b474a")
        panel.pack(fill="x", pady=(0, 12))
        tk.Label(panel, text=title, bg="#1d2426", fg="#62c8f2", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        return panel

    def current_data(self):
        return SCENARIOS[self.scenario]

    def risk_score(self):
        data = self.current_data()
        score = (
            data["density"] * 0.38
            + data["weather"] * 0.27
            + data["anomaly"] * 0.48
            + max(0, 90 - data["speed"]) * 0.24
            + math.sin(self.tick / 34) * 4
        )
        return max(5, min(99, round(score)))

    def confidence_values(self):
        data = self.current_data()
        return {
            "Pavement defect": round(22 + data["anomaly"] * 0.46 + data["weather"] * 0.18 + abs(math.sin(self.tick / 25)) * 8),
            "Stopped object": round(18 + data["anomaly"] * 0.62 + abs(math.cos(self.tick / 31)) * 6),
            "Waterlogging": round(16 + data["weather"] * 0.72 + abs(math.sin(self.tick / 28)) * 8),
        }

    def update_scenario(self, name):
        self.scenario = name
        data = self.current_data()
        self.action_title.config(text=data["action"])
        self.action_detail.config(text=data["detail"])
        self.add_log("Scenario changed", data["incident"] or "Normal flow restored across the corridor.")

    def add_log(self, title, detail):
        stamp = time.strftime("%H:%M:%S")
        self.log_list.insert(0, f"{stamp} | {title}: {detail}")
        while self.log_list.size() > 9:
            self.log_list.delete(tk.END)

    def run_scan(self):
        self.inspections += 1
        self.robot["scan_pulse"] = 48
        confidence = self.confidence_values()
        top_label, top_value = max(confidence.items(), key=lambda item: item[1])
        if self.scenario == "Normal":
            detail = f"No major hazard found. Highest signal: {top_label} {top_value}%."
        else:
            detail = f"AI vision prioritizes {top_label.lower()} for review at {top_value}% confidence."
        self.add_log("Rover AI scan complete", detail)

    def toggle_autoscan(self):
        self.autoscan_enabled = not self.autoscan_enabled
        state = "enabled" if self.autoscan_enabled else "disabled"
        self.add_log("Auto-scan changed", f"Rover automatic inspection is now {state}.")

    def risk_x_position(self):
        return 80 + (self.risk_km.get() / 25) * 950

    def risk_y_position(self):
        return 130 + ((self.risk_lane.get() - 0.5) / 4) * 230

    def update_risk_location(self, _value=None):
        km = self.risk_km.get()
        lane = self.risk_lane.get()
        self.risk_location_label.config(text=f"Circle location: KM {km:.1f}, Lane {lane:.1f}")
        if self.robot_target is not None and not self.robot_returning:
            self.robot_target = self.risk_x_position()

    def start_risk_drag(self, event):
        if 130 <= event.y <= 360:
            self.dragging_risk_zone = True
            self.move_risk_zone_to(event.x, event.y)

    def drag_risk_zone(self, event):
        if self.dragging_risk_zone:
            self.move_risk_zone_to(event.x, event.y)

    def stop_risk_drag(self, _event):
        self.dragging_risk_zone = False

    def move_risk_zone_to(self, x, y):
        km = max(2, min(23, ((x - 80) / 950) * 25))
        lane = max(1, min(4, ((y - 130) / 230) * 4 + 0.5))
        self.risk_km.set(round(km * 2) / 2)
        self.risk_lane.set(round(lane, 1))
        self.update_risk_location()

    def send_to_risk_zone(self):
        self.robot_returning = False
        self.robot_target = self.risk_x_position()
        self.add_log("Mission assigned", f"Rover path planner moving to KM {self.risk_km.get():.1f} risk zone.")

    def return_to_base(self):
        self.robot_returning = True
        self.robot_target = None
        self.add_log("Rover return command", "Rover navigating back to the service base.")

    def update_robot(self):
        target = 80 if self.robot_returning else self.robot_target or 1030
        direction = 1 if target > self.robot["x"] else -1
        distance = abs(target - self.robot["x"])
        if distance > 2:
            self.robot["x"] += direction * 1.7
        elif self.robot_returning:
            self.robot_returning = False
            self.add_log("Rover docked", "Battery recharge and inspection data upload started.")
        elif self.robot_target is not None:
            self.robot_target = None
            self.robot["scan_pulse"] = 42
            self.add_log("Rover reached risk zone", "Local AI scan started near the hazard marker.")
        else:
            self.robot["x"] = 80

        data = self.current_data()
        self.robot["battery"] = max(24, self.robot["battery"] - 0.0025)
        self.robot["vision"] = round(58 + data["anomaly"] * 0.34 + abs(math.sin(self.tick / 23)) * 10)
        self.robot["scan_pulse"] = max(0, self.robot["scan_pulse"] - 1)

    def draw_highway(self):
        canvas = self.canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 900)
        height = max(canvas.winfo_height(), 430)

        canvas.create_rectangle(0, 0, width, height, fill="#151819", outline="")
        canvas.create_rectangle(0, 130, width, 360, fill="#273033", outline="")
        canvas.create_rectangle(0, 95, width, 124, fill="#202729", outline="")
        canvas.create_rectangle(0, 365, width, 396, fill="#202729", outline="")

        for lane in range(1, 4):
            y = 130 + lane * 57
            for x in range(0, width, 56):
                canvas.create_line(x, y, x + 28, y, fill="#d7ddda", width=2)

        self.draw_sensors(width)
        self.draw_vehicles(width)
        self.draw_risk_zone()
        self.draw_robot()

    def draw_sensors(self, width):
        for label, x_ratio in [("CCTV", 0.12), ("RWIS", 0.31), ("RSU", 0.52), ("Radar", 0.75), ("VMS", 0.91)]:
            x = width * x_ratio
            self.canvas.create_rectangle(x - 32, 62, x + 32, 100, fill="#1d2426", outline="#62c8f2", width=2)
            self.canvas.create_text(x, 82, text=label, fill="#eef5f4", font=("Segoe UI", 9))

    def draw_vehicles(self, width):
        data = self.current_data()
        for vehicle in self.vehicles:
            y = 145 + vehicle["lane"] * 57
            vehicle["x"] += vehicle["speed"] * (data["speed"] / 80)
            if vehicle["x"] > width + 50:
                vehicle["x"] = -70
            x = vehicle["x"]
            self.canvas.create_rectangle(x, y, x + 42, y + 22, fill=vehicle["color"], outline="")
            self.canvas.create_rectangle(x + 8, y + 4, x + 26, y + 10, fill="#111516", outline="")

    def draw_risk_zone(self):
        data = self.current_data()
        if not data["incident"]:
            return
        color = "#ff6f61" if self.scenario == "Incident" else "#f0bd58"
        x = self.risk_x_position()
        y = self.risk_y_position()
        label_y = min(350, y + 64)
        self.canvas.create_oval(x - 58, y - 48, x + 58, y + 48, outline=color, width=3)
        self.canvas.create_line(x, y - 48, x, y + 48, fill=color, dash=(5, 5))
        self.canvas.create_line(x - 58, y, x + 58, y, fill=color, dash=(5, 5))
        self.canvas.create_text(
            x,
            label_y,
            text=f"{data['incident']} | KM {self.risk_km.get():.1f}, Lane {self.risk_lane.get():.1f}",
            fill="#eef5f4",
            font=("Segoe UI", 10, "bold"),
        )

    def draw_robot(self):
        x = self.robot["x"]
        y = self.robot["y"]
        target = 80 if self.robot_returning else self.robot_target or 1030
        target_y = y + 14 if self.robot_returning or self.robot_target is None else self.risk_y_position()
        radius = 38 + abs(math.sin(self.tick / 8)) * 20 + self.robot["scan_pulse"]
        self.canvas.create_line(x + 21, y + 14, target + 20, target_y, fill="#55d691", dash=(8, 8), width=2)
        self.canvas.create_oval(x + 21 - radius, y + 14 - radius, x + 21 + radius, y + 14 + radius, outline="#55d691", width=2)
        self.canvas.create_rectangle(x, y, x + 45, y + 30, fill="#55d691", outline="")
        self.canvas.create_rectangle(x + 10, y + 7, x + 32, y + 16, fill="#111516", outline="")
        self.canvas.create_oval(x + 33, y + 6, x + 42, y + 15, fill="#62c8f2", outline="")
        self.canvas.create_text(x + 22, y - 9, text="ROVER", fill="#eef5f4", font=("Segoe UI", 9, "bold"))

    def draw_camera_feed(self):
        confidence = self.confidence_values()
        width = max(self.camera.winfo_width(), 260)
        self.camera.delete("all")
        self.camera.create_rectangle(0, 0, width, 120, fill="#121819", outline="")

        for gx in range(0, width, 24):
            self.camera.create_line(gx, 0, gx, 120, fill="#1d3034")
        for gy in range(0, 120, 24):
            self.camera.create_line(0, gy, width, gy, fill="#1d3034")

        self.camera.create_polygon(30, 112, width / 2 - 42, 24, width / 2 + 42, 24, width - 30, 112, fill="#273033", outline="#3b474a")
        scan_y = 8 + (self.tick * 2) % 104
        self.camera.create_line(0, scan_y, width, scan_y, fill="#55d691", width=2)

        if self.scenario == "Normal":
            self.camera.create_text(width / 2, 64, text="CLEAR ROAD", fill="#55d691", font=("Segoe UI", 11, "bold"))
            return

        defect = confidence["Pavement defect"]
        stopped = confidence["Stopped object"]
        water = confidence["Waterlogging"]
        self.camera.create_rectangle(width * 0.24, 68, width * 0.46, 96, outline="#f0bd58", width=2)
        self.camera.create_text(width * 0.35, 62, text=f"defect {defect}%", fill="#f0bd58", font=("Segoe UI", 8, "bold"))
        self.camera.create_rectangle(width * 0.58, 42, width * 0.82, 74, outline="#ff6f61", width=2)
        self.camera.create_text(width * 0.70, 36, text=f"object {stopped}%", fill="#ff6f61", font=("Segoe UI", 8, "bold"))
        self.camera.create_text(width * 0.50, 106, text=f"waterlogging {water}%", fill="#62c8f2", font=("Segoe UI", 8, "bold"))

    def update_labels(self):
        data = self.current_data()
        risk = self.risk_score()
        speed = round(data["speed"] + math.sin(self.tick / 18) * 3)
        detection = max(12, round(50 - risk / 2 + random.random() * 5))
        km = max(0, min(25, self.robot["x"] / 1100 * 25))
        confidence = self.confidence_values()

        self.clock_label.config(text=f"Live monitoring  {time.strftime('%H:%M')}")
        self.risk_location_label.config(text=f"Circle location: KM {self.risk_km.get():.1f}, Lane {self.risk_lane.get():.1f}")
        self.kpis["AI risk score"].config(text=f"{risk}")
        self.kpis["Avg. speed"].config(text=f"{speed} km/h")
        self.kpis["Detection time"].config(text=f"{detection}s")
        self.kpis["Robot inspections"].config(text=str(self.inspections))
        self.kpis["Robot battery"].config(text=f"{round(self.robot['battery'])}%")
        mission = "Return to base" if self.robot_returning else "Risk-zone mission" if self.robot_target else "Patrol KM 0-25"
        self.robot_info.config(
            text=(
                f"Mode: {'Returning' if self.robot_returning else 'Autonomous'}\n"
                f"Mission: {mission}\n"
                f"Auto-scan: {'ON' if self.autoscan_enabled else 'OFF'}\n"
                f"Location: KM {km:.1f}\n"
                f"AI vision: {self.robot['vision']}%\n"
                f"Pavement defect: {confidence['Pavement defect']}%\n"
                f"Stopped object: {confidence['Stopped object']}%\n"
                f"Waterlogging: {confidence['Waterlogging']}%"
            )
        )

    def animate(self):
        self.tick += 1
        self.update_robot()
        self.draw_highway()
        self.draw_camera_feed()
        self.update_labels()
        if self.autoscan_enabled and self.tick - self.last_autoscan_tick > 420 and self.risk_score() >= 60:
            self.last_autoscan_tick = self.tick
            self.run_scan()
        if self.tick % 260 == 0:
            data = self.current_data()
            self.add_log("AI model refresh", data["incident"] or "No abnormal pattern detected.")
        self.root.after(33, self.animate)


def main():
    root = tk.Tk()
    HighwayAIApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
