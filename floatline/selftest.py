"""Check the packaged Qt resources and the spawned OCR worker without desktop access."""

import cv2
import numpy as np
from PySide6.QtGui import QPixmap

from .app import ART
from .catalog import CATCHES
from .sonar import read, warm_up, worker_pool


def run():
    for image in ("icon", "pond", "check", "empty"):
        if QPixmap(str(ART / f"{image}.svg")).isNull():
            raise RuntimeError(f"Missing Qt resource: {image}")
    if len(CATCHES) != 128:
        raise RuntimeError("Incomplete catch catalog")
    frame = np.full((112, 400, 3), 36, np.uint8)
    for color, width in [((150, 10, 10), 7), ((240, 240, 240), 2)]:
        cv2.putText(
            frame, "Bass", (161, 66), cv2.FONT_HERSHEY_SIMPLEX, 1, color, width, cv2.LINE_AA
        )
    # Two synthetic blue-outlined labels, independent of installed system fonts.
    sample = np.frombuffer((ART / "sonar-check.png").read_bytes(), np.uint8)
    chinese = cv2.imdecode(sample, cv2.IMREAD_COLOR)
    with worker_pool() as pool:
        pool.submit(warm_up).result(timeout=60)
        result = pool.submit(read, frame, 200).result(timeout=30)
        labels = pool.submit(read, chinese, 128).result(timeout=30)
    if len(result) != 1 or result[0].item is None or result[0].item.id != 2290:
        raise RuntimeError(f"OCR check failed: {result!r}")
    if len(labels) != 2 or {r.item.zh for r in labels if r.item} != {"珍珠木匣", "鲈鱼"}:
        raise RuntimeError(f"Chinese OCR check failed: {labels!r}")
