import sys
from multiprocessing import freeze_support


def main():
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from floatline.app import MainWindow

    if sys.platform == "darwin":
        from floatline import macos as desktop
    elif sys.platform == "win32":
        from floatline import windows as desktop
    else:
        raise SystemExit("Floatline 支持 Windows 和 macOS。")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    if "--self-test" in sys.argv:
        from floatline.selftest import run

        run()
        return 0
    window = MainWindow(desktop, QSettings("Miralchile", "Floatline"))
    window.show()
    return app.exec()


if __name__ == "__main__":
    # A packaged OCR child must enter the worker before any GUI imports.
    freeze_support()
    sys.exit(main())
