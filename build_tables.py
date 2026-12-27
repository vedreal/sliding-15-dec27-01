"""Offline builder for tables.txt (not run by the grader).

For each of the nine five-tile groups used by main.py, run 0-1 BFS on the
abstract problem whose state is (blank cell, positions of the group tiles):
sliding a group tile costs 1, sliding any other tile costs 0, and the goal
is the group tiles home with the blank anywhere.  The table shipped for a
group is, for every placement of its tiles (base-16 code, one digit per
tile), the abstract distance minimised over the blank cell, minus the
group's Manhattan distance.  Placements that cannot occur (two tiles on one
cell) are filled with 0 delta so the byte string stays smooth.

Pure Python: roughly half a minute per group, a few minutes in total.
"""

import base64
import os
import zlib
from collections import deque

PARTITIONS = (
    ((10, 11, 13, 14, 15), (1, 2, 5, 6, 9), (3, 4, 7, 8, 12)),
    ((1, 2, 3, 4, 6), (5, 9, 10, 13, 14), (7, 8, 11, 12, 15)),
    ((11, 12, 13, 14, 15), (1, 5, 6, 9, 10), (2, 3, 4, 7, 8)),
)

ADJ = []
for _c in range(16):
    _r, _col = divmod(_c, 4)
    ADJ.append([q for q in (_c - 4 if _r else -1, _c + 4 if _r < 3 else -1,
                            _c - 1 if _col else -1,
                            _c + 1 if _col < 3 else -1) if q >= 0])


def group_delta_table(group):
    """Delta table (bytes, 16**5 entries) for one five-tile group."""
    # Abstract distance over (blank, tile positions), base-16 code with the
    # blank as the lowest digit; 255 = unreached.
    dist = bytearray(b"\xff" * (16 ** 6))
    home = [t - 1 for t in group]
    base = 0
    for i, h in enumerate(home):
        base |= h << (4 * (i + 1))
    queue = deque()
    for b in range(16):
        if b not in home:
            dist[base | b] = 0
            queue.append(base | b)
    shifts = [4 * (i + 1) for i in range(5)]
    while queue:
        code = queue.popleft()
        d = dist[code]
        blank = code & 15
        pos = [(code >> s) & 15 for s in shifts]
        for q in ADJ[blank]:
            hit = -1
            for i, p in enumerate(pos):
                if p == q:
                    hit = i
                    break
            if hit >= 0:
                ncode = code ^ (blank ^ q) ^ ((blank ^ q) << shifts[hit])
                if d + 1 < dist[ncode]:
                    dist[ncode] = d + 1
                    queue.append(ncode)
            else:
                ncode = (code & ~15) | q
                if d < dist[ncode]:
                    dist[ncode] = d
                    queue.appendleft(ncode)

    table = bytearray(16 ** 5)
    for code in range(16 ** 5):
        # Minimise over the blank cell (lowest digit of the abstract code).
        best = 255
        row = code << 4
        for b in range(16):
            v = dist[row | b]
            if v < best:
                best = v
        if best == 255:
            continue  # impossible placement: delta 0
        man = 0
        for i, t in enumerate(group):
            p = (code >> (4 * i)) & 15
            man += abs(p // 4 - (t - 1) // 4) + abs(p % 4 - (t - 1) % 4)
        table[code] = best - man
    return bytes(table)


def main():
    blob = b"".join(group_delta_table(group)
                    for part in PARTITIONS for group in part)
    encoded = base64.b64encode(zlib.compress(blob, 9)).decode()
    # Long lines: base64 decoding ignores whitespace, so wrapping is
    # purely cosmetic; 16384-char lines match the shipped tables.txt.
    lines = [encoded[i:i + 16384] for i in range(0, len(encoded), 16384)]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "tables.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("wrote", path, len(encoded), "base64 chars")


if __name__ == "__main__":
    main()
