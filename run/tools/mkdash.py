#!/usr/bin/env python3
import json, base64, urllib.request, sqlite3, sys, os
DB=os.path.expanduser("~/live_db/live.db")
WIN=int(os.environ.get("WIN","300"))*1000000
FROM=os.environ.get("FROM","now-5m")
lab={}
if len(sys.argv)>1 and os.path.exists(sys.argv[1]):
    for l in open(sys.argv[1]):
        p=l.split()
        if len(p)==2: lab[int(p[1])]=int(p[0])
try:
    con=sqlite3.connect("file:%s?mode=ro"%DB,uri=True,timeout=5)
    rn=[r[0] for r in con.execute("select rnti from MAC_UE where tstamp > (select max(tstamp) from MAC_UE)-60000000 group by rnti order by min(tstamp)")]
except Exception as e:
    sys.exit("khong doc duoc live.db: %s"%e)
if not rn: sys.exit("live.db chua co RNTI nao")
rn.sort(key=lambda r: lab.get(r,999))
W="tstamp > (select max(tstamp) from MAC_UE) - %d"%WIN
DS={"type":"frser-sqlite-datasource","uid":"live-sqlite"}
def nm(r): return "ue%d (%d)"%(lab[r],r) if r in lab else "rnti %d"%r
def rate(r,col,mul):
    return ("with d as (select tstamp, %s - lag(%s) over (order by tstamp) as dv from MAC_UE where rnti=%d and %s) "
            "select tstamp/1000000 as time, sum(dv)*%s as \"%s\" from d where dv>=0 group by 1 order by 1")%(col,col,r,W,mul,nm(r))
def avg(r,col):
    return "select tstamp/1000000 as time, avg(%s) as \"%s\" from MAC_UE where rnti=%d and %s group by 1 order by 1"%(col,nm(r),r,W)
def panel(i,title,q,unit,x,y,log=False):
    custom={"lineWidth":1,"showPoints":"never"}
    if log: custom["scaleDistribution"]={"type":"log","log":10}
    return {"id":i,"type":"timeseries","title":title,"datasource":DS,"gridPos":{"x":x,"y":y,"w":12,"h":9},
      "fieldConfig":{"defaults":{"unit":unit,"custom":custom},"overrides":[]},
      "targets":[{"refId":chr(65+k),"datasource":DS,"queryText":q(r),"rawQueryText":q(r),"queryType":"time series","timeColumns":["time"]} for k,r in enumerate(rn)]}
P=[panel(1,"DL throughput theo UE (Mbps, tu TBS)",lambda r:rate(r,"dl_aggr_tbs","8/1e6"),"Mbits",0,0),
   panel(2,"DL throughput (truc log)",lambda r:rate(r,"dl_aggr_tbs","8/1e6"),"Mbits",12,0,True),
   panel(3,"DL PRB moi giay",lambda r:rate(r,"dl_aggr_prb","1"),"short",0,9),
   panel(4,"DL MCS (dl_mcs1)",lambda r:avg(r,"dl_mcs1"),"short",12,9)]
dash={"uid":"flexric-live","title":"FlexRIC live (MAC)","refresh":"1s","time":{"from":FROM,"to":"now"},"panels":P}
req=urllib.request.Request("http://localhost:3000/api/dashboards/db",data=json.dumps({"dashboard":dash,"overwrite":True}).encode(),
  headers={"Content-Type":"application/json","Authorization":"Basic "+base64.b64encode(b"admin:admin").decode()})
print(urllib.request.urlopen(req).read().decode()); print("RNTI:",[nm(r) for r in rn])
