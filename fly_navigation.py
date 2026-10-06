"""Run: python fly_navigation.py; smoke test: python fly_navigation.py --headless.

Educational navigation baseline, not a connectome or biological brain model.
Only the Python standard library is required; the GUI additionally needs Tk.
"""

import argparse
import math
import random

WIDTH, HEIGHT = 900, 600
RADIUS = 9
SENSOR_RANGE = 110
ANGLES = (-0.85, 0.0, 0.85)
OBSTACLES = ((260, 185, 55), (460, 380, 65), (650, 180, 50))
# User-reported one-second trials, FlyWire v630 / Shiu model, 2026-10-06.
# (food label, artificial stimulation Hz, measured MN9 spikes/s)
FOOD_SETTINGS = (("No sugar", 0, 0), ("Lower sugar", 75, 57),
                 ("Higher sugar", 150, 80))


def clamp(value, low, high):
    return max(low, min(high, value))


class World:
    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        self.x, self.y, self.heading = 100.0, 300.0, 0.0
        self.food = self.place_food()
        self.collected = self.collisions = self.steps = 0
        self.food_setting = 2
        self.contact_ticks = 0
        self.contact_setting = None
        self.last_contact = None

    def select_food(self, setting):
        if setting not in range(len(FOOD_SETTINGS)):
            raise ValueError("Food setting must be 0, 1, or 2")
        self.food_setting = setting

    def free(self, x, y, margin=RADIUS):
        return (margin <= x <= WIDTH - margin
                and margin <= y <= HEIGHT - margin
                and all(math.hypot(x - ox, y - oy) > radius + margin
                        for ox, oy, radius in OBSTACLES))

    def place_food(self):
        for _ in range(10000):
            x, y = self.rng.uniform(30, WIDTH - 30), self.rng.uniform(30, HEIGHT - 30)
            if self.free(x, y, 30) and math.hypot(x - self.x, y - self.y) > 80:
                return x, y
        raise RuntimeError("Could not find a free food location")

    def sensors(self):
        readings = []
        for offset in ANGLES:
            angle = self.heading + offset
            distance = SENSOR_RANGE
            for d in range(2, SENSOR_RANGE + 1, 2):
                if not self.free(self.x + d * math.cos(angle),
                                 self.y + d * math.sin(angle)):
                    distance = d
                    break
            readings.append(distance / SENSOR_RANGE)
        return readings

    def step(self, dt=1 / 60):
        """Fixed simulation timestep; controller has direct access to food bearing."""
        if self.contact_ticks:
            self.steps += 1
            self.contact_ticks -= 1
            if not self.contact_ticks:
                self.food = self.place_food()
                self.contact_setting = None
            return
        left, front, right = self.sensors()
        target = math.atan2(self.food[1] - self.y, self.food[0] - self.x)
        error = math.atan2(math.sin(target - self.heading),
                           math.cos(target - self.heading))
        turn = clamp(2.5 * error, -3.0, 3.0)
        if min(left, front, right) < 0.65:
            turn += 5.0 * (right - left)
        if front < 0.4:
            turn = 3.8 if right >= left else -3.8
        self.heading = (self.heading + clamp(turn, -4, 4) * dt) % math.tau
        speed = 85 * clamp(front, 0.12, 1)
        x = self.x + speed * math.cos(self.heading) * dt
        y = self.y + speed * math.sin(self.heading) * dt
        if self.free(x, y):
            self.x, self.y = x, y
        else:
            self.collisions += 1
            self.heading = (self.heading + 0.35) % math.tau
        self.steps += 1
        if math.hypot(self.x - self.food[0], self.y - self.food[1]) < 20:
            self.collected += 1
            self.contact_setting = self.food_setting
            self.last_contact = self.food_setting
            self.contact_ticks = max(1, round(1 / dt))


def run_gui(seed):
    try:
        import tkinter as tk
    except ImportError as exc:
        raise SystemExit("Tk is required for the window. Install Python with Tk support, "
                         "or run with --headless.") from exc
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise SystemExit("A desktop display is required. Try --headless on a server.") from exc
    root.title("FruitFly | recorded feeding response")
    world = World(seed)
    paused = False
    status = tk.StringVar()
    tk.Label(root, text="FRUIT-FLY NAVIGATION · Rule-based prototype, not a brain simulation",
             bg="#101827", fg="#e2e8f0", pady=12).pack(fill="x")
    tk.Label(root, text="Recorded neural-response playback · Measured rates only · No live brain model",
             bg="#101827", fg="#fbbf24", pady=6).pack(fill="x")
    controls = tk.Frame(root, bg="#101827")
    controls.pack(fill="x")
    selection = tk.IntVar(value=world.food_setting)
    for number, (label, stimulus, rate) in enumerate(FOOD_SETTINGS):
        tk.Radiobutton(controls, text=f"{number+1}: {label} ({stimulus} Hz input)",
                       variable=selection, value=number,
                       command=lambda: world.select_food(selection.get()),
                       bg="#101827", fg="#e2e8f0", selectcolor="#334155",
                       activebackground="#334155", activeforeground="white").pack(side="left", padx=12)
    feeding = tk.StringVar()
    tk.Label(root, textvariable=feeding, bg="#101827", fg="#86efac", pady=8).pack(fill="x")
    meter = tk.Canvas(root, width=WIDTH, height=22, bg="#1e293b", highlightthickness=0)
    meter.pack()
    tk.Label(root, text="MN9 meter: 0–80 spikes/s (observed range, not a biological maximum). "
             "Food labels are not calibrated concentrations.",
             bg="#101827", fg="#94a3b8", pady=5).pack(fill="x")
    canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#101827", highlightthickness=0)
    canvas.pack()
    tk.Label(root, textvariable=status, bg="#101827", fg="#cbd5e1", pady=10).pack(fill="x")

    def toggle(event=None):
        nonlocal paused
        paused = not paused

    def reset(event=None):
        nonlocal world
        world = World(seed)
        world.select_food(selection.get())

    def choose(number):
        selection.set(number)
        world.select_food(number)

    for number in range(3):
        root.bind(str(number + 1), lambda event, n=number: choose(n))

    root.bind("<space>", toggle)
    root.bind("r", reset)
    root.bind("R", reset)

    def frame():
        if not paused:
            world.step()
        canvas.delete("all")
        for x, y, radius in OBSTACLES:
            canvas.create_oval(x-radius, y-radius, x+radius, y+radius,
                               fill="#334155", outline="#64748b", width=2)
        fx, fy = world.food
        canvas.create_oval(fx-8, fy-8, fx+8, fy+8, fill="#4ade80", outline="")
        shown_setting = world.contact_setting if world.contact_ticks else world.food_setting
        canvas.create_text(fx, fy-20, text=FOOD_SETTINGS[shown_setting][0].upper(), fill="#86efac")
        meter.delete("all")
        if world.contact_ticks:
            label, stimulus, rate = FOOD_SETTINGS[world.contact_setting]
            meter.create_rectangle(0, 0, WIDTH * rate / 80, 22, fill="#4ade80", outline="")
            feeding.set(f"FOOD CONTACT · {label} · Recorded MN9: {rate} spikes/s "
                        f"at {stimulus} Hz input · Next target uses selected setting")
        else:
            last = "None yet" if world.last_contact is None else (
                f"{FOOD_SETTINGS[world.last_contact][0]} → "
                f"{FOOD_SETTINGS[world.last_contact][2]} spikes/s")
            feeding.set(f"Seeking food · MN9 playback inactive · Last contact: {last}")
        for offset, fraction in zip(ANGLES, world.sensors()):
            angle = world.heading + offset
            canvas.create_line(world.x, world.y,
                               world.x + fraction*SENSOR_RANGE*math.cos(angle),
                               world.y + fraction*SENSOR_RANGE*math.sin(angle),
                               fill="#f59e0b" if fraction < 0.65 else "#38bdf8", dash=(4, 4))
        points = []
        for offset, length in ((0, 14), (2.5, 10), (-2.5, 10)):
            points.extend((world.x + length*math.cos(world.heading+offset),
                           world.y + length*math.sin(world.heading+offset)))
        canvas.create_polygon(*points, fill="#f8fafc", outline="#38bdf8")
        status.set(f"Food contacts: {world.collected}    Blocked steps: {world.collisions}    "
                   f"Simulated time: {world.steps / 60:.1f}s    "
                   f"SPACE: pause/resume   R: reset   {'PAUSED' if paused else ''}")
        root.after(16, frame)

    frame()
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--steps", type=int, default=12000)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps must be positive")
    if args.headless:
        world = World(args.seed)
        for _ in range(args.steps):
            world.step()
            assert world.free(world.x, world.y), "Fly crossed a wall or obstacle"
        print(f"seed={args.seed} steps={world.steps} food={world.collected} "
              f"blocked_steps={world.collisions}")
    else:
        run_gui(args.seed)


if __name__ == "__main__":
    main()
