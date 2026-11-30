"""Interface stubs for candidate generation and Minimax search."""

from __future__ import annotations

from .game import Move, PenteGame, Player
from .enums import Stone, Minimax
from .heuristics import evaluate

WIN_SCORE = 1_000_000


def candidate_moves(game: PenteGame, radius: int = Minimax.RADIUS) -> list[Move]:
    """Generate a reduced set of legal points near existing stones."""
    list_of_moves = []


    return list_of_moves
    raise NotImplementedError


def order_moves(game: PenteGame, moves: list[Move], player: Player) -> list[Move]:
    """Order candidates to try wins, blocks, and captures before quiet moves."""
    candidate = []
    

    raise NotImplementedError


def choose_move(
    game: PenteGame,
    depth: int = Minimax.DEPTH,
    branch_limit: int = Minimax.BRANCH_LIMIT,
) -> Move | None:
    """Choose a move for the side to move using Minimax and alpha-beta pruning."""
    
    raise NotImplementedError


def minimax(
    game: PenteGame,
    depth: int,
    ai_player: Player,
    alpha: float,
    beta: float,
    branch_limit: int = Minimax.BRANCH_LIMIT,
) -> float:
    """Search a position recursively, maximizing for AI and minimizing for opponent."""
    opponent = Player.BLACK if ai_player == Player.WHITE else Player.WHITE
    for move in order_moves(game, candidate_moves(game), ai_player)[:branch_limit]:
        game.make_move(move)
        score = -minimax(game, depth - 1, opponent, -beta, -alpha, branch_limit)
        game.undo_move()
        if score >= beta:
            return score
        alpha = max(alpha, score)
    raise NotImplementedError


def node_score(game: PenteGame, player: Player, move: Move, depth_remaining: int) -> float:
    """Return a large depth-adjusted score for a terminal win or loss."""
    node = evaluate(game, player, move, depth_remaining)

    return node


def immediate_winning_moves(game: PenteGame, player: Player) -> list[Move]:
    """Find candidate moves that win immediately for ``player``."""
    raise NotImplementedError
