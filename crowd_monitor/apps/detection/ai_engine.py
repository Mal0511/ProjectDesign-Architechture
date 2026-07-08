from __future__ import annotations

import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from django.conf import settings

if TYPE_CHECKING:
    import numpy as np


class CrowdDetector:
    def __init__(self, model_path="yolov8n.pt", confidence=0.5):
        from ultralytics import YOLO

        self.model_path = model_path or settings.YOLO_MODEL_PATH
        self.confidence = confidence if confidence is not None else settings.YOLO_CONFIDENCE
        self.model = YOLO(self.model_path)

    def detect_image(self, image_path: str) -> dict:
        cv2 = _cv2()
        frame = cv2.imread(image_path)
        if frame is None:
            raise ValueError("Unable to read image file.")

        result = self.detect_frame(frame)
        output_dir = Path(settings.MEDIA_ROOT) / "uploads" / "annotated" / "images"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{Path(image_path).stem}_{uuid.uuid4().hex[:8]}.jpg"
        cv2.imwrite(str(output_path), result["annotated_frame"])

        return {
            "people_count": result["people_count"],
            "density_level": result["density_level"],
            "annotated_image_path": _media_relative(output_path),
            "bboxes": result["bboxes"],
        }

    def detect_video(self, video_path: str, output_path: str) -> dict:
        cv2 = _cv2()
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError("Unable to open video file.")

        fps = cap.get(cv2.CAP_PROP_FPS) or 20
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if width <= 0 or height <= 0:
            cap.release()
            raise ValueError("Video has invalid frame dimensions.")

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(
            str(output_file),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height),
        )

        total_frames = 0
        total_count = 0
        peak_count = 0
        density_totals = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            detection = self.detect_frame(frame)
            annotated_frame = detection["annotated_frame"]
            writer.write(annotated_frame)
            total_frames += 1
            people_count = detection["people_count"]
            total_count += people_count
            peak_count = max(peak_count, people_count)
            density_totals[detection["density_level"]] += 1

        cap.release()
        writer.release()

        if total_frames == 0:
            raise ValueError("Video does not contain readable frames.")

        avg_count = round(total_count / total_frames, 2)
        duration = round(total_frames / fps, 2)
        return {
            "total_frames": total_frames,
            "avg_count": avg_count,
            "peak_count": peak_count,
            "duration": duration,
            "density_totals": density_totals,
            "annotated_video_path": _media_relative(output_file),
        }

    def detect_frame(self, frame: "np.ndarray") -> dict:
        cv2 = _cv2()
        from apps.alerts.models import AlertConfig

        results = self.model(frame, conf=self.confidence, verbose=False)
        annotated = frame.copy()
        bboxes = []

        if results:
            for box in results[0].boxes:
                class_id = int(box.cls[0].item())
                if class_id != 0:
                    continue
                confidence = float(box.conf[0].item())
                x1, y1, x2, y2 = [int(value) for value in box.xyxy[0].tolist()]
                bboxes.append(
                    {
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                        "confidence": round(confidence, 4),
                    }
                )

        config = AlertConfig.get_active()
        people_count = len(bboxes)
        density_level = self.get_density_level(people_count, config)
        color = _density_color(density_level)

        for bbox in bboxes:
            x1, y1, x2, y2 = bbox["x1"], bbox["y1"], bbox["x2"], bbox["y2"]
            label = f"Person {bbox['confidence']:.2f}"
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            text_y = y1 - 8 if y1 > 20 else y1 + 18
            cv2.putText(annotated, label, (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

        cv2.putText(
            annotated,
            f"People: {people_count} | Density: {density_level}",
            (16, 32),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2,
        )

        return {
            "people_count": people_count,
            "density_level": density_level,
            "annotated_frame": annotated,
            "bboxes": bboxes,
        }

    def get_density_level(self, count: int, config) -> str:
        if count < config.low_threshold:
            return "LOW"
        if count < config.high_threshold:
            return "MEDIUM"
        return "HIGH"


def _cv2():
    import cv2

    return cv2


def _density_color(density_level: str):
    if density_level == "HIGH":
        return (0, 0, 255)
    if density_level == "MEDIUM":
        return (0, 255, 255)
    return (0, 180, 0)


def _media_relative(path: Path) -> str:
    media_root = Path(settings.MEDIA_ROOT).resolve()
    return str(path.resolve().relative_to(media_root)).replace("\\", "/")
