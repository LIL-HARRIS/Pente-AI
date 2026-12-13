# Pente AI

An intelligent Pente player. The AI uses Minimax, alpha-beta pruning, and heuristic evaluation.

## Architecture

```text
             User interface
                   │
                   ▼
             Game interface
           ┌───────┴────────┐
           ▼                ▼
       Game rules         AI search
                              │
                       ┌──────┴──────┐
                       ▼             ▼
                  Move search    Heuristics
```

- **Game rules** own the board, turns, legal move validation, captures, win detection, and reversible moves for search.
- **Move search** generates a reduced set of candidate moves, orders them, and explores them with Minimax and alpha-beta pruning. An evaluator callable is threaded through candidate scoring and search.
- **Heuristics** provide two selectable evaluators: `PATTERN` preserves the original line-pattern scoring, while `THREAT` scores open threes/fours, forks, capture tactics, capture-win progress, center proximity, and tempo.
- **GUI** displays the board and passes user-selected moves to the game rules. It must not duplicate game rules.

`choose_move`, `minimax`, `order_moves`, and `node_score` default to the pattern evaluator. Use `get_evaluator(HeuristicType.THREAT)` as the `evaluator` argument to select the threat evaluator without changing the default behavior.

Use `choose_move_with_stats(game, depth, branch_limit, evaluator, use_pruning)` to compare searches with and without alpha-beta pruning. It returns the chosen move and a `SearchStats` instance containing visited nodes, cutoffs, heuristic evaluations, deepest ply, elapsed seconds, best score, and chosen move. Both modes use the same move ordering and branch limit; disabling pruning removes only alpha-beta cutoffs.

### Shared game-state data structure

`PenteGame` in `pente_ai/game.py` is the shared representation of one position. It is a dataclass, so a new game starts with a separate empty 19×19 board and separate capture counters for White and Black. The UI and AI receive the same object; the UI reads it to display the position, while the AI reads it during search and will use the move/undo API to explore future positions.

| Field            | Type                      | Meaning                                                                      |
| ---------------- | ------------------------- | ---------------------------------------------------------------------------- |
| `board`          | `list[list[int]]`         | 19×19 matrix: `0` empty, `1` White, `2` Black                                |
| `current_player` | `int`                     | Side whose turn it is (`WHITE` or `BLACK`)                                   |
| `captures`       | `dict[int, int]`          | Number of opposing stones each player has captured; counts stones, not pairs |
| `winner`         | `int \| None`             | Winning side, or `None` while play continues                                 |
| `last_move`      | `tuple[int, int] \| None` | Most recent `(row, column)`, useful for highlighting and local win checks    |
| `move_count`     | `int`                     | Number of moves made, starting at zero                                       |

`MoveRecord` stores the move and the prior values needed to restore the state after AI search. The data structures and default initialization are present; the game-rule and AI methods remain placeholders.

## Planned class and module relationships

The module boxes below group top-level Python functions; they are not proposed Python classes. The UI box is a future component, not a file in the scaffold.

```mermaid
classDiagram
    class PenteGame["PenteGame<br/>pente_ai/game.py"] {
        +board: list[list[int]]
        +current_player: Player
        +captures: dict[Player, int]
        +winner: Player | None
        +last_move: Move | None
        +move_count: int
        +is_legal_move(row, col)
        +legal_moves()
        +make_move(row, col)
        +undo_move(record)
        +find_captures(row, col, player)
        +is_line_win(row, col, player)
        +is_capture_win(player)
        +check_winner(row, col, player)
        +has_line_win(player)
        +is_game_over()
        +is_draw()
        +copy()
    }

    class MoveRecord["MoveRecord<br/>pente_ai/game.py"] {
        +move
        +player
        +captured_positions
        +previous_current_player
        +previous_winner
        +previous_last_move
        +previous_capture_count
        +previous_move_count
    }

    class AIModule["AI module<br/>pente_ai/ai_engine.py"] {
        +candidate_moves(game, radius)
        +order_moves(game, moves, player)
        +choose_move(game, depth, branch_limit)
        +minimax(game, depth, ai_player, alpha, beta)
        +terminal_score(game, ai_player, depth_remaining)
        +immediate_winning_moves(game, player)
    }

    class HeuristicsModule["Heuristics module<br/>pente_ai/heuristics.py"] {
        +evaluate(game, player)
        +score_patterns(game, player)
        +score_capture_progress(game, player)
        +count_vulnerable_pairs(game, player)
        +score_vulnerable_pairs(game, player)
    }

    class FutureUI["Future UI<br/>technology undecided"] {
        +display board and status
        +submit human move
        +request AI move
    }

    AIModule ..> PenteGame : reads state and explores moves
    PenteGame ..> MoveRecord : returns and consumes for undo
    AIModule ..> HeuristicsModule : scores search positions
    HeuristicsModule ..> PenteGame : reads board and captures
    FutureUI ..> PenteGame : displays state and submits moves
    FutureUI ..> AIModule : requests an AI move
```

The Python files define these interfaces only. Each function and method currently raises `NotImplementedError`; the rules, search, and scoring logic have not been implemented.

## Rules of the game

These are the rules based on the written assignment. They intentionally use its White-first turn order.

### Board and turn order

- The board is a 19×19 grid of intersections. Stones are placed on intersections, not in the squares.
- Each point is represented as `0 = empty`, `1 = White`, or `2 = Black`.
- White takes the first turn. Players then alternate, placing one stone per turn.
- Stones stay where they are placed unless removed by a capture.

### Legal moves

- A move must be on the board and on an empty intersection.
- A move may be played anywhere on the board; this project does not impose an opening-center or tournament restriction.
- No move may be made after a player has won.

### Capturing stones

Capturing occurs if you place one of your stones on both sides of a pair of your opponents stones. For example, if the stones are like this XOO and you place your stone so it becomes XOOX, then your opponents stones are removed from the board, leaving X\_\_X. Capturing is good to slow your opponent from getting 5 in a row, but you can also win at Pente by capturing. If you capture 10 or more of your opponents stones you win (5 or more captures).

Another thing to realize is you can't play into a capture. If the board position is like this XO_X, and you place your stone such that the board is like XOOX, then your stones are NOT captured.

- Captures can happen horizontally, vertically, or diagonally, in either direction.
- Only pairs are captured. A single enemy stone or three consecutive enemy stones do not match the capture pattern.
- All captures caused by one move are resolved on that move. One move may capture pairs in multiple directions.
- Captured stones are removed from the board. The capturing player's count increases by two for each pair (the count tracks stones, not pairs).
- A player may place a stone between two enemy stones. That move is legal, and the newly placed stone is not captured as a result of that placement.

### Winning and ending the game

A player wins as soon as either condition is met:

1. **Five in a row:** five or more of that player's stones form an unbroken horizontal, vertical, or diagonal line.
2. **Captures:** that player has captured ten or more opposing stones (five pairs).

The win is checked after captures from the move have been resolved. If the board fills with no winner, the game is a draw; the assignment does not specify this rare case.

## Project files

```text
pente_ai/
  __init__.py      # Package entry points
  game.py          # Board state and rules
  heuristics.py    # Position evaluation
  ai_engine.py     # Candidate generation and Minimax/alpha-beta
  enums.py         # game enums
  gui.py           # game GUI built with tkinter

main.py            # Start the game GUI
```

## install requirments

```
pip install -r requirment.txt
```

## references

**Live website:** https://www.pente.org/gameServer/mmai/

(Heuristic Threat)
"""Evaluate Pente using explicit tactical threats rather than H1's line scores.

    The terminal check matches Heuristic 1: a win is worth ``_WIN_SCORE`` plus
    remaining search depth, and a loss is the corresponding negative value.
    For non-terminal positions, this evaluator counts open fours (two winning
    endpoints), open threes (including broken threes that can become open
    fours), and forks (multiple independent open-three/open-four threats).
    These are tactical continuations, rather than H1's weighted totals for
    maximal runs and one-gap line patterns.

    It separately rewards capture opportunities against an opponent pair and
    penalizes pairs the opponent can capture on their next move. Captured-stone
    progress has a quadratic bonus from six stones onward, emphasizing the
    capture-win threshold instead of H1's pair-based progress scale. A small
    center-proximity term favors stones near the board center, and a tempo term
    favors the side currently to move. The result is always from ``player``'s
    perspective: that side's total minus the opponent's total.
    """

"""Score the position with a tactical threat model (Heuristic 2).

    Terminal positions use the same convention as Heuristic 1: a win scores
    ``_WIN_SCORE`` plus non-negative remaining depth, and a loss scores the
    corresponding negative value.

    For a non-terminal position, open fours are four stones with two empty
    endpoints, so either endpoint can complete five in a row. One-point fours
    have a single completion square. Open threes include contiguous
    ``.XXX.`` formations and broken threes that can become an open four with
    one placement. Multiple open-three/open-four formations receive a large
    fork bonus because they create more than one urgent continuation.

    Capture tactics are counted separately from line threats: a side gains
    value for an opponent pair it can capture on a following move and loses
    value for each of its own pairs exposed to capture. Existing captured
    stones receive a base bonus plus a quadratic increase from six stones
    onward, reflecting the strong tactical pressure near the ten-stone win
    threshold. Each stone also receives a small center-proximity bonus, and
    the side currently to move receives tempo.

    Unlike Heuristic 1, which scores maximal runs, one-gap patterns, and
    vulnerable pairs with fixed pattern values, this evaluator scores
    completion opportunities, forks, capture tactics, capture-win progress,
    board location, and initiative. The returned score is the selected
    player's total minus the opponent's total.
    """

        """Combine line threats, capture tactics, capture progress, and location."""

            """Reward stones near the center with a small Chebyshev-distance bonus."""

    """Count distinct capturable pairs for either the attacker or defender.

    ``pair_owner`` identifies the side whose two stones form the pair, while
    ``capturing_side`` must already have the anchor stone beyond that pair.
    """
