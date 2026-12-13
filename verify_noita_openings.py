#!/usr/bin/env python3
"""Verify the Park-Miller opening match for the nine Noita eye messages.

Zero external dependencies; requires Python 3.9+.

Usage:
    python3 verify_noita_openings.py
    python3 verify_noita_openings.py --all-orders
    python3 verify_noita_openings.py --all-orders --source trigrams.json
    python3 verify_noita_openings.py --print-deck
"""

from __future__ import annotations

import argparse
import ctypes
import json
import time
from pathlib import Path
from typing import Any, Callable

# Park-Miller (MINSTD) parameters: s_{k+1} = (A * s_k) mod P
P = 2**31 - 1
HALF_P = P // 2
A = 16807
INV_A = pow(A, -1, P)
A_SQUARED = (A * A) % P

DECK_SIZE = 83
REPORTED_STATE = 234899046

MESSAGE_NAMES = ("E1", "W1", "E2", "W2", "E3", "W3", "E4", "W4", "E5")
REPORTED_OPENINGS = (50, 80, 36, 76, 63, 34, 27, 77, 33)
REPORTED_SWAPS = (33, 77, 27, 34, 63, 76, 36, 27, 50)
WEST2_CHAIN = ((1, 66), (5, 54), (6, 69), (7, 46), (8, 32), (12, 26))


# ---------------------------------------------------------------------------
# Sampling rules and exact state intervals
# ---------------------------------------------------------------------------

def pick_round(i: int, s: int) -> int:
    """Nearest integer to i * s / P (exact ties are impossible since P is odd)."""
    return (i * s + HALF_P) // P


def pick_trunc(i: int, s: int) -> int:
    """Conventional floor((i + 1) * s / P)."""
    return ((i + 1) * s) // P


def ceil_div(num: int, den: int) -> int:
    """Exact integer ceiling division ceil(num / den) for den > 0."""
    return (num + den - 1) // den


def interval_round(i: int, j: int) -> tuple[int, int]:
    """Return [lo, hi] of all nonzero states s with pick_round(i, s) == j."""
    lo = max(1, ceil_div(j * P - HALF_P, i))
    hi = min(P - 1, (j * P + HALF_P) // i)
    return lo, hi


def interval_trunc(i: int, j: int) -> tuple[int, int]:
    """Return [lo, hi] of all nonzero states s with pick_trunc(i, s) == j."""
    lo = max(1, ceil_div(j * P, i + 1))
    hi = min(P - 1, ((j + 1) * P - 1) // (i + 1))
    return lo, hi


def intersect_two_steps(
    l1: int, r1: int, l2: int, r2: int
) -> list[tuple[int, int]]:
    """All x in [l1, r1] whose successor y = (A * x) mod P lies in [l2, r2].

    Writing y = A * x - q * P for integer q, the bounds x in [l1, r1] and
    y in [l2, r2] constrain q to [ceil((A*l1 - r2)/P), floor((A*r1 - l2)/P)].
    Each feasible q yields one exact contiguous interval of x. Because the
    update is invertible mod P, the returned intervals cover every surviving
    starting state s0 = (x * INV_A) mod P exactly once.
    """
    q_min = ceil_div(A * l1 - r2, P)
    q_max = (A * r1 - l2) // P
    intervals: list[tuple[int, int]] = []
    for q in range(q_min, q_max + 1):
        lo = max(l1, ceil_div(l2 + q * P, A))
        hi = min(r1, (r2 + q * P) // A)
        if lo <= hi:
            intervals.append((lo, hi))
    return intervals


# ---------------------------------------------------------------------------
# Shuffles and direct checks
# ---------------------------------------------------------------------------

def shuffle_deck(
    start_state: int, pick_fn: Callable[[int, int], int]
) -> tuple[list[int], list[tuple[int, int, int]]]:
    """Run descending Fisher-Yates on 0..82 with no warm-up.

    Returns (final_deck, trace) where each trace entry is (slot_i, swap_j, state_s).
    """
    s = start_state
    deck = list(range(DECK_SIZE))
    trace: list[tuple[int, int, int]] = []
    for i in range(DECK_SIZE - 1, 0, -1):
        s = (A * s) % P
        j = pick_fn(i, s)
        deck[i], deck[j] = deck[j], deck[i]
        trace.append((i, j, s))
    return deck, trace


def check_float_equivalence(start_state: int, exact_trace: list[tuple[int, int, int]]) -> tuple[bool, bool]:
    """Compare exact integer rounding against float64 and float32 rounding."""
    s = start_state
    f64_ok = True
    f32_ok = True
    for i, j_exact, _ in exact_trace:
        s = (A * s) % P
        j_f64 = int(i * (s / float(P)) + 0.5)
        u32 = ctypes.c_float(ctypes.c_float(s).value / ctypes.c_float(P).value).value
        j_f32 = int(ctypes.c_float(i * u32 + 0.5).value)
        if j_f64 != j_exact:
            f64_ok = False
        if j_f32 != j_exact:
            f32_ok = False
    return f64_ok, f32_ok


def required_swaps_for_tail(target_tail: tuple[int, ...]) -> list[tuple[int, int]]:
    """Compute the exact (slot_i, swap_j) pairs that place target_tail at the end."""
    deck = list(range(DECK_SIZE))
    swaps: list[tuple[int, int]] = []
    for step, card in enumerate(reversed(target_tail)):
        i = DECK_SIZE - 1 - step
        j = deck.index(card)
        swaps.append((i, j))
        deck[i], deck[j] = deck[j], deck[i]
    return swaps


# ---------------------------------------------------------------------------
# Exhaustive searches across all P - 1 = 2,147,483,646 nonzero states
# ---------------------------------------------------------------------------

def search_exact_order(
    target_tail: tuple[int, ...],
    interval_fn: Callable[[int, int], tuple[int, int]],
    pick_fn: Callable[[int, int], int],
) -> tuple[dict[int, int], list[int]]:
    """Exhaustively count and recover states producing target_tail in exact order."""
    swaps = required_swaps_for_tail(target_tail)
    n_picks = len(swaps)
    l1, r1 = interval_fn(*swaps[0])
    l2, r2 = interval_fn(*swaps[1])

    counts = {k: 0 for k in range(1, n_picks + 1)}
    counts[1] = r1 - l1 + 1

    iv2 = intersect_two_steps(l1, r1, l2, r2)
    counts[2] = sum(hi - lo + 1 for lo, hi in iv2)

    survivors: list[int] = []
    remaining = swaps[2:]
    for lo, hi in iv2:
        for x in range(lo, hi + 1):
            s = (A * x) % P  # updated state at step 2
            ok = True
            for step_num, (i, req_j) in enumerate(remaining, start=3):
                s = (A * s) % P
                if pick_fn(i, s) != req_j:
                    ok = False
                    break
                counts[step_num] += 1
            if ok:
                survivors.append((x * INV_A) % P)

    return counts, survivors


def search_any_order(
    opening_set: frozenset[int],
) -> tuple[dict[int, int], list[tuple[int, tuple[int, ...]]]]:
    """Exhaustively find all states placing opening_set in the last slots in ANY order.

    Receives ONLY an unordered set of opening labels. It independently recovers
    each surviving starting state and the exact order produced in the tail slots.
    """
    n_picks = len(opening_set)
    tail_start = DECK_SIZE - n_picks
    counts = {k: 0 for k in range(1, n_picks + 1)}
    survivors: list[tuple[int, tuple[int, ...]]] = []

    base_deck = list(range(DECK_SIZE))
    step1_positions = sorted(opening_set)

    # Step 1 (i = 82): every card currently sits at its own index.
    for j1 in step1_positions:
        l1, r1 = interval_round(DECK_SIZE - 1, j1)
        counts[1] += r1 - l1 + 1

        deck1 = base_deck.copy()
        deck1[82], deck1[j1] = deck1[j1], deck1[82]
        rem1 = opening_set - {deck1[82]}

        # Step 2 (i = 81): find current slot of every remaining target card.
        for j2 in sorted(deck1.index(card) for card in rem1):
            l2, r2 = interval_round(DECK_SIZE - 2, j2)
            iv2 = intersect_two_steps(l1, r1, l2, r2)

            deck2 = deck1.copy()
            deck2[81], deck2[j2] = deck2[j2], deck2[81]
            rem2 = rem1 - {deck2[81]}
            allowed_j3 = frozenset(deck2.index(card) for card in rem2)

            for lo, hi in iv2:
                counts[2] += hi - lo + 1
                # z = s_3 = (A^2 * x) mod P; advancing by A_SQUARED avoids mod per step.
                z = (A_SQUARED * lo) % P
                for x in range(lo, hi + 1):
                    j3 = (80 * z + HALF_P) // P
                    if j3 in allowed_j3:
                        counts[3] += 1
                        d = deck2.copy()
                        d[80], d[j3] = d[j3], d[80]
                        s = z
                        ok = True
                        for i in range(79, tail_start - 1, -1):
                            s = (A * s) % P
                            j = (i * s + HALF_P) // P
                            if d[j] not in opening_set:
                                ok = False
                                break
                            d[i], d[j] = d[j], d[i]
                            counts[DECK_SIZE - i] += 1
                        if ok:
                            s0 = (x * INV_A) % P
                            survivors.append((s0, tuple(d[tail_start:])))
                    z += A_SQUARED
                    if z >= P:
                        z -= P

    return counts, survivors


# ---------------------------------------------------------------------------
# Optional pinned-data loading (--source trigrams.json)
# ---------------------------------------------------------------------------

def load_messages_from_json(path: Path) -> list[list[int]]:
    """Load the nine community trigram rows from a JSON transcription file.

    Accepts a 9-element list of integer lists, a dict keyed by message names
    (e.g. E1..E5 / W1..W4 or East 1..East 5), or a wrapper dict with key
    'messages', 'trigrams', or 'rows'.
    """
    raw: Any = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        for key in ("messages", "trigrams", "rows"):
            if key in raw:
                raw = raw[key]
                break

    if isinstance(raw, list):
        rows = raw
    elif isinstance(raw, dict):
        # Match keys like "E1", "e1", "East 1", "east_1", or "0".."8".
        normalized = {str(k).lower().replace(" ", "").replace("_", ""): v for k, v in raw.items()}
        rows = []
        long_names = ("east1", "west1", "east2", "west2", "east3", "west3", "east4", "west4", "east5")
        for idx, (short_name, long_name) in enumerate(zip(MESSAGE_NAMES, long_names)):
            if short_name.lower() in normalized:
                rows.append(normalized[short_name.lower()])
            elif long_name in normalized:
                rows.append(normalized[long_name])
            elif str(idx) in normalized:
                rows.append(normalized[str(idx)])
            else:
                raise ValueError(f"Could not find message {short_name!r} in {path}")
    else:
        raise ValueError(f"Unsupported JSON structure in {path}")

    if len(rows) != 9 or not all(isinstance(r, list) and all(isinstance(v, int) for v in r) for r in rows):
        raise ValueError(f"Expected 9 lists of integers in {path}")
    return rows


# ---------------------------------------------------------------------------
# CLI presentation
# ---------------------------------------------------------------------------

def format_counts_row(label: str, counts: dict[int, int]) -> str:
    cols = (1, 2, 3, 4, 5, 8, 9)
    values = "  ".join(f"{counts[c]:>11,}" for c in cols)
    return f"{label:<24}{values}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproduce and exhaustively verify the Park-Miller opening match for the Noita eye messages."
    )
    parser.add_argument(
        "--all-orders",
        action="store_true",
        help="Also run the exhaustive unordered-set search across all 2,147,483,646 nonzero states (~6s).",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional path to a pinned trigrams.json transcription file to cross-check.",
    )
    parser.add_argument(
        "--print-deck",
        action="store_true",
        help="Print the full 83-card rounded shuffled deck from state 234899046.",
    )
    args = parser.parse_args()

    openings = REPORTED_OPENINGS
    messages: list[list[int]] | None = None
    if args.source is not None:
        messages = load_messages_from_json(args.source)
        openings = tuple(row[0] for row in messages)
        total_symbols = sum(len(row) for row in messages)
        unique_symbols = sorted({v for row in messages for v in row})
        assert openings == REPORTED_OPENINGS, f"Openings mismatch: {openings} != {REPORTED_OPENINGS}"
        assert all(row[1:3] == [66, 5] for row in messages), "Expected shared prefix [66, 5] in all 9 rows"
        assert unique_symbols == list(range(DECK_SIZE)), "Expected alphabet 0..82"
        print(f"[source] Loaded {args.source}: 9 messages, {total_symbols} trigrams, alphabet 0..82, openings match.")

    # 1. Direct match and float equivalence
    deck_r, trace_r = shuffle_deck(REPORTED_STATE, pick_round)
    assert tuple(deck_r[74:]) == openings
    first_nine_swaps = tuple(j for _, j, _ in trace_r[:9])
    assert first_nine_swaps == REPORTED_SWAPS
    f64_ok, f32_ok = check_float_equivalence(REPORTED_STATE, trace_r)
    assert f64_ok and f32_ok

    print(f"[match]  State {REPORTED_STATE} (rounded, no warm-up):")
    print(f"         deck[74:]       = {deck_r[74:]}")
    print(f"         first 9 swaps   = {list(first_nine_swaps)}")
    print(f"         float64 / f32   = {'identical across all 82 swaps' if (f64_ok and f32_ok) else 'DIFFERS'}")

    # 2. Truncation vs rounding divergence at step 9
    deck_t, trace_t = shuffle_deck(REPORTED_STATE, pick_trunc)
    trunc_slots = [deck_t.index(card) for card in openings]
    assert trunc_slots == [1, 75, 76, 77, 78, 79, 80, 81, 82]
    assert deck_t[74] == 51
    assert [j for _, j, _ in trace_t[:8]] == [j for _, j, _ in trace_r[:8]]
    step9_i, step9_j_r, step9_s = trace_r[8]
    assert step9_i == 74 and step9_s == 1465118639 and step9_j_r == 50
    print(f"[step 9] Truncation puts openings at slots {trunc_slots} (deck[74] = {deck_t[74]}).")
    print(
        f"         i = {step9_i}, s = {step9_s}: "
        f"75*s/p = {75 * step9_s / P:.6f} -> floor 51; "
        f"74*s/p = {74 * step9_s / P:.6f} -> round 50."
    )

    # 3. Secondary lead in West 2
    for prev_pair, curr_pair in zip(WEST2_CHAIN, WEST2_CHAIN[1:]):
        prev_pos, prev_val = prev_pair
        curr_pos, curr_val = curr_pair
        assert deck_r[curr_val] == prev_val
        if messages is not None:
            assert messages[3][prev_pos] == prev_val and messages[3][curr_pos] == curr_val
    chain_str = ", ".join(f"deck[{curr}]={prev}" for (_, prev), (_, curr) in zip(WEST2_CHAIN, WEST2_CHAIN[1:]))
    print(f"[west 2] Exploratory deck chain verified: {chain_str}.")

    # 4. Exhaustive uniqueness checks over all 2,147,483,646 nonzero states
    print()
    print(f"Exhaustive check across all {P - 1:,} nonzero Park-Miller states:")
    header = "Required picks          " + "  ".join(f"{c:>11}" for c in (1, 2, 3, 4, 5, 8, 9))
    print(header)
    print("-" * len(header))

    t0 = time.perf_counter()
    trunc_counts, trunc_survivors = search_exact_order(openings, interval_trunc, pick_trunc)
    assert trunc_survivors == []
    print(format_counts_row("Truncation, exact order", trunc_counts))

    round_counts, round_survivors = search_exact_order(openings, interval_round, pick_round)
    assert round_survivors == [REPORTED_STATE]
    print(format_counts_row("Rounding, exact order", round_counts))
    t_exact = time.perf_counter() - t0

    if args.all_orders:
        t1 = time.perf_counter()
        # Pass ONLY the unordered set — recover both state and order before checking.
        any_counts, any_survivors = search_any_order(frozenset(openings))
        print(format_counts_row("Rounding, any order", any_counts))
        t_any = time.perf_counter() - t1

        assert len(any_survivors) == 1, f"Expected unique survivor, got {any_survivors}"
        recovered_state, recovered_order = any_survivors[0]
        assert recovered_state == REPORTED_STATE
        assert recovered_order == openings
        print()
        print(
            f"[unique] Unordered search recovered state {recovered_state} and exact order "
            f"{list(recovered_order)} ({t_any:.2f}s)."
        )
    else:
        print()
        print(f"[unique] Exact-order search verified in {t_exact:.2f}s. Pass --all-orders for the full unordered proof.")

    if args.print_deck:
        print()
        print(f"Full 83-card rounded deck from state {REPORTED_STATE}:")
        print(deck_r)


if __name__ == "__main__":
    main()
