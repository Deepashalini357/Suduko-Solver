"""
Sudoku Solver & Game Engine (Function-Based Architecture)
-------------------------------------------------------
Pure Python functions for validating, solving, generating, and playing Sudoku.
Board representation: 9x9 list of lists of ints (0 represents an empty cell).
"""

import random
from typing import Dict, Generator, List, Optional, Set, Tuple

Board = List[List[int]]

DIFFICULTY_CLUES: Dict[str, int] = {
    "easy": 40,
    "medium": 32,
    "hard": 25,
}


def create_empty_board() -> Board:
    """Create and return an empty 9x9 Sudoku board filled with zeros."""
    return [[0 for _ in range(9)] for _ in range(9)]


def copy_board(board: Board) -> Board:
    """Return a deep copy of a 9x9 Sudoku board."""
    return [row[:] for row in board]


def is_valid_move(board: Board, row: int, col: int, num: int) -> bool:
    """Check whether placing `num` (1-9) at `(row, col)` obeys Sudoku rules."""
    if not (1 <= num <= 9):
        return False

    # Check row and column
    for i in range(9):
        if i != col and board[row][i] == num:
            return False
        if i != row and board[i][col] == num:
            return False

    # Check 3x3 subgrid
    box_row = (row // 3) * 3
    box_col = (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if (r != row or c != col) and board[r][c] == num:
                return False

    return True


def validate_initial_board(board: Board) -> Tuple[bool, Optional[Tuple[int, int]]]:
    """
    Verify that a partially filled board has no rule conflicts.
    Returns (True, None) if valid, or (False, (row, col)) for the first conflict.
    """
    if len(board) != 9 or any(len(row) != 9 for row in board):
        return False, None

    for r in range(9):
        for c in range(9):
            val = board[r][c]
            if val == 0:
                continue
            if not (1 <= val <= 9) or not is_valid_move(board, r, c, val):
                return False, (r, c)
    return True, None


def get_candidates(board: Board, row: int, col: int) -> List[int]:
    """Return all valid candidate numbers (1-9) for an empty cell."""
    if board[row][col] != 0:
        return []
    used: Set[int] = set(board[row])
    used.update(board[r][col] for r in range(9))
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            used.add(board[r][c])
    return [n for n in range(1, 10) if n not in used]


def find_empty_cell(board: Board) -> Optional[Tuple[int, int]]:
    """Find the next empty cell (row, col) in row-major order, or None if full."""
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                return r, c
    return None


def find_best_empty_cell(board: Board) -> Optional[Tuple[int, int, List[int]]]:
    """
    Minimum Remaining Values (MRV) heuristic:
    Find the empty cell with the fewest valid candidates to speed up backtracking.
    Returns (row, col, candidates) or None if the board is completely filled.
    """
    best_cell: Optional[Tuple[int, int, List[int]]] = None
    best_count = 10

    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                candidates = get_candidates(board, r, c)
                if len(candidates) == 0:
                    return r, c, []
                if len(candidates) < best_count:
                    best_count = len(candidates)
                    best_cell = (r, c, candidates)
                    if best_count == 1:
                        return best_cell
    return best_cell


def solve_board(board: Board, randomize: bool = False) -> bool:
    """
    Solve the Sudoku board in-place using recursive backtracking.
    Returns True if a solution exists, False otherwise.
    """
    is_ok, _ = validate_initial_board(board)
    if not is_ok:
        return False
    return _solve_recursive(board, randomize)


def _solve_recursive(board: Board, randomize: bool) -> bool:
    """Internal recursive backtracking helper using MRV cell selection."""
    cell = find_best_empty_cell(board)
    if cell is None:
        return True

    row, col, candidates = cell
    if not candidates:
        return False

    if randomize:
        random.shuffle(candidates)

    for num in candidates:
        board[row][col] = num
        if _solve_recursive(board, randomize):
            return True
        board[row][col] = 0

    return False


def solve_with_steps(
    board: Board,
) -> Generator[Tuple[int, int, int, str], None, bool]:
    """
    Generator that solves a copy of the board step-by-step for animation.
    Yields (row, col, value, action) where action is 'try' or 'backtrack'.
    Returns True if solved, False if unsolvable.
    """
    is_ok, _ = validate_initial_board(board)
    if not is_ok:
        return False

    def _step(b: Board) -> Generator[Tuple[int, int, int, str], None, bool]:
        cell = find_best_empty_cell(b)
        if cell is None:
            return True

        row, col, candidates = cell
        if not candidates:
            return False

        for num in candidates:
            b[row][col] = num
            yield (row, col, num, "try")
            solved = yield from _step(b)
            if solved:
                return True
            b[row][col] = 0
            yield (row, col, 0, "backtrack")

        return False

    return (yield from _step(board))


def count_solutions(board: Board, limit: int = 2) -> int:
    """
    Count solutions for `board`, stopping early once `limit` solutions are found.
    Used to guarantee generated puzzles have a unique solution.
    """
    is_ok, _ = validate_initial_board(board)
    if not is_ok:
        return 0

    working = copy_board(board)

    def _count(b: Board) -> int:
        cell = find_best_empty_cell(b)
        if cell is None:
            return 1
        row, col, candidates = cell
        if not candidates:
            return 0

        total = 0
        for num in candidates:
            b[row][col] = num
            total += _count(b)
            b[row][col] = 0
            if total >= limit:
                return total
        return total

    return _count(working)


def _fill_diagonal_boxes(board: Board) -> None:
    """Fill the three independent diagonal 3x3 boxes with random permutations."""
    for start in (0, 3, 6):
        nums = list(range(1, 10))
        random.shuffle(nums)
        idx = 0
        for r in range(start, start + 3):
            for c in range(start, start + 3):
                board[r][c] = nums[idx]
                idx += 1


def generate_puzzle(difficulty: str = "medium") -> Tuple[Board, Board]:
    """
    Generate a new Sudoku puzzle with a unique solution.
    Returns (puzzle_board, solution_board).
    """
    diff_key = difficulty.lower()
    target_clues = DIFFICULTY_CLUES.get(diff_key, DIFFICULTY_CLUES["medium"])

    solution = create_empty_board()
    _fill_diagonal_boxes(solution)
    solve_board(solution, randomize=True)

    puzzle = copy_board(solution)
    positions = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(positions)

    clues_remaining = 81
    for r, c in positions:
        if clues_remaining <= target_clues:
            break
        backup = puzzle[r][c]
        puzzle[r][c] = 0

        if count_solutions(puzzle, limit=2) != 1:
            puzzle[r][c] = backup
        else:
            clues_remaining -= 1

    return puzzle, solution


def get_hint(board: Board, solution: Board) -> Optional[Tuple[int, int, int]]:
    """
    Find a hint `(row, col, correct_value)` for an empty or incorrect cell.
    Returns None if the board already matches the solution.
    """
    empty_or_wrong: List[Tuple[int, int]] = []
    for r in range(9):
        for c in range(9):
            if board[r][c] != solution[r][c]:
                empty_or_wrong.append((r, c))

    if not empty_or_wrong:
        return None

    row, col = random.choice(empty_or_wrong)
    return row, col, solution[row][col]


def find_mistakes(board: Board, solution: Optional[Board] = None) -> List[Tuple[int, int]]:
    """
    Return a list of `(row, col)` coordinates that contain incorrect entries.
    If `solution` is provided, compares filled cells against `solution`.
    Otherwise, checks for Sudoku rule conflicts among filled cells.
    """
    mistakes: List[Tuple[int, int]] = []
    for r in range(9):
        for c in range(9):
            val = board[r][c]
            if val == 0:
                continue
            if solution is not None:
                if val != solution[r][c]:
                    mistakes.append((r, c))
            elif not is_valid_move(board, r, c, val):
                mistakes.append((r, c))
    return mistakes


def is_board_complete(board: Board) -> bool:
    """Return True if every cell is filled (1-9) and all Sudoku rules are satisfied."""
    for r in range(9):
        for c in range(9):
            val = board[r][c]
            if val == 0 or not is_valid_move(board, r, c, val):
                return False
    return True


def parse_board_string(text: str) -> Optional[Board]:
    """
    Parse an 81-character puzzle string (digits 1-9, and 0 or '.' for empty).
    Whitespace and separators are ignored. Returns None if invalid length/chars.
    """
    cleaned = [ch for ch in text if not ch.isspace() and ch not in "|+-,"]
    if len(cleaned) != 81:
        return None

    board = create_empty_board()
    for idx, ch in enumerate(cleaned):
        r, c = divmod(idx, 9)
        if ch in ("0", "."):
            board[r][c] = 0
        elif "1" <= ch <= "9":
            board[r][c] = int(ch)
        else:
            return None
    return board


def format_board(board: Board, show_coords: bool = False) -> str:
    """Return a readable ASCII representation of the 9x9 Sudoku board."""
    lines: List[str] = []
    if show_coords:
        lines.append("    1 2 3   4 5 6   7 8 9")
        lines.append("  +-------+-------+-------+")
    else:
        lines.append("+-------+-------+-------+")

    for r in range(9):
        row_cells = [str(board[r][c]) if board[r][c] != 0 else "." for c in range(9)]
        formatted_row = (
            f"{' '.join(row_cells[0:3])} | "
            f"{' '.join(row_cells[3:6])} | "
            f"{' '.join(row_cells[6:9])}"
        )
        prefix = f"{r + 1} | " if show_coords else "| "
        lines.append(f"{prefix}{formatted_row} |")
        if r in (2, 5, 8):
            lines.append("  +-------+-------+-------+" if show_coords else "+-------+-------+-------+")

    return "\n".join(lines)
