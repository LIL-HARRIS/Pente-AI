from __future__ import annotations

import argparse
import csv
import os
import random
import statistics as st
from multiprocessing import Pool, cpu_count
from time import perf_counter

from pente_ai import PenteGame, candidate_moves, choose_move, choose_move_with_stats
from pente_ai.enums import HeuristicType, Stone
from pente_ai.heuristics_registry import get_evaluator

HEURISTICS = ("PATTERN", "THREAT")
SEARCH_BRANCH = 12          # branch limit used in experiment 1


# ----------------------------------------------------------------- helpers
def random_opening(n_moves: int, seed: int) -> list[tuple[int, int]]:
    """Random but reproducible opening; stones stay close together."""
    rng = random.Random(seed)
    game = PenteGame()
    moves = []
    for _ in range(n_moves):
        choices = candidate_moves(game, radius=1)
        if not choices:
            break
        move = rng.choice(choices)
        game.make_move(*move)
        moves.append(move)
        if game.is_game_over():      # extremely unlikely; stop early
            break
    return moves


def replay(moves) -> PenteGame:
    game = PenteGame()
    for move in moves:
        game.make_move(*move)
    return game


def save_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  saved {path}")


def mean(values):
    return sum(values) / len(values) if values else 0.0


# ------------------------------------------------------ experiment 1 worker
def run_search(task):
    moves, hname, depth, branch, prune = task
    game = replay(moves)
    evaluator = get_evaluator(HeuristicType[hname])
    move, stats = choose_move_with_stats(game, depth, branch, evaluator, prune)
    return {
        "stones": len(moves),
        "heuristic": hname,
        "depth": depth,
        "branch_limit": branch,
        "pruning": prune,
        "nodes": stats.nodes_visited,
        "cutoffs": stats.cutoffs,
        "leaf_evals": stats.leaf_evals,
        "seconds": round(stats.elapsed_seconds, 4),
        "move": move,
        "score": stats.best_score,
    }


def experiment_pruning(pool, positions, depths, out):
    print("\n[1] Alpha-Beta pruning effect")
    tasks = [
        (pos, h, d, SEARCH_BRANCH, prune)
        for pos in positions
        for h in HEURISTICS
        for d in depths
        for prune in (False, True)
    ]
    raw = pool.map(run_search, tasks, chunksize=1)
    save_csv(os.path.join(out, "exp1_pruning_raw.csv"), raw,
             list(raw[0].keys()))

    summary = []
    for h in HEURISTICS:
        for d in depths:
            no = [r for r in raw if r["heuristic"] == h and r["depth"] == d and not r["pruning"]]
            yes = [r for r in raw if r["heuristic"] == h and r["depth"] == d and r["pruning"]]
            same = sum(1 for a, b in zip(no, yes) if a["move"] == b["move"])
            n_no, n_yes = mean([r["nodes"] for r in no]), mean([r["nodes"] for r in yes])
            t_no, t_yes = mean([r["seconds"] for r in no]), mean([r["seconds"] for r in yes])
            summary.append({
                "heuristic": h, "depth": d, "positions": len(no),
                "nodes_no_pruning": round(n_no, 1),
                "nodes_with_pruning": round(n_yes, 1),
                "node_reduction_pct": round(100 * (1 - n_yes / n_no), 1) if n_no else 0,
                "cutoffs_avg": round(mean([r["cutoffs"] for r in yes]), 1),
                "leaf_evals_no_pruning": round(mean([r["leaf_evals"] for r in no]), 1),
                "leaf_evals_with_pruning": round(mean([r["leaf_evals"] for r in yes]), 1),
                "seconds_no_pruning": round(t_no, 3),
                "seconds_with_pruning": round(t_yes, 3),
                "speedup_x": round(t_no / t_yes, 2) if t_yes else 0,
                "same_move_pct": round(100 * same / len(no), 1) if no else 0,
            })
    save_csv(os.path.join(out, "exp1_pruning_summary.csv"), summary,
             list(summary[0].keys()))
    print_table(summary, ["heuristic", "depth", "nodes_no_pruning",
                          "nodes_with_pruning", "node_reduction_pct",
                          "seconds_no_pruning", "seconds_with_pruning",
                          "same_move_pct"])
    return summary


# ------------------------------------------------------- experiment 2 worker
def make_player(spec):
    kind, hname, depth, branch, seed = spec
    if kind == "random":
        rng = random.Random(seed)
        return lambda g: rng.choice(candidate_moves(g))
    evaluator = get_evaluator(HeuristicType[hname])
    return lambda g: choose_move(g, depth, branch, evaluator)


def play_game(task):
    label, spec_a, spec_b, opening, a_is_white, max_moves = task
    game = replay(opening)
    # opening has an even length, so White is always to move here
    white, black = (spec_a, spec_b) if a_is_white else (spec_b, spec_a)
    players = {Stone.WHITE: make_player(white), Stone.BLACK: make_player(black)}
    spent = {Stone.WHITE: 0.0, Stone.BLACK: 0.0}
    played = {Stone.WHITE: 0, Stone.BLACK: 0}
    plies = 0
    while not game.is_game_over() and plies < max_moves:
        side = game.current_player
        t0 = perf_counter()
        move = players[side](game)
        spent[side] += perf_counter() - t0
        played[side] += 1
        game.make_move(*move)
        plies += 1

    a_side = Stone.WHITE if a_is_white else Stone.BLACK
    b_side = Stone.BLACK if a_is_white else Stone.WHITE
    if game.winner is None:
        result, how = "draw", "move cap"
    else:
        result = "A" if game.winner == a_side else "B"
        how = "captures" if game.captures[game.winner] >= 10 else "five in a row"
    return {
        "matchup": label, "a_is_white": a_is_white, "result": result, "how": how,
        "moves": plies + len(opening),
        "a_sec_per_move": spent[a_side] / max(1, played[a_side]),
        "b_sec_per_move": spent[b_side] / max(1, played[b_side]),
    }


def experiment_games(pool, n_games, depth, branch, max_moves, out):
    print("\n[2] Head-to-head games")
    P = lambda h, d: ("ai", h, d, branch, 0)
    matchups = [
        (f"PATTERN d{depth} vs THREAT d{depth}", P("PATTERN", depth), P("THREAT", depth)),
    ]
    # every game starts from a different random opening; the colours alternate
    # (game 1: PATTERN is White, game 2: THREAT is White, game 3: PATTERN is White)
    label, spec_a, spec_b = matchups[0]
    tasks = [
        (label, spec_a, spec_b, random_opening(4, seed=100 + i), i % 2 == 0, max_moves)
        for i in range(n_games)
    ]
    raw = pool.map(play_game, tasks, chunksize=1)
    save_csv(os.path.join(out, "exp2_games_raw.csv"), raw, list(raw[0].keys()))

    summary = []
    for label, _, _ in matchups:
        rows = [r for r in raw if r["matchup"] == label]
        n = len(rows)
        wins_a = sum(r["result"] == "A" for r in rows)
        wins_b = sum(r["result"] == "B" for r in rows)
        summary.append({
            "matchup": label, "games": n,
            "A_wins": wins_a, "B_wins": wins_b, "draws": n - wins_a - wins_b,
            "A_win_pct": round(100 * wins_a / n, 1),
            "wins_by_five": sum(r["how"] == "five in a row" for r in rows),
            "wins_by_captures": sum(r["how"] == "captures" for r in rows),
            "avg_moves": round(mean([r["moves"] for r in rows]), 1),
            "A_sec_per_move": round(mean([r["a_sec_per_move"] for r in rows]), 3),
            "B_sec_per_move": round(mean([r["b_sec_per_move"] for r in rows]), 3),
        })
    save_csv(os.path.join(out, "exp2_games_summary.csv"), summary,
             list(summary[0].keys()))
    print_table(summary, ["matchup", "games", "A_wins", "B_wins", "draws",
                          "avg_moves", "A_sec_per_move", "B_sec_per_move"])
    return summary


# ------------------------------------------------------------------ output
def print_table(rows, cols):
    widths = [max(len(c), *(len(str(r[c])) for r in rows)) for c in cols]
    print("  " + " | ".join(c.ljust(w) for c, w in zip(cols, widths)))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in rows:
        print("  " + " | ".join(str(r[c]).ljust(w) for c, w in zip(cols, widths)))


# -------------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="small, fast run")
    parser.add_argument("--depths", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--positions", type=int, default=6,
                        help="positions for experiment 1")
    parser.add_argument("--games", type=int, default=3,
                        help="number of Pattern-vs-Threat games (colours alternate)")
    parser.add_argument("--game-depth", type=int, default=2)
    parser.add_argument("--game-branch", type=int, default=10)
    parser.add_argument("--max-moves", type=int, default=60,
                        help="game is declared a draw after this many moves")
    parser.add_argument("--workers", type=int, default=max(1, cpu_count() - 1))
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    if args.quick:
        args.positions, args.games, args.max_moves = 3, 2, 40
        args.depths = [1, 2]

    os.makedirs(args.out, exist_ok=True)

    # positions at different stages of the game (4, 8, 12 stones, ...)
    sizes = [4, 8, 12, 6, 10, 14, 16, 18]
    positions = [random_opening(sizes[i % len(sizes)], seed=i) for i in range(args.positions)]

    print(f"workers={args.workers}  positions={len(positions)}  depths={args.depths}")
    with Pool(args.workers) as pool:
        pruning = experiment_pruning(pool, positions, args.depths, args.out)
        games = experiment_games(pool, args.games, args.game_depth,
                                 args.game_branch, args.max_moves, args.out)
    print(f"\nDone. Everything is in the '{args.out}' folder.")


if __name__ == "__main__":
    main()