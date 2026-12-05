"""Unit tests for the function-based Sudoku solver and game engine."""

import unittest

from sudoku_engine import (
    DIFFICULTY_CLUES,
    copy_board,
    count_solutions,
    create_empty_board,
    find_empty_cell,
    find_mistakes,
    format_board,
    generate_puzzle,
    get_hint,
    is_board_complete,
    is_valid_move,
    parse_board_string,
    solve_board,
    solve_with_steps,
    validate_initial_board,
)
from sudoku_web import (
    handle_check,
    handle_hint,
    handle_new_game,
    handle_parse_puzzle,
    handle_solve,
    handle_solve_steps,
)

SAMPLE_PUZZLE = (
    "530070000"
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

SAMPLE_SOLUTION = (
    "534678912"
    "672195348"
    "198342567"
    "859761423"
    "426853791"
    "713924856"
    "961537284"
    "287419635"
    "345286179"
)


class TestSudokuEngine(unittest.TestCase):
    def test_create_and_parse_board(self) -> None:
        empty = create_empty_board()
        self.assertEqual(len(empty), 9)
        self.assertTrue(all(len(row) == 9 and all(v == 0 for v in row) for row in empty))

        board = parse_board_string(SAMPLE_PUZZLE)
        self.assertIsNotNone(board)
        self.assertEqual(board[0][0], 5)
        self.assertEqual(board[0][2], 0)
        self.assertIsNone(parse_board_string("123"))
        self.assertIsNone(parse_board_string("x" * 81))

    def test_is_valid_move_and_validate(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        assert board is not None
        self.assertTrue(validate_initial_board(board)[0])
        self.assertTrue(is_valid_move(board, 0, 2, 4))
        self.assertFalse(is_valid_move(board, 0, 2, 5))  # row conflict
        self.assertFalse(is_valid_move(board, 0, 2, 8))  # column & box conflict

        bad = copy_board(board)
        bad[0][2] = 5
        ok, conflict = validate_initial_board(bad)
        self.assertFalse(ok)
        self.assertIsNotNone(conflict)

    def test_solve_known_puzzle(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        expected = parse_board_string(SAMPLE_SOLUTION)
        assert board is not None and expected is not None

        self.assertTrue(solve_board(board))
        self.assertEqual(board, expected)
        self.assertTrue(is_board_complete(board))
        self.assertIsNone(find_empty_cell(board))

    def test_solve_unsolvable_board(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        assert board is not None
        # Force an impossible conflict
        board[0][1] = 5
        self.assertFalse(solve_board(board))

    def test_solve_with_steps_generator(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        expected = parse_board_string(SAMPLE_SOLUTION)
        assert board is not None and expected is not None

        gen = solve_with_steps(board)
        steps = 0
        try:
            while True:
                _, _, _, action = next(gen)
                self.assertIn(action, ("try", "backtrack"))
                steps += 1
        except StopIteration as stop:
            self.assertTrue(stop.value)

        self.assertGreater(steps, 0)
        self.assertEqual(board, expected)

    def test_generate_puzzle_uniqueness_and_difficulties(self) -> None:
        for diff, expected_clues in DIFFICULTY_CLUES.items():
            puzzle, solution = generate_puzzle(diff)
            self.assertTrue(is_board_complete(solution))
            self.assertEqual(count_solutions(puzzle, limit=2), 1)
            clue_count = sum(1 for r in range(9) for c in range(9) if puzzle[r][c] != 0)
            self.assertGreaterEqual(clue_count, expected_clues)

    def test_hint_and_mistakes(self) -> None:
        puzzle = parse_board_string(SAMPLE_PUZZLE)
        solution = parse_board_string(SAMPLE_SOLUTION)
        assert puzzle is not None and solution is not None

        hint = get_hint(puzzle, solution)
        self.assertIsNotNone(hint)
        r, c, val = hint
        self.assertEqual(val, solution[r][c])

        wrong = copy_board(puzzle)
        wrong[0][2] = 9 if solution[0][2] != 9 else 1
        mistakes = find_mistakes(wrong, solution)
        self.assertIn((0, 2), mistakes)

    def test_format_board(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        assert board is not None
        rendered = format_board(board, show_coords=True)
        self.assertIn("1 2 3   4 5 6   7 8 9", rendered)
        self.assertIn("5 3 .", rendered)


class TestSudokuWebHandlers(unittest.TestCase):
    def test_web_new_game_and_solve(self) -> None:
        status, data = handle_new_game({"difficulty": "easy"})
        self.assertEqual(status, 200)
        self.assertEqual(data["difficulty"], "easy")

        status2, solved = handle_solve({"board": data["puzzle"]})
        self.assertEqual(status2, 200)
        self.assertTrue(solved["solved"])
        self.assertEqual(solved["solution"], data["solution"])

    def test_web_solve_steps_and_hint(self) -> None:
        board = parse_board_string(SAMPLE_PUZZLE)
        expected = parse_board_string(SAMPLE_SOLUTION)
        assert board is not None and expected is not None

        status, steps_data = handle_solve_steps({"board": board})
        self.assertEqual(status, 200)
        self.assertTrue(steps_data["solved"])
        self.assertGreater(len(steps_data["steps"]), 0)
        self.assertEqual(steps_data["solution"], expected)

        status_h, hint_data = handle_hint({"board": board})
        self.assertEqual(status_h, 200)
        self.assertIsNotNone(hint_data["hint"])

    def test_web_check_and_parse(self) -> None:
        status_p, parsed = handle_parse_puzzle({"text": SAMPLE_PUZZLE})
        self.assertEqual(status_p, 200)
        self.assertTrue(parsed["valid"])
        self.assertTrue(parsed["has_solution"])

        status_c, checked = handle_check({"board": parsed["solution"], "solution": parsed["solution"]})
        self.assertEqual(status_c, 200)
        self.assertTrue(checked["complete"])
        self.assertEqual(checked["mistakes"], [])


if __name__ == "__main__":
    unittest.main()
