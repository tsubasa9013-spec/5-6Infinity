# 5-6Infinity v2 engine — loaded by the Colab bootstrap cell
import numpy as np
from numba import njit, types
from numba.typed import Dict
import matplotlib.pyplot as plt
import json, time, os

BLOCK = 104
TILE = 16
MASK63 = 0x7FFFFFFFFFFFFFFF

def make_coordinates(n: int) -> np.ndarray:
    """5,6,5,6,... spacing. For even n, lower middle index is anchored at 0."""
    if n < 1:
        raise ValueError("n must be >= 1")
    mid = (n - 1) // 2
    xs = np.empty(n, dtype=np.int64)
    xs[mid] = 0
    for i in range(mid + 1, n):
        j = i - mid - 1
        xs[i] = xs[i - 1] + (5 if j % 2 == 0 else 6)
    for i in range(mid - 1, -1, -1):
        j = mid - 1 - i
        xs[i] = xs[i + 1] - (6 if j % 2 == 0 else 5)
    return xs

@njit
def _contains(a, value):
    lo, hi = 0, len(a)
    while lo < hi:
        m = (lo + hi) // 2
        if a[m] < value:
            lo = m + 1
        else:
            hi = m
    return lo < len(a) and a[lo] == value

@njit
def _tile_key(tx, ty):
    # Signed 32-bit tile coordinates packed into int64.
    return (np.int64(tx) << np.int64(32)) | (np.int64(ty) & np.int64(0xFFFFFFFF))

def new_state(n: int):
    coords = make_coordinates(n)
    # Each sparse 16x16 tile stores 256 cells in 16 uint16 row words (32 bytes).
    tiles = Dict.empty(key_type=types.int64, value_type=types.uint16[::1])
    return {"n": n, "coords": coords, "tiles": tiles, "x": 0, "y": 0,
            "direction": 0, "steps": 0, "history": [], "candidate": None}

@njit
def run_blocks(coords, tiles, x, y, direction, block_count):
    hashes = np.empty(block_count, dtype=np.int64)
    dxs = np.empty(block_count, dtype=np.int64)
    dys = np.empty(block_count, dtype=np.int64)
    for b in range(block_count):
        sx, sy = x, y
        h = np.int64(0)
        for _ in range(104):
            base_black = _contains(coords, x) and _contains(coords, y)
            tx, ty = x // 16, y // 16
            lx, ly = x - tx * 16, y - ty * 16
            key = _tile_key(tx, ty)
            flipped = False
            if key in tiles:
                flipped = (tiles[key][ly] & (np.uint16(1) << np.uint16(lx))) != 0
            is_black = base_black != flipped
            old_direction = direction
            if is_black:
                direction = (direction + 1) & 3
            else:
                direction = (direction + 3) & 3

            # Toggle this cell's deviation bit.
            # Keep zero-filled tiles: Numba typed.Dict deletion is not supported
            # reliably across Colab/Numba versions.
            if key in tiles:
                rows = tiles[key]
            else:
                rows = np.zeros(16, dtype=np.uint16)
                tiles[key] = rows
            rows[ly] = rows[ly] ^ (np.uint16(1) << np.uint16(lx))

            # 0=N, 1=E, 2=S, 3=W; y decreases northward.
            if direction == 0:
                y -= 1
            elif direction == 1:
                x += 1
            elif direction == 2:
                y += 1
            else:
                x -= 1

            code = old_direction * 2 + (1 if is_black else 0)
            h = (h * np.int64(1315423911) + np.int64(code + 1)) & np.int64(0x7FFFFFFFFFFFFFFF)
        hashes[b] = h
        dxs[b] = x - sx
        dys[b] = y - sy
    return x, y, direction, tiles, hashes, dxs, dys

def _update_history(state, hashes, dxs, dys, first_block_step):
    for j in range(len(hashes)):
        item = (int(hashes[j]), int(dxs[j]), int(dys[j]))
        state["history"].append(item)
        if len(state["history"]) > 3:
            state["history"].pop(0)
        if state["candidate"] is None and len(state["history"]) == 3:
            a, b, c = state["history"]
            if a == b == c and (c[1] != 0 or c[2] != 0):
                state["candidate"] = {
                    "step": first_block_step + (j + 1) * 104,
                    "displacement_per_104": [c[1], c[2]],
                    "trace_hash": c[0],
                    "status": "heuristic_candidate_only"
                }

def run_experiment(n=5, steps=1_000_000, batch_steps=1_040_000,
                   report=True, checkpoint_path=None, checkpoint_every_batches=10):
    if steps < 104:
        raise ValueError("steps must be at least 104")
    state = new_state(n)
    total_blocks = steps // 104
    batch_blocks = max(1, batch_steps // 104)
    done_blocks = 0
    started = time.time()
    batch_no = 0
    while done_blocks < total_blocks:
        count = min(batch_blocks, total_blocks - done_blocks)
        x, y, d, tiles, hs, dxs, dys = run_blocks(
            state["coords"], state["tiles"], state["x"], state["y"], state["direction"], count
        )
        state.update(x=x, y=y, direction=d, tiles=tiles)
        old_steps = state["steps"]
        _update_history(state, hs, dxs, dys, old_steps + done_blocks * 104)
        done_blocks += count
        state["steps"] = done_blocks * 104
        batch_no += 1
        if report:
            print(f'{state["steps"]:,} steps | ant=({x:,},{y:,}) | tiles={len(tiles):,} | {time.time()-started:.1f}s')
        if checkpoint_path and batch_no % checkpoint_every_batches == 0:
            save_checkpoint(state, checkpoint_path)
    if checkpoint_path:
        save_checkpoint(state, checkpoint_path)
    return state

@njit
def render_window(coords, tiles, cx, cy, radius):
    size = radius * 2 + 1
    out = np.zeros((size, size), dtype=np.uint8)
    for iy in range(size):
        y = cy + radius - iy
        for ix in range(size):
            x = cx + ix - radius
            base_black = _contains(coords, x) and _contains(coords, y)
            tx, ty = x // 16, y // 16
            lx, ly = x - tx * 16, y - ty * 16
            key = _tile_key(tx, ty)
            flipped = False
            if key in tiles:
                flipped = (tiles[key][ly] & (np.uint16(1) << np.uint16(lx))) != 0
            out[iy, ix] = 1 if (base_black != flipped) else 0
    return out

def show_window(state, radius=100):
    a = render_window(state["coords"], state["tiles"], state["x"], state["y"], radius)
    plt.figure(figsize=(7, 7))
    plt.imshow(a, cmap="gray_r", interpolation="nearest", vmin=0, vmax=1)
    plt.scatter([radius], [radius], c="red", s=18, label="ant")
    plt.title(f'5-6Infinity v2 | n={state["n"]} | step={state["steps"]:,}')
    plt.legend()
    plt.axis("off")
    plt.show()

def save_checkpoint(state, filename="langton_56_v2_checkpoint.npz"):
    keys = np.fromiter(state["tiles"].keys(), dtype=np.int64, count=len(state["tiles"]))
    rows = np.zeros((len(keys), 16), dtype=np.uint16)
    for i, k in enumerate(keys):
        rows[i] = state["tiles"][np.int64(k)]
    hist = np.asarray(state["history"], dtype=np.int64).reshape((-1, 3))
    np.savez_compressed(
        filename, n=state["n"], keys=keys, rows=rows, x=state["x"], y=state["y"],
        direction=state["direction"], steps=state["steps"], history=hist,
        candidate=json.dumps(state["candidate"])
    )
    print("Saved checkpoint:", filename, "| tiles:", len(keys))

def load_checkpoint(filename="langton_56_v2_checkpoint.npz"):
    z = np.load(filename, allow_pickle=False)
    n = int(z["n"])
    tiles = Dict.empty(key_type=types.int64, value_type=types.uint16[::1])
    for i, k in enumerate(z["keys"]):
        tiles[np.int64(k)] = np.asarray(z["rows"][i], dtype=np.uint16)
    history = [tuple(map(int, row)) for row in z["history"]]
    return {"n": n, "coords": make_coordinates(n), "tiles": tiles,
            "x": int(z["x"]), "y": int(z["y"]), "direction": int(z["direction"]),
            "steps": int(z["steps"]), "history": history,
            "candidate": json.loads(str(z["candidate"]))}

def continue_experiment(state, additional_steps=1_000_000, batch_steps=1_040_000,
                        report=True, checkpoint_path=None, checkpoint_every_batches=10):
    blocks = additional_steps // 104
    batch_blocks = max(1, batch_steps // 104)
    done_blocks = 0
    batch_no = 0
    started = time.time()
    while done_blocks < blocks:
        count = min(batch_blocks, blocks - done_blocks)
        x, y, d, tiles, hs, dxs, dys = run_blocks(
            state["coords"], state["tiles"], state["x"], state["y"], state["direction"], count
        )
        old_steps = state["steps"]
        state.update(x=x, y=y, direction=d, tiles=tiles)
        _update_history(state, hs, dxs, dys, old_steps + done_blocks * 104)
        done_blocks += count
        state["steps"] = old_steps + done_blocks * 104
        batch_no += 1
        if report:
            print(f'{state["steps"]:,} total steps | ant=({x:,},{y:,}) | tiles={len(tiles):,} | {time.time()-started:.1f}s')
        if checkpoint_path and batch_no % checkpoint_every_batches == 0:
            save_checkpoint(state, checkpoint_path)
    if checkpoint_path:
        save_checkpoint(state, checkpoint_path)
    return state
