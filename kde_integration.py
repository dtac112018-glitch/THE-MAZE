#!/usr/bin/env python3
"""Real KDE / Plasma desktop integration for THE MAZE.

- mystery_dialog(): a real, blank KDE window with a single "???" button.
- panic_confirmed(): a real KDE confirmation dialog BEFORE any real crash.
- set_black_wallpaper() / restore_wallpaper(): Plasma wallpaper control.

Everything degrades gracefully to a printed warning on non-KDE desktops.
"""
import os
import subprocess

_qapp = None


def get_qapp():
    global _qapp
    if _qapp is None:
        from PyQt6.QtWidgets import QApplication
        _qapp = QApplication.instance() or QApplication(["THE_MAZE"])
    return _qapp


def mystery_dialog(on_accept=None):
    """Blank notification-style KDE window with one '???' button."""
    get_qapp()
    from PyQt6.QtWidgets import QMessageBox
    from PyQt6.QtCore import Qt
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.NoIcon)
    box.setWindowTitle(" ")
    box.setText(" ")
    box.setStandardButtons(QMessageBox.StandardButton.NoButton)
    btn = box.addButton("???", QMessageBox.ButtonRole.AcceptRole)
    box.setWindowFlags(
        box.windowFlags()
        | Qt.WindowType.WindowStaysOnTopHint
        | Qt.WindowType.Dialog
    )
    box.setMinimumWidth(320)
    box.exec()
    if on_accept is not None:
        on_accept()


def panic_confirmed():
    """Real KDE warning dialog. Returns True only if the user deliberately
    clicks 'CRASH SYSTEM NOW'. Default/focused button is Cancel."""
    get_qapp()
    from PyQt6.QtWidgets import QMessageBox
    from PyQt6.QtCore import Qt
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle("REAL KERNEL PANIC — CONFIRM")
    box.setText(
        "A REAL kernel panic will execute.\n\n"
        "The entire operating system crashes instantly:\n"
        "• every unsaved file is lost\n"
        "• in-progress writes can corrupt data\n"
        "• the jumpscare sound CANNOT keep playing after the crash\n\n"
        "Continue anyway?"
    )
    box.setStandardButtons(QMessageBox.StandardButton.NoButton)
    yes = box.addButton("CRASH SYSTEM NOW", QMessageBox.ButtonRole.YesRole)
    no = box.addButton("Cancel", QMessageBox.ButtonRole.NoRole)
    box.setDefaultButton(no)
    box.setEscapeButton(no)
    box.setWindowFlags(box.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
    box.exec()
    return box.clickedButton() is yes


def execute_kernel_panic():
    """Write 'c' to /proc/sysrq-trigger (requires root; pkexec shows the
    graphical KDE password prompt). Requires sysrq enabled:
        sudo sysctl -w kernel.sysrq=1
    """
    env = os.environ.copy()
    env.setdefault("DISPLAY", env.get("DISPLAY", ":0"))
    cmd = ["pkexec", "sh", "-c", "echo c > /proc/sysrq-trigger"]
    try:
        subprocess.Popen(cmd, env=env)
    except Exception as e:
        print("panic trigger failed:", e)


# ---------------- Plasma wallpaper ----------------

_wallpaper_black = False


def _plasma_eval(js):
    try:
        subprocess.run(
            ["qdbus", "org.kde.plasmashell", "/PlasmaShell",
             "org.kde.PlasmaShell.evaluateScript", js],
            capture_output=True, timeout=4,
        )
        return True
    except Exception:
        return False


def set_black_wallpaper():
    global _wallpaper_black
    js = (
        'var d; for (i=0;i<desktops.length;i++){ '
        'd=desktops[i]; '
        'd.wallpaperPlugin="org.kde.color"; '
        'd.currentConfigGroup=Array("Wallpaper","org.kde.color","General"); '
        'd.writeConfig("Color","#000000"); '
        'd.writeConfig("Alpha","255"); }'
    )
    if _plasma_eval(js):
        _wallpaper_black = True
        return
    # fallback: solid black image
    black = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "assets", "black.png")
    try:
        subprocess.run(["plasma-apply-wallpaperimage", black],
                       capture_output=True, timeout=4)
        _wallpaper_black = True
    except Exception:
        print("WARNING: could not change Plasma wallpaper (not on KDE?)")


def restore_wallpaper():
    global _wallpaper_black
    if not _wallpaper_black:
        return
    js = (
        'var d; for (i=0;i<desktops.length;i++){ '
        'd=desktops[i]; '
        'd.wallpaperPlugin="org.kde.image"; '
        'd.currentConfigGroup=Array("Wallpaper","org.kde.image","General"); '
        'd.writeConfig("Image",""); }'
    )
    _plasma_eval(js)
    _wallpaper_black = False
