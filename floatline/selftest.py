"""Smoke check the packaged Qt resources and both ONNX sessions without desktop access."""

import cv2
import numpy as np
from PySide6.QtGui import QPixmap

from .app import ART
from .catalog import CATCHES
from .sonar import Sonar


def run():
    for image in ("icon", "pond", "check", "empty"):
        if QPixmap(str(ART / f"{image}.svg")).isNull():
            raise RuntimeError(f"Missing Qt resource: {image}")
    if len(CATCHES) != 128:
        raise RuntimeError("Incomplete catch catalog")
    frame = np.full((112, 400, 3), 36, np.uint8)
    cv2.putText(frame, "Bass", (161, 66), cv2.FONT_HERSHEY_SIMPLEX, 1, (240, 240, 240), 2)
    result = Sonar().read(frame, 200)
    if result is None or result.id != 2290:
        raise RuntimeError(f"OCR check failed: {result!r}")
