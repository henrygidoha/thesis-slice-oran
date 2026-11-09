import os, re, glob, html, sys
from django.conf import settings
ROOT = os.path.expanduser("~/thesis_final_one"); RUNS = ROOT + "/results/cl3_runs"; FIG = ROOT + "/figures"
if not settings.configured:
    settings.configure(DEBUG=True, ALLOWED_HOSTS=["*"], ROOT_URLCONF=__name__, SECRET_KEY="viewer", USE_TZ=False)
from django.http import HttpResponse, FileResponse, Http404
from django.urls import path
pat = re.compile(r"(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+[KMG]?Bytes\s+([\d.]+)\s+([KMG]?)bits/sec")
U = {"K": 1e-3, "M": 1.0, "G": 1e3, "": 1e-6}
PH = {"A": "Baseline", "B": "Cap 15%, chưa ASSOC", "D": "Phân loại + ASSOC + cap 15%"}
TAI = {1: "eMBB (50 Mbps DL)", 2: "URLLC (700 kbps hai chiều)", 3: "mMTC (60 kbps UL)"}
SST = {1: 3, 2: 1, 3: 2}
COL = {"A": "#2a7", "B": "#e90", "D": "#c33"}

def series(f):
    v = []
    if not os.path.exists(f): return v
    for l in open(f):
        if "receiver" in l or "sender" in l or "[TX-C]" in l: continue
        m = pat.search(l)
        if m and float(m.group(2)) - float(m.group(1)) <= 1.5: v.append(float(m.group(3)) * U[m.group(4)])
    return v

def mean(v): return sum(v) / len(v) if v else None
def fm(x): return "-" if x is None else (f"{x:.3f}" if x < 1 else f"{x:.1f}")
def runs(): return [d for d in sorted(glob.glob(RUNS + "/cl3_*")) if os.path.isdir(d)]

def labels(d):
    r = {}
    f = d + "/classify.txt"
    if os.path.exists(f):
        for l in open(f):
            m = re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s*$", l)
            if m: r[int(m.group(1))] = m.group(3)
    return r

def means(d): return {(p, n): mean(series(f"{d}/{p}_t{n}.txt")) for p in PH for n in (1, 2, 3)}

def svg(ser):
    W, H = 600, 200; mx = max([max(v) for v in ser.values() if v] + [1]); out = [f'<svg width="{W}" height="{H}" style="background:#fafafa;border:1px solid #ccc">']
    for k, v in ser.items():
        if len(v) < 2: continue
        pts = " ".join(f"{20 + i * (W - 40) / (len(v) - 1):.1f},{H - 20 - (x / mx) * (H - 40):.1f}" for i, x in enumerate(v))
        out.append(f'<polyline fill="none" stroke="{COL[k]}" stroke-width="2" points="{pts}"/>')
    for i, k in enumerate(ser): out.append(f'<text x="{30 + i * 190}" y="14" fill="{COL[k]}" font-size="12">{html.escape(PH[k])}</text>')
    out.append(f'<text x="4" y="30" font-size="10">{mx:.0f} Mbps</text></svg>'); return "".join(out)

def page(title, body):
    return HttpResponse(f'<html><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>body{{font-family:sans-serif;margin:24px;max-width:960px}}table{{border-collapse:collapse}}td,th{{border:1px solid #bbb;padding:5px 10px;text-align:right}}th{{background:#eee}}img{{max-width:100%}}</style></head><body><h2>{html.escape(title)}</h2>{body}</body></html>')

def index(request):
    R = runs(); b = f"<p>{len(R)} lần chạy closed-loop 3 UE (UE1 SST3/tải eMBB, UE2 SST1/tải URLLC, UE3 SST2/tải mMTC).</p>"
    if R:
        M = [means(d) for d in R]
        b += "<h3>Trung bình qua các lần (Mbps)</h3><table><tr><th>UE</th><th>Tải</th>" + "".join(f"<th>{html.escape(PH[p])}</th>" for p in PH) + "</tr>"
        for n in (1, 2, 3):
            b += f"<tr><td>UE{n}</td><td style='text-align:left'>{TAI[n]}</td>" + "".join(f"<td>{fm(mean([m[(p, n)] for m in M if m[(p, n)] is not None]))}</td>" for p in PH) + "</tr>"
        b += "</table>"
    for f in ("cl3_ue1_thoigian.png", "cl3_ue_cot.png"):
        if os.path.exists(f"{FIG}/{f}"): b += f'<p><img src="/fig/{f}"></p>'
    b += "<h3>Các lần chạy</h3><ul>"
    for d in R:
        n = os.path.basename(d); L = labels(d); b += f'<li><a href="/run/{n}/">{n}</a> — nhãn đoán: {", ".join(f"UE{k}→{v}" for k, v in sorted(L.items())) or "-"}</li>'
    return page("Closed-loop phân loại slice (3 UE)", b + "</ul>")

def detail(request, name):
    d = RUNS + "/" + os.path.basename(name)
    if not os.path.isdir(d): raise Http404
    M = means(d); L = labels(d)
    b = '<p><a href="/">← danh sách</a></p><table><tr><th>UE</th><th>Tải</th><th>SST core</th><th>Nhãn đúng</th><th>Nhãn đoán</th>' + "".join(f"<th>{html.escape(PH[p])}</th>" for p in PH) + "</tr>"
    for n in (1, 2, 3):
        pr = L.get(n, "-"); ok = "" if pr == "-" else (" ✓" if pr == str(n) else " ✗")
        b += f"<tr><td>UE{n}</td><td style='text-align:left'>{TAI[n]}</td><td>{SST[n]}</td><td>{n}</td><td>{pr}{ok}</td>" + "".join(f"<td>{fm(M[(p, n)])}</td>" for p in PH) + "</tr>"
    b += "</table><h3>UE1 theo từng giây (Mbps)</h3>" + svg({p: series(f"{d}/{p}_t1.txt") for p in PH})
    return page(os.path.basename(d), b)

def fig(request, f):
    p = FIG + "/" + os.path.basename(f)
    if not os.path.exists(p): raise Http404
    return FileResponse(open(p, "rb"), content_type="image/png")

urlpatterns = [path("", index), path("run/<str:name>/", detail), path("fig/<str:f>", fig)]
if __name__ == "__main__":
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
