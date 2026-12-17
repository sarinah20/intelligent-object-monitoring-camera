# notifications.py
import cv2
import time
import os

def context_alert(obj_id, class_name, frame, logs_dir="logs"):
    """
    Handles context-aware notifications:
    - Saves image
    - Prints alert message
    """

    os.makedirs(logs_dir, exist_ok=True)
    timestamp = time.strftime("%H-%M-%S")
    filename = f"{logs_dir}/{class_name}_{obj_id}_{timestamp}.jpg"
    cv2.imwrite(filename, frame)
    print(f"[ALERT] Object {class_name} (ID: {obj_id}) violated radius. Image saved: {filename}")
    print()

    