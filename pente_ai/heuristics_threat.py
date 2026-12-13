"""Threat-oriented position evaluation, independent of the pattern heuristic."""

from __future__ import annotations

from .enums import HeuristicThreat 

from .enums import Stone
from .game import BOARD_SIZE, Move, PenteGame, Player

_WIN_SCORE = 1_000_000



def evaluate_threat(
    game: PenteGame,
    player: Player,
    move: Move,
    depth_remaining: int,
) -> int:
    if game is None or player not in (Stone.WHITE, Stone.BLACK):
        raise ValueError("invalid inputs")

    opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE
    winner = game.winner
    row, col = move
    if (
        winner is None
        and PenteGame.in_bounds(row, col)
        and game.board[row][col] == player
    ):
        winner = game.check_winner(row, col, player)

    if winner is not None:
        terminal = _WIN_SCORE + max(depth_remaining, 0)
        return terminal if winner == player else -terminal

    player_score = _score_side(game, player)
    opponent_score = _score_side(game, opponent)
    tempo = (
        HeuristicThreat.TEMPO.value
        if game.current_player == player
        else -HeuristicThreat.TEMPO.value
    )
    return player_score - opponent_score + tempo


def _score_side(game: PenteGame, side: Player) -> int:
    open_fours, four_threats, open_threes, forks = _line_threats(game, side)
    opponent = Stone.BLACK if side == Stone.WHITE else Stone.WHITE
    capture_opportunities = _captureable_pairs(game, opponent, side)
    vulnerable_pairs = _captureable_pairs(game, side, opponent)
    captures = min(max(game.captures.get(side, 0), 0), 10)

    return (
        open_fours * HeuristicThreat.OPEN_FOUR.value
        + four_threats * HeuristicThreat.FOUR_THREAT.value
        + open_threes * HeuristicThreat.OPEN_THREE.value
        + forks * HeuristicThreat.FORK.value
        + capture_opportunities * HeuristicThreat.CAPTURE_OPPORTUNITY.value
        - vulnerable_pairs * HeuristicThreat.VULNERABLE_PAIR.value
        + captures * HeuristicThreat.CAPTURED_STONE.value
        + max(0, captures - 5) ** 2 * HeuristicThreat.NEAR_CAPTURE_WIN.value
        + _center_score(game, side)
    )


def _line_threats(
    game: PenteGame,
    side: Player,
) -> tuple[int, int, int, int]:
    """Count open fours, one-point fours, open threes, and fork branches."""
    open_fours = 0
    four_threats = 0
    open_threes = 0
    for coordinates in _all_lines():
        line = [game.board[row][col] for row, col in coordinates]
        for start in range(len(line)):
            if start + 6 <= len(line):
                window = line[start : start + 6]
                middle = window[1:5]
                if (
                    window[0] == Stone.EMPTY
                    and window[5] == Stone.EMPTY
                    and middle.count(side) == 4
                ):
                    open_fours += 1
                elif (
                    window[0] == Stone.EMPTY
                    and window[5] == Stone.EMPTY
                    and middle.count(side) == 3
                    and middle.count(Stone.EMPTY) == 1
                ):
                    open_threes += 1

            if start + 5 <= len(line):
                window = line[start : start + 5]
                if window.count(side) == 4 and window.count(Stone.EMPTY) == 1:
                    four_threats += 1
                elif (
                    window[0] == Stone.EMPTY
                    and window[4] == Stone.EMPTY
                    and window[1:4].count(side) == 3
                ):
                    open_threes += 1

    forks = min(3, max(0, open_fours + open_threes - 1))
    return open_fours, four_threats, open_threes, forks


def _captureable_pairs(
    game: PenteGame,
    pair_owner: Player,
    capturing_side: Player,
) -> int:
    """Count distinct pairs a legal next placement could capture."""
    pairs: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    directions = (
        (-1, -1), (-1, 0), (-1, 1), (0, -1),
        (0, 1), (1, -1), (1, 0), (1, 1),
    )
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if game.board[row][col] != Stone.EMPTY:
                continue
            for dr, dc in directions:
                first = (row + dr, col + dc)
                second = (row + 2 * dr, col + 2 * dc)
                anchor = (row + 3 * dr, col + 3 * dc)
                if not all(game.in_bounds(r, c) for r, c in (first, second, anchor)):
                    continue
                if (
                    game.board[first[0]][first[1]] == pair_owner
                    and game.board[second[0]][second[1]] == pair_owner
                    and game.board[anchor[0]][anchor[1]] == capturing_side
                ):
                    pairs.add(tuple(sorted((first, second))))
    return len(pairs)


def _center_score(game: PenteGame, side: Player) -> int:
    """Give each stone a small, distance-scaled center-proximity value."""
    center = BOARD_SIZE // 2
    total = 0
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if game.board[row][col] == side:
                distance = max(abs(row - center), abs(col - center))
                total += max(0, center - distance) * HeuristicThreat.CENTER_PROXIMITY.value
    return total


def _all_lines() -> list[list[tuple[int, int]]]:
    """Return each row, column, and diagonal exactly once."""
    lines = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                if PenteGame.in_bounds(row - dr, col - dc):
                    continue
                line = []
                current_row, current_col = row, col
                while PenteGame.in_bounds(current_row, current_col):
                    line.append((current_row, current_col))
                    current_row += dr
                    current_col += dc
                lines.append(line)
    return lines
