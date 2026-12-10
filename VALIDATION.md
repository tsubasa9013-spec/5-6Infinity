# 5-6Infinity engine audit (reliable-engine-v2)

## Changes in this branch

- Replaced the lossy 32-bit XOR chunk key with nested `Map<number, Map<number, Uint32Array>>` storage. Distinct chunk coordinates no longer collapse to the same key.
- Replaced signed 32-bit coordinate extraction (`>>` / `&`) with `Math.floor` and exact local-coordinate subtraction. This avoids the 32-bit coordinate wraparound that would otherwise matter beyond roughly 2.1 billion cells.
- Changed each 16x16 chunk from 256 bytes to a 256-bit bitmap (32 bytes), reducing raw cell-state storage by 8x.
- Changed trail and snapshot coordinates from `Int32Array` to `Float64Array`.
- Added safe-integer guards. JavaScript `Number` represents every integer exactly only through 2^53-1; the new 10-billion-step batch is below that limit.
- Added a +100億 (10,000,000,000-step) batch control.
- Replaced the 32-bit-only local-pattern comparison with a 32-bit lookup hash plus an exact 81-bit signature for the sampled 9x9 neighborhood.
- During large batches, behavior sampling uses 1040-step intervals (10 × 104), while ordinary stepping can still sample at 104-step multiples.
- The UI now says “Highway候補（局所一致）”, not “Highway発生”.

## Important scientific limitation

The detector is still a **candidate detector**, not a proof that a highway continues forever. It confirms repeated local 9x9 states, direction, and matching diagonal displacement over consecutive sampled intervals. Cells outside that 9x9 neighborhood can still affect future motion, so this condition alone is not a mathematical certificate of an infinite highway. The displayed step is the first detected candidate, not necessarily the true onset step.

The general highway conjecture for every finite initial configuration remains unproved. The known theorem that the ant's path is unbounded is weaker: unbounded motion does not by itself imply a period-104 highway.

## Runtime and memory limits

The 10-billion-step button queues work in time slices; it does not make 10 billion steps instant. Memory still grows with the number of chunks visited. The bitmap reduces raw cell storage, but JavaScript `Map` and object overhead remain. On a phone, a very long run can still be limited by available memory, battery, thermal throttling, or browser lifecycle.

The safe-integer ceiling is 9,007,199,254,740,991. This branch is designed to represent counts and coordinates beyond 1 billion and 2.1 billion, but no claim is made that a particular device can finish 10 billion steps.

## Validation status

- JavaScript syntax parse: passed.
- Static checks: old XOR chunk-key function removed; coordinate chunking no longer uses 32-bit bitwise operators; coordinate history no longer uses signed 32-bit arrays; 10-billion-step control present.
- Not yet runtime-verified: compare the engine against an independently written reference simulator for several small finite 5-6 arrays, run long-duration benchmarks on target devices, and independently certify any Highway candidate.

## References

- Langton's ant definition and standard period-104 highway: https://mathworld.wolfram.com/LangtonsAnt.html
- 2026 paper summarizing finite-region escape and the still-open highway observation: https://drops.dagstuhl.de/storage/00lipics/lipics-vol386-mfcs2026/html/LIPIcs.MFCS.2026.49/LIPIcs.MFCS.2026.49.html
- JavaScript safe integer limit: https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Number/MAX_SAFE_INTEGER
