"""Find the blue outline of an item popup and read the whole line off the Qt process."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cache
from multiprocessing import get_context
from pathlib import Path

import cv2
import numpy as np

from .catalog import Catch, identify

# The Chinese recognition model sometimes mixes these forms into simplified names.
VARIANTS = str.maketrans("鱒鯉黃魚鱸", "鳟鲤黄鱼鲈")


@dataclass(frozen=True)
class Reading:
    text: str
    score: float
    box: tuple[int, int, int, int]

    @property
    def item(self) -> Catch | None:
        if self.score < 0.75:
            return None
        return identify(self.text.translate(VARIANTS))


def worker_pool():
    return ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn"))


@cache
def recognizer():
    import rapidocr

    model = Path(rapidocr.__file__).parent / "models" / "PP-OCRv6_rec_small.onnx"
    return rapidocr.RapidOCR(
        params={
            "Global.use_det": False,
            "Global.use_cls": False,
            "Global.log_level": "error",
            "Rec.model_path": str(model),
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        }
    )


def warm_up():
    # The first inference initializes ONNX. Keep the model inside the worker.
    recognizer().recognize_txt([np.zeros((36, 120, 3), dtype=np.uint8)])


def boxes(image: np.ndarray, center: int):
    # Terraria's item sonar uses a blue shadow even when the text is white or
    # rarity-colored. Closing bridges the gaps between letters of the same line.
    blue, green, red = cv2.split(image)
    hue = cv2.subtract(blue, cv2.max(red, green))
    mask = cv2.compare(hue, 47, cv2.CMP_GT)
    mask[(blue < 75) | (cv2.absdiff(red, green) > 42)] = 0
    joined = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 13), np.uint8))
    components = cv2.connectedComponentsWithStats(joined)[2][1:]
    for left, top, w, h, pixels in components:
        if not (9 <= h <= 85 and pixels >= 50 and w >= 0.58 * h):
            continue
        # The text is not always centered on the float. Long labels shift
        # farther than short ones at the same zoom.
        if abs(left + w / 2 - center) > 0.45 * w + max(h, 30):
            continue
        # Exclude partial names touching the edge of the search area.
        if left == 0 or left + w == image.shape[1]:
            continue
        area = mask[top : top + h, left : left + w]
        rows = np.flatnonzero(area.mean(axis=1) > 25.5)
        cols = np.flatnonzero(area.mean(axis=0) > 25.5)
        if not len(rows) or not len(cols):
            continue
        x, y = int(left + cols[0]), int(top + rows[0])
        right, bottom = int(left + cols[-1] + 1), int(top + rows[-1] + 1)
        if bottom - y >= 8 and right - x >= 0.62 * (bottom - y):
            yield x, y, right, bottom


def read(image: np.ndarray, center: int) -> tuple[Reading, ...]:
    regions = list(boxes(image, center))
    if not regions:
        return ()
    # Pass the original, unscaled line crops together. The recognizer resizes each
    # line to its own input height and reports model failures to the worker.
    crops = [image[y:bottom, x:right] for x, y, right, bottom in regions]
    result = recognizer().recognize_txt(crops)
    return tuple(
        Reading(text, float(score), region)
        for text, score, region in zip(result.txts, result.scores, regions, strict=True)
        if text
    )
