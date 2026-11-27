#!/bin/bash
# check_thesis.sh - read-only checks for ch_design.tex and ch_results.tex
# Usage: cd ~/thesis_final_one && bash check_thesis.sh 2>&1 | tee check_thesis.out
# Paste check_thesis.out back; every "EXPECT" line says what the thesis text needs.
# Only section 3 (git commit) changes anything, and it is commented out.

cd ~/thesis_final_one || exit 1
TEX_DIR=${TEX_DIR:-.}          # directory with the thesis .tex files (change if different)
RUNS="2000_20261125_2016 2003_20261125_1833 2004_20261125_2040 2005_20261125_2048 2006_20261125_2032"
F=""; for r in $RUNS; do F="$F results/cl10_n10_nocap_s$r.out"; done

echo "##### 1. LaTeX: placeholders, forbidden words, undefined references"
echo "EXPECT: no HASH_ left; 'cap' only in the Results sentences about the 15% series;"
echo "        'frozen'/'v2' only inside \\includegraphics file names; no sec:v3, sec:validation"
grep -rnE "HASH_|sec:v3|sec:validation|CHECK" --include=*.tex $TEX_DIR | grep -v openairinterface5g
grep -rnEi "\bcap(ped)?\b|frozen|\bv2\b|model v|supplementary" --include=*.tex $TEX_DIR | grep -v openairinterface5g
echo "-- after compiling: grep -iE 'undefined|multiply defined' main.log"

echo; echo "##### 2. Abstract / Introduction / Conclusion still citing old facts"
echo "EXPECT: nothing about cap, v2, frozen, 59 -> 65, or 'no resource limit' claims"
find $TEX_DIR -iname "*abstract*.tex" -o -iname "*introduction*.tex" -o -iname "*conclusion*.tex" | grep -v openairinterface5g | while read f; do
  echo "== $f"; grep -nEi "\bcap(ped)?\b|frozen|\bv2\b|65 of 72|59 to 65|90\.3|0\.66|resource limit" "$f"; done

echo; echo "##### 3. Git: patches must be committed before the table cites them"
echo "-- OAI (staged but uncommitted at the last check)"
git -C openairinterface5g status --short | head
git -C openairinterface5g diff --cached --stat | tail -5
echo "-- FlexRIC (xapp_slice_cap.c was untracked; 3 files modified)"
git -C flexric status --short | grep -v build_py
echo "-- is the 2048 -> 32768 buffer change real?"
git -C flexric diff -- src/xApp/db/sqlite3/sqlite3_wrapper.c | grep -nE "^[-+].*(2048|32768)"
echo "-- to commit (run by hand, then put the printed hashes into HASH_OAI / HASH_FLEXRIC):"
echo "   git -C openairinterface5g commit -m 'closedloop-slice-v1: slice association and per-slice PRB budget' && git -C openairinterface5g log -1 --format=%h"
echo "   git -C flexric add examples/xApp/c/slice/xapp_slice_cap.c examples/xApp/c/slice/CMakeLists.txt examples/xApp/c/monitor/xapp_gmrp_rate.c src/xApp/db/sqlite3/sqlite3_wrapper.c"
echo "   git -C flexric commit -m 'thesis-xapp: slice control xApp, rate monitor, SQL buffer' && git -C flexric log -1 --format=%h"

echo; echo "##### 4. Ten-UE series (tab:cl10 and exclusions)"
echo "EXPECT per file: embb 4/4 urllc 0/3 mmtc 3/3"
for f in $F; do awk -v f=$f '/^ +[0-9]+ +(embb|urllc|mmtc) /{n[$2]++; if($4==$5)c[$2]++} END{print f, "embb",c["embb"]+0"/"n["embb"], "urllc",c["urllc"]+0"/"n["urllc"], "mmtc",c["mmtc"]+0"/"n["mmtc"]}' $f; done
echo "EXPECT: 'before' column 2,4,4,6,5 (total 21) - recomputed from the seed shuffle:"
python3 - <<'PY'
import random
SST=[1,1,2,2,3,3,1,1,2,3]; T={'embb':1,'urllc':2,'mmtc':3}
for s in (2000,2003,2004,2005,2006):
    r=random.Random(s); c=['embb']*4+['urllc']*3+['mmtc']*3; r.shuffle(c)
    print(s, sum(SST[i]==T[c[i]] for i in range(10)))
PY
echo "EXPECT: 10 received association messages per run (dirs 201617 183334 204055 204855 203212 = seeds 2000 2003 2004 2005 2006)"
for d in 201617 183334 204055 204855 203212; do echo $d $(grep -c "UE_SLICE_ASSOC rx" results/cl10_runs/$d/gnb.log); done
echo "-- time of each association message (seed 2000) to get the real gap between messages"
grep "UE_SLICE_ASSOC rx" results/cl10_runs/201617/gnb.log | awk '{print $2}'
echo "-- reasons of the 5 failed attempts (must all be infrastructure failures)"
for f in results/cl10_n10_nocap_s2003_20261125_1824.out results/cl10_n10_nocap_s2003_20261125_1826.out results/cl10_n10_nocap_s2003_20261125_1828.out results/cl10_n10_nocap_s2004_20261125_2022.out results/cl10_n10_nocap_s2005_20261125_2027.out; do echo "== $f"; head -5 $f; echo ...; tail -3 $f; done
echo "-- the one abort (seed 2000): which step"
grep -n "Aborted" results/cl10_n10_nocap_s2000_20261125_2016.out
echo "-- per-seed summed eMBB throughput A (before) and D (after), Mbit/s"
for f in $F; do awk -v f=$(basename $f) '/^ +[0-9]+ +(embb|urllc|mmtc) /{a[$2]+=$7; d[$2]+=$9} END{printf "%s eMBB A=%.1f D=%.1f\n", f, a["embb"], d["embb"]}' $f; done
echo "-- mean per class (EXPECT embb 3.825/2.215, urllc 0.299/0.298, mmtc 0.030/0.030)"
awk '/^ +[0-9]+ +(embb|urllc|mmtc) /{a[$2]+=$7; d[$2]+=$9; n[$2]++} END{for(c in n)printf "%s n=%d A=%.3f D=%.3f\n",c,n[c],a[c]/n[c],d[c]/n[c]}' $F
echo "-- seeds 2001/2002 in the cap-free series (EXPECT empty) and in the old series"
ls results | grep -E "nocap_s200[12]"; grep -n -E "perm_200[12]|2001,2002|2001, 2002" docs/STATE_LOG.md | cut -c1-170

echo; echo "##### 5. Timing table and loop time"
echo "EXPECT medians 0.010 / 0.637 / 0.011 / 0.005 / 0.028 / total 0.697; p95 0.011 / 0.718 / 0.018 / 0.007 / 0.045 / 0.779"
head -3 results/D_timing/D_stages.csv
python3 - <<'PY'
import pandas as pd
d=pd.read_csv('results/D_timing/D_stages.csv')
num=d.select_dtypes('number')
print(len(d),'rows'); print(num.describe(percentiles=[.5,.95]).T[['50%','95%']].round(3))
PY
echo "EXPECT label file written 9-19 s after traffic end (collect_end -> classify) and ~100 s to the end of the D measurement"
for d in 201617 183334 204055 204855 203212; do r=results/cl10_runs/$d
 echo $d labels_after=$(( $(stat -c %Y $r/classify.txt) - $(stat -c %Y $r/C_t1.txt) ))s to_D_end=$(( $(stat -c %Y $r/D_t1.txt) - $(stat -c %Y $r/classify.txt) ))s; done

echo; echo "##### 6. Three-UE runs, tab:medians, direction figure"
echo "EXPECT 3/3 classification in each repetition"
grep -iE "phan loai|du doan|dung" results/closedloop_3ue_20261125_18*_r?.out | cut -c1-140
echo "-- tab:medians: which runs does the script cover? (EXPECT 48 = 30 training + 18 offline test)"
sed -n 235,262p run/tools/analysis/run_offline_analysis.py
grep -rn "457\|19964\|19 964" docs results/offline_analysis 2>/dev/null | head -5
echo "-- direction figure data (EXPECT dl 971 0.943, ul 1242 0.957, bidir 700 0.69)"
cat results/hinh_4_5_du_lieu.csv

echo; echo "##### 7. Subscriber database (Design, Slice Definition)"
echo "EXPECT: UEs 1-10 with SST 1 1 2 2 3 3 1 1 2 3 and 5QI 9 9 7 7 8 8 9 9 7 8 - the last check showed only UEs 1-6"
python3 - <<'PY'
import re
t=open('cn5g/database/oai_db.sql').read().replace('\\"','"')
for m in re.finditer(r"""\('(00101\d{10})',\s*'00101',\s*'\{"sst":\s*(\d)(.*?)\);""",t,re.S):
    print(m.group(1),'sst',m.group(2),'5qi',re.findall(r'"5qi":\s*(\d+)',m.group(3)))
PY
grep -c "00101000000000[7-9]\|0010100000000010" cn5g/database/oai_db.sql
grep -n "sql\|database" run/tools/restart_core.sh | head -5
grep -nE "dl_frequencyBand|nr_band|absoluteFrequencySSB|dl_UL_Transmission|nrofDownlinkSlots|nrofUplinkSlots" run/gnb.conf | cut -c1-110

echo; echo "##### 8. Fixed-cell test (5000-5023) and its host conditions"
echo "EXPECT 72 units, 59 correct; URLLC 100/120 B 0/12, 250/300 B 12/12; one chua_du mMTC unit (seed 5019)"
python3 - <<'PY'
import pandas as pd
d=pd.read_csv('results/v3_eval_test_detail.csv')
print(len(d),int(d.ok_v1.sum())); print(d.groupby('y_true').ok_v1.agg(['sum','count']))
print(d[d.y_true==2].groupby(['payload','direction']).ok_v1.agg(['sum','count']))
print(d[~d.ok_v1][['seed','y_true','pred_v1','n_win_v1','payload','direction']].to_string())
PY
ls run/data/batch_20261118_135913 | grep -i cond
head -5 run/data/batch_20261118_135913/batch_conditions.tsv 2>/dev/null

echo; echo "##### 9. Figures that may still carry old labels (v2, frozen, cap)"
for p in figures/en/fig_data_split.pdf figures/en/confusion_matrix_online_v2.pdf figures/en/feature_importance_frozen.pdf figures/en/fig_arch.pdf figures/en/fig_loop.pdf figures/en/fig_pipeline.pdf; do
  echo "== $p"; (pdftotext $p - 2>/dev/null || strings $p | head -0) | grep -inE "v2|v3|frozen|cap|supplement" ; done
echo "(if pdftotext is missing, open the figures by eye)"

echo; echo "##### 10. Host memory (free -h showed 6.6 GiB swap in use at one moment)"
free -h | head -3

echo; echo "##### log"
echo "$(date +%F): Design/Results chuong cuoi: chi v1; cl10 nocap 35/50 (URLLC 0/15, 5 UE bi chuyen khoi SST2); fixed-cell 59/72; throughput eMBB 15.3->8.9 Mbit/s (chua tim nguyen nhan); commit OAI/FlexRIC truoc khi ghi hash; ket qua check_thesis.sh trong check_thesis.out" >> docs/STATE_LOG.md
