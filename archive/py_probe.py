#!/usr/bin/env python3
import xapp_sdk as ric, time, statistics, collections
NAMES=("MAC","RLC","PDCP","GTP")
S={k:{"n":0,"ts":[],"nue":collections.Counter(),"shown":False,"err":None} for k in NAMES}
def fields(o):
    out=[]
    for a in dir(o):
        if a.startswith("_") or a in ("this","thisown"): continue
        try:
            if not callable(getattr(o,a)): out.append(a)
        except Exception: pass
    return out
def val(e,a):
    try: return str(getattr(e,a))[:24]
    except Exception: return "ERR"
def rec(name,ind,vec):
    s=S[name]
    try:
        s["n"]+=1; s["ts"].append(int(ind.tstamp)); s["nue"][len(vec)]+=1
        if not s["shown"] and len(vec)>0:
            s["shown"]=True
            print(f"[{name}] truong ind:",fields(ind),flush=True)
            e=vec[0]; print(f"[{name}] phan tu[0]:",{a:val(e,a) for a in fields(e)},flush=True)
    except Exception as x:
        if s["err"] is None: s["err"]=repr(x); print(f"[{name}] LOI callback:",s["err"],flush=True)
class MAC(ric.mac_cb):
    def __init__(self): ric.mac_cb.__init__(self)
    def handle(self,ind): rec("MAC",ind,ind.ue_stats)
class RLC(ric.rlc_cb):
    def __init__(self): ric.rlc_cb.__init__(self)
    def handle(self,ind): rec("RLC",ind,ind.rb_stats)
class PDCP(ric.pdcp_cb):
    def __init__(self): ric.pdcp_cb.__init__(self)
    def handle(self,ind): rec("PDCP",ind,ind.rb_stats)
class GTP(ric.gtp_cb):
    def __init__(self): ric.gtp_cb.__init__(self)
    def handle(self,ind): rec("GTP",ind,ind.gtp_stats)
ric.init()
conn=ric.conn_e2_nodes(); assert len(conn)>0
print("E2 nodes:",len(conn),flush=True)
cbs=[MAC(),RLC(),PDCP(),GTP()]; I=ric.Interval_ms_10; h=[]
h.append(ric.report_mac_sm(conn[0].id,I,cbs[0])); time.sleep(1)
h.append(ric.report_rlc_sm(conn[0].id,I,cbs[1])); time.sleep(1)
h.append(ric.report_pdcp_sm(conn[0].id,I,cbs[2])); time.sleep(1)
h.append(ric.report_gtp_sm(conn[0].id,I,cbs[3])); time.sleep(1)
try: ric.xapp_wait()
except KeyboardInterrupt: print("KeyboardInterrupt (Python bat SIGINT)",flush=True)
for k in NAMES:
    s=S[k]; ts=s["ts"]
    if len(ts)<2: print(f"[{k}] n={s['n']} (qua it)"); continue
    d=sorted(b-a for a,b in zip(ts,ts[1:]))
    print(f"[{k}] n={s['n']} dt_tstamp median={statistics.median(d)} p95={d[int(.95*len(d))]} max={d[-1]} | ue/ban tin: {dict(s['nue'].most_common(4))}",flush=True)
for f,hh in ((ric.rm_report_mac_sm,h[0]),(ric.rm_report_rlc_sm,h[1]),(ric.rm_report_pdcp_sm,h[2]),(ric.rm_report_gtp_sm,h[3])): f(hh)
ok=False
for _ in range(2000):
    if ric.try_stop(): ok=True; break
    time.sleep(0.005)
print("try_stop() =",ok,flush=True)
