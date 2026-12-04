"""DB text detection with an ONNX PaddleOCR detection model."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np
import onnxruntime as ort

log = logging.getLogger(__name__)


@dataclass
class DetBox:
    points: np.ndarray  # (4, 2) float32, original image coordinates
    score: float

    @property
    def rect(self) -> tuple[int, int, int, int]:
        xs = self.points[:, 0]
        ys = self.points[:, 1]
        x0, y0 = float(xs.min()), float(ys.min())
        return (
            int(round(x0)),
            int(round(y0)),
            int(round(xs.max() - x0)),
            int(round(ys.max() - y0)),
        )


def order_points(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as top-left, top-right, bottom-right, bottom-left."""
    pts = np.asarray(pts, dtype=np.float32)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array(
        [pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]],
        dtype=np.float32,
    )


def crop_quad(image: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """Perspective-crop a quadrilateral from an image."""
    pts = order_points(quad)
    width = max(1, int(round(max(np.linalg.norm(pts[0] - pts[1]), np.linalg.norm(pts[2] - pts[3])))))
    height = max(1, int(round(max(np.linalg.norm(pts[0] - pts[3]), np.linalg.norm(pts[1] - pts[2])))))
    dst = np.array([[0, 0], [width, 0], [width, height], [0, height]], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(pts, dst)
    return cv2.warpPerspective(
        image, matrix, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )


class DbDetector:
    def __init__(
        self,
        model_path: str,
        *,
        max_side: int = 1280,
        det_threshold: float = 0.3,
        box_threshold: float = 0.5,
        unclip_ratio: float = 1.6,
        threads: int = 0,
    ) -> None:
        self.model_path = model_path
        self.max_side = max(320, int(max_side))
        self.det_threshold = float(det_threshold)
        self.box_threshold = float(box_threshold)
        self.unclip_ratio = float(unclip_ratio)
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        if threads > 0:
            options.intra_op_num_threads = int(threads)
            options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name

    # ------------------------------------------------------------------ pipeline
    def detect(self, image_bgr: np.ndarray) -> list[DetBox]:
        if image_bgr.ndim == 2:
            image_bgr = cv2.cvtColor(image_bgr, cv2.COLOR_GRAY2BGR)
        h, w = image_bgr.shape[:2]
        if h < 8 or w < 8:
            return []
        tensor, ratio_h, ratio_w, out_h, out_w = self._preprocess(image_bgr)
        outputs = self.session.run(None, {self.input_name: tensor})
        prob = np.asarray(outputs[0])
        prob = np.squeeze(prob)
        if prob.ndim != 2:
            log.warning("Unexpected detection output shape %s", outputs[0].shape)
            return []
        if prob.shape != (out_h, out_w):
            prob = cv2.resize(prob, (out_w, out_h))
        boxes = self._postprocess(prob, ratio_h, ratio_w, self.det_threshold, self.box_threshold)
        if not boxes:
            # Retry with a more permissive threshold for low-contrast game UI.
            boxes = self._postprocess(prob, ratio_h, ratio_w, max(0.15, self.det_threshold - 0.1), 0.25)
        return boxes

    # ------------------------------------------------------------------ internals
    def _preprocess(self, image_bgr: np.ndarray) -> tuple[np.ndarray, float, float, int, int]:
        h, w = image_bgr.shape[:2]
        ratio = min(1.0, self.max_side / float(max(h, w)))
        out_h = max(32, int(round(h * ratio / 32)) * 32)
        out_w = max(32, int(round(w * ratio / 32)) * 32)
        resized = cv2.resize(image_bgr, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
        x = resized.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        x = (x - mean) / std
        tensor = np.ascontiguousarray(x.transpose(2, 0, 1)[None])
        return tensor, h / float(out_h), w / float(out_w), out_h, out_w

    def _postprocess(
        self, prob: np.ndarray, ratio_h: float, ratio_w: float, threshold: float, box_threshold: float
    ) -> list[DetBox]:
        mask = (prob > threshold).astype(np.uint8)
        if not mask.any():
            return []
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        img_h, img_w = prob.shape
        boxes: list[DetBox] = []
        for contour in contours:
            if len(contour) < 4:
                continue
            (cx, cy), (bw, bh), angle = cv2.minAreaRect(contour)
            if min(bw, bh) < 3:
                continue
            area_mask = np.zeros_like(mask)
            cv2.fillPoly(area_mask, [contour], 1)
            score = float(prob[area_mask > 0].mean()) if area_mask.any() else 0.0
            if score < box_threshold:
                continue
            # Unclip: dilate the rotated rect by the standard DB offset.
            offset = (bw * bh * self.unclip_ratio) / max(1e-6, 2.0 * (bw + bh))
            new_bw, new_bh = bw + 2 * offset, bh + 2 * offset
            quad = cv2.boxPoints(((cx, cy), (new_bw, new_bh), angle)).astype(np.float32)
            quad[:, 0] = np.clip(quad[:, 0] * ratio_w, 0, img_w * ratio_w)
            quad[:, 1] = np.clip(quad[:, 1] * ratio_h, 0, img_h * ratio_h)
            if new_bw < 6 or new_bh < 6:
                continue
            boxes.append(DetBox(points=quad, score=score))
        boxes.sort(key=lambda b: (b.points[:, 1].mean(), b.points[:, 0].mean()))
        return boxes
