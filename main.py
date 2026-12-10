"""Shortest Path Blitz: 2-tier POSIX zero-os exact SSSP solver (pure Python 3.13 stdlib)."""
import gc
import sys

if sys.platform == "win32":
    import nt as P
    _B, _S, _ENV = P.O_BINARY, "\\", P.environ
    _IK, _OK, _ID, _OD = "MAKEFUN_INPUT_DIR", "MAKEFUN_OUTPUT_DIR", "/input", "/output"
else:
    import posix as P
    _B, _S, _ENV = 0, "/", P.environ
    _IK, _OK, _ID, _OD = b"MAKEFUN_INPUT_DIR", b"MAKEFUN_OUTPUT_DIR", b"/input", b"/output"

gc.disable()

_T2 = '''
from _heapq import heappop, heappush, heappushpop

def _t2(d, n, m, q, nl):
  sh = max(1, n.bit_length())
  mk = (1 << sh) - 1
  sz = len(d)
  if sz and d[sz - 1] == 10:
    sz -= 1
  if q > 20000 and n >= 500:
    exec(_TQ, globals())
    res = _try_qdedup(d, n, m, q, nl, sz, sh)
    if res is not None:
      return res
  av = adj = None
  mw = 0
  dok = False
  qv = []
  try:
    p = nl + 1
    re = m
    fst = True
    while p < sz:
      e = d.find(b"\\n", p + 32768)
      if e < 0 or e > sz:
        e = sz
      tk = d[p:e].split()
      if re > 0:
        ln = d.count(b"\\n", p, e) + 1
        if ln <= re:
          if len(tk) != ln * 3:
            raise ValueError
          etk = tk
          re -= ln
        else:
          c = re * 3
          if len(tk) < c:
            raise ValueError
          etk = tk[:c]
          qv = list(map(int, tk[c:]))
          re = 0
        if fst:
          fst = False
          if max(map(int, etk[2:30:3])) <= 64:
            dok = True
            av = [[] for _ in range(n)]
          else:
            adj = [[] for _ in range(n)]
        it = map(int, etk)
        if dok:
          for u, v, w in zip(it, it, it):
            if w > mw:
              mw = w
            av[u].append((v, w))
          if mw > 64:
            dok = False
            adj = [[(w << sh) + v - u for v, w in a] for u, a in enumerate(av)]
            av = None
        else:
          for u, v, w in zip(it, it, it):
            adj[u].append((w << sh) + v - u)
      else:
        if qv:
          qv.extend(map(int, tk))
        else:
          qv = list(map(int, tk))
      p = e + 1
    if re or len(qv) != 2 * q:
      raise ValueError
  except Exception:
    exec(_TF, globals())
    n, m, q, sh, mk, adj, qv = _parse_fb(d)
    av = None
    dok = False
  qs = qv[0::2]
  qt = qv[1::2]
  ss = set(qs)
  ns = len(ss)
  if n >= 1000 and ns <= 16 and q <= 60:
    if adj is None:
      adj = [[(w << sh) + v - u for v, w in a] for u, a in enumerate(av)]
    exec(_TB, globals())
    return _bidir(n, adj, None, qs, qt, None, None, sh)
  if dok and ns <= 24 and q >= ns * 64:
    exec(_TD, globals())
    return _dial(n, av, ss, qs, qt, mw)
  if adj is None:
    adj = [[(w << sh) + v - u for v, w in a] for u, a in enumerate(av)]
  if ns > 24 or q < ns * 64:
    exec(_TM, globals())
    return _many(n, adj, qs, qt, sh, ns)
  I = (1 << (58 + sh)) | n
  pop = heappop
  push = heappush
  pp = heappushpop
  ds = [None] * n
  for s in ss:
    D = [I] * n
    D.append(None)
    D[s] = s
    if adj[s]:
      hp = [I]
      k = s
      while True:
        u = k & mk
        du = D[u]
        if k != du:
          if du is None:
            break
          k = pop(hp)
          continue
        nx = None
        for e in adj[u]:
          nk = k + e
          v = nk & mk
          if nk < D[v]:
            D[v] = nk
            if nx is None:
              nx = nk
            elif nk < nx:
              push(hp, nx)
              nx = nk
            else:
              push(hp, nk)
        k = pop(hp) if nx is None else pp(hp, nx)
    ds[s] = D
  _str = str
  return ("\\n".join(["-1" if (b := ds[s][t]) is I else _str(b >> sh) for s, t in zip(qs, qt)]) + "\\n").encode()
'''

_TQ = '''
def _try_qdedup(d, n, m, q, nl, sz, sh):
  try:
    ps = d[:sz].rsplit(b"\\n", q)
    if len(ps) != q + 1:
      return None
    ql = ps[1:]
    dl = list(set(ql))
    if len(dl) > 64:
      return None
    eb = ps[0]
    p = nl + 1
    ez = len(eb)
    re = m
    adj = [[] for _ in range(n)]
    ra = [[] for _ in range(n)]
    while p < ez:
      e = eb.find(b"\\n", p + 32768)
      if e < 0:
        e = ez
      tk = eb[p:e].split()
      ln = eb.count(b"\\n", p, e) + 1
      if len(tk) != ln * 3:
        return None
      it = map(int, tk)
      for u, v, w in zip(it, it, it):
        ws = w << sh
        adj[u].append(ws + v - u)
        ra[v].append(ws + u - v)
      re -= ln
      p = e + 1
    if re:
      return None
    qv = list(map(int, b" ".join(dl).split()))
    if len(qv) != 2 * len(dl):
      return None
    exec(_TB, globals())
    return _bidir(n, adj, ra, qv[0::2], qv[1::2], ql, dl, sh)
  except Exception:
    return None
'''

_TF = '''
def _parse_fb(d):
  t = d.split()
  n, m, q = int(t[0]), int(t[1]), int(t[2])
  o = 3 + 3 * m
  sh = max(1, n.bit_length())
  mk = (1 << sh) - 1
  adj = [[] for _ in range(n)]
  it = map(int, t[3:o])
  for u, v, w in zip(it, it, it):
    adj[u].append((w << sh) + v - u)
  return n, m, q, sh, mk, adj, list(map(int, t[o:o + 2 * q]))
'''

_TD = '''
def _dial(n, av, ss, qs, qt, mw):
  B = mw + 1
  I = 1 << 29
  ds = [None] * n
  for s in ss:
    D = [I] * n
    D[s] = 0
    if av[s]:
      bk = [[] for _ in range(B)]
      bk[0].append(s)
      iq = 1
      d0 = 0
      ix = 0
      while iq:
        b = bk[ix]
        while not b:
          d0 += 1
          ix += 1
          if ix == B:
            ix = 0
          b = bk[ix]
        while b:
          u = b.pop()
          iq -= 1
          if D[u] != d0:
            continue
          for v, w in av[u]:
            nd = d0 + w
            if nd < D[v]:
              D[v] = nd
              if w:
                bi = ix + w
                if bi >= B:
                  bi -= B
                bk[bi].append(v)
              else:
                b.append(v)
              iq += 1
    ds[s] = D
  _str = str
  return ("\\n".join(["-1" if (b := ds[s][t]) is I else _str(b) for s, t in zip(qs, qt)]) + "\\n").encode()
'''

_TB = '''
def _bidir(n, adj, ra, qs, qt, ql, dl, sh):
  mk = (1 << sh) - 1
  nm = ~mk
  I = 1 << (58 + sh)
  if ra is None:
    ra = [[] for _ in range(n)]
    for u, au in enumerate(adj):
      for e in au:
        t = e + u
        v = t & mk
        ra[v].append((t & nm) + u - v)
  ans = {}
  df = [I] * n
  db = [I] * n
  pop = heappop
  push = heappush
  bl = dl is not None
  ps = list(zip(qs, qt)) if bl else list(set(zip(qs, qt)))
  for idx, (s, t) in enumerate(ps):
    key = dl[idx] if bl else (s, t)
    if s == t:
      ans[key] = b"0" if bl else "0"
      continue
    if not adj[s] or not ra[t]:
      ans[key] = b"-1" if bl else "-1"
      continue
    df[s] = s
    db[t] = t
    tf = [s]
    tb = [t]
    hf = [s]
    hb = [t]
    mu = I
    while hf and hb:
      if (hf[0] & nm) + (hb[0] & nm) >= mu:
        break
      if len(hf) <= len(hb):
        k = pop(hf)
        u = k & mk
        if k != df[u]:
          continue
        for e in adj[u]:
          nk = k + e
          v = nk & mk
          if nk < df[v]:
            df[v] = nk
            push(hf, nk)
            tf.append(v)
            bv = db[v]
            if bv < I:
              c = (nk & nm) + (bv & nm)
              if c < mu:
                mu = c
      else:
        k = pop(hb)
        u = k & mk
        if k != db[u]:
          continue
        for e in ra[u]:
          nk = k + e
          v = nk & mk
          if nk < db[v]:
            db[v] = nk
            push(hb, nk)
            tb.append(v)
            fv = df[v]
            if fv < I:
              c = (fv & nm) + (nk & nm)
              if c < mu:
                mu = c
    val = "-1" if mu is I else str(mu >> sh)
    ans[key] = val.encode() if bl else val
    for v in tf:
      df[v] = I
    for v in tb:
      db[v] = I
  if ql is not None:
    return b"\\n".join(map(ans.__getitem__, ql)) + b"\\n"
  return ("\\n".join([ans[p] for p in zip(qs, qt)]) + "\\n").encode()
'''

_TM = '''
def _many(n, adj, qs, qt, sh, ns):
  mk = (1 << sh) - 1
  I = (1 << (58 + sh)) | n
  pop = heappop
  push = heappush
  _str = str
  gr = {}
  ans = {}
  for s, t in zip(qs, qt):
    if s == t:
      ans[(s, t)] = "0"
    else:
      g = gr.get(s)
      if g is None:
        gr[s] = {t}
      else:
        g.add(t)
  fresh = ns <= 24
  D = [I] * n
  D.append(None)
  mr = [-1] * n
  for s, ts in gr.items():
    if not adj[s]:
      for t in ts:
        ans[(s, t)] = "-1"
      continue
    for t in ts:
      mr[t] = s
    lf = len(ts)
    if fresh:
      D = [I] * n
      D.append(None)
      D[s] = s
      hp = [s, I]
      while True:
        k = pop(hp)
        u = k & mk
        du = D[u]
        if k != du:
          if du is None:
            break
          continue
        if mr[u] == s:
          lf -= 1
          if not lf:
            break
        for e in adj[u]:
          nk = k + e
          v = nk & mk
          if nk < D[v]:
            D[v] = nk
            push(hp, nk)
    else:
      D[s] = s
      tc = [s]
      hp = [s, I]
      while True:
        k = pop(hp)
        u = k & mk
        du = D[u]
        if k != du:
          if du is None:
            break
          continue
        if mr[u] == s:
          lf -= 1
          if not lf:
            break
        for e in adj[u]:
          nk = k + e
          v = nk & mk
          if nk < D[v]:
            D[v] = nk
            push(hp, nk)
            tc.append(v)
    for t in ts:
      b = D[t]
      ans[(s, t)] = "-1" if b is I else _str(b >> sh)
    if not fresh:
      for v in tc:
        D[v] = I
  return ("\\n".join([ans[p] for p in zip(qs, qt)]) + "\\n").encode()
'''


def solve(d):
    nl = d.find(b"\n")
    h = d[:nl].split() if nl >= 0 else d.split()
    n, m, q = int(h[0]), int(h[1]), int(h[2])
    if not m:
        t = d[nl + 1:].split()[:2 * q] if nl >= 0 else d.split()[3:3 + 2 * q]
        it = iter(t)
        return ("\n".join("0" if a == b else "-1" for a, b in zip(it, it)) + "\n").encode()
    if len(d) < 4096 and n <= 256:
        t = d.split()
        o = 3 + 3 * m
        adj = [[] for _ in range(n)]
        it = map(int, t[3:o])
        for u, v, w in zip(it, it, it):
            adj[u].append((v, w))
        qv = list(map(int, t[o:o + 2 * q]))
        qs, qt = qv[0::2], qv[1::2]
        I = 1 << 64
        ds = {}
        for s in set(qs):
            D = [I] * n
            D[s] = 0
            q0 = [(0, s)]
            while q0:
                mn = min(q0)
                q0.remove(mn)
                bd, u = mn
                if bd != D[u]:
                    continue
                for v, w in adj[u]:
                    nd = bd + w
                    if nd < D[v]:
                        D[v] = nd
                        q0.append((nd, v))
            ds[s] = D
        return ("\n".join("-1" if (x := ds[s][t]) is I else str(x) for s, t in zip(qs, qt)) + "\n").encode()
    exec(_T2, globals())
    return _t2(d, n, m, q, nl)


def main():
    a = sys.argv
    id_ = a[1] if len(a) > 1 else (_ENV.get(_IK, _ID) if _B else _ENV.get(_IK, _ID).decode())
    od = a[2] if len(a) > 2 else (_ENV.get(_OK, _OD) if _B else _ENV.get(_OK, _OD).decode())
    ns = sorted(P.listdir(id_))
    nm = next((f for f in ns if f.endswith(".in")), ns[0])
    f = P.open(id_ + _S + nm, P.O_RDONLY | _B)
    sz = P.fstat(f).st_size
    d = P.read(f, sz)
    if len(d) < sz:
        cs = [d]
        rem = sz - len(d)
        while rem > 0 and (b := P.read(f, rem)):
            cs.append(b)
            rem -= len(b)
        d = b"".join(cs)
    P.close(f)
    out = solve(d)
    stem = nm[:-3] if nm.endswith(".in") else nm.rsplit(".", 1)[0]
    op = od + _S + stem + ".out"
    fl = P.O_WRONLY | P.O_CREAT | P.O_TRUNC | _B
    try:
        f = P.open(op, fl, 0o666)
    except FileNotFoundError:
        P.mkdir(od)
        f = P.open(op, fl, 0o666)
    i = P.write(f, out)
    ln = len(out)
    if i < ln:
        mv = memoryview(out)
        wr = P.write
        while i < ln:
            i += wr(f, mv[i:])
    P.close(f)


if __name__ == "__main__":
    main()
    P._exit(0)
