import csv, os, statistics as st
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = os.path.expanduser('~/thesis_final_one/results/')
OUT = os.path.expanduser('~/thesis_final_one/figures/en/')
SESS = [("Night,\n15 Nov",     R+"extra_s4_1115_024543", {'sm_skip': {'C'}, 'prb': {'B': 163600, 'C': 24000}}),
        ("Afternoon,\n15 Nov", R+"extra_s4_1115_142107", {'sm_skip': set(),  'prb': {'B': 163600, 'C': 24000}}),
        ("Afternoon,\n16 Nov", R+"extra_s4_1116_153405", {'sm_skip': set(),  'prb': None})]
COL = {'A': '#9aa5b1', 'B': '#d1603d', 'C': '#2f6f9f'}
def load(d):
    rows = []
    for r in csv.DictReader(open(d + '/summary.csv')):
        if r['id'] == 'W0': continue
        f = lambda k: float(r[k]) if r.get(k) not in (None, '', '-') else None
        rows.append(dict(c=r['cond'], med=f('median'), p95=f('p95'), sm=f('emb_sum'), prb=f('prb_med')))
    return rows
fig, ax = plt.subplots(1, 3, figsize=(12, 3.8)); w = 0.25
for si, (lab, d, o) in enumerate(SESS):
    rows = load(d)
    for k, c in enumerate('ABC'):
        x = si + (k - 1) * w
        for a, key in ((ax[0], 'med'), (ax[1], 'sm'), (ax[2], 'prb')):
            if key != 'med' and c == 'A': continue
            if key == 'sm' and c in o['sm_skip']: continue
            if key == 'prb' and o['prb']:
                a.bar(x, o['prb'][c], w * 0.9, color=COL[c]); continue
            v = [r[key] for r in rows if r['c'] == c and r[key] is not None]
            if not v: continue
            m = st.mean(v) if key != 'prb' else st.median(v)
            sd = st.stdev(v) if len(v) > 1 and key != 'prb' else 0
            a.bar(x, m, w * 0.9, yerr=sd or None, color=COL[c], capsize=2, label=c if (si == 0 and a is ax[0]) else None)
            a.scatter([x + 0.04 * ((i % 3) - 1) for i in range(len(v))], v, s=8, c='k', zorder=3)
            if key in ('med', 'sm'): print(f"{lab.replace(chr(10),' '):18} {c} {key:3} n={len(v)} mean={m:.1f} sd={sd:.1f}")
for a, t in zip(ax, ["URLLC UE RTT, median per run (ms)", "Summed eMBB throughput (Mbit/s)", "Slice 1 PRB/s, median of loaded seconds"]):
    a.set_title(t, fontsize=9); a.set_xticks(range(len(SESS))); a.set_xticklabels([s[0] for s in SESS], fontsize=8); a.grid(axis='y', alpha=.3)
ax[0].legend(title='State', fontsize=8, title_fontsize=8)
plt.tight_layout(); os.makedirs(OUT, exist_ok=True)
plt.savefig(OUT + 'contention_3sessions.pdf'); plt.savefig(OUT + 'contention_3sessions.png', dpi=200); print('ok')
