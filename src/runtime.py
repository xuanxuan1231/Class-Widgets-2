import sys

# PyInstaller sets ``sys.frozen``; Nuitka instead injects ``__compiled__`` into
# every module it compiles. Treat both as packaged builds so runtime behavior
# (resource paths, autostart, desktop shortcuts, restart) stays identical.
IS_FROZEN = bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()
