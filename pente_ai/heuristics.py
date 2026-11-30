"""Interface stubs for non-terminal Pente position evaluation."""

from __future__ import annotations

from .game import BOARD_SIZE, Move, PenteGame, Player
from .enums import Stone, Heuristic

DEFENSE_BIAS = 1.1


_WIN_SCORE = 1_000_000


def evaluate(game: PenteGame, player: Player, move: Move, depth_remaining: int) -> int:
    """Score a non-terminal position from ``player``'s perspective."""
    _BoardHelper.validate_inputs(game, player)

    opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE

    winner = game.winner
    if winner is None:
        try:
            winner = game.check_winner(move[0], move[1], player)
            if winner is None:
                winner = game.check_winner(move[0], move[1], opponent)
        except NotImplementedError:
            winner = None

    if winner is not None:
        terminal = _WIN_SCORE + max(depth_remaining, 0)
        return terminal if winner == player else -terminal

    player_score = (
        score_patterns(game, player)
        + score_capture_progress(game, player)
        + score_vulnerable_pairs(game, player)
    )
    opponent_score = (
        score_patterns(game, opponent)
        + score_capture_progress(game, opponent)
        + score_vulnerable_pairs(game, opponent)
    )

    return int(round(player_score - DEFENSE_BIAS * opponent_score))


def score_patterns(game: PenteGame, player: Player) -> int:
    """Score contiguous and split line patterns for one player."""
    _BoardHelper.validate_inputs(game, player)

    board = game.board
    directions = ((0, 1), (1, 0), (1, 1), (1, -1))
    total_score = 0

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            cell = board[row][col]

            if cell == player:
                for dr, dc in directions:
                    prev_r, prev_c = row - dr, col - dc
                    if _BoardHelper.in_bounds(prev_r, prev_c) and board[prev_r][prev_c] == player:
                        continue

                    length = _BoardHelper.count_run(board, row, col, dr, dc, player)
                    after_r, after_c = row + length * dr, col + length * dc
                    open_ends = int(_BoardHelper.is_open(board, prev_r, prev_c)) + int(
                        _BoardHelper.is_open(board, after_r, after_c)
                    )

                    if length >= 5:
                        total_score += Heuristic.FIVE_PAIR.value
                    elif length == 4:
                        if open_ends == 2:
                            total_score += Heuristic.FOUR_PAIR_NO_OPPONENT_STONE.value
                        elif open_ends == 1:
                            total_score += Heuristic.FOUR_PAIR_OPPONENT_STONE.value
                    elif length == 3:
                        if open_ends == 2:
                            total_score += Heuristic.THREE_PAIR_NO_OPPONENT_STONE.value
                        elif open_ends == 1:
                            total_score += Heuristic.THREE_PAIR_OPPONENT_STONE.value
                    elif length == 2 and open_ends >= 1:
                        total_score += Heuristic.TWO_PAIR.value
                    elif length == 1 and open_ends >= 1:
                        total_score += Heuristic.ONE_PAIR.value

            elif cell == Stone.EMPTY:
                for dr, dc in directions:
                    left_len = _BoardHelper.count_run(board, row - dr, col - dc, -dr, -dc, player)
                    if left_len == 0:
                        continue
                    right_len = _BoardHelper.count_run(board, row + dr, col + dc, dr, dc, player)
                    if right_len == 0:
                        continue

                    combined = left_len + right_len
                    left_outer_r = row - (left_len + 1) * dr
                    left_outer_c = col - (left_len + 1) * dc
                    right_outer_r = row + (right_len + 1) * dr
                    right_outer_c = col + (right_len + 1) * dc
                    open_ends = int(_BoardHelper.is_open(board, left_outer_r, left_outer_c)) + int(
                        _BoardHelper.is_open(board, right_outer_r, right_outer_c)
                    )

                    if combined >= 4:
                        total_score += Heuristic.FOUR_PAIR_OPPONENT_STONE.value
                    elif combined == 3:
                        if open_ends == 2:
                            total_score += Heuristic.THREE_PAIR_NO_OPPONENT_STONE.value
                        elif open_ends == 1:
                            total_score += Heuristic.THREE_PAIR_OPPONENT_STONE.value
                    elif combined == 2 and open_ends >= 1:
                        total_score += Heuristic.TWO_PAIR.value

    return total_score


def score_capture_progress(game: PenteGame, player: Player) -> int:
    """Score captured stones and proximity to the capture-win threshold."""
    _BoardHelper.validate_inputs(game, player)

    captured_stones = min(max(game.captures.get(player, 0), 0), 10)
    if captured_stones == 0:
        return 0

    pairs = captured_stones // 2
    base_score = pairs * Heuristic.CAPTURE.value
    proximity_bonus = (pairs * (pairs - 1) // 2) * 100
    return base_score + proximity_bonus


def score_vulnerable_pairs(game: PenteGame, player: Player) -> int:
    """Return the heuristic penalty for pairs vulnerable to capture."""
    _BoardHelper.validate_inputs(game, player)

    opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE
    board = game.board
    directions = ((0, 1), (1, 0), (1, 1), (1, -1))
    vulnerable_count = 0

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col] != player:
                continue

            for dr, dc in directions:
                prev_r, prev_c = row - dr, col - dc
                if _BoardHelper.in_bounds(prev_r, prev_c) and board[prev_r][prev_c] == player:
                    continue

                if _BoardHelper.count_run(board, row, col, dr, dc, player) != 2:
                    continue

                after_r, after_c = row + 2 * dr, col + 2 * dc
                if not (_BoardHelper.in_bounds(prev_r, prev_c) and _BoardHelper.in_bounds(after_r, after_c)):
                    continue

                prev_cell = board[prev_r][prev_c]
                after_cell = board[after_r][after_c]
                if (prev_cell == opponent and after_cell == Stone.EMPTY) or (
                    prev_cell == Stone.EMPTY and after_cell == opponent
                ):
                    vulnerable_count += 1

    return vulnerable_count * Heuristic.VULNERABLE_PAIRS.value


class _BoardHelper:
    """Internal board scanning helpers for heuristic evaluation."""

    @staticmethod
    def validate_inputs(game: PenteGame, player: Player) -> None:
        if game is None or player not in (Stone.WHITE, Stone.BLACK):
            raise ValueError("invalid inputs")

    @staticmethod
    def in_bounds(row: int, col: int) -> bool:
        return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE

    @staticmethod
    def count_run(
        board: list[list[Stone]],
        row: int,
        col: int,
        dr: int,
        dc: int,
        player: Player,
    ) -> int:
        count = 0
        r, c = row, col
        while _BoardHelper.in_bounds(r, c) and board[r][c] == player:
            count += 1
            r += dr
            c += dc
        return count

    @staticmethod
    def is_open(board: list[list[Stone]], row: int, col: int) -> bool:
        return _BoardHelper.in_bounds(row, col) and board[row][col] == Stone.EMPTY
