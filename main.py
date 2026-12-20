import os
from operator import itemgetter

# Pair table for counts 0..15: PT[(letter - 97) * 16 + count] == b"<letter><count>".
PT = [bytes([c]) + str(n).encode() for c in range(97, 123) for n in range(16)]
DIG = b"0123456789" + b"0" * 246          # length byte -> digit char (placeholder 0 above 9)
BIG = b"\x00" * 10 + b"\x01" * 246        # length byte -> 1 if count needs more than one digit
SEP = b"\x00" + b"\n" * 255               # boundary mask byte -> separator, else deleted


def plain(s):
    out = []
    ap = out.append
    prev = -1
    cnt = 0
    for c in s:
        if c == prev:
            cnt += 1
        else:
            if cnt:
                ap(PT[(prev - 97) * 16 + cnt] if cnt < 16
                   else bytes([prev]) + str(cnt).encode())
            prev = c
            cnt = 1
    if cnt:
        ap(PT[(prev - 97) * 16 + cnt] if cnt < 16
           else bytes([prev]) + str(cnt).encode())
    return b"".join(out)


def split_path(s):
    """Boundary mask via big-int XOR, runs via C split, assembly via slice assigns."""
    n = len(s)
    x = int.from_bytes(s, "big")
    y = (x ^ (x >> 8)).to_bytes(n, "big")   # y[i] != 0 exactly at run starts (i > 0)
    buf = bytearray(2 * n)
    buf[0::2] = s
    buf[1:2 * n - 1:2] = y[1:].translate(SEP)
    buf[2 * n - 1] = 10
    runs = buf.translate(None, delete=b"\x00").split(b"\n")
    if runs[-1] == b"":
        runs.pop()
    letters = bytes(map(itemgetter(0), runs))
    r = len(runs)
    lengths = list(map(len, runs))
    try:
        lb = bytes(lengths)
    except ValueError:                      # some run longer than 255
        lb = bytes([10 if v > 9 else v for v in lengths])
    out = bytearray(2 * r)
    out[0::2] = letters
    out[1::2] = lb.translate(DIG)
    mask = lb.translate(BIG)
    if b"\x01" not in mask:
        return bytes(out)
    pieces = []
    prev = 0
    start = 0
    while True:
        i = mask.find(b"\x01", start)
        if i < 0:
            break
        pieces.append(bytes(out[prev:2 * i + 1]))
        pieces.append(str(lengths[i]).encode())
        prev = 2 * i + 2
        start = i + 1
    pieces.append(bytes(out[prev:]))
    return b"".join(pieces)


def chunk_tuple(ch, size):
    runs = []
    prev = -1
    cnt = 0
    for c in ch:
        if c == prev:
            cnt += 1
        else:
            if cnt:
                runs.append((prev, cnt))
            prev = c
            cnt = 1
    if cnt:
        runs.append((prev, cnt))
    if len(runs) == 1:
        c = runs[0][0]
        return (c, size, b"", c, size)
    mid = b"".join(PT[(c - 97) * 16 + n] if n < 16
                   else bytes([c]) + str(n).encode() for c, n in runs[1:-1])
    return (runs[0][0], runs[0][1], mid, runs[-1][0], runs[-1][1])


def chunk_path(s, size, max_miss):
    """Cache encodings of fixed-size chunks; None if too many distinct chunks."""
    cache = {}
    get = cache.get
    out = []
    ap = out.append
    pend_c = -1
    pend_n = 0
    n = len(s)
    full = n // size * size
    miss = 0
    if size == 8:
        keys = memoryview(s[:full]).cast("Q")
        for key in keys:
            v = get(key)
            if v is None:
                miss += 1
                if miss > max_miss:
                    return None
                v = chunk_tuple(key.to_bytes(8, "little"), 8)
                cache[key] = v
            fc, fn, mid, lc, ln = v
            if fn == 8:
                if fc == pend_c:
                    pend_n += 8
                else:
                    if pend_n:
                        ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
                           else bytes([pend_c]) + str(pend_n).encode())
                    pend_c, pend_n = fc, 8
                continue
            if fc == pend_c:
                pend_n += fn
            else:
                if pend_n:
                    ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
                       else bytes([pend_c]) + str(pend_n).encode())
                pend_c, pend_n = fc, fn
            ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
               else bytes([pend_c]) + str(pend_n).encode())
            if mid:
                ap(mid)
            pend_c, pend_n = lc, ln
    else:
        for i in range(0, full, size):
            ch = s[i:i + size]
            v = get(ch)
            if v is None:
                miss += 1
                if miss > max_miss:
                    return None
                v = chunk_tuple(ch, size)
                cache[ch] = v
            fc, fn, mid, lc, ln = v
            if fn == size:
                if fc == pend_c:
                    pend_n += size
                else:
                    if pend_n:
                        ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
                           else bytes([pend_c]) + str(pend_n).encode())
                    pend_c, pend_n = fc, size
                continue
            if fc == pend_c:
                pend_n += fn
            else:
                if pend_n:
                    ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
                       else bytes([pend_c]) + str(pend_n).encode())
                pend_c, pend_n = fc, fn
            ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
               else bytes([pend_c]) + str(pend_n).encode())
            if mid:
                ap(mid)
            pend_c, pend_n = lc, ln
    for c in s[full:]:
        if c == pend_c:
            pend_n += 1
        else:
            if pend_n:
                ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
                   else bytes([pend_c]) + str(pend_n).encode())
            pend_c, pend_n = c, 1
    if pend_n:
        ap(PT[(pend_c - 97) * 16 + pend_n] if pend_n < 16
           else bytes([pend_c]) + str(pend_n).encode())
    return b"".join(out)


def encode(s):
    n = len(s)
    if n <= 8192:
        return plain(s)
    sample = s[:16384]
    distinct64 = len({sample[i:i + 64] for i in range(0, len(sample) - 63, 64)})
    if distinct64 <= 4:
        result = chunk_path(s, 512, 80)
        return result if result is not None else split_path(s)
    if distinct64 * 4 <= len(sample) // 64:
        result = chunk_path(s, 256, 80)
        return result if result is not None else split_path(s)
    if len(set(sample)) <= 3:
        result = chunk_path(s, 8, 8192)
        return result if result is not None else split_path(s)
    return split_path(s)


def main():
    inp = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(inp)[0]
    with open(os.path.join(inp, name), "rb") as f:
        s = f.read()
    if s.endswith(b"\n"):
        s = s[:-1]
        if s.endswith(b"\r"):
            s = s[:-1]
    result = encode(s) + b"\n"
    target = os.path.join(out, name[:-3] + ".out" if name.endswith(".in") else name + ".out")
    try:
        with open(target, "wb") as f:
            f.write(result)
    except FileNotFoundError:
        os.makedirs(out, exist_ok=True)
        with open(target, "wb") as f:
            f.write(result)


main()
