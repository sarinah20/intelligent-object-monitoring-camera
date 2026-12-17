import cv2
import customtkinter as ctk
import tkinter as tk
from tkinter import scrolledtext, simpledialog
from PIL import Image, ImageTk
import time
import winsound
from plyer import notification
import os
from collections import deque


class SmartCameraUI:
    def __init__(self, root, width=800, height=450, app=None):
        self.app = app
        self.root = root
        self.width = width
        self.height = height
        
        # ------------------- Theme -------------------
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ------------------- Layout -------------------
        root.grid_rowconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=0)
        root.grid_columnconfigure(0, weight=3)
        root.grid_columnconfigure(1, weight=1)

        self.left_frame = ctk.CTkFrame(root)
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.right_frame = ctk.CTkFrame(root)
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        self.bottom_frame = ctk.CTkFrame(root, height=40)
        self.bottom_frame.grid(row=1, column=0, columnspan=2, sticky="we", padx=5, pady=5)

        self.left_frame.grid_rowconfigure(1, weight=1)
        self.left_frame.grid_rowconfigure(2, weight=0)
        self.left_frame.grid_columnconfigure(0, weight=1)

        # ------------------- Alert label & video -------------------
        self.alert_label = ctk.CTkLabel(
            self.left_frame,
            text="System Ready",
            height=40,
            corner_radius=8,
            fg_color="#1f1f1f",
            font=("Segoe UI",16,"bold"),
            text_color="#00ff88"
        )
        self.alert_label.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        self.tracking_status = ctk.CTkLabel(
            self.left_frame,
            text="⚪ No Object Selected",
            height=30,
            corner_radius=8,
            fg_color="#202020",
            font=("Segoe UI", 13, "bold")
        )

        self.tracking_status.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=5,
            pady=(0,5)
        )

        self.video_frame = ctk.CTkFrame(
            self.left_frame,
            corner_radius=12
        )

        self.video_frame.grid_rowconfigure(0, weight=1)
        self.video_frame.grid_columnconfigure(0, weight=1)

        self.video_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.video_label = tk.Label(
            self.video_frame,
            bd=0,
            bg="black"
        )

        self.video_label.pack(
            fill="both",
            expand=True,
            padx=3,
            pady=3
        )

        # ------------------- Control buttons section-------------------
        ctk.CTkLabel(
            self.right_frame,
            text="CAMERA CONTROLS",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(10,5))

        button_style = {
            "width": 220,
            "height": 40,
            "corner_radius": 10,
            "font": ("Segoe UI", 14, "bold")
        }

        self.start_btn = ctk.CTkButton(
            self.right_frame,
            text="📷 Camera Running",
            state="disabled",
            command=lambda: self.app.start_camera() if self.app else None,
            **button_style
        )

        self.select_btn = ctk.CTkButton(
            self.right_frame,
            text="🎯 Select Object",
            command=lambda: self.app.enable_selection() if self.app else None,
            **button_style
        )

        self.reset_btn = ctk.CTkButton(
            self.right_frame,
            text="🔄 Reset Tracking",
            command=lambda: self.app.reset_tracking() if self.app else None,
            **button_style
        )

    

        for btn in [
            self.start_btn,
            self.select_btn,
            self.reset_btn,
        
        ]:
            btn.pack(pady=6)

        
        # ------------------- Event log -------------------
        ctk.CTkLabel(
            self.right_frame,
            text="EVENT LOG",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(15,5))
        self.log_box = ctk.CTkTextbox(
            self.right_frame,
            height=180,
            corner_radius=8,
            font=("Consolas",11)
        )
        self.log_box.pack(side="bottom", fill="x", pady=10)
        self.log_box.insert("end", "EVENT LOG:\n")
        self.log_box.configure(state="disabled")

        # ------------------- Alerts / notifications -------------------
        ctk.CTkLabel(self.right_frame, text="Alerts / Notifications", font=("Segoe UI", 13, "bold")).pack(pady=6)
        

        # ------------------- Status bar -------------------
        self.status_var = tk.StringVar()
        self.status_var.set("Camera: OFF | Detection: INACTIVE | Tracker: NONE | Faces Loaded: 0 | FPS: 0")
        self.status_label = ctk.CTkLabel(
            self.bottom_frame,
            textvariable=self.status_var,
            anchor="w",
            height=30,
            font=("Consolas", 12, "bold")
        )
        self.status_label.pack(fill="both", padx=10)

        # ------------------- Settings -------------------
        ctk.CTkLabel(
            self.right_frame,
            text="MONITOR SETTINGS",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(15,5))

        # Radius slider
        self.radius_slider = ctk.CTkSlider(
            self.right_frame,
            from_=50,
            to=500,
            command=self.update_radius_display
        )
        self.radius_slider.set(100)
        self.radius_slider.pack(pady=4)

        self.radius_value_label = ctk.CTkLabel(self.right_frame, text=f"Radius: {int(self.radius_slider.get())} px")
        self.radius_value_label.pack()
        self.radius_slider.bind("<ButtonRelease-1>", self.update_radius_display)
        self.radius = int(self.radius_slider.get())

        # Draw tick labels after rendering
        def draw_slider_labels():
            slider_y = self.radius_slider.winfo_y()
            slider_h = self.radius_slider.winfo_height()
            for val in [100, 150, 200]:
                tk.Label(self.right_frame, text=str(val), fg="white", bg="#1e1e1e").place(
                    x=185,
                    y=slider_y + (500 - val) * slider_h / 450
                )
        self.root.after(100, draw_slider_labels)


        # Alert toggle
        self.alert_toggle_var = tk.IntVar(value=1)
        self.alert_checkbox = ctk.CTkCheckBox(self.right_frame, text="Enable Alerts", variable=self.alert_toggle_var)
        self.alert_checkbox.pack(pady=8)

        # Tracking paths
        self.path_points = deque(maxlen=20)
        self.track_ids = {}
        
        # Logs directory
        os.makedirs("logs", exist_ok=True)
        self.log_file = "logs/events.log"

        # Time tracking
        self.prev_time = time.time()
        self.last_photo_time = 0
        

    # ------------------- Update radius label -------------------
    def update_radius_display(self, event=None):
        new_radius = int(self.radius_slider.get())
        if new_radius != self.radius:
            self.radius = new_radius
            self.radius_value_label.configure(text=f"Radius: {self.radius} px")
            self.flash_alert(f"Monitoring radius set to {self.radius}px")

    # ------------------- Update video frame -------------------
    def update_frame(self, frame, tracking_info=None, faces_info=None):
        h = self.video_label.winfo_height()
        w = self.video_label.winfo_width()
        if h > 0 and w > 0:
            frame = cv2.resize(frame, (w, h))

        fps = 1 / (time.time() - self.prev_time)
        self.prev_time = time.time()
        ts = time.strftime("%H:%M:%S")
        cv2.putText(frame, f"FPS: {int(fps)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"SMART CAMERA v1.0", (10, h - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        cv2.putText(frame, f"YOLOv8 Detection | Time: {ts}", (10, h - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

        # Draw tracking info
        if tracking_info and len(tracking_info) == 8:
            x, y, w_box, h_box, cls_name, cx, cy, radius = tracking_info
            color = (0, 255, 0)
            dist = int(((cx - w//2)**2 + (cy - h//2)**2)**0.5)
            if radius and dist > radius:
                color = (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + w_box, y + h_box), color, 2)
            cv2.circle(frame, (cx, cy), 5, (255, 0, 0), -1)
            if radius:
                cv2.circle(frame, (cx, cy), radius, (255, 255, 0), 2)
            self.path_points.append((cx, cy))
            for i in range(1, len(self.path_points)):
                cv2.line(frame, self.path_points[i-1], self.path_points[i], color, 2)

        # Draw faces info
        if faces_info:
            for f in faces_info:
                if len(f) < 6:
                    continue
                fx, fy, fw, fh, name, conf = f
                color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), color, 2)
                cv2.putText(frame, f"{name} | {conf:.2f}", (fx, fy - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        # Display
        img = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        self.video_label.configure(image=img)
        self.video_label.image = img

        status_text = f"Camera: ON | Detection: ACTIVE | Tracker: {'LOCKED' if tracking_info else 'NONE'} | Faces Loaded: {len(faces_info) if faces_info else 0} | FPS: {int(fps)}"
        self.status_var.set(status_text)

    # ------------------- Alerts / Logging -------------------
    def alert(self, msg, sound_type="alert"):
        ts = time.strftime("%H:%M:%S")
        full_msg = f"[{ts}] {msg}\n"
        self.alert_box.configure(state='normal')
        self.alert_box.insert(tk.END, full_msg)
        self.alert_box.see(tk.END)
        self.alert_box.configure(state='disabled')
        if sound_type == "alert":
            winsound.Beep(1200, 600)
        elif sound_type == "warning":
            winsound.Beep(1000, 400)
        if self.alert_toggle_var.get():
            notification.notify(title="Smart Camera Alert", message=msg, timeout=4)
        with open(self.log_file, "a") as f:
            f.write(full_msg)
        if float(self.alert_box.index('end')) > 50:
            self.alert_box.delete('1.0','2.0')

    def add_log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{time.strftime('%H:%M:%S')} - {message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def flash_alert(self, message, duration=2000):

        color = "#00ff88"
    
        if "⚠" in message:
            color = "#ff4444"
    
        elif "Tracking" in message:
            color = "#00aaff"
    
        self.alert_label.configure(
            text=message,
            text_color=color
        )
    
        self.alert_label.after(
            duration,
            lambda: self.alert_label.configure(
                text="System Ready",
                text_color="#00ff88"
            )
        )
    
    def ask_radius(self):
        return simpledialog.askinteger("Monitoring Radius", "Enter radius (px):", minvalue=10, maxvalue=1000)
    
    def set_tracking_active(self, object_name):
        self.tracking_status.configure(
            text=f"🟢 Monitoring: {object_name}",
            fg_color="#114422"
        )
    def set_tracking_inactive(self):
        self.tracking_status.configure(
            text="⚪ No Object Selected",
            fg_color="#202020"
        )