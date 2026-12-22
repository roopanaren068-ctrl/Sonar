import math
import threading
import tkinter as tk
import serial

# --- CONFIGURATION ---
PORT = "COM6"  # Change to your Arduino COM port (e.g., 'COM4' or '/dev/ttyUSB0')
BAUD = 9600

# Try connecting to Arduino, fallback to simulation mode if not connected
try:
  ser = serial.Serial(PORT, BAUD, timeout=1)
except Exception:
  ser = None


class RadarApp:

  def __init__(self, root):
    self.root = root
    self.root.title("Arduino Ultrasonic Radar - Python GUI")
    self.root.geometry("900x680")  # <--- FIXED HERE (used 'x' instead of ',')
    self.root.configure(bg="#0b0f19")

    self.current_angle = 0
    self.current_distance = 0
    self.detected_objects = {}  # Stores angle: distance for plotting targets

    # Top Title & Stats Panel
    title_label = tk.Label(
        root,
        text="ULTRASONIC RADAR SYSTEM (Python + Tkinter)",
        fg="#00ff66",
        bg="#0b0f19",
        font=("Consolas", 16, "bold"),
    )
    title_label.pack(pady=10)

    info_frame = tk.Frame(root, bg="#0b0f19")
    info_frame.pack(pady=5)

    self.angle_label = tk.Label(
        info_frame,
        text="Angle: 0°",
        fg="#00ff66",
        bg="#0b0f19",
        font=("Consolas", 13, "bold"),
    )
    self.angle_label.pack(side=tk.LEFT, padx=30)

    self.dist_label = tk.Label(
        info_frame,
        text="Distance: 0 cm",
        fg="#00ff66",
        bg="#0b0f19",
        font=("Consolas", 13, "bold"),
    )
    self.dist_label.pack(side=tk.RIGHT, padx=30)

    # Canvas for Radar Screen
    self.canvas_width = 840
    self.canvas_height = 500
    self.canvas = tk.Canvas(
        root,
        width=self.canvas_width,
        height=self.canvas_height,
        bg="#000000",
        highlightthickness=0,
    )
    self.canvas.pack(pady=10)

    # Center origin of the radar (bottom middle)
    self.cx = self.canvas_width // 2
    self.cy = self.canvas_height - 30

    # Start serial reading thread
    self.running = True
    if ser:
      self.thread = threading.Thread(target=self.read_serial)
      self.thread.daemon = True
      self.thread.start()
    else:
      self.angle_label.config(
          text="Status: Serial Port Disconnected (Simulating Mode)"
      )
      self.thread = threading.Thread(target=self.simulate_data)
      self.thread.daemon = True
      self.thread.start()

    # Start canvas refresh loop
    self.update_radar_display()

  def read_serial(self):
    while self.running:
      try:
        if ser and ser.in_waiting:
          line = ser.readline().decode("utf-8").strip()
          if "," in line:
            parts = line.split(",")
            angle_val = float(parts[0])
            dist_val = float(parts[1])
            self.current_angle = angle_val
            self.current_distance = dist_val

            # Store target if within valid radar range (< 100cm)
            if 0 < dist_val < 100:
              self.detected_objects[angle_val] = dist_val
            elif angle_val in self.detected_objects:
              del self.detected_objects[angle_val]
      except Exception as e:
        print("Error reading serial:", e)

  def simulate_data(self):
    import time

    angle = 15
    direction = 1
    while self.running:
      self.current_angle = angle
      self.current_distance = 35.0 if (70 < angle < 110) else 150.0
      if self.current_distance < 100:
        self.detected_objects[angle] = self.current_distance
      elif angle in self.detected_objects:
        del self.detected_objects[angle]

      angle += direction * 3
      if angle >= 165 or angle <= 15:
        direction *= -1
      time.sleep(0.03)

  def update_radar_display(self):
    # Clear previous frame elements
    self.canvas.delete("radar_item")

    # Update info text
    self.angle_label.config(text=f"Angle: {int(self.current_angle)}°")
    self.dist_label.config(text=f"Distance: {self.current_distance:.1f} cm")

    max_radius = 400

    # Draw radar distance rings
    for r in [100, 200, 300, 400]:
      self.canvas.create_arc(
          self.cx - r,
          self.cy - r,
          self.cx + r,
          self.cy + r,
          start=0,
          extent=180,
          style=tk.ARC,
          outline="#003311",
          width=2,
          tags="radar_item",
      )

    # Draw angle grid lines
    for ang in range(30, 180, 30):
      rad = math.radians(ang)
      x = self.cx + max_radius * math.cos(rad)
      y = self.cy - max_radius * math.sin(rad)
      self.canvas.create_line(
          self.cx,
          self.cy,
          x,
          y,
          fill="#003311",
          width=1,
          tags="radar_item",
      )
      # Angle labels
      tx = self.cx + (max_radius + 20) * math.cos(rad)
      ty = self.cy - (max_radius + 20) * math.sin(rad)
      self.canvas.create_text(
          tx,
          ty,
          text=f"{ang}°",
          fill="#00aa44",
          font=("Consolas", 9),
          tags="radar_item",
      )

    # Draw active radar sweeping line
    sweep_rad = math.radians(self.current_angle)
    sx = self.cx + max_radius * math.cos(sweep_rad)
    sy = self.cy - max_radius * math.sin(sweep_rad)
    self.canvas.create_line(
        self.cx,
        self.cy,
        sx,
        sy,
        fill="#00ff66",
        width=3,
        tags="radar_item",
      )

    # Draw detected obstacle targets (red points)
    scale_factor = 4.0  # Pixels per centimeter ratio
    for ang, dist in list(self.detected_objects.items()):
      if dist <= 100:
        d_pix = dist * scale_factor
        obj_rad = math.radians(ang)
        ox = self.cx + d_pix * math.cos(obj_rad)
        oy = self.cy - d_pix * math.sin(obj_rad)
        self.canvas.create_oval(
            ox - 5,
            oy - 5,
            ox + 5,
            oy + 5,
            fill="red",
            outline="orange",
            tags="radar_item",
        )

    # Loop frame update (~30 FPS)
    self.root.after(30, self.update_radar_display)

  def on_closing(self):
    self.running = False
    if ser:
      ser.close()
    self.root.destroy()


if __name__ == "__main__":
  root = tk.Tk()
  app = RadarApp(root)
  root.protocol("WM_DELETE_WINDOW", app.on_closing)
  root.mainloop()