# The Noita Eye Puzzle

In the game *Noita*, nine grids of pixel-art eyeballs appear in the background of the East and West parallel worlds when playing without mods: five in the East (`E1`–`E5`) and four in the West (`W1`–`W4`). Together they contain 3,108 eyeballs. The developers have confirmed the eyes hide a real message, and years later nobody has decoded it.

## 1. Eyes to numbers

Every eyeball looks in one of five directions (`0` through `4`). Reading three eyes at a time as a 3-digit base-5 number (`25a + 5b + c`) turns the 3,108 eyeballs into 1,036 numbers between `0` and `124`. (In the actual in-game grids, you step across pairs of rows, alternating forward and backward for each group of three.)

![Five eye gaze directions mapped to 0–4, and three eyes read in base 5 as 50](figures/eye-digits.svg)

## 2. Only 83 values ever appear

Out of all 125 possible numbers (`0`–`124`), every single number from `0` to `82` appears in the messages — and `83` through `124` never appear once.

![83 values from 0 to 82 are used; 42 values from 83 to 124 never appear](figures/alphabet-83.svg)

A wrong reading order would scatter numbers across all 125 values. Cutting off cleanly at `82` is why everyone treats the messages as a cipher over an **83-symbol alphabet**.

## 3. The pattern at the start of every message

Line up all nine messages. Every single one opens with a different number, immediately followed by the same two numbers: `66, 5`.

![All nine messages open with a distinct symbol followed by 66, 5](figures/openings.svg)

A few other clues stand out across the 1,036 symbols:

- **Every symbol shows up about equally often.** That rules out a simple letter-for-letter substitution cipher.
- **No symbol ever repeats twice in a row.** Across 1,027 adjacent pairs, `x, x` happens zero times (by chance you'd expect about 12).
- **Messages share repeating spacing patterns.** Segments of different messages repeat symbols at the same distances, hinting at real structure underneath a keyed or stateful cipher.

## 4. Why check Noita's random number generator

Nine different starting symbols followed by an identical `66, 5` look like message numbers (`1`–`9`) or starting keys. If the cipher runs through a shuffled list of `0`–`82`, those nine opening symbols might sit right next to each other in the shuffled list.

*Noita* uses a classic random number generator called **Park–Miller**:

```python
s = (16807 * s) % (2**31 - 1)
```

It has `2,147,483,646` nonzero states — small enough to search every single one.

Next: [One Park–Miller state reproduces all nine openings](OPENING_MATCH.md).
