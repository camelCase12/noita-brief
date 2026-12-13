# Noita Eye-Message Openings & Park–Miller State `234899046`

Starting from Park–Miller state `234899046`, a rounded backwards shuffle of `0`–`82` puts all nine *Noita* eye-message opening symbols in the last nine slots, in message order. Out of all `2,147,483,646` nonzero Park–Miller states, it is the only state that puts even that unordered set of nine symbols in those slots.

This is a reproducible match for nine opening symbols, not a decryption of the remaining 1,027 symbols.

## Read

- **[The Noita Eye Puzzle](EYE_PUZZLE.md)** — Short visual introduction to the puzzle.
- **[The Opening Match](OPENING_MATCH.md)** — The state `234899046`, how it works, the exhaustive uniqueness check, and caveats.

## Reproduce in 8 lines

```python
p = 2**31 - 1
s = 234899046
deck = list(range(83))
for i in range(82, 0, -1):
    s = 16807 * s % p
    j = (i * s + p // 2) // p
    deck[i], deck[j] = deck[j], deck[i]

assert deck[74:] == [50, 80, 36, 76, 63, 34, 27, 77, 33]
```

## Run the verifier

[`verify_noita_openings.py`](verify_noita_openings.py) uses only the Python standard library (Python 3.9+):

```bash
# Verify the match, step 9, float equivalence, West 2 chain, and exact-order uniqueness (~0.2s)
python3 verify_noita_openings.py

# Also check all 9! orderings across all 2,147,483,646 states (~4s)
python3 verify_noita_openings.py --all-orders

# Optional: cross-check a local trigrams.json file, or print the full 83-card deck
python3 verify_noita_openings.py --all-orders --source trigrams.json
python3 verify_noita_openings.py --print-deck
```

---

*13 December 2026 · Chase Brower, in concert with Astra 6.3 Pro.*
