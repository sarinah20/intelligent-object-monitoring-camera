import cv2
from ultralytics import YOLO


class YoloDetector:
    def __init__(
        self,
        model_path="models/yolov8n.pt",
        confidence_threshold=0.3,
        iou_threshold=0.45
    ):
        self.model = YOLO(model_path, verbose=False)
        self.conf_thres = confidence_threshold
        self.iou_thres = iou_threshold
        self.class_names = self.model.names

    def detect(self, frame):
        results = self.model(
            frame,
            conf=self.conf_thres,
            iou=self.iou_thres,
            verbose=False
        )

        detections = []

        for r in results:
            if r.boxes is None:
                continue

            boxes = r.boxes.xyxy.cpu().numpy()
            scores = r.boxes.conf.cpu().numpy()
            class_ids = r.boxes.cls.cpu().numpy()

            for box, score, cls_id in zip(boxes, scores, class_ids):
                detections.append({
                    "class": self.class_names[int(cls_id)],
                    "confidence": float(score),
                    "bbox": box.astype(int)
                })

        return detections

    @staticmethod
    def draw_results(image, detections):
        img = image.copy()

        for obj in detections:
            x1, y1, x2, y2 = obj["bbox"]
            label = f'{obj["class"]} {obj["confidence"]:.2f}'

            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(
                img,
                label,
                (x1, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )

        return img