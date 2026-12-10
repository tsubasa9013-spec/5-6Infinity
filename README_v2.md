# 5-6Infinity v2 — Bit-Tiled Engine

This branch adds an experimental Colab notebook using sparse 16×16 bit tiles.

## Files
- `colab/5-6Infinity_v2_BitTiles.ipynb`: optimized experimental implementation.
- `colab/engine_v2_bittiles.py`: reloadable engine source fetched by the notebook bootstrap cell.

## What changed from v1
- Stores changed cells as 1-bit deviations inside sparse 16×16 tiles (16 uint16 rows = 32 bytes of cell data per allocated tile).
- Keeps the initial 5-6 lattice implicit; it does not allocate all n² initial black cells.
- Retains zero-filled tiles to avoid Numba `typed.Dict` deletion incompatibilities.
- Checkpoints include tile contents, ant position/direction, total steps, Highway-candidate history, and candidate metadata.
- Supports periodic checkpoint saves to Google Drive and restoration after a runtime disconnect. The resume cell automatically reloads the engine source from this branch, remounts Drive, and loads the latest checkpoint.

## Important limitations
- This is an experimental implementation and has not been benchmarked in Colab in this repository workflow.
- Bit tiling reduces cell-state payload, but dictionary/tile overhead and runtime may still be substantial.
- It does not guarantee that a 25-million-cell initial lattice can run to completion in a free Colab session.
- The 104-step trace hash is only a heuristic candidate detector, not a proof of a Highway. Verify translated local board states independently.
- The even-n origin convention is inherited from v1 and should be confirmed against the intended mathematical definition.

Open in Colab:
https://colab.research.google.com/github/tsubasa9013-spec/5-6Infinity/blob/optimized-v2-bittiles/colab/5-6Infinity_v2_BitTiles.ipynb
