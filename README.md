# 5-6Infinity — Python / Google Colab edition

This branch contains an independent Python implementation of the 5-6 alternating-array Langton's Ant experiment.

## Run

1. Open `colab/5-6Infinity_Colab.ipynb` in GitHub.
2. Download the notebook, then upload it to [Google Colab](https://colab.research.google.com/).
3. Run the cells from top to bottom.
4. Start with the included small test before increasing `n` or the step count.

## Model

- Standard Langton's Ant: white = turn left, black = turn right; flip the current cell, then move one cell.
- Initial black cells are the Cartesian product of a 1-D coordinate sequence whose gaps alternate 5, 6, 5, 6, ...
- For odd `n`, the middle black cell is at (0, 0). For even `n`, the lower-middle indexed cell is anchored at (0, 0).
- The initial pattern is represented implicitly. Only cells whose current color differs from their initial color are stored, avoiding an n²-sized initial dictionary.

## Important limits

The 104-step trace-hash check is a **Highway candidate detector**, not a proof. A hash match can theoretically collide and does not by itself prove the full translated board state repeats. Confirm candidates by comparing the local configuration and trajectory over multiple blocks.

The sparse Numba dictionary can still grow substantially during long runs. This implementation does not promise that billion-step runs will fit every Colab runtime. Save checkpoints periodically.
