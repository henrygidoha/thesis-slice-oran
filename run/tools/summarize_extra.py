#!/usr/bin/env python3
import re, os, sys, csv, math, statistics as st
O = sys.argv[1]
IV = re.compile(r'^\[\s*\d+\]\s+(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+\S+\s+([\d.]+)\s+([KMG]?)bits/sec')
MUL = {'': 1e-6, 'K': 1e-3, 'M': 1.0, 'G': 1e3}
def pct(s, q):
    s = sorted(s); return s[min(len(s)-1, int(round(q*(len(s)-1))))]
def tput(path, a=5, b=30):
    """Mbit/s medio tu cac dong 1 giay (giay a..b), khong phu thuoc dong 'receiver' cuoi."""
    if not os.path.exists(path): return None
    v = []
    for line in open(path, errors='ignore'):
        m = IV.match(line)
        if m:
            s, e = float(m.group(1)), float(m.group(2))
            if e - s < 1.5 and s >= a and e <= b:
                v.append(float(m.group(3))*MUL[m.group(4)])
    return sum(v)/len(v) if v else None
def ping(path):
    if not os.path.exists(path): return [], None
    txt = open(path, errors='ignore').read()
    t = [float(x) for x in re.findall(r'time=([\d.]+) ms', txt)]
    m = re.search(r'(\d+) packets transmitted, (\d+) received', txt)
    loss = 100.0*(1-int(m.group(2))/int(m.group(1))) if m else None
    return t, loss
def secs(hms):
    h, m, s_ = map(int, hms.split(':')); return h*3600 + m*60 + s_
PRB = []
LOG = os.path.join(O, 'slice_enforce.log')
if os.path.exists(LOG):
    RX = re.compile(r'^\S+ (\d\d:\d\d:\d\d) .*used=\[(\d+),(\d+),(\d+)\] cap=\[(\d+),')
    for l in open(LOG, errors='ignore'):
        m = RX.match(l)
        if m: PRB.append((secs(m.group(1)), int(m.group(2)), int(m.group(5))))
def prb_stats(t0, t1, a=5, b=33):
    lo = secs(t0) + a; hi = min(secs(t0) + b, secs(t1))
    v = [u for (t, u, c) in PRB if lo <= t <= hi]
    return (st.median(v), max(v), sum(1 for x in v if x > 30000), len(v)) if v else None
rows = []
for line in open(os.path.join(O, 'phases.txt')):
    id_, cond, t0, t1 = line.split()
    base = f'{O}/{id_}_{cond}'
    t, loss = ping(base + '_ping.txt')
    u1, u2 = tput(base + '_sb_ue1.txt'), tput(base + '_sb_ue2.txt')
    r = dict(id=id_, cond=cond, n_ping=len(t), loss=loss, ue1=u1, ue2=u2,
             emb_sum=(u1 or 0)+(u2 or 0) if (u1 is not None or u2 is not None) else None)
    if t: r.update(mean=st.mean(t), median=st.median(t), p95=pct(t, .95), p99=pct(t, .99))
    ps = prb_stats(t0, t1)
    if ps: r.update(prb_med=ps[0], prb_max=ps[1], prb_hi=ps[2], prb_n=ps[3])
    rows.append(r)
cols = ['id','cond','n_ping','loss','mean','median','p95','p99','ue1','ue2','emb_sum','prb_med','prb_max','prb_hi','prb_n']
with open(os.path.join(O, 'summary.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
fmt = lambda x: '   -  ' if x is None else f'{x:6.2f}'
print('id   cond  n   loss%  mean  med   p95   p99   ue1   ue2   sum(Mbit/s, s5-30)')
for r in rows:
    print(f"{r['id']:4} {r['cond']:4} {r['n_ping']:3} {fmt(r['loss'])} {fmt(r.get('mean'))} {fmt(r.get('median'))} {fmt(r.get('p95'))} {fmt(r.get('p99'))} {fmt(r['ue1'])} {fmt(r['ue2'])} {fmt(r['emb_sum'])}")
if PRB:
    print('\nPRB/s cua slice 1 trong cua so on dinh (t0+5..t0+33 s), moi dong log = 1 s:')
    print('id   cond  median     max   >30000  n')
    for r in rows:
        if 'prb_med' in r: print(f"{r['id']:4} {r['cond']:4} {r['prb_med']:8.0f} {r['prb_max']:7d} {r['prb_hi']:6d} {r['prb_n']:4d}")
data = [r for r in rows if r['id'] != 'W0']
conds = sorted({r['cond'] for r in data})
print('\nTheo dieu kien (bo W0), don vi = 1 luot:')
for c in conds:
    rs = [r for r in data if r['cond'] == c]
    for k in ('median', 'p95', 'emb_sum', 'ue1'):
        v = [r[k] for r in rs if r.get(k) is not None]
        if v: print(f'  {c:4} {k:8} n={len(v)} mean={st.mean(v):.2f} sd={st.pstdev(v) if len(v)<2 else st.stdev(v):.2f} min={min(v):.2f} max={max(v):.2f}')
try:
    from scipy.stats import mannwhitneyu
    print('\nMann-Whitney (hai phia, tren gia tri moi luot):')
    for a, b in (('A','B'), ('B','C'), ('A','C')):
        for k in ('median', 'p95'):
            x = [r[k] for r in data if r['cond']==a and r.get(k) is not None]
            y = [r[k] for r in data if r['cond']==b and r.get(k) is not None]
            if len(x) > 1 and len(y) > 1: print(f'  {a} vs {b} {k}: p={mannwhitneyu(x, y).pvalue:.3f}')
except Exception as e:
    print('\n(scipy khong co -> bo qua Mann-Whitney)')
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    pc = [c for c in conds if any(r.get('median') is not None for r in data if r['cond']==c)]
    if pc:
        fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
        for j, k in enumerate(('median', 'p95')):
            ax[j].boxplot([[r[k] for r in data if r['cond']==c] for c in pc], showmeans=True); ax[j].set_xticks(range(1, len(pc)+1)); ax[j].set_xticklabels(pc)
            for i, c in enumerate(pc):
                ys = [r[k] for r in data if r['cond']==c]
                ax[j].scatter([i+1+0.06*((n%3)-1) for n in range(len(ys))], ys, s=12, alpha=.6)
            ax[j].set_ylabel(f'URLLC UE RTT per run, {k} (ms)'); ax[j].grid(alpha=.3)
        plt.tight_layout(); plt.savefig(os.path.join(O, 'rtt_by_condition.png'), dpi=200)
except Exception as e:
    print('khong ve duoc hinh:', e)
