"""Exact 15-puzzle solver: A* over two additive pattern-database partitions.

Partition A groups tiles (1,2,5,6,9), (3,4,7,8,12), (10,11,13,14,15).
Partition B is the transpose of A, so the same three tables serve both:
a B-group index stores transposed tile positions in A-slot order.
Each table holds, for every placement of its five tiles (direct base-16
index, 16**5 entries), half the excess of the disjoint pattern-database
value over the group's Manhattan sum (the excess is always even).
Heuristic = Manhattan + 2 * max(residual_A, residual_B), admissible;
A* reopens states, so the first goal popped is optimal.
Tables were built offline by 0-1 BFS over (tile positions, blank),
minimised over the blank, and ship deflated+base64 in tables.txt.
"""
import base64
import os
import sys
import zlib

GROUPS = ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15))
NEIGH = tuple(
    tuple(x for x in (p - 4 if p >= 4 else -1, p + 4 if p < 12 else -1,
                      p - 1 if p % 4 else -1, p + 1 if p % 4 < 3 else -1) if x >= 0)
    for p in range(16))
MAN = tuple(tuple(abs(p // 4 - (t - 1) // 4) + abs(p % 4 - (t - 1) % 4) if t else 0
                  for p in range(16)) for t in range(16))
TRANSPOSE = tuple((p % 4) * 4 + p // 4 for p in range(16))

# Per tile: A group/shift, B group (table index)/shift.
GA = [0] * 16
SA = [0] * 16
GB = [0] * 16
SB = [0] * 16
for _gi, _g in enumerate(GROUPS):
    for _s, _t in enumerate(_g):
        GA[_t] = _gi
        SA[_t] = 4 * _s
        _tt = TRANSPOSE[_t - 1] + 1  # transposed tile, same slot in B
        GB[_tt] = _gi
        SB[_tt] = 4 * _s

_TABLES = None


def tables():
    global _TABLES
    if _TABLES is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
        with open(path, "rb") as fh:
            raw = zlib.decompress(base64.b64decode(fh.read()))
        n = 16 ** 5
        _TABLES = (raw[0:n], raw[n:2 * n], raw[2 * n:3 * n])
    return _TABLES


def solve(board):
    pos = [0] * 16
    for i, t in enumerate(board):
        pos[t] = i
    man = 0
    for t in range(1, 16):
        man += MAN[t][pos[t]]
    if man == 0:
        return 0
    tabs = tables()
    idx = [0] * 6
    ra = rb = 0
    for gi, g in enumerate(GROUPS):
        va = vb = 0
        for s, t in enumerate(g):
            va |= pos[t] << (4 * s)
            tt = TRANSPOSE[t - 1] + 1
            vb |= TRANSPOSE[pos[tt]] << (4 * s)
        idx[gi] = va
        idx[gi + 3] = vb
        ra += tabs[gi][va]
        rb += tabs[gi][vb]
    state = 0
    for i, t in enumerate(board):
        state |= t << (4 * i)
    h = man + 2 * (ra if ra > rb else rb)
    buckets = [[] for _ in range(256)]
    buckets[h].append((state, pos[0], -1, 0, man, ra, rb, tuple(idx)))
    best = {state: 0}
    cur = h
    neigh = NEIGH
    ga_of, sa_of, gb_of, sb_of, man_of = GA, SA, GB, SB, MAN
    while True:
        while not buckets[cur]:
            cur += 1
        state, blank, prev, g, man, ra, rb, idx = buckets[cur].pop()
        if best.get(state, 999) < g:
            continue
        if man == 0:
            return g
        ng = g + 1
        for nb in neigh[blank]:
            if nb == prev:
                continue
            t = (state >> (4 * nb)) & 15
            ns = (state & ~(15 << (4 * nb))) | (t << (4 * blank))
            if best.get(ns, 999) <= ng:
                continue
            d = blank - nb
            ga = ga_of[t]
            ia = idx[ga]
            ia2 = ia + (d << sa_of[t])
            tab_a = tabs[ga]
            ra2 = ra + tab_a[ia2] - tab_a[ia]
            gb = gb_of[t]
            ib = idx[gb + 3]
            db = d * 4 if -1 <= d <= 1 else d // 4
            ib2 = ib + (db << sb_of[t])
            tab_b = tabs[gb]
            rb2 = rb + tab_b[ib2] - tab_b[ib]
            man2 = man + man_of[t][blank] - man_of[t][nb]
            best[ns] = ng
            nidx = list(idx)
            nidx[ga] = ia2
            nidx[gb + 3] = ib2
            f = ng + man2 + 2 * (ra2 if ra2 > rb2 else rb2)
            if f < cur:
                cur = f
            buckets[f].append((ns, nb, blank, ng, man2, ra2, rb2, tuple(nidx)))


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    try:
        for fn in sorted(os.listdir(in_dir)):
            if fn.endswith(".in"):
                name = fn
                break
    except OSError:
        pass
    if name is not None:
        with open(os.path.join(in_dir, name), "r", encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = sys.stdin.read()
    nums = [int(x) for x in text.split()]
    answers = [str(solve(nums[i:i + 16])) for i in range(0, len(nums) - 15, 16)]
    out = "\n".join(answers) + ("\n" if answers else "")
    if name is not None:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w", encoding="utf-8") as fh:
            fh.write(out)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
