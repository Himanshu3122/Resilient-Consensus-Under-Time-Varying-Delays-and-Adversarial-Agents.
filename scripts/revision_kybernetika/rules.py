"""Resilient consensus rules compared on identical graphs, delays, and attacks.

Rules (all use the trimming parameter F):
  wmsr         timestamp-free W-MSR, the rule analyzed in the paper
  lazy         the same rule with self-weight (tau+1)/(tau+2), rest split equally
  stamped      W-MSR that never replaces a value by an older one (sender timestamps).
               Adversaries forge their stamps, so filtering binds normal senders only.
  async        W-MSR with partially asynchronous updates: agent i updates every p_i steps,
               p_i in {1,2,3}, random phase, and holds its state otherwise
  multihop     two-hop W-MSR with minimum-message-cover trimming (Yuan and Ishii); every path
               has total delay at most tau, adversarial relays replace what they forward
  quantized    W-MSR followed by randomized rounding to a grid of 1e-3
  linear       no trimming (F = 0)
For one-hop rules the random delays are drawn in the same order as in rdc.simulate, so 'wmsr'
reproduces rdc.simulate exactly.
"""
import math
import random

from rdc.dynamics import trim, trim_update
from rdc.metrics import fit_rate

Q = 1e-3


def cover_trim(messages, F):
    """Drop the longest prefix of messages (most extreme first) coverable by F nodes."""
    covers = {0}
    for idx, (_, mask) in enumerate(messages):
        new = set()
        for c in covers:
            if c & mask:
                new.add(c)
            elif c.bit_count() < F:
                m = mask
                while m:
                    b = m & -m
                    new.add(c | b)
                    m ^= b
        if not new:
            return messages[idx:]
        covers = new
    return []


def run(rule, nbrs, adv, x0, F, tau, sched, attack, seed=0, steps=40000, tol=1e-6,
        adv_hi=20.0, adv_lo=-10.0, record=False, hub_control=None, side=None):
    n = len(nbrs)
    advs = set(adv)
    normal = [i for i in range(n) if i not in advs]
    rng = random.Random(seed)
    aux = random.Random(777 + seed)
    W = tau + 1
    x = list(x0)
    if rule == "quantized":
        x = [round(v / Q) * Q for v in x]
    hist = [list(x) for _ in range(W)]
    M0, m0 = max(x[i] for i in normal), min(x[i] for i in normal)
    trimF = 0 if rule == "linear" else F
    period = {i: aux.randint(1, 3) for i in normal}
    phase = {i: aux.randrange(period[i]) for i in normal}
    stamp = {}
    paths = {i: [(j, m) for m in nbrs[i] for j in nbrs[m] if j != i] for i in normal} if rule == "multihop" else None
    beta = (tau + 1) / (tau + 2)
    Mk, mk = M0, m0
    D = [Mk - mk]
    viol, exc, tconv = 0, 0.0, None
    for k in range(steps):
        cur = hist[-1]
        xs = sorted(cur[i] for i in normal)
        med, cmax, cmin = xs[len(xs) // 2], xs[-1], xs[0]
        b = {"constant": adv_hi, "oscillating": adv_hi if k % 2 == 0 else adv_lo,
             "polarize": cmax if k % 2 == 0 else cmin}.get(attack)
        if b is not None:
            for a in adv:
                cur[a] = b
        wmax = [max(h[j] for h in hist) for j in range(n)]
        wmin = [min(h[j] for h in hist) for j in range(n)]
        up = {i: cur[i] >= med for i in normal}

        def deliver(i, j):
            if j in advs and attack == "replay":
                return M0 if up[i] else m0
            if rule == "stamped" and j not in advs:
                last = stamp.get((i, j), -tau)
                lo = max(last, k - tau)
                if sched == "random":
                    s = max(lo, k - rng.randint(0, tau))
                elif sched == "fixed":
                    s = k - tau
                else:
                    cand = range(lo, k + 1)
                    pick = max if up[i] else min
                    s = pick(cand, key=lambda t: hist[t - k + tau][j])
                stamp[i, j] = s
                return hist[s - k + tau][j]
            if sched == "random":
                return hist[W - 1 - rng.randint(0, tau)][j]
            if sched == "fixed":
                return hist[0][j]
            return wmax[j] if up[i] else wmin[j]

        new = list(cur)
        for i in normal:
            vals = [deliver(i, j) for j in nbrs[i]]
            xi = cur[i]
            if rule == "async" and (k + phase[i]) % period[i]:
                continue
            if rule == "multihop":
                direct = dict(zip(nbrs[i], vals))
                msg = [(v, 1 << j) for j, v in direct.items()]
                for j, m in paths[i]:
                    if m in advs:
                        v = direct[m]  # forged relay: the adversary substitutes its own value
                    elif j in advs and attack == "replay":
                        v = M0 if up[m] else m0
                    elif sched == "random":
                        v = hist[W - 1 - aux.randint(0, tau)][j]
                    elif sched == "fixed":
                        v = hist[0][j]
                    else:
                        v = wmax[j] if up[i] else wmin[j]
                    msg.append((v, 1 << j | 1 << m))
                hi = cover_trim(sorted((t for t in msg if t[0] > xi), key=lambda t: -t[0]), F)
                lo = cover_trim(sorted((t for t in msg if t[0] < xi), key=lambda t: t[0]), F)
                kept = [t[0] for t in hi + lo] + [t[0] for t in msg if t[0] == xi]
                new[i] = (xi + sum(kept)) / (1 + len(kept))
            elif rule == "lazy":
                kept = trim(xi, vals, F)
                new[i] = beta * xi + (1 - beta) * sum(kept) / len(kept) if kept else xi
            else:
                new[i] = trim_update(xi, vals, trimF)
                if rule == "quantized":
                    u = new[i] / Q
                    r = round(u)
                    if abs(u - r) < 1e-7:
                        new[i] = r * Q
                    else:
                        f = math.floor(u)
                        new[i] = (f + (aux.random() < u - f)) * Q
            exc = max(exc, new[i] - M0, m0 - new[i])
        hist.pop(0)
        hist.append(new)
        M1 = max(h[i] for h in hist for i in normal)
        m1 = min(h[i] for h in hist for i in normal)
        viol += M1 > Mk + 1e-12 or m1 < mk - 1e-12
        Mk, mk = M1, m1
        D.append(Mk - mk)
        if tconv is None and D[-1] < 1e-3 - 1e-9:
            tconv = k + 1
        if D[-1] < tol:
            break
    out = dict(t_conv=tconv, viol=viol, excursion=exc, D_final=D[-1], steps=len(D) - 1,
               rate=None if rule == "quantized" else fit_rate(D, low=tol), hull=[mk, Mk])
    if record:
        out["D"] = D
    return out
