"""
Sudoku Solver & Game Application (Terminal / CLI - Function-Based)
------------------------------------------------------------------
Interactive command-line Sudoku game built with pure Python functions.
"""

import time
from typing import Optional

from sudoku_engine import (
    Board,
    copy_board,
    find_mistakes,
    format_board,
    generate_puzzle,
    get_hint,
    is_board_complete,
    is_valid_move,
    parse_board_string,
    solve_board,
    validate_initial_board,
)


def print_banner() -> None:
    """Display the game title banner."""
    print("\n" + "=" * 44)
    print("       SUDOKU SOLVER & GAME (PYTHON)")
    print("=" * 44)


def print_help() -> None:
    """Print available in-game commands."""
    print("\nCommands:")
    print("  <row> <col> <num>  -> Place 1-9 at (row, col), e.g. '2 4 7'")
    print("  <row> <col> 0      -> Clear cell (row, col)")
    print("  hint               -> Fill one cell automatically")
    print("  check              -> Check current entries for mistakes")
    print("  solve              -> Solve the entire puzzle")
    print("  reset              -> Reset to starting clues")
    print("  help               -> Show commands")
    print("  quit               -> Return to main menu\n")


def play_game(puzzle: Board, solution: Optional[Board], label: str) -> None:
    """Run an interactive Sudoku game session in the terminal."""
    board = copy_board(puzzle)
    fixed = [[puzzle[r][c] != 0 for c in range(9)] for r in range(9)]
    mistakes = 0
    hints = 0
    start_time = time.time()

    print(f"\nStarted {label} Sudoku! Type 'help' for commands.")
    print_help()

    while True:
        elapsed = int(time.time() - start_time)
        mins, secs = divmod(elapsed, 60)
        print(f"\n[{label}] Time: {mins:02d}:{secs:02d} | Mistakes: {mistakes} | Hints: {hints}")
        print(format_board(board, show_coords=True))

        if is_board_complete(board):
            print(f"\nCongratulations! Puzzle solved in {mins:02d}:{secs:02d}!")
            break

        try:
            raw = input("\nEnter move or command: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting game.")
            return

        if not raw:
            continue
        if raw in ("quit", "exit", "q", "menu"):
            break
        if raw == "help":
            print_help()
            continue
        if raw == "reset":
            board = copy_board(puzzle)
            print("Board reset to starting clues.")
            continue
        if raw == "check":
            bad = find_mistakes(board, solution)
            if not bad:
                print("No mistakes found so far!")
            else:
                coords = ", ".join(f"({r + 1},{c + 1})" for r, c in bad)
                print(f"Mistake(s) at: {coords}")
            continue
        if raw == "hint":
            if solution is None:
                candidate = copy_board(board)
                if not solve_board(candidate):
                    print("This board currently has no valid solution.")
                    continue
                solution = candidate
            hint = get_hint(board, solution)
            if hint is None:
                print("Board is already solved!")
            else:
                r, c, val = hint
                board[r][c] = val
                hints += 1
                print(f"Hint: placed {val} at row {r + 1}, col {c + 1}.")
            continue
        if raw == "solve":
            solved_board = copy_board(puzzle)
            if solve_board(solved_board):
                board = solved_board
                print("\nSolved by Python Backtracking Solver:")
                print(format_board(board, show_coords=True))
                break
            print("This puzzle has no valid solution.")
            continue

        parts = raw.split()
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            r, c, val = (int(parts[0]) - 1, int(parts[1]) - 1, int(parts[2]))
            if not (0 <= r < 9 and 0 <= c < 9 and 0 <= val <= 9):
                print("Row and col must be 1-9, and value must be 0-9.")
                continue
            if fixed[r][c]:
                print("Cannot overwrite a starting clue.")
                continue
            if val == 0:
                board[r][c] = 0
                print(f"Cleared ({r + 1}, {c + 1}).")
            elif solution is not None:
                board[r][c] = val
                if val != solution[r][c]:
                    mistakes += 1
                    print(f"Warning: {val} does not match the solution at ({r + 1}, {c + 1}).")
            elif is_valid_move(board, r, c, val):
                board[r][c] = val
            else:
                mistakes += 1
                print(f"Invalid move: {val} conflicts with row, column, or 3x3 box.")
        else:
            print("Unknown command. Type 'help' to see valid inputs.")


def custom_puzzle_flow() -> None:
    """Allow the user to input a custom Sudoku puzzle and solve or play it."""
    print("\nEnter 81 characters (1-9 for clues, 0 or '.' for empty).")
    print("You can paste a single 81-char line, or enter 9 rows one by one:")
    lines = []
    first = input("Line 1 (or full 81 chars): ").strip()
    if len([ch for ch in first if not ch.isspace() and ch not in "|+-,"]) == 81:
        raw = first
    else:
        lines.append(first)
        for i in range(2, 10):
            lines.append(input(f"Line {i}: ").strip())
        raw = "".join(lines)

    board = parse_board_string(raw)
    if board is None:
        print("Invalid input: expected exactly 81 digits (0-9 or '.').")
        return

    is_ok, conflict = validate_initial_board(board)
    if not is_ok:
        print(f"Invalid puzzle: conflict at row {conflict[0] + 1}, col {conflict[1] + 1}.")
        return

    solution = copy_board(board)
    if not solve_board(solution):
        print("This puzzle has no valid solution.")
        return

    choice = input("Type 's' to solve immediately, or 'p' to play it yourself [s/p]: ").strip().lower()
    if choice == "p":
        play_game(board, solution, "Custom")
    else:
        print("\nSolved Custom Puzzle:")
        print(format_board(solution, show_coords=True))


def run_cli_app() -> None:
    """Run the main CLI menu loop."""
    print_banner()
    while True:
        print("\nMain Menu:")
        print("  1. New Game — Easy")
        print("  2. New Game — Medium")
        print("  3. New Game — Hard")
        print("  4. Solve / Play Custom Puzzle")
        print("  5. Quit")

        try:
            choice = input("Select an option (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return

        if choice == "1":
            puzzle, solution = generate_puzzle("easy")
            play_game(puzzle, solution, "Easy")
        elif choice == "2":
            puzzle, solution = generate_puzzle("medium")
            play_game(puzzle, solution, "Medium")
        elif choice == "3":
            puzzle, solution = generate_puzzle("hard")
            play_game(puzzle, solution, "Hard")
        elif choice == "4":
            custom_puzzle_flow()
        elif choice == "5":
            print("Thanks for playing!")
            return
        else:
            print("Please enter a number from 1 to 5.")


if __name__ == "__main__":
    run_cli_app()
