import sys, os, re, atexit, runpy, unicodedata, matplotlib
matplotlib.use("Agg"); matplotlib.rcParams["pdf.fonttype"]=42
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes
from matplotlib.artist import Artist
OUT=os.path.expanduser("~/thesis_final_one/figures/en"); os.makedirs(OUT,exist_ok=True)
def norm(s):
    s=unicodedata.normalize("NFD",s.replace("đ","d").replace("Đ","D"))
    return "".join(c for c in s if unicodedata.category(c)!="Mn").casefold().strip()
RAW={"Luật ngưỡng":"Threshold rule","MLP nhỏ":"Small MLP (64, 32 units)",
 "Bỏ nhóm hướng":"Direction-specific features removed (5 left)",
 "Chỉ giữ đặc trưng tổng hợp":"Direction-agnostic aggregates only (8 features)",
 "Chỉ đặc trưng tổng hợp":"Direction-agnostic aggregates only (8 features)",
 "Chỉ đặc trưng kích thước gói":"Packet size only (2 features)","Chỉ kích thước gói":"Packet size only (2 features)",
 "Chỉ đặc trưng tốc độ":"Rate only (4 features)","Chỉ tốc độ":"Rate only (4 features)",
 "Bỏ nhóm HARQ":"Without HARQ group","Bỏ nhóm PRB":"Without PRB/TBS group","Bỏ nhóm BSR":"Without BSR/PHR group",
 "Bỏ nhóm RLC":"Without RLC group","Bỏ nhóm PDCP":"Without PDCP group","Cơ sở":"Baseline (no cap)"}
P=sorted(((norm(k),v) for k,v in RAW.items()),key=lambda kv:-len(kv[0]))
LEFT=set(); VN=re.compile("[À-ÖØ-öø-ỹ]")
def tr(s):
    if not isinstance(s,str): return s
    n=norm(s)
    for k,v in P:
        if n.startswith(k): return v
    if VN.search(s): LEFT.add(s)
    return s
def trl(x):
    try: return [tr(i) for i in x]
    except TypeError: return x
def patch(cls,name,pos,kws,islist=False):
    orig=getattr(cls,name); conv=trl if islist else tr
    def f(self,*a,**k):
        a=list(a)
        if len(a)>pos: a[pos]=conv(a[pos])
        for key in kws:
            if key in k: k[key]=conv(k[key])
        return orig(self,*a,**k)
    setattr(cls,name,f)
patch(Axes,"set_title",0,("label",)); patch(Axes,"set_xlabel",0,("xlabel",)); patch(Axes,"set_ylabel",0,("ylabel",))
patch(Axes,"set_xticklabels",0,("labels",),True); patch(Axes,"set_yticklabels",0,("labels",),True)
patch(Axes,"text",2,("s",)); patch(Axes,"annotate",0,("text","s")); patch(Artist,"set_label",0,("s",)); patch(Figure,"suptitle",0,("t",))
_orig=Figure.savefig
def sv(self,fname,*a,**k):
    if isinstance(fname,(str,os.PathLike)):
        k.setdefault("bbox_inches","tight"); p=os.path.join(OUT,os.path.basename(str(fname))); _orig(self,p,*a,**k)
        if p.lower().endswith(".png"): _orig(self,p[:-4]+".pdf",bbox_inches="tight")
        print("saved",p)
    else: _orig(self,fname,*a,**k)
Figure.savefig=sv; plt.show=lambda *a,**k: None
atexit.register(lambda: print("LEFTOVER (con tieng Viet):",sorted(LEFT)) if LEFT else print("khong con chu tieng Viet"))
script=os.path.abspath(sys.argv[1]); sys.argv=sys.argv[1:]; sys.path.insert(0,os.path.dirname(script))
runpy.run_path(script,run_name="__main__")
