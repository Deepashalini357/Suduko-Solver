"""
Sudoku Solver & Game Web Server (Function-Based Backend)
--------------------------------------------------------
Serves the interactive, responsive Sudoku web application and exposes JSON API
endpoints powered by the pure Python functions in `sudoku_engine.py`.
"""

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
import socket
import threading
from typing import Any, Dict, List, Optional, Tuple
import webbrowser

from sudoku_engine import (
    copy_board,
    find_mistakes,
    generate_puzzle,
    get_hint,
    is_board_complete,
    parse_board_string,
    solve_board,
    solve_with_steps,
    validate_initial_board,
)

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


def is_valid_board_shape(board: Any) -> bool:
    """Validate that `board` is a 9x9 grid of integers between 0 and 9."""
    if not isinstance(board, list) or len(board) != 9:
        return False
    for row in board:
        if not isinstance(row, list) or len(row) != 9:
            return False
        for val in row:
            if not isinstance(val, int) or isinstance(val, bool) or not (0 <= val <= 9):
                return False
    return True


def handle_new_game(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Generate a new unique-solution Sudoku puzzle for the requested difficulty."""
    difficulty = str(payload.get("difficulty", "medium")).lower()
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"
    puzzle, solution = generate_puzzle(difficulty)
    return HTTPStatus.OK, {
        "difficulty": difficulty,
        "puzzle": puzzle,
        "solution": solution,
    }


def handle_solve(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Solve the provided 9x9 Sudoku board instantly using Python backtracking."""
    board = payload.get("board")
    if not is_valid_board_shape(board):
        return HTTPStatus.BAD_REQUEST, {"error": "Invalid 9x9 board format."}

    is_ok, conflict = validate_initial_board(board)
    if not is_ok:
        return HTTPStatus.OK, {
            "solved": False,
            "conflict": list(conflict) if conflict else None,
            "error": "Board contains conflicting clues.",
        }

    working = copy_board(board)
    solved = solve_board(working)
    return HTTPStatus.OK, {
        "solved": solved,
        "solution": working if solved else None,
        "error": None if solved else "This puzzle has no valid solution.",
    }


def handle_solve_steps(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Return step-by-step solver actions so the web UI can animate backtracking."""
    board = payload.get("board")
    if not is_valid_board_shape(board):
        return HTTPStatus.BAD_REQUEST, {"error": "Invalid 9x9 board format."}

    is_ok, conflict = validate_initial_board(board)
    if not is_ok:
        return HTTPStatus.OK, {
            "solved": False,
            "conflict": list(conflict) if conflict else None,
            "steps": [],
            "error": "Board contains conflicting clues.",
        }

    working = copy_board(board)
    gen = solve_with_steps(working)
    steps: List[Dict[str, Any]] = []
    max_steps = 4000
    solved = False

    try:
        while len(steps) < max_steps:
            row, col, val, action = next(gen)
            steps.append({"row": row, "col": col, "val": val, "action": action})
        # Finish remaining steps silently if the puzzle took many branches
        solved = solve_board(working)
    except StopIteration as stop:
        solved = bool(stop.value)

    return HTTPStatus.OK, {
        "solved": solved,
        "steps": steps,
        "solution": working if solved else None,
        "error": None if solved else "This puzzle has no valid solution.",
    }


def handle_hint(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Compute a valid hint using the known solution or by solving the board."""
    board = payload.get("board")
    solution = payload.get("solution")
    if not is_valid_board_shape(board):
        return HTTPStatus.BAD_REQUEST, {"error": "Invalid 9x9 board format."}

    if not is_valid_board_shape(solution):
        candidate = copy_board(board)
        if not solve_board(candidate):
            return HTTPStatus.OK, {
                "hint": None,
                "error": "No valid solution exists from the current board.",
            }
        solution = candidate

    hint = get_hint(board, solution)
    if hint is None:
        return HTTPStatus.OK, {"hint": None, "complete": True}

    r, c, val = hint
    return HTTPStatus.OK, {
        "hint": {"row": r, "col": c, "val": val},
        "solution": solution,
    }


def handle_check(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Check current entries for mistakes and verify if the board is complete."""
    board = payload.get("board")
    solution = payload.get("solution")
    if not is_valid_board_shape(board):
        return HTTPStatus.BAD_REQUEST, {"error": "Invalid 9x9 board format."}

    sol_board: Optional[List[List[int]]] = solution if is_valid_board_shape(solution) else None
    mistakes = find_mistakes(board, sol_board)
    complete = is_board_complete(board) and len(mistakes) == 0
    return HTTPStatus.OK, {
        "mistakes": [list(pos) for pos in mistakes],
        "complete": complete,
    }


def handle_parse_puzzle(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Parse an 81-character puzzle string and validate/solve it."""
    raw = str(payload.get("text", ""))
    parsed = parse_board_string(raw)
    if parsed is None:
        return HTTPStatus.OK, {
            "valid": False,
            "error": "Expected 81 digits (1-9, and 0 or '.' for empty cells).",
        }

    is_ok, conflict = validate_initial_board(parsed)
    if not is_ok:
        return HTTPStatus.OK, {
            "valid": False,
            "conflict": list(conflict) if conflict else None,
            "error": f"Rule conflict at row {conflict[0] + 1}, col {conflict[1] + 1}.",
        }

    solution = copy_board(parsed)
    has_solution = solve_board(solution)
    return HTTPStatus.OK, {
        "valid": True,
        "puzzle": parsed,
        "solution": solution if has_solution else None,
        "has_solution": has_solution,
    }


API_ROUTES = {
    "/api/new-game": handle_new_game,
    "/api/solve": handle_solve,
    "/api/solve-steps": handle_solve_steps,
    "/api/hint": handle_hint,
    "/api/check": handle_check,
    "/api/parse": handle_parse_puzzle,
}


def make_handler(web_dir: str = WEB_DIR):
    """Create a request handler class serving static files and Python API endpoints."""

    class SudokuRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal output clean; only log errors if needed
            return

        def _send_json(self, status_code: int, data: Dict[str, Any]) -> None:
            body = json.dumps(data).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _serve_file(self, rel_path: str) -> None:
            safe_rel = rel_path.lstrip("/").split("?")[0] or "index.html"
            if safe_rel == "":
                safe_rel = "index.html"
            full_path = os.path.abspath(os.path.join(web_dir, safe_rel))
            base_dir = os.path.abspath(web_dir)

            if not full_path.startswith(base_dir) or not os.path.isfile(full_path):
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return

            content_type, _ = mimetypes.guess_type(full_path)
            if content_type is None:
                content_type = "application/octet-stream"

            with open(full_path, "rb") as fh:
                content = fh.read()

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:
            if self.path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return
            self._serve_file(self.path)

        def do_POST(self) -> None:
            handler_fn = API_ROUTES.get(self.path)
            if handler_fn is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint."})
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
                if not isinstance(payload, dict):
                    payload = {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON body."})
                return

            status_code, response_data = handler_fn(payload)
            self._send_json(status_code, response_data)

    return SudokuRequestHandler


def find_available_port(host: str, preferred_port: int = 8050) -> int:
    """Return `preferred_port` if free, otherwise bind port 0 to get an open port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if sock.connect_ex((host, preferred_port)) != 0:
            return preferred_port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return sock.getsockname()[1]


def run_web_app(host: str = "127.0.0.1", port: int = 8050, open_browser: bool = True) -> None:
    """Start the interactive Sudoku web server and open it in the default browser."""
    actual_port = find_available_port(host, port)
    server = ThreadingHTTPServer((host, actual_port), make_handler(WEB_DIR))
    url = f"http://{host}:{actual_port}"

    print(f"Sudoku Web App running at {url}")
    print("Press Ctrl+C to stop the server.")

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Sudoku Web App...")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_web_app()
