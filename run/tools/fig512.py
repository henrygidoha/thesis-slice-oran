import os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT = os.path.expanduser('~/thesis_final_one/figures/en/')
# (nhan, tong so UE, eMBB+mMTC dung, URLLC dung)
RUNS = [("6 UE\n1514", 6, 4, 0), ("6 UE\n1715", 6, 4, 0), ("6 UE\n1735", 6, 4, 0), ("6 UE\n1741", 6, 4, 0),
        ("10 UE\n1547", 10, 7, 0), ("10 UE\nrep1", 10, 7, 3), ("10 UE\nrep2", 10, 7, 1),
        ("Perm.\n2000", 10, 7, 0), ("Perm.\n2003", 10, 7, 0), ("Perm.\n2004", 10, 7, 0),
        ("Perm.\n2005", 10, 7, 0), ("Perm.\n2006", 10, 7, 2)]
fig, ax = plt.subplots(figsize=(9, 3.6))
for i, (lab, n, a, b) in enumerate(RUNS):
    ax.bar(i, a, 0.65, color='#2f6f9f', label='eMBB and mMTC UEs' if i == 0 else None)
    ax.bar(i, b, 0.65, bottom=a, color='#d1603d', label='URLLC UEs' if i == 0 else None)
    ax.bar(i, n, 0.65, fill=False, edgecolor='k', linestyle='--', linewidth=0.8, label='UEs in the run' if i == 0 else None)
ax.set_xticks(range(len(RUNS))); ax.set_xticklabels([r[0] for r in RUNS], fontsize=7)
ax.set_ylabel('UEs labelled correctly'); ax.set_ylim(0, 11); ax.grid(axis='y', alpha=.3)
ax.legend(fontsize=8, loc='upper left', ncol=3)
plt.tight_layout(); os.makedirs(OUT, exist_ok=True)
plt.savefig(OUT + 'closedloop_runs.pdf'); plt.savefig(OUT + 'closedloop_runs.png', dpi=200); print('ok')
