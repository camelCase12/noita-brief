# One Park–Miller state reproduces all nine Noita eye-message openings

*13 December 2026 · Produced with Astra 6.3 Pro*  
*New to the puzzle? Start with [The Noita Eye Puzzle](EYE_PUZZLE.md).*

Start with the list `[0, 1, 2, …, 82]` and shuffle it backwards (from slot `82` down to slot `1`) using *Noita*'s Park–Miller random number generator starting at state **`234899046`**.

At the end of the shuffle, the last nine slots (`74` through `82`) hold:

```text
[50, 80, 36, 76, 63, 34, 27, 77, 33]
```

Those are the exact first symbols of all nine *Noita* eye messages (`E1, W1, E2, W2, E3, W3, E4, W4, E5`), in order.

- **What this is:** an exact match for the 9 opening symbols — and the **only** Park–Miller state out of all `2,147,483,646` nonzero states that puts even that *unordered set* of 9 numbers into the last 9 slots.
- **What this is not:** a decryption of the puzzle. We have no verified plaintext for the other 1,027 symbols, and we don't know whether `234899046` maps to any *Noita* world seed.

---

## Try it yourself

| Message | E1 | W1 | E2 | W2 | E3 | W3 | E4 | W4 | E5 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Opening symbol** | 50 | 80 | 36 | 76 | 63 | 34 | 27 | 77 | 33 |
| **Slot in shuffled deck** | 74 | 75 | 76 | 77 | 78 | 79 | 80 | 81 | 82 |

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

Two details about this shuffle:

- **No warm-up.** The first RNG output is used right away.
- **Rounding instead of truncation.** `(i * s + p // 2) // p` is exact integer math for `round(i * s / p)`. Because `p` is odd, `i * s / p` can never land on an exact `.5` tie. (Note that rounding is slightly biased: `0` and `i` each get picked about half as often as interior indices. Standard `float64` and `float32` rounding `int(i * (s / p) + 0.5)` produce the exact same 82 swaps at `234899046`.)

---

## How the first 9 swaps work

A backwards Fisher–Yates shuffle locks in slot `82` first, then `81`, down to `74`. To land the nine openings in slots `74`–`82`, the first nine swap indices have to be:

```text
33, 77, 27, 34, 63, 76, 36, 27, 50
```

Notice that `27` shows up twice. On swap 3, swapping slot `80` with slot `27` puts card `27` into slot `80` and parks card `80` in slot `27`. Five steps later, swap 8 grabs card `80` back out of slot `27` and puts it into slot `75`.

![Slots 74 through 82 filled right to left, and how swap 3 parks card 80 in slot 27 for swap 8 to retrieve](figures/deck-tail.svg)

---

## How we found it — and why rounding fixes step 9

We originally searched Park–Miller shuffles for states that place the nine openings next to each other.

Under the usual truncation formula `floor((i + 1) * s / p)`, state `234899046` was *almost* a full match: it placed 8 of the 9 openings into slots `75`–`82` in exact order, missing only slot `74` (which got `51` instead of `50`, leaving `50` in slot `1`).

Switching from truncation to rounding leaves the first 8 picks untouched — they stay identical. Only step 9 (`i = 74`, where the RNG state is `1,465,118,639`) changes:

- **Truncation:** `floor(75 * s / p) = floor(51.17) = 51` (miss)
- **Rounding:** `round(74 * s / p) = round(50.49) = 50` (hit)

![At step 9, floor(75*s/p) lands at 51.17 giving 51 while round(74*s/p) lands at 50.49 giving 50](figures/step9-rounding.svg)

---

## Checking all 2.15 billion states

Looping over `2,147,483,646` states one by one in Python would be slow, so [`verify_noita_openings.py`](verify_noita_openings.py) takes a direct exact shortcut:

1. **Step 1 narrows `s₁` to one range.** Picking a given first swap index `j₁` restricts the updated state `s₁` to a single contiguous range of integers (about `1/82` of all states).
2. **Step 2 narrows `s₂` to one range.** Picking `j₂` restricts `s₂` to another range. Since `s₂ = (16807 * s₁) mod p`, we can write `s₂ = 16807 * s₁ - q * p` and directly solve for every `s₁` whose next state lands in the step-2 range. Because multiplying by `16807` is invertible mod `p`, this checks every single starting state in milliseconds without skipping or double-counting any.
3. **Steps 3–9 run directly.** Only ~323,000 states survive two picks in exact order (and ~23.3 million across all `9! = 362,880` possible orders), which Python simulates in a few seconds.

Surviving states out of `2,147,483,646` as you require more openings from the right:

| Openings matched from the right | 1 | 2 | 3 | 4 | 5 | 8 | 9 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Truncation, exact order** | 25,873,297 | 314,760 | 3,899 | 48 | 1 | 1 | **0** |
| **Rounding, exact order** | 26,188,825 | 323,376 | 4,049 | 50 | 1 | 1 | **1** |
| **Rounding, any order** | 235,699,425 | 23,283,131 | 1,924,191 | 146,107 | 9,286 | 2 | **1** |

Even when you give the script **only the unordered set** `{27, 33, 34, 36, 50, 63, 76, 77, 80}`, exactly one state (`234899046`) survives — and it recovers the published `E1, W1, E2, W2, E3, W3, E4, W4, E5` order on its own.

To reproduce the table (~4 seconds, Python 3.9+, no external packages):

```bash
python3 verify_noita_openings.py --all-orders
```

Add `--source trigrams.json` to cross-check against a local transcription file, or `--print-deck` to print the full 83-card shuffled deck.

---

## A curious lead in West 2

One pattern worth noting shows up in the full shuffled deck `deck[0..82]`. Look at message `W2` (counting the opening `76` as position `0`): positions `1, 5, 6, 7, 8, 12` are `66, 54, 69, 46, 32, 26`.

In our shuffled deck, each number looks up the previous one:

```text
deck[54] = 66,  deck[69] = 54,  deck[46] = 69,  deck[32] = 46,  deck[26] = 32
```

**Be cautious with this:** those positions were spotted *after* looking at the deck, and positions `2–4` and `9–11` don't fit the chain. For this to be real rather than coincidence, a single fixed rule needs to explain the gaps and predict more positions.

---

## Caveats and scope

- **We searched variants until one fit.** All nine opening symbols were already known before we tried rounding, and we searched across multiple shuffle directions and slot positions. Uniqueness inside *this* specific setup doesn't tell us the probability that *Noita*'s developers actually used it.
- **Only 9 of 1,036 symbols are explained.** What this gives the community is one concrete 83-card shuffled deck — with fixed slots `74`–`82` for the nine openings — to test decryption ideas against.
- **Prior work.** The idea that the nine openings come from a Park–Miller-shuffled deck circulates in the *Noita* eye-puzzle community, though we haven't found any public report of state `234899046` or this nine-opening match. If someone found it earlier, dated references are welcome.
