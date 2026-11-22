ROOT=$HOME/thesis_final_one; EXT=192.168.70.135; SL=$ROOT/flexric/build/examples/xApp/c/slice
cap(){ ( cd $SL && env CAP1=${1:-100} CAP2=${2:-100} CAP3=${3:-100} ./xapp_slice_cap >/dev/null 2>&1 ); echo "cap slice1=${1:-100}% slice2=${2:-100}% slice3=${3:-100}%"; }
ld(){ local n=$1 k=$2 t=${3:-60} o
  case $k in embb) o="-b ${4:-50M} -l 1200 -R --forceflush";; urllc) o="-b ${4:-300K} -l 100 --bidir";; mmtc) o="-b ${4:-30K} -l 80";; *) echo "dung: ld <ue> embb|urllc|mmtc [giay] [toc do]"; return;; esac
  docker exec -d oai-ext-dn iperf3 -s -1 -p $((5200+n)); sleep 1
  sudo ip netns exec ue$n iperf3 -c $EXT -p $((5200+n)) --bind-dev oaitun_ue1 -u -t $t --connect-timeout 5000 $o > /tmp/sb_ue$n.txt 2>&1 &
  disown; echo "ue$n: $k ${4:-mac dinh}, ${t}s -> /tmp/sb_ue$n.txt"; }
res(){ for f in /tmp/sb_ue*.txt; do echo "== $f"; grep receiver $f | tail -2; done; }
rtt(){ sudo ip netns exec ue$1 ping -c ${2:-10} -i 0.2 -I oaitun_ue1 $EXT | tail -2; }
tag(){ : > $HOME/live_db/rnti.txt
  for n in $(seq 1 $1); do ld $n embb 8 10M >/dev/null; sleep 6
    r=$(sqlite3 $HOME/live_db/live.db "select rnti from MAC_UE where tstamp > (select max(tstamp) from MAC_UE)-4000000 group by rnti order by max(dl_aggr_tbs)-min(dl_aggr_tbs) desc limit 1;")
    echo "$n $r" >> $HOME/live_db/rnti.txt; sleep 4; done
  cat $HOME/live_db/rnti.txt; python3 $ROOT/run/tools/mkdash.py $HOME/live_db/rnti.txt | tail -1; }
