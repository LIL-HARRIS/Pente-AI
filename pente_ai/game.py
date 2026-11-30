"""Interface stubs for Pente board state and rules; no rules are implemented."""

from __future__ import annotations

from dataclasses import dataclass, field
from .enums import Stone

BOARD_SIZE = 19
Player = Stone
Coordinate = tuple[int, int]
Move = Coordinate
Board = list[list[Stone]]


def _empty_board() -> Board:
    """Create a fresh empty board for a new game state."""
    return [[Stone.EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def _initial_captures() -> dict[Player, int]:
    """Create independent capture counters for both players."""
    return {Stone.WHITE: 0, Stone.BLACK: 0}


@dataclass(frozen=True)
class MoveRecord:
    """Prior state needed to undo a move during search."""

    move: Move
    player: Player
    captured_positions: tuple[Coordinate, ...]
    previous_current_player: Player
    previous_winner: Player | None
    previous_last_move: Move | None
    previous_capture_count: int
    previous_move_count: int


@dataclass
class PenteGame:
    """Shared game state and planned rules API used by the UI and AI."""

    board: Board = field(default_factory=_empty_board)
    current_player: Player = Stone.WHITE
    captures: dict[Player, int] = field(default_factory=_initial_captures)
    winner: Player | None = None
    last_move: Move | None = None
    move_count: int = 0

    @staticmethod
    # start legal moves fns
    def in_bounds(row: int, col: int) -> bool:
        """Return whether a board coordinate is within the 19×19 grid."""
        raise NotImplementedError

    def is_legal_move(self, row: int, col: int) -> bool:
        """Check bounds, vacancy, and whether the game is still active."""
        raise NotImplementedError

    def legal_moves(self) -> list[Move]:
        """Return all legal moves, without AI-specific candidate pruning."""
        raise NotImplementedError
    # end legal moves fns

    # start game state fns
    def make_move(self, row: int, col: int) -> MoveRecord:
        """Place a stone, resolve captures, update the turn, and check victory."""
        raise NotImplementedError

    def undo_move(self, record: MoveRecord) -> None:
        """Restore the entire position to the state before ``record``."""
        raise NotImplementedError
    # end game state fns


    # start capture and win checking fns
    def find_captures(self, row: int, col: int, player: Player) -> list[Coordinate]:
        """Find enemy stone coordinates captured by a move at this point."""

        if not self.in_bounds(row, col):
            return []

        if self.board[row][col] != player:
            return []

        opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE

        directions = [
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1),           (0, 1),
            (1, -1),  (1, 0),  (1, 1),
        ]

        captured_positions = []

        for dr, dc in directions:
            positions = [
                (row + dr * distance, col + dc * distance)
                for distance in (1, 2, 3)
            ]

            if not all(
                self.in_bounds(r, c)
                for r, c in positions
            ):
                continue

            first, second, third = positions

            if (
                self.board[first[0]][first[1]] == opponent
                and self.board[second[0]][second[1]] == opponent
                and self.board[third[0]][third[1]] == player
            ):
                captured_positions.extend([first, second])

        return list(dict.fromkeys(captured_positions))


    def is_line_win(self, row: int, col: int, player: Player) -> bool:
        """Check for five or more contiguous stones through a given point."""

        if not self.in_bounds(row, col):
            return False

        if self.board[row][col] != player:
            return False

        directions = [
            (0, 1),
            (1, 0),
            (1, 1),
            (1, -1),
        ]

        for dr, dc in directions:
            count = 1

            for direction in (1, -1):
                r = row + dr * direction
                c = col + dc * direction

                while (
                    self.in_bounds(r, c)
                    and self.board[r][c] == player
                ):
                    count += 1
                    r += dr * direction
                    c += dc * direction

            if count >= 5:
                return True

        return False


    def is_capture_win(self, player: Player) -> bool:
        """Check whether the player has captured at least ten stones."""

        return self.captures[player] >= 10


    def check_winner(self, row: int, col: int, player: Player) -> Player | None:
        """Return the winner after a move, or None if play continues."""

        if self.is_line_win(row, col, player):
            return player

        if self.is_capture_win(player):
            return player

        return None


    def has_line_win(self, player: Player) -> bool:
        """Check whether the player's current board position contains a five."""

        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                if (
                    self.board[row][col] == player
                    and self.is_line_win(row, col, player)
                ):
                    return True

        return False


    def is_game_over(self) -> bool:
        """Return whether a winner exists or no legal moves remain."""

        if self.winner is not None:
            return True

        return all(
            self.board[row][col] != Stone.EMPTY
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)
        )


    def is_draw(self) -> bool:
        """Return whether the board is full and neither player has won."""

        board_full = all(
            self.board[row][col] != Stone.EMPTY
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)
        )

        if not board_full:
            return False

        if self.winner is not None:
            return False

        for player in (Stone.WHITE, Stone.BLACK):
            if self.has_line_win(player) or self.is_capture_win(player):
                return False

        return True

    # end capture and win checking fns


    # copy of game state for analysis or display
    def copy(self) -> PenteGame:
        """Return an independent copy of the position for analysis or display."""
        raise NotImplementedError
