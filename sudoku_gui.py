"""
Sudoku Solver & Game Application (Tkinter GUI - Function-Based)
----------------------------------------------------------------
Interactive desktop Sudoku game with puzzle generation, difficulty levels,
live validation, hints, timer, custom puzzle solver mode, and animated solving.
"""

import time
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import Any, Dict, Optional, Tuple

from sudoku_engine import (
    copy_board,
    create_empty_board,
    find_mistakes,
    generate_puzzle,
    get_hint,
    is_board_complete,
    is_valid_move,
    parse_board_string,
    solve_board,
    solve_with_steps,
    validate_initial_board,
)

# Color Palette (Modern Dark Slate Theme)
COLORS = {
    "bg": "#0F172A",
    "panel": "#1E293B",
    "panel_hover": "#334155",
    "grid_bg": "#1E293B",
    "cell_bg": "#0F172A",
    "cell_peer": "#1E293B",
    "cell_same_num": "#1D4ED8",
    "cell_selected": "#2563EB",
    "cell_error_bg": "#7F1D1D",
    "cell_hint_bg": "#064E3B",
    "cell_try_bg": "#78350F",
    "thin_line": "#334155",
    "thick_line": "#94A3B8",
    "text_fixed": "#F8FAFC",
    "text_user": "#38BDF8",
    "text_solver": "#34D399",
    "text_error": "#FCA5A5",
    "text_muted": "#94A3B8",
    "accent": "#3B82F6",
    "accent_green": "#10B981",
    "accent_amber": "#F59E0B",
    "accent_red": "#EF4444",
}

CELL_SIZE = 56
GRID_SIZE = CELL_SIZE * 9


def create_app_state() -> Dict[str, Any]:
    """Initialize and return the mutable game state dictionary."""
    return {
        "puzzle": create_empty_board(),
        "board": create_empty_board(),
        "solution": None,
        "fixed": [[False] * 9 for _ in range(9)],
        "solver_cells": set(),
        "hint_cells": set(),
        "error_cells": set(),
        "active_try_cell": None,
        "selected": (0, 0),
        "difficulty": "medium",
        "custom_mode": False,
        "mistakes": 0,
        "hints_used": 0,
        "start_time": time.time(),
        "elapsed_paused": 0,
        "game_over": False,
        "animating": False,
        "solve_gen": None,
        "animate_solver": True,
        "status_text": "Welcome! Select a cell and type 1-9 to play.",
    }


def format_elapsed(seconds: int) -> str:
    """Format elapsed seconds as MM:SS."""
    mins, secs = divmod(max(0, seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def start_new_game(state: Dict[str, Any], ui: Dict[str, Any], difficulty: Optional[str] = None) -> None:
    """Generate a new unique Sudoku puzzle and reset game counters."""
    stop_animation(state, ui)
    if difficulty:
        state["difficulty"] = difficulty

    puzzle, solution = generate_puzzle(state["difficulty"])
    state["puzzle"] = copy_board(puzzle)
    state["board"] = copy_board(puzzle)
    state["solution"] = solution
    state["fixed"] = [[puzzle[r][c] != 0 for c in range(9)] for r in range(9)]
    state["solver_cells"] = set()
    state["hint_cells"] = set()
    state["error_cells"] = set()
    state["active_try_cell"] = None
    state["custom_mode"] = False
    state["mistakes"] = 0
    state["hints_used"] = 0
    state["start_time"] = time.time()
    state["game_over"] = False
    state["status_text"] = f"New {state['difficulty'].title()} game started!"

    update_ui(state, ui)


def enter_custom_mode(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Clear the grid so the user can input any custom Sudoku puzzle to solve."""
    stop_animation(state, ui)
    empty = create_empty_board()
    state["puzzle"] = copy_board(empty)
    state["board"] = copy_board(empty)
    state["solution"] = None
    state["fixed"] = [[False] * 9 for _ in range(9)]
    state["solver_cells"] = set()
    state["hint_cells"] = set()
    state["error_cells"] = set()
    state["active_try_cell"] = None
    state["custom_mode"] = True
    state["mistakes"] = 0
    state["hints_used"] = 0
    state["start_time"] = time.time()
    state["game_over"] = False
    state["status_text"] = "Custom Mode: Enter clues (1-9) or Paste, then click Solve!"

    update_ui(state, ui)


def paste_custom_puzzle(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Prompt the user for an 81-character puzzle string and load it."""
    stop_animation(state, ui)
    raw = simpledialog.askstring(
        "Paste Sudoku Puzzle",
        "Enter 81 characters (digits 1-9, and 0 or '.' for empty cells):",
        parent=ui["root"],
    )
    if raw is None:
        return

    parsed = parse_board_string(raw)
    if parsed is None:
        messagebox.showerror(
            "Invalid Puzzle",
            "Could not parse puzzle. Please provide exactly 81 digits (0-9 or '.').",
            parent=ui["root"],
        )
        return

    is_ok, conflict = validate_initial_board(parsed)
    if not is_ok:
        messagebox.showerror(
            "Invalid Clues",
            f"The pasted puzzle has a rule conflict at row {conflict[0] + 1}, col {conflict[1] + 1}.",
            parent=ui["root"],
        )
        return

    solution_candidate = copy_board(parsed)
    has_solution = solve_board(solution_candidate)

    state["puzzle"] = copy_board(parsed)
    state["board"] = copy_board(parsed)
    state["solution"] = solution_candidate if has_solution else None
    state["fixed"] = [[parsed[r][c] != 0 for c in range(9)] for r in range(9)]
    state["solver_cells"] = set()
    state["hint_cells"] = set()
    state["error_cells"] = set()
    state["active_try_cell"] = None
    state["custom_mode"] = False
    state["mistakes"] = 0
    state["hints_used"] = 0
    state["start_time"] = time.time()
    state["game_over"] = False
    state["status_text"] = (
        "Custom puzzle loaded! Play or click Solve."
        if has_solution
        else "Puzzle loaded, but note: it has no valid solution."
    )
    update_ui(state, ui)


def reset_current_board(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Reset user-entered cells back to the initial puzzle state."""
    stop_animation(state, ui)
    state["board"] = copy_board(state["puzzle"])
    state["solver_cells"] = set()
    state["hint_cells"] = set()
    state["error_cells"] = set()
    state["active_try_cell"] = None
    state["game_over"] = False
    state["status_text"] = "Board reset to starting clues."
    update_ui(state, ui)


def stop_animation(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Stop any in-progress solver animation."""
    if state["animating"]:
        state["animating"] = False
        state["solve_gen"] = None
        state["active_try_cell"] = None
        if ui.get("after_id"):
            ui["root"].after_cancel(ui["after_id"])
            ui["after_id"] = None


def place_number(state: Dict[str, Any], ui: Dict[str, Any], num: int) -> None:
    """Place `num` (1-9) or erase (0) into the currently selected cell."""
    if state["animating"] or state["game_over"]:
        return

    row, col = state["selected"]
    if not state["custom_mode"] and state["fixed"][row][col]:
        state["status_text"] = "Starting clues cannot be modified."
        update_ui(state, ui)
        return

    state["solver_cells"].discard((row, col))
    state["hint_cells"].discard((row, col))

    if num == 0:
        state["board"][row][col] = 0
        state["error_cells"].discard((row, col))
        state["status_text"] = f"Cleared cell ({row + 1}, {col + 1})."
        update_ui(state, ui)
        return

    if state["custom_mode"]:
        if is_valid_move(state["board"], row, col, num):
            state["board"][row][col] = num
            state["error_cells"].discard((row, col))
            state["status_text"] = f"Added clue {num} at ({row + 1}, {col + 1})."
        else:
            state["board"][row][col] = num
            state["error_cells"].add((row, col))
            state["status_text"] = f"Conflict placing {num} at ({row + 1}, {col + 1})!"
    else:
        state["board"][row][col] = num
        solution = state["solution"]
        is_correct = (
            num == solution[row][col]
            if solution is not None
            else is_valid_move(state["board"], row, col, num)
        )
        if is_correct:
            state["error_cells"].discard((row, col))
            state["status_text"] = f"Placed {num} at ({row + 1}, {col + 1})."
        else:
            state["error_cells"].add((row, col))
            state["mistakes"] += 1
            state["status_text"] = f"Oops! {num} doesn't belong at ({row + 1}, {col + 1})."

    if is_board_complete(state["board"]) and not state["error_cells"]:
        state["game_over"] = True
        elapsed = int(time.time() - state["start_time"])
        state["status_text"] = f"Puzzle Solved in {format_elapsed(elapsed)}!"
        update_ui(state, ui)
        messagebox.showinfo(
            "Congratulations!",
            f"You solved the puzzle!\n\nTime: {format_elapsed(elapsed)}\nMistakes: {state['mistakes']}\nHints used: {state['hints_used']}",
            parent=ui["root"],
        )
        return

    update_ui(state, ui)


def trigger_hint(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Fill one empty or wrong cell using the solver's solution."""
    if state["animating"] or state["game_over"]:
        return

    if state["solution"] is None:
        candidate = copy_board(state["board"])
        if not solve_board(candidate):
            state["status_text"] = "No valid solution exists from the current board."
            update_ui(state, ui)
            return
        state["solution"] = candidate

    hint = get_hint(state["board"], state["solution"])
    if hint is None:
        state["status_text"] = "Board is already complete!"
        update_ui(state, ui)
        return

    r, c, val = hint
    state["board"][r][c] = val
    state["selected"] = (r, c)
    state["error_cells"].discard((r, c))
    state["hint_cells"].add((r, c))
    state["hints_used"] += 1
    state["status_text"] = f"Hint: placed {val} at ({r + 1}, {c + 1})."

    if is_board_complete(state["board"]):
        state["game_over"] = True
        state["status_text"] = "Puzzle complete!"

    update_ui(state, ui)


def trigger_check(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Highlight any mistakes on the current board."""
    if state["animating"]:
        return

    mistakes = find_mistakes(state["board"], state["solution"])
    state["error_cells"] = set(mistakes)
    if not mistakes:
        state["status_text"] = "Looking good! No mistakes found so far."
    else:
        state["status_text"] = f"Found {len(mistakes)} mistake(s) highlighted in red."
    update_ui(state, ui)


def trigger_solve(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Solve the puzzle either instantly or with live backtracking animation."""
    if state["animating"]:
        stop_animation(state, ui)
        state["status_text"] = "Solver animation paused."
        update_ui(state, ui)
        return

    # Base board to solve from: if custom mode, lock current valid clues; else use puzzle clues
    if state["custom_mode"]:
        is_ok, conflict = validate_initial_board(state["board"])
        if not is_ok:
            state["error_cells"] = {conflict} if conflict else set()
            state["status_text"] = "Fix conflicting clues before solving."
            update_ui(state, ui)
            return
        base_board = copy_board(state["board"])
        state["puzzle"] = copy_board(base_board)
        state["fixed"] = [[base_board[r][c] != 0 for c in range(9)] for r in range(9)]
        state["custom_mode"] = False
    else:
        base_board = copy_board(state["puzzle"])
        state["board"] = copy_board(base_board)

    state["error_cells"] = set()
    state["hint_cells"] = set()
    state["solver_cells"] = set()

    if not ui["animate_var"].get():
        solved = solve_board(state["board"])
        if not solved:
            state["status_text"] = "This puzzle has no valid solution."
            messagebox.showwarning("Unsolvable", "No solution exists for this puzzle.", parent=ui["root"])
        else:
            for r in range(9):
                for c in range(9):
                    if not state["fixed"][r][c]:
                        state["solver_cells"].add((r, c))
            state["game_over"] = True
            state["status_text"] = "Solved instantly using backtracking + MRV!"
        update_ui(state, ui)
        return

    # Animated solve
    state["animating"] = True
    state["solve_gen"] = solve_with_steps(state["board"])
    state["status_text"] = "Solving step-by-step..."
    update_ui(state, ui)
    step_animation(state, ui)


def step_animation(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Advance the animated backtracking solver on a Tkinter timer."""
    if not state["animating"] or state["solve_gen"] is None:
        return

    speed_ms = max(1, int(ui["speed_var"].get()))
    steps_per_tick = 4 if speed_ms <= 5 else 1

    try:
        for _ in range(steps_per_tick):
            row, col, val, action = next(state["solve_gen"])
            state["active_try_cell"] = (row, col)
            if action == "try":
                state["solver_cells"].add((row, col))
            else:
                state["solver_cells"].discard((row, col))
        draw_grid(state, ui)
        ui["after_id"] = ui["root"].after(speed_ms, lambda: step_animation(state, ui))
    except StopIteration as stop:
        state["animating"] = False
        state["solve_gen"] = None
        state["active_try_cell"] = None
        ui["after_id"] = None
        if stop.value:
            state["game_over"] = True
            state["status_text"] = "Solver finished! Puzzle solved."
        else:
            state["status_text"] = "Puzzle is unsolvable."
            messagebox.showwarning("Unsolvable", "No solution exists for this puzzle.", parent=ui["root"])
        update_ui(state, ui)


def on_canvas_click(event: tk.Event, state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Select the clicked Sudoku cell."""
    col = min(8, max(0, event.x // CELL_SIZE))
    row = min(8, max(0, event.y // CELL_SIZE))
    state["selected"] = (row, col)
    update_ui(state, ui)


def on_key_press(event: tk.Event, state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Handle number entry, deletion, and arrow-key navigation."""
    if event.char in "123456789" and event.char != "":
        place_number(state, ui, int(event.char))
        return
    if event.keysym in ("BackSpace", "Delete", "0"):
        place_number(state, ui, 0)
        return

    row, col = state["selected"]
    moves = {
        "Up": (-1, 0),
        "Down": (1, 0),
        "Left": (0, -1),
        "Right": (0, 1),
        "w": (-1, 0),
        "s": (1, 0),
        "a": (0, -1),
        "d": (0, 1),
    }
    if event.keysym in moves:
        dr, dc = moves[event.keysym]
        state["selected"] = ((row + dr) % 9, (col + dc) % 9)
        update_ui(state, ui)


def draw_grid(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Render the 9x9 Sudoku grid, highlights, numbers, and box borders."""
    canvas: tk.Canvas = ui["canvas"]
    canvas.delete("all")

    sel_r, sel_c = state["selected"]
    sel_val = state["board"][sel_r][sel_c]
    sel_box = (sel_r // 3, sel_c // 3)

    for r in range(9):
        for c in range(9):
            x1, y1 = c * CELL_SIZE, r * CELL_SIZE
            x2, y2 = x1 + CELL_SIZE, y1 + CELL_SIZE
            val = state["board"][r][c]

            fill = COLORS["cell_bg"]
            if (r, c) == state["active_try_cell"]:
                fill = COLORS["cell_try_bg"]
            elif (r, c) in state["error_cells"]:
                fill = COLORS["cell_error_bg"]
            elif (r, c) == (sel_r, sel_c):
                fill = COLORS["cell_selected"]
            elif (r, c) in state["hint_cells"]:
                fill = COLORS["cell_hint_bg"]
            elif sel_val != 0 and val == sel_val:
                fill = COLORS["cell_same_num"]
            elif r == sel_r or c == sel_c or (r // 3, c // 3) == sel_box:
                fill = COLORS["cell_peer"]

            canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline="")

            if val != 0:
                if (r, c) in state["error_cells"]:
                    fg = COLORS["text_error"]
                elif state["fixed"][r][c]:
                    fg = COLORS["text_fixed"]
                elif (r, c) in state["solver_cells"] or (r, c) in state["hint_cells"]:
                    fg = COLORS["text_solver"]
                else:
                    fg = COLORS["text_user"]

                weight = "bold" if state["fixed"][r][c] else "normal"
                canvas.create_text(
                    x1 + CELL_SIZE // 2,
                    y1 + CELL_SIZE // 2,
                    text=str(val),
                    fill=fg,
                    font=("Segoe UI", 20, weight),
                )

    # Draw thin and thick grid lines
    for i in range(10):
        width = 3 if i % 3 == 0 else 1
        color = COLORS["thick_line"] if i % 3 == 0 else COLORS["thin_line"]
        pos = i * CELL_SIZE
        canvas.create_line(pos, 0, pos, GRID_SIZE, width=width, fill=color)
        canvas.create_line(0, pos, GRID_SIZE, pos, width=width, fill=color)


def update_ui(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Synchronize labels, buttons, and grid display with current state."""
    draw_grid(state, ui)

    mode_label = "Custom" if state["custom_mode"] else state["difficulty"].title()
    ui["mode_var"].set(f"Mode: {mode_label}")
    ui["mistakes_var"].set(f"Mistakes: {state['mistakes']}")
    ui["hints_var"].set(f"Hints: {state['hints_used']}")
    ui["status_var"].set(state["status_text"])

    ui["solve_btn"].config(text="Stop" if state["animating"] else "Solve")

    # Update digit counts on number pad buttons
    counts = {n: 0 for n in range(1, 10)}
    for r in range(9):
        for c in range(9):
            v = state["board"][r][c]
            if 1 <= v <= 9:
                counts[v] += 1

    for n, btn in ui["num_buttons"].items():
        remaining = 9 - counts[n]
        if remaining <= 0:
            btn.config(text=f"{n}\n✓", fg=COLORS["accent_green"])
        else:
            btn.config(text=f"{n}\n({remaining})", fg=COLORS["text_fixed"])


def tick_timer(state: Dict[str, Any], ui: Dict[str, Any]) -> None:
    """Update the elapsed clock every second while a game is active."""
    if not state["game_over"]:
        elapsed = int(time.time() - state["start_time"])
        ui["timer_var"].set(f"Time: {format_elapsed(elapsed)}")
    ui["root"].after(1000, lambda: tick_timer(state, ui))


def make_button(
    parent: tk.Widget,
    text: str,
    command: Any,
    bg: str = COLORS["panel_hover"],
    fg: str = COLORS["text_fixed"],
    width: int = 12,
) -> tk.Button:
    """Helper function to create a consistently styled flat button."""
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=COLORS["accent"],
        activeforeground=COLORS["text_fixed"],
        relief=tk.FLAT,
        bd=0,
        padx=10,
        pady=7,
        width=width,
        cursor="hand2",
        font=("Segoe UI", 10, "bold"),
    )


def build_ui(root: tk.Tk, state: Dict[str, Any]) -> Dict[str, Any]:
    """Construct all Tkinter widgets and bind events."""
    root.title("Sudoku Solver & Game — Python Functions")
    root.configure(bg=COLORS["bg"])
    root.resizable(False, False)

    ui: Dict[str, Any] = {
        "root": root,
        "after_id": None,
        "mode_var": tk.StringVar(),
        "timer_var": tk.StringVar(value="Time: 00:00"),
        "mistakes_var": tk.StringVar(),
        "hints_var": tk.StringVar(),
        "status_var": tk.StringVar(),
        "animate_var": tk.BooleanVar(value=True),
        "speed_var": tk.IntVar(value=15),
        "num_buttons": {},
    }

    # Header bar
    header = tk.Frame(root, bg=COLORS["bg"], padx=20, pady=12)
    header.pack(fill=tk.X)

    tk.Label(
        header,
        text="SUDOKU SOLVER & GAME",
        bg=COLORS["bg"],
        fg=COLORS["text_fixed"],
        font=("Segoe UI", 18, "bold"),
    ).pack(side=tk.LEFT)

    stats = tk.Frame(header, bg=COLORS["bg"])
    stats.pack(side=tk.RIGHT)
    for var in (ui["mode_var"], ui["mistakes_var"], ui["hints_var"], ui["timer_var"]):
        tk.Label(
            stats,
            textvariable=var,
            bg=COLORS["panel"],
            fg=COLORS["text_fixed"],
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=4,
        ).pack(side=tk.LEFT, padx=4)

    # Main content area (Grid on left, Controls on right)
    main = tk.Frame(root, bg=COLORS["bg"], padx=20, pady=4)
    main.pack()

    canvas = tk.Canvas(
        main,
        width=GRID_SIZE,
        height=GRID_SIZE,
        bg=COLORS["grid_bg"],
        highlightthickness=2,
        highlightbackground=COLORS["thick_line"],
    )
    canvas.grid(row=0, column=0, padx=(0, 20), pady=4)
    canvas.bind("<Button-1>", lambda e: on_canvas_click(e, state, ui))
    ui["canvas"] = canvas

    side = tk.Frame(main, bg=COLORS["panel"], padx=16, pady=16)
    side.grid(row=0, column=1, sticky="ns", pady=4)

    # Difficulty / New Game Section
    tk.Label(
        side,
        text="NEW GAME",
        bg=COLORS["panel"],
        fg=COLORS["text_muted"],
        font=("Segoe UI", 9, "bold"),
    ).pack(anchor="w")

    diff_frame = tk.Frame(side, bg=COLORS["panel"], pady=6)
    diff_frame.pack(fill=tk.X)
    for idx, diff in enumerate(("easy", "medium", "hard")):
        btn = make_button(
            diff_frame,
            diff.title(),
            lambda d=diff: start_new_game(state, ui, d),
            width=7,
        )
        btn.grid(row=0, column=idx, padx=2)

    # Actions Section
    tk.Label(
        side,
        text="GAME & SOLVER ACTIONS",
        bg=COLORS["panel"],
        fg=COLORS["text_muted"],
        font=("Segoe UI", 9, "bold"),
    ).pack(anchor="w", pady=(10, 4))

    actions = tk.Frame(side, bg=COLORS["panel"])
    actions.pack(fill=tk.X)

    solve_btn = make_button(
        actions,
        "Solve",
        lambda: trigger_solve(state, ui),
        bg=COLORS["accent_green"],
        width=11,
    )
    solve_btn.grid(row=0, column=0, padx=3, pady=3)
    ui["solve_btn"] = solve_btn

    make_button(
        actions,
        "Hint",
        lambda: trigger_hint(state, ui),
        bg=COLORS["accent"],
        width=11,
    ).grid(row=0, column=1, padx=3, pady=3)

    make_button(
        actions,
        "Check",
        lambda: trigger_check(state, ui),
        bg=COLORS["accent_amber"],
        width=11,
    ).grid(row=1, column=0, padx=3, pady=3)

    make_button(
        actions,
        "Reset",
        lambda: reset_current_board(state, ui),
        width=11,
    ).grid(row=1, column=1, padx=3, pady=3)

    make_button(
        actions,
        "Custom Board",
        lambda: enter_custom_mode(state, ui),
        width=11,
    ).grid(row=2, column=0, padx=3, pady=3)

    make_button(
        actions,
        "Paste 81-Char",
        lambda: paste_custom_puzzle(state, ui),
        width=11,
    ).grid(row=2, column=1, padx=3, pady=3)

    # Solver Animation Controls
    anim_frame = tk.Frame(side, bg=COLORS["panel"], pady=8)
    anim_frame.pack(fill=tk.X)

    tk.Checkbutton(
        anim_frame,
        text="Animate Solver",
        variable=ui["animate_var"],
        bg=COLORS["panel"],
        fg=COLORS["text_fixed"],
        selectcolor=COLORS["bg"],
        activebackground=COLORS["panel"],
        activeforeground=COLORS["text_fixed"],
        font=("Segoe UI", 9),
    ).pack(side=tk.LEFT)

    tk.Scale(
        anim_frame,
        from_=1,
        to=60,
        orient=tk.HORIZONTAL,
        variable=ui["speed_var"],
        bg=COLORS["panel"],
        fg=COLORS["text_muted"],
        highlightthickness=0,
        troughcolor=COLORS["bg"],
        length=95,
        showvalue=False,
    ).pack(side=tk.RIGHT)
    tk.Label(
        anim_frame,
        text="Delay:",
        bg=COLORS["panel"],
        fg=COLORS["text_muted"],
        font=("Segoe UI", 9),
    ).pack(side=tk.RIGHT, padx=(0, 4))

    # Number Pad
    tk.Label(
        side,
        text="NUMBER PAD",
        bg=COLORS["panel"],
        fg=COLORS["text_muted"],
        font=("Segoe UI", 9, "bold"),
    ).pack(anchor="w", pady=(8, 4))

    pad = tk.Frame(side, bg=COLORS["panel"])
    pad.pack()
    for n in range(1, 10):
        r, c = divmod(n - 1, 3)
        btn = tk.Button(
            pad,
            text=f"{n}\n(9)",
            command=lambda num=n: place_number(state, ui, num),
            bg=COLORS["bg"],
            fg=COLORS["text_fixed"],
            activebackground=COLORS["accent"],
            activeforeground=COLORS["text_fixed"],
            relief=tk.FLAT,
            width=7,
            height=2,
            cursor="hand2",
            font=("Segoe UI", 10, "bold"),
        )
        btn.grid(row=r, column=c, padx=3, pady=3)
        ui["num_buttons"][n] = btn

    make_button(
        side,
        "Erase Cell (0 / Del)",
        lambda: place_number(state, ui, 0),
        bg=COLORS["accent_red"],
        width=22,
    ).pack(pady=(8, 0))

    # Status footer
    footer = tk.Frame(root, bg=COLORS["bg"], padx=20, pady=10)
    footer.pack(fill=tk.X)
    tk.Label(
        footer,
        textvariable=ui["status_var"],
        bg=COLORS["bg"],
        fg=COLORS["text_user"],
        font=("Segoe UI", 10),
        anchor="w",
    ).pack(side=tk.LEFT)

    tk.Label(
        footer,
        text="Keys: 1-9 enter | Arrows/WASD move | Backspace/0 erase",
        bg=COLORS["bg"],
        fg=COLORS["text_muted"],
        font=("Segoe UI", 9),
        anchor="e",
    ).pack(side=tk.RIGHT)

    root.bind("<Key>", lambda e: on_key_press(e, state, ui))
    return ui


def run_gui_app() -> None:
    """Launch the Sudoku Tkinter GUI application."""
    root = tk.Tk()
    state = create_app_state()
    ui = build_ui(root, state)
    start_new_game(state, ui, "medium")
    tick_timer(state, ui)
    root.mainloop()


if __name__ == "__main__":
    run_gui_app()
