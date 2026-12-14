"""Emit Nuitka options that expose plugin-accessible standard library modules.

Nuitka standalone builds auto-include most of the standard library, but they
deliberately skip modules that are expensive or that enable optional plugins
(for example ``sqlite3``, ``xml``, ``ctypes``, ``logging``, ``subprocess`` or
``tkinter``). CW2 loads external plugins dynamically at runtime, so imports
made only by those plugins cannot be detected while Nuitka builds the app.

This script reproduces the standard library surface that the old PyInstaller
spec collected explicitly and prints it as Nuitka arguments:

    --enable-plugin=tk-inter
    --include-package=<comma separated packages>
    --include-module=<comma separated modules>

Modules that are not available in the build interpreter are skipped. Tk is
always expected to work: some plugins create ``tkinter`` windows, Nuitka's
PySide6 plugin only allows a second GUI toolkit while the ``tk-inter`` plugin
is active, and that plugin is also what bundles the Tcl/Tk runtime files. If
the build interpreter cannot start a Tcl interpreter, the build is aborted
instead of silently shipping a distribution whose plugins cannot use tkinter.
"""

import importlib.util
import sys
import sysconfig
from pathlib import Path

# Same exclusions as the previous PyInstaller spec: never bundle test suites,
# caches or optional Tk demos.
_IGNORED_NAMES = {
    "site-packages",
    "dist-packages",
    "test",
    "tests",
    "__pycache__",
    "idlelib",
    "turtledemo",
}

# Modules that the old spec always added explicitly because they are extension
# modules or have no public ".py" file to discover.
_EXTRA_MODULES = ("mmap", "_elementtree", "_sqlite3", "winsound")

# The native part of tkinter is an extension module, so the source scan below
# cannot find it; the Tk plugin needs it to trigger its Tcl/Tk handling.
_TK_EXTRA_MODULES = ("_tkinter",)

# Nuitka handles these itself: "encodings" and "importlib" are early/frozen
# imports, and "site" is applied by its own startup machinery (including it
# again is documented to cause problems with ".pth" files).
_SKIP_MODULES = {"encodings", "importlib", "site"}


def _stdlib_roots():
    roots = []
    for key in ("stdlib", "platstdlib"):
        path = sysconfig.get_path(key)
        if path and path not in roots:
            roots.append(path)
    return roots


def _discover():
    packages = set()
    modules = set()

    for root in _stdlib_roots():
        root_path = Path(root)
        if not root_path.is_dir():
            continue

        for entry in root_path.iterdir():
            name = entry.name
            if name in _IGNORED_NAMES or name.startswith("."):
                continue

            if entry.is_dir():
                if (entry / "__init__.py").is_file():
                    packages.add(name)
            elif name.endswith(".py") and not name.startswith("_"):
                modules.add(name[:-3])

    return packages, modules


def _available(name):
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _tk_support_error():
    """Return None when Tcl/Tk are usable, otherwise an explanation."""
    try:
        import tkinter
    except Exception as exc:
        return "tkinter cannot be imported (%s)" % exc

    try:
        tcl = tkinter.Tcl()
    except Exception as exc:
        return "a Tcl interpreter cannot be started (%s)" % exc

    try:
        tcl_library = Path(tcl.eval("info library"))
    except Exception as exc:
        return "the Tcl library directory cannot be queried (%s)" % exc

    if not tcl_library.is_dir():
        return "the Tcl library directory %s does not exist" % tcl_library

    return None


def _emit(option):
    """Write one Nuitka option terminated by a bare "\n".

    The build scripts split this output with the shell's ``read`` builtin,
    which only strips "\n". On Windows the text-mode stdout would translate
    "\n" into "\r\n" and leave a stray "\r" at the end of every argument
    (Nuitka then reports e.g. "unknown plug-in 'tk-inter'"), so write bytes.
    """
    data = (option + "\n").encode()
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:
        sys.stdout.write(data.decode())
    else:
        buffer.write(data)


def main():
    tk_error = _tk_support_error()
    if tk_error is not None:
        raise SystemExit(
            "Class Widgets 2 plugins use tkinter, but %s.\n"
            "Install Tcl/Tk for the build Python (or point TCL_LIBRARY and "
            "TK_LIBRARY at an existing installation) before packaging."
            % tk_error
        )

    packages, modules = _discover()

    packages = {
        name
        for name in packages
        if name not in _SKIP_MODULES and _available(name)
    }
    modules = {
        name
        for name in modules
        if name not in _SKIP_MODULES and _available(name)
    }
    modules.update(
        name
        for name in _EXTRA_MODULES + _TK_EXTRA_MODULES
        if name not in modules and _available(name)
    )

    _emit("--enable-plugin=tk-inter")
    if packages:
        _emit("--include-package=" + ",".join(sorted(packages)))
    if modules:
        _emit("--include-module=" + ",".join(sorted(modules)))


if __name__ == "__main__":
    main()
