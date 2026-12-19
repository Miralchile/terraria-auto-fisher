## Third-party components

Floatline is an independent utility. Terraria and its item names belong to their respective owners. No game files, sprites or sounds are distributed with this program.

The desktop packages use [Qt 6.8.3](https://download.qt.io/archive/qt/6.8/6.8.3/single/) and [Qt for Python 6.8.3](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/) from The Qt Company and contributors. The Qt libraries and Python bindings are dynamically linked and unmodified. Their applicable [LGPLv3](LGPL-3.0-only.txt) and [GPLv3](GPL-3.0-only.txt) texts are included. You can build the application from source against compatible replacement libraries. Reverse engineering for the purpose of debugging modifications to those libraries is permitted.

The bundled PP-OCRv6 detection and recognition models are supplied by [RapidOCR](https://pypi.org/project/rapidocr/3.10.1/). Upstream weights are copyright Baidu and/or the applicable PaddleOCR rights holders. RapidOCR converted the models to ONNX. Floatline uses those files unchanged. See the Apache-2.0 license and MODEL_LICENSES.md in the bundled RapidOCR package metadata for attribution and provenance.

The distribution also uses Python, NumPy, OpenCV, ONNX Runtime, MSS, PyObjC on macOS, pywin32 and psutil on Windows, and their dependencies. See the bundled licenses and [the dependency list](https://github.com/Miralchile/terraria-auto-fisher/blob/main/requirements.txt).
