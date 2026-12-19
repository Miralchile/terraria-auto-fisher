"""Package and smoke-test an app for the current OS and CPU."""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import onnxruntime
import rapidocr
from PySide6.QtGui import QGuiApplication, QIcon

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
MAC = sys.platform == "darwin"
os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QGuiApplication([])
ort = Path(onnxruntime.__file__).parent
ocr = Path(rapidocr.__file__).parent
packages = ["rapidocr", "onnxruntime", "mss"]
packages += (
    ["pyobjc-framework-Quartz", "pyobjc-framework-ApplicationServices"]
    if MAC
    else ["pywin32", "psutil"]
)
icon = QIcon("floatline/art/icon.svg").pixmap(1024, 1024)
Path("build").mkdir(exist_ok=True)
if not icon.save("build/icon.png"):
    raise RuntimeError("Unable to render application icon")
subprocess.run(
    [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name=Floatline",
        "--icon=build/icon.png",
        "--osx-bundle-identifier=io.github.miralchile.floatline",
        "--hidden-import=rapidocr.main",
        f"--add-data={ocr / 'config.yaml'}:rapidocr",
        f"--add-data={ocr / 'default_models.yaml'}:rapidocr",
        f"--add-data={ocr / 'models' / 'PP-OCRv6_rec_small.onnx'}:rapidocr/models",
        *[f"--recursive-copy-metadata={name}" for name in packages],
        "--add-data=notices:notices",
        f"--add-data={ort / 'LICENSE'}:notices/onnxruntime",
        f"--add-data={ort / 'ThirdPartyNotices.txt'}:notices/onnxruntime",
        "--hidden-import=PySide6.QtSvg",
        "--add-data=floatline/art:floatline/art",
        "--add-data=floatline/catches.csv:floatline",
        "--add-data=floatline/desktop.qss:floatline",
        "main.py",
    ],
    check=True,
)
app_dir = Path("dist/Floatline.app" if MAC else "dist/Floatline")
executable = app_dir / ("Contents/MacOS/Floatline" if MAC else "Floatline.exe")
subprocess.run([str(executable), "--self-test"], check=True, timeout=150)
if MAC:
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app_dir)], check=True)
    name = "Floatline-macOS-" + platform.machine()
    subprocess.run(
        ["ditto", "-c", "-k", "--keepParent", str(app_dir), f"dist/{name}.zip"], check=True
    )
else:
    shutil.make_archive("dist/Floatline-Windows-x64", "zip", "dist", app_dir.name)
