import cv2
import os
import time
import winsound

from notifications import context_alert
from telegram_alert import (
    send_telegram_alert,
    send_telegram_photo
)


class AlertManager:

    def __init__(self, app):
        self.app = app

    def handle_object_moved_alert(self):

        self.app.ui.flash_alert(
            f"⚠ {self.app.selected_class} moved outside radius"
        )

        winsound.Beep(1000, 500)

        self.save_snapshot("intruder")

        context_alert(
            "object",
            self.app.selected_class,
            self.app.current_frame,
            self.app.logs_dir
        )

        self.send_alert(
            f"⚠ {self.app.selected_class} moved outside the allowed area.",
            send_photo=True
        )

        self.app.ui.add_log(
            "⚠ Object moved outside radius"
        )

    def save_snapshot(self, prefix="event"):

        if self.app.current_frame is None:
            return None

        filename = os.path.join(
            self.app.logs_dir,
            f"{prefix}_{int(time.time())}.jpg"
        )

        cv2.imwrite(
            filename,
            self.app.current_frame
        )

        return filename

    def can_send_alert(self):

        return (
            time.time()
            - self.app.last_alert_time
            > self.app.ALERT_COOLDOWN
        )

    def send_alert(
        self,
        message,
        send_photo=False
    ):

        if not self.can_send_alert():
            return

        send_telegram_alert(message)

        if (
            send_photo
            and self.app.current_frame is not None
        ):
            send_telegram_photo(
                self.app.current_frame,
                message
            )

        self.app.last_alert_time = time.time()