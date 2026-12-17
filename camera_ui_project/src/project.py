import cv2
import customtkinter as ctk
import time
import os
import math
import winsound
from collections import deque
from smart_camera_ui import SmartCameraUI
from PIL import Image, ImageTk

from detector import YoloDetector
from telegram_alert import send_telegram_photo
from object_tracker import ObjectTracker
from alert_manager import AlertManager

class SmartCameraApp:

    def __init__(self, root):

        self.root = root
        self.root.title("Smart Object Monitoring Camera")
        self.root.geometry("900x600")

        # ---------------- UI ----------------
        self.ui = SmartCameraUI(root, app=self)
        self.video_label = self.ui.video_label
        self.select_btn = self.ui.select_btn

        self.video_label.bind("<Button-1>", self.on_click)
        self.select_btn.configure(command=self.enable_selection)

        # ---------------- Camera ----------------
        self.cap = cv2.VideoCapture(0)

        if not self.cap.isOpened():
            raise RuntimeError("Camera not accessible")

        # ---------------- YOLO ----------------
        self.detector = YoloDetector("models/yolov8n.pt")

        # ---------------- State ----------------
        self.running = True
        self.current_frame = None
        self.detected_objects = []

        self.selected_class = None
        self.object_center = None
        self.initial_center = None
        self.radius = 0
        self.frame_count = 0

        self.tracker = ObjectTracker()
        self.alert_manager = AlertManager(self)
        self.last_face_check = 0


        self.logs_dir = "camera_ui_project/intruder_logs"
        os.makedirs(self.logs_dir, exist_ok=True)

        self.faces_dir = "assets/captured_faces"
        os.makedirs(self.faces_dir, exist_ok=True)

        self.last_face_check = 0
        self.event_snapshots = deque(maxlen=5)

        self.last_alert_time = 0
        self.ALERT_COOLDOWN = 15

        self.update_video()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # VIDEO LOOP 
    def update_video(self):

        if not self.running:
            return

        try:
            # Update radius from slider
            if self.ui.radius_slider:
                self.radius = int(self.ui.radius_slider.get())

            # Read frame
            ret, frame = self.cap.read()
            if not ret:
                self.root.after(30, self.update_video)
                return

            w = self.video_label.winfo_width() or 800
            h = self.video_label.winfo_height() or 450
            self.current_frame = cv2.resize(frame, (w, h))
            display = self.current_frame.copy()

            # ---------------- YOLO Detection ----------------
            self.frame_count += 1
            current_time = time.time()

            if not hasattr(self, "prev_fps_time"):
                self.prev_fps_time = current_time

            fps = int(1 / max(current_time - self.prev_fps_time, 0.001))
            self.prev_fps_time = current_time

            if self.frame_count % 2 == 0:
                self.detected_objects = self.detector.detect(
                    self.current_frame
                )

            for obj in self.detected_objects:
                x1, y1, x2, y2 = obj["bbox"]
                name = obj["class"]

                # Skip drawing the selected object; tracker will draw it
                if self.tracker.active and name == self.selected_class:
                    continue
                
                # CASE 1: No monitoring active → show all non-person objects
                if not (self.selected_class and self.radius):
                    if name != "person":
                        color = (0, 255, 0)

                        cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(
                            display,
                            name,
                            (x1, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,
                            color,
                            2
                        )

                # CASE 2: Monitoring active → show only persons inside radius
                else:
                    if name == "person" and self.initial_center:
                        cx = (x1 + x2) // 2
                        cy = (y1 + y2) // 2

                        dist = math.hypot(
                            cx - self.initial_center[0],
                            cy - self.initial_center[1]
                        )

                        if dist <= self.radius:
                            color = (0, 0, 255)

                            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                            cv2.putText(
                                display,
                                "Person",
                                (x1, y1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                color,
                                2
                            )

            # ---------------- Lost Object Check ----------------

            if (
                self.selected_class
                and self.tracker.active
                and not any(
                    obj["class"] == self.selected_class
                    for obj in self.detected_objects
                )
            ):
                self.alert_manager.send_alert("⚠ Monitored object lost!", send_photo=True)
                self.reset_tracking()

              
            # ---------------- Person-based alert + auto-save ----------------
            if self.selected_class and self.object_center and self.initial_center and self.radius:
                dist = math.hypot(self.object_center[0] - self.initial_center[0],
                                  self.object_center[1] - self.initial_center[1])

                # Object moved outside radius
                if dist > self.radius and self.alert_manager.can_send_alert():
                    self.ui.flash_alert(f"⚠ {self.selected_class} moved outside radius")
                    if time.time() - self.last_alert_time > self.ALERT_COOLDOWN:
                        self.alert_manager.send_alert(f"⚠ {self.selected_class} is not present in the desired location. Object has been removed")
                        self.last_alert_time = time.time()

                # ---------------- Person inside radius (alert + save + Telegram) ----------------
                for obj in self.detected_objects:
                    if obj['class'] == "person" and self.initial_center:
                    
                        x1, y1, x2, y2 = obj['bbox']
                        cx, cy = (x1 + x2)//2, (y1 + y2)//2
                
                        face_dist = math.hypot(cx - self.initial_center[0], cy - self.initial_center[1])
                
                        if face_dist <= self.radius and self.alert_manager.can_send_alert():
                        
                            # 1️⃣ Flash UI alert
                            self.ui.flash_alert("⚠️ Person detected inside Alert zone!")
                            winsound.Beep(1200, 400)
                
                            # 2️⃣ Save snapshot to intruder_logs
                            os.makedirs(self.logs_dir, exist_ok=True)
                            timestamp = int(time.time())
                            filename = os.path.join(self.logs_dir, f"person_inside_{timestamp}.jpg")
                
                            if self.current_frame is not None:
                                cv2.imwrite(filename, self.current_frame)
                                print(f"[INFO] Saved snapshot: {filename}")
                            else:
                                print("[WARN] current_frame is None, image not saved")
                
                            # 3️⃣ Send snapshot to Telegram
                            if self.current_frame is not None:
                                send_telegram_photo(self.current_frame, "⚠️ Person detected inside Alert zone!")
                
                            # 4️⃣ Reset cooldown
                            self.last_alert_time = time.time()
                            thumb = cv2.resize(self.current_frame, (160, 120))
                            self.event_snapshots.append(
                                (thumb, time.strftime("%H:%M:%S"), "Person")
                            )
                
            # ---------------- Tracker ----------------
            if self.tracker.active:
                success, track_box, radius_violated = self.tracker.update(
                    self.current_frame,
                    self.radius
                )

                if success:
                    x, y, w, h = track_box

                    cx = x + w // 2
                    cy = y + h // 2

                    self.object_center = (cx, cy)
                    self.initial_center = self.tracker.initial_center

                    if self.initial_center and self.radius:


                        overlay = display.copy()

                        cv2.circle(
                            overlay,
                            self.initial_center,
                            self.radius,
                            (0, 255, 255),
                            -1
                        )

                        cv2.addWeighted(
                            overlay,
                            0.15,
                            display,
                            0.85,
                            0,
                            display
                        )

                        cv2.circle(
                            display,
                            self.initial_center,
                            self.radius,
                            (0, 255, 255),
                            2
                        )

                        cv2.putText(
                            display,
                            f"Radius: {self.radius}px",
                            (
                                self.initial_center[0] - 50,
                                self.initial_center[1] - self.radius - 10
                            ),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,
                            (0, 255, 255),
                            2
                        )

                    cv2.rectangle(
                        display,
                        (x, y),
                        (x + w, y + h),
                        (0, 255, 255),
                        2
                    )

                    if self.selected_class:
                        cv2.putText(
                            display,
                            self.selected_class,
                            (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 255, 255),
                            2
                        )

                    if radius_violated:
                         self.alert_manager.handle_object_moved_alert()

                else:
                     self.ui.flash_alert("Object lost. Attempting recovery...")

                     recovered = False

                     for det in self.detected_objects:
                         if det["class"] == self.selected_class:
                             x1, y1, x2, y2 = det["bbox"]

                             self.tracker.start(
                                 self.current_frame,
                                 (x1, y1, x2, y2)
                             )

                             self.ui.add_log("Object re-detected")
                             recovered = True
                             break
                            
                     if not recovered:
                         self.alert_manager.send_alert(
                             "⚠ Monitored object lost!",
                             send_photo=True
                         )
                         self.reset_tracking()
           
            
            # ---------------- Display ----------------
            self.draw_event_snapshots(display)
            img = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(display, cv2.COLOR_BGR2RGB)))
            self.ui.status_var.set(
                f"Camera: ON | Detection: ACTIVE | "
                f"Tracker: {'LOCKED' if self.tracker.active else 'NONE'} | "
                f"FPS: {fps}"
            )
            self.video_label.configure(image=img)
            self.video_label.image = img

        except Exception as e:
            print(f"[ERROR] Frame processing failed: {e}")


        self.root.after(60, self.update_video)

    # OBJECT SELECTION

    def enable_selection(self):
        self.ui.flash_alert("Click on any detected object to start monitoring")
        self.reset_tracking()

    def on_click(self, event):

        if self.current_frame is None:
            return
        x = int(event.x * self.current_frame.shape[1] / self.video_label.winfo_width())
        y = int(event.y * self.current_frame.shape[0] / self.video_label.winfo_height())

        # Check which detected object contains the click
        for obj in self.detected_objects:
            x1, y1, x2, y2 = obj['bbox']
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.selected_class = obj['class']
                self.initial_center = ((x1 + x2)//2, (y1 + y2)//2)
                self.object_center = self.initial_center

                # Start tracker
                self.tracker.start(self.current_frame, (x1, y1, x2, y2))
                self.ui.flash_alert(f"Tracking: {self.selected_class}")
                self.ui.set_tracking_active(self.selected_class)
                return

      
        self.ui.flash_alert("Click inside a detected object to select it")

    def reset_tracking(self):
        self.tracker.reset()
        self.ui.set_tracking_inactive()

        self.selected_class = None
        self.object_center = None
        self.initial_center = None

        self.ui.add_log("Tracking reset")

    def draw_event_snapshots(self, display):
        for idx, (img, ts, name) in enumerate(self.event_snapshots):
            x = 10
            y = 10 + idx * 130

            if y + 120 <= display.shape[0] and x + 160 <= display.shape[1]:
                display[y:y+120, x:x+160] = img

            cv2.putText(
                display,
                f"{name} {ts}",
                (x, y + 115),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 255, 255),
                1
            )    

    def on_close(self):

        self.running = False

        if self.cap.isOpened():
            self.cap.release()

        cv2.destroyAllWindows()
        self.root.destroy()

# RUN APP

if __name__ == "__main__":

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()

    app = SmartCameraApp(root)

    root.mainloop()
