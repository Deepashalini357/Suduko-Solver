"""
Entry point for the Sudoku Solver & Game Application.
By default launches the interactive, responsive Web Application in your browser.
Optional flags:
  --web   Launch the web application (default)
  --gui   Launch the Tkinter desktop application
  --cli   Launch the terminal CLI application
"""

import os
import subprocess
import sys


def find_tkinter_python() -> str | None:
    """Locate a Python executable on Windows that has tkinter installed."""
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python314\python.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python313\python.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python311\python.exe"),
    ]
    for exe in candidates:
        if os.path.isfile(exe):
            try:
                res = subprocess.run(
                    [exe, "-c", "import tkinter"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
                if res.returncode == 0:
                    return exe
            except OSError:
                continue
    return None


def main() -> None:
    """Launch the requested interface (Web by default, or --gui / --cli)."""
    if "--cli" in sys.argv:
        from sudoku_cli import run_cli_app

        run_cli_app()
        return

    if "--gui" in sys.argv:
        try:
            import tkinter  # noqa: F401
            from sudoku_gui import run_gui_app

            run_gui_app()
            return
        except ModuleNotFoundError:
            gui_python = find_tkinter_python()
            if gui_python:
                gui_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sudoku_gui.py")
                subprocess.run([gui_python, gui_script], check=False)
                return
            print("Tkinter is not available. Launching the Web App instead...")

    from sudoku_web import run_web_app

    run_web_app()


if __name__ == "__main__":
    main()
