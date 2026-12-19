from pathlib import Path

import cv2
import numpy as np

from .catalog import Catch, identify


class Sonar:
    """Read a single label directly above the line, using only bundled models."""

    def __init__(self):
        import rapidocr

        models = Path(rapidocr.__file__).parent / "models"
        self.engine = rapidocr.RapidOCR(
            params={
                "Global.use_cls": False,
                "Global.log_level": "error",
                "Det.model_path": str(models / "PP-OCRv6_det_small.onnx"),
                "Rec.model_path": str(models / "PP-OCRv6_rec_small.onnx"),
                "Det.limit_type": "max",
                "Det.limit_side_len": 736,
                "EngineConfig.onnxruntime.intra_op_num_threads": 2,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            }
        )
        # RapidOCR initializes its inference sessions on the first image.
        self.engine(np.zeros((96, 320, 3), dtype=np.uint8))

    def read(self, image: np.ndarray, center_x: int) -> Catch | None:
        enlarged = cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        result = self.engine(enlarged)
        if not result.txts:
            return None
        labels = [
            text
            for box, text, score in zip(result.boxes, result.txts, result.scores)
            if score >= 0.82 and abs(box[:, 0].mean() / 2 - center_x) <= 30
        ]
        return identify(labels[0]) if len(labels) == 1 else None
