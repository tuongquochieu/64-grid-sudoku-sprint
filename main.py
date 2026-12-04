"""64-Grid Sudoku Sprint entry: fast pure-Python Sudoku batch solver.

Reads the single batch file in /input (<id>.in: N then N lines of 81 digits),
solves every grid, writes /output/<id>.out (N lines of 81 digits).

Solver: candidate bitmasks per cell. The initial fixpoint propagates naked
and hidden singles with per-unit digit counts; the search then branches on
the minimum-remaining-values cell (ties broken by degree: most 2-candidate
peers) with scan-based hidden-single propagation and a packed-int undo
trail. Deterministic: fixed cell/digit order everywhere, no clocks, no RNG.
"""
import os

FULL = 0x1FF

# ---- geometry tables (built once at import) ----
UNITS = []
for _r in range(9):
    UNITS.append(tuple(_r * 9 + _c for _c in range(9)))
for _c in range(9):
    UNITS.append(tuple(_r * 9 + _c for _r in range(9)))
for _br in range(3):
    for _bc in range(3):
        UNITS.append(tuple((_br * 3 + _dr) * 9 + _bc * 3 + _dc
                           for _dr in range(3) for _dc in range(3)))

CELL_UNITS = []   # per cell: its 3 unit tuples
CNT_BASE = []     # per cell: base offsets into the unit-digit count array
PEERS = []        # per cell: its 20 peers
for _i in range(81):
    _r, _c = divmod(_i, 9)
    _b = (_r // 3) * 3 + _c // 3
    CELL_UNITS.append((UNITS[_r], UNITS[9 + _c], UNITS[18 + _b]))
    CNT_BASE.append((_r * 9, (9 + _c) * 9, (18 + _b) * 9))
    _ps = set()
    for _u in CELL_UNITS[_i]:
        _ps.update(_u)
    _ps.discard(_i)
    PEERS.append(tuple(sorted(_ps)))

BIT2DIG = [0] * 512   # single-bit mask -> digit 1..9
BIT2IDX = [0] * 512   # single-bit mask -> digit index 0..8
for _d in range(9):
    BIT2DIG[1 << _d] = _d + 1
    BIT2IDX[1 << _d] = _d
POP = [bin(_i).count('1') for _i in range(512)]


# ---- phase A: initial fixpoint with per-unit digit counts ----

def _elim_a(cand, cnt, undo, i, bit):
    c = cand[i]
    if not c & bit:
        return True
    undo.append((i << 9) | c)
    c &= ~bit
    cand[i] = c
    if c == 0:
        return False
    d = BIT2IDX[bit]
    for base in CNT_BASE[i]:
        p = base + d
        n = cnt[p] - 1
        cnt[p] = n
        if n == 0:
            return False
        if n == 1:
            for j in UNITS[p // 9]:
                if cand[j] & bit:
                    if cand[j] != bit and not _assign_a(cand, cnt, undo, j, bit):
                        return False
                    break
    if c & (c - 1) == 0:
        for p in PEERS[i]:
            if not _elim_a(cand, cnt, undo, p, c):
                return False
    return True


def _assign_a(cand, cnt, undo, i, bit):
    others = cand[i] & ~bit
    while others:
        b = others & -others
        others ^= b
        if not _elim_a(cand, cnt, undo, i, b):
            return False
    return True


# ---- phase B: MRV search with scan-based hidden singles ----

def _elim_b(cand, undo, i, bit):
    c = cand[i]
    if not c & bit:
        return True
    undo.append((i << 9) | c)
    c &= ~bit
    cand[i] = c
    if c == 0:
        return False
    if c & (c - 1) == 0:
        for p in PEERS[i]:
            if not _elim_b(cand, undo, p, c):
                return False
    for u in CELL_UNITS[i]:
        spot = -1
        cnt = 0
        for j in u:
            if cand[j] & bit:
                cnt += 1
                spot = j
                if cnt > 1:
                    break
        if cnt == 0:
            return False
        if cnt == 1 and cand[spot] != bit:
            if not _assign_b(cand, undo, spot, bit):
                return False
    return True


def _assign_b(cand, undo, i, bit):
    others = cand[i] & ~bit
    while others:
        b = others & -others
        others ^= b
        if not _elim_b(cand, undo, i, b):
            return False
    return True


def _dfs(cand, undo):
    best = -1
    best_n = 10
    best_deg = -1
    for i in range(81):
        c = cand[i]
        if c & (c - 1):
            n = POP[c]
            if n < best_n:
                deg = 0
                for p in PEERS[i]:
                    if POP[cand[p]] == 2:
                        deg += 1
                best_n = n
                best = i
                best_deg = deg
            elif n == best_n:
                deg = 0
                for p in PEERS[i]:
                    if POP[cand[p]] == 2:
                        deg += 1
                if deg > best_deg:
                    best = i
                    best_deg = deg
    if best < 0:
        return True
    # least-constraining value first: order candidate digits by how many
    # peers still hold them (fewest first) — measured faster on the kit's
    # practice batches than fixed digit order.
    bits = []
    c = cand[best]
    while c:
        b = c & -c
        c ^= b
        inc = 0
        for p in PEERS[best]:
            if cand[p] & b:
                inc += 1
        bits.append((inc, b))
    bits.sort()
    for _, bit in bits:
        mark = len(undo)
        if _assign_b(cand, undo, best, bit) and _dfs(cand, undo):
            return True
        while len(undo) > mark:
            pk = undo.pop()
            cand[pk >> 9] = pk & 511
    return False


def solve(vals):
    cand = [FULL] * 81
    cnt = [9] * 243
    undo = []
    for i, v in enumerate(vals):
        if v and not _assign_a(cand, cnt, undo, i, 1 << (v - 1)):
            return None
    for c in cand:
        if c & (c - 1):
            break
    else:
        return [BIT2DIG[c] for c in cand]
    undo.clear()
    if not _dfs(cand, undo):
        return None
    return [BIT2DIG[c] for c in cand]


# ---- batch I/O ----

_IN_TABLE = bytes.maketrans(b'0123456789', bytes(range(10)))
_OUT_TABLE = bytes.maketrans(bytes(range(10)), b'0123456789')


def main():
    names = [n for n in os.listdir('/input') if n.endswith('.in')]
    name = names[0]
    with open('/input/' + name, 'rb') as f:
        data = f.read()
    toks = data.split()
    n = int(toks[0])
    out = bytearray()
    for t in toks[1:1 + n]:
        vals = list(t.translate(_IN_TABLE))
        sol = solve(vals)
        if sol is None:
            out += t
        else:
            out += bytes(sol).translate(_OUT_TABLE)
        out += b'\n'
    os.makedirs('/output', exist_ok=True)
    with open('/output/' + name[:-3] + '.out', 'wb') as f:
        f.write(bytes(out))


if __name__ == '__main__':
    main()
