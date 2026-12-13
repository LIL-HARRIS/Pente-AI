"""Candidate generation and alpha-beta search for Pente."""

from __future__ import annotations

from math import inf

from .enums import HeuristicType, Minimax, Stone
from .game import BOARD_SIZE, Move, PenteGame, Player
from .heuristics import score_patterns
from .heuristics_registry import Evaluator, get_evaluator

WIN_SCORE = 1_000_000
DEFAULT_EVALUATOR = get_evaluator(HeuristicType.PATTERN)


def candidate_moves(game: PenteGame, radius: int = Minimax.RADIUS.value) -> list[Move]:
    """Return empty points within ``radius`` of a stone, in board order.

    With an empty board, the center is the only useful first move. A negative
    radius is treated as zero.
    """
    if game.is_game_over():
        return []
    radius = max(0, int(radius))
    if game.occupied_count() == 0:
        center = BOARD_SIZE // 2
        return [(center, center)]

    points: set[Move] = set()
    for row, col in game.iter_occupied_positions():
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if game.in_bounds(r, c) and game.board[r][c] == Stone.EMPTY:
                    points.add((r, c))
    return sorted(points)


def _project_move(game: PenteGame, move: Move, player: Player) -> PenteGame:
    """Return a copy with ``move`` played by the requested side."""
    projected = game.copy()
    projected.current_player = player
    projected.make_move(*move)
    return projected


def immediate_winning_moves(game: PenteGame, player: Player) -> list[Move]:
    """Find legal candidate moves that win immediately for ``player``."""
    if player not in (Stone.WHITE, Stone.BLACK) or game.is_game_over():
        return []
    winning = []
    for move in candidate_moves(game):
        projected = _project_move(game, move, player)
        if projected.winner == player:
            winning.append(move)
    return winning


def order_moves(
    game: PenteGame,
    moves: list[Move],
    player: Player,
    evaluator: Evaluator = DEFAULT_EVALUATOR,
) -> list[Move]:
    """Order moves by wins, urgent blocks, captures, then positional value."""
    if not moves:
        return []
    score_patterns(game, player)
    opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE
    opponent_wins = set(immediate_winning_moves(game, opponent))
    scored: list[tuple[float, Move]] = []
    for move in moves:
        if not game.is_legal_move(*move):
            continue
        projected = _project_move(game, move, player)
        if projected.winner == player:
            score = WIN_SCORE
        else:
            # Occupying an opponent's immediate winning point prevents that
            # threat; evaluation also rewards creating our own threats.
            score = evaluator(projected, player, move, 0)
            if move in opponent_wins:
                score += WIN_SCORE // 2
            captured = projected.captures[player] - game.captures[player]
            score += captured * 2_000
        scored.append((score, move))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [move for _, move in scored]


def node_score(
    game: PenteGame,
    player: Player,
    move: Move,
    depth_remaining: int,
    evaluator: Evaluator = DEFAULT_EVALUATOR,
) -> float:
    """Score a terminal win or loss, preferring faster wins and slower losses."""
    if game.winner is not None:
        winner = game.winner
    else:
        winner = game.check_winner(*move, player)
    if winner is None:
        return float(evaluator(game, player, move, depth_remaining))
    bonus = max(0, depth_remaining)
    return float(WIN_SCORE + bonus if winner == player else -WIN_SCORE - bonus)


def minimax(
    game: PenteGame,
    depth: int,
    ai_player: Player,
    alpha: float,
    beta: float,
    branch_limit: int = Minimax.BRANCH_LIMIT.value,
    evaluator: Evaluator = DEFAULT_EVALUATOR,
) -> float:
    """Search from ``ai_player``'s perspective using alpha-beta pruning."""
    if game.winner is not None:
        return float(WIN_SCORE + depth if game.winner == ai_player else -WIN_SCORE - depth)
    if depth <= 0 or game.is_game_over():
        move = game.last_move or (BOARD_SIZE // 2, BOARD_SIZE // 2)
        return node_score(game, ai_player, move, 0, evaluator)

    moves = order_moves(game, candidate_moves(game), game.current_player, evaluator)
    moves = moves[:max(1, int(branch_limit))]
    if not moves:
        move = game.last_move or (BOARD_SIZE // 2, BOARD_SIZE // 2)
        return node_score(game, ai_player, move, 0, evaluator)

    maximizing = game.current_player == ai_player
    best = -inf if maximizing else inf
    for move in moves:
        game.make_move(*move)
        score = minimax(game, depth - 1, ai_player, alpha, beta, branch_limit, evaluator)
        game.undo_move()
        if maximizing:
            best = max(best, score)
            alpha = max(alpha, best)
        else:
            best = min(best, score)
            beta = min(beta, best)
        if alpha >= beta:
            break
    return best


def choose_move(
    game: PenteGame,
    depth: int = Minimax.DEPTH.value,
    branch_limit: int = Minimax.BRANCH_LIMIT.value,
    evaluator: Evaluator = DEFAULT_EVALUATOR,
) -> Move | None:
    """Choose a move for the side to move using Minimax and alpha-beta."""
    if game.is_game_over():
        return None
    moves = candidate_moves(game)
    if not moves:
        return None
    player = game.current_player

    # Never overlook a one-move win or leave an immediate win unblocked.
    wins = immediate_winning_moves(game, player)
    if wins:
        return wins[0]
    opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE
    threats = immediate_winning_moves(game, opponent)
    if threats:
        safe = []
        for move in moves:
            projected = _project_move(game, move, player)
            if projected.winner == player or not immediate_winning_moves(projected, opponent):
                safe.append(move)
        if safe:
            return order_moves(game, safe, player, evaluator)[0]

    ordered = order_moves(game, moves, player, evaluator)[:max(1, int(branch_limit))]
    best_move = ordered[0]
    best_score = -inf
    alpha, beta = -inf, inf
    for move in ordered:
        game.make_move(*move)
        score = minimax(
            game,
            max(0, int(depth) - 1),
            player,
            alpha,
            beta,
            branch_limit,
            evaluator,
        )
        game.undo_move()
        if score > best_score:
            best_score, best_move = score, move
        alpha = max(alpha, best_score)
    return best_move
