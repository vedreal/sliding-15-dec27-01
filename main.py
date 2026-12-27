"""Optimal 15-puzzle solver: exact A* guided by additive pattern databases.

Method
------
For a group of five tiles, a pattern-database (PDB) table stores, for every
placement of those tiles, the fewest moves of *those* tiles needed to bring
them home, where sliding any other tile costs 0 in the abstract problem
(the blank is minimised over, which can only lower the value).  Summing the
tables of three disjoint groups that partition the 15 tiles therefore never
overestimates the true number of moves: every real move slides exactly one
tile, so it is charged to exactly one group, and each group needs at least
its table value of its own moves.  We use three different partitions of the
tiles and take the maximum of the three sums, which is still admissible.

The tables are stored as (table value - Manhattan distance of the group),
so the heuristic is  Manhattan(board) + max over partitions of the summed
stored deltas.  They were computed offline by 0-1 BFS on each abstract
problem (see build_tables.py) and are shipped deflated + base64 in
tables.txt; they are only read and unpacked here.  The base64 text is
wrapped in long lines; base64 decoding ignores whitespace, so the line
wrapping carries no information and the unpacked tables are unchanged.

Search is exact A* (bucketed by f = g + h, largest g first inside a bucket)
with a best-g table that allows re-opening a board reached with fewer moves,
because the minimised-over-blank bound is admissible but not consistent.
The goal is accepted only when it is taken from the lowest non-empty
f-bucket, so no shorter solution can exist: the printed number is proven
optimal by the search itself.
"""

import base64
import os
import zlib

# Three partitions of the 15 tiles into three groups of five.
PARTITIONS = (
    ((10, 11, 13, 14, 15), (1, 2, 5, 6, 9), (3, 4, 7, 8, 12)),
    ((1, 2, 3, 4, 6), (5, 9, 10, 13, 14), (7, 8, 11, 12, 15)),
    ((11, 12, 13, 14, 15), (1, 5, 6, 9, 10), (2, 3, 4, 7, 8)),
)
GOAL = sum(t << (4 * (t - 1)) for t in range(1, 16))
TABLE_SIZE = 16 ** 5  # one base-16 digit per tile position in a group

# DIST[tile][cell]: Manhattan distance of tile from its home cell.
DIST = [None] + [
    tuple(abs(c // 4 - (t - 1) // 4) + abs(c % 4 - (t - 1) % 4) for c in range(16))
    for t in range(1, 16)
]

# ADJ[blank]: tuple of (neighbour cell, 4*neighbour, blank-neighbour,
# Manhattan deltas by tile for sliding that tile into the blank).
ADJ = []
for _c in range(16):
    _r, _col = divmod(_c, 4)
    _lst = []
    for _q in (_c - 4 if _r else -1, _c + 4 if _r < 3 else -1,
               _c - 1 if _col else -1, _c + 1 if _col < 3 else -1):
        if _q >= 0:
            _lst.append((_q, 4 * _q, _c - _q,
                         tuple([0] + [DIST[t][_c] - DIST[t][_q]
                                      for t in range(1, 16)])))
    ADJ.append(tuple(_lst))
ADJ = tuple(ADJ)


def load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
    with open(path, "rb") as fh:
        blob = zlib.decompress(base64.b64decode(fh.read()))
    return [blob[i * TABLE_SIZE:(i + 1) * TABLE_SIZE] for i in range(9)]


TABLES = load_tables()

# INFO[tile]: for each partition, (shift of the tile's group code inside the
# packed partition code, that group's table, shift of the tile's own digit
# inside the packed code, shift of its digit inside the group code).
INFO = [None] * 16
for _t in range(1, 16):
    _lst = []
    for _pi, _part in enumerate(PARTITIONS):
        for _gi, _group in enumerate(_part):
            if _t in _group:
                _slot = _group.index(_t)
                _lst += [20 * _gi, TABLES[_pi * 3 + _gi],
                         20 * _gi + 4 * _slot, 4 * _slot]
    INFO[_t] = tuple(_lst)
INFO = tuple(INFO)


def solve(tiles):
    """Fewest moves to solve one board given as 16 tile numbers, row-major."""
    pos = [0] * 16
    board = 0
    for cell, t in enumerate(tiles):
        pos[t] = cell
        board |= t << (4 * cell)
    if board == GOAL:
        return 0
    blank = pos[0]
    md = 0
    for t in range(1, 16):
        md += DIST[t][pos[t]]
    pcs = []
    vs = []
    for pi, part in enumerate(PARTITIONS):
        pc = 0
        v = 0
        for gi, group in enumerate(part):
            code = 0
            for slot, t in enumerate(group):
                code |= pos[t] << (4 * slot)
            pc |= code << (20 * gi)
            v += TABLES[pi * 3 + gi][code]
        pcs.append(pc)
        vs.append(v)

    # Buckets by f; inside a bucket, sub-buckets by g, largest g first.
    # A neighbour can land in a lower f-bucket than the current one (the
    # bound is not consistent), so f is allowed to move back down; the
    # goal is only accepted from the lowest non-empty bucket, which is
    # what makes the returned g provably optimal.
    buckets = [dict() for _ in range(256)]
    maxg = [-1] * 256
    f = md + max(vs)
    buckets[f][0] = [(board, blank, -1, pcs[0], pcs[1], pcs[2],
                      vs[0], vs[1], vs[2], md)]
    maxg[f] = 0
    best = {board: 0}
    best_get = best.get
    info = INFO
    adj = ADJ

    while True:
        bucket = buckets[f]
        mg = maxg[f]
        while mg >= 0 and not bucket.get(mg):
            mg -= 1
        maxg[f] = mg
        if mg < 0:
            f += 1
            if f >= 256:
                raise ValueError("board is not solvable")
            continue
        board, blank, prev, pc0, pc1, pc2, v0, v1, v2, md = bucket[mg].pop()
        g = mg
        if best_get(board, -1) != g:
            continue
        if board == GOAL:
            return g
        ng = g + 1
        sb = 4 * blank
        for q, sq, dd, deltas in adj[blank]:
            if q == prev:
                continue
            tile = (board >> sq) & 15
            nb = board ^ (tile << sq) ^ (tile << sb)
            if best_get(nb, 999) <= ng:
                continue
            (s0, t0, cs0, sl0, s1, t1, cs1, sl1,
             s2, t2, cs2, sl2) = info[tile]
            oc = (pc0 >> s0) & 0xFFFFF
            nc = oc + (dd << sl0)
            nv0 = v0 - t0[oc] + t0[nc]
            npc0 = pc0 + (dd << cs0)
            oc = (pc1 >> s1) & 0xFFFFF
            nc = oc + (dd << sl1)
            nv1 = v1 - t1[oc] + t1[nc]
            npc1 = pc1 + (dd << cs1)
            oc = (pc2 >> s2) & 0xFFFFF
            nc = oc + (dd << sl2)
            nv2 = v2 - t2[oc] + t2[nc]
            npc2 = pc2 + (dd << cs2)
            nmd = md + deltas[tile]
            nh = nv0 if nv0 >= nv1 else nv1
            if nv2 > nh:
                nh = nv2
            best[nb] = ng
            nf = ng + nmd + nh
            bd = buckets[nf]
            lst = bd.get(ng)
            entry = (nb, q, blank, npc0, npc1, npc2, nv0, nv1, nv2, nmd)
            if lst is None:
                bd[ng] = [entry]
            else:
                lst.append(entry)
            if ng > maxg[nf]:
                maxg[nf] = ng
            if nf < f:
                f = nf


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            nums = list(map(int, fh.read().split()))
        answers = [str(solve(nums[i:i + 16]))
                   for i in range(0, len(nums), 16)]
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w") as fh:
            if answers:
                fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
