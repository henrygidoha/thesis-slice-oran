#!/usr/bin/env python3
"""
build_dataset.py — Build labelled time-windowed dataset from real FlexRIC + OAI runs.

Supports:
  - Single-UE and Multi-UE runs
  - Multi-element manifest.json mapping to CU UE ID via gnb.log ue_start_ts
  - Backward compatibility with single-element manifest (object or 1-element list)
  - Windowing by configurable duration (--window-s, default 1.0 s)
  - Cumulative counter deltas with reset detection (NaN on reset)
  - Clamped BSR (int32, negative or 4294967295 treated as missing)
  - Anti-leakage: NO KPM measurements in feature columns
  - Derived throughput and packet stats from PDCP
  - Metadata columns: meta_rate_kbps, meta_pkt_len, meta_direction
  - S-NSSAI slice labelling with agreement verification

Usage:
  python3 build_dataset.py --run-dir DIR [--run-dir DIR2 ...] --out out.csv --report report.txt [--window-s 1.0]
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import json
import math
import os
import re
import sqlite3
import statistics
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Any

# 5QI fixed design mapping: {SST: 5QI}
FIVE_QI_MAP = {1: 9, 2: 7, 3: 8}

MAC_COUNTERS = [
    "dl_aggr_tbs", "ul_aggr_tbs", "dl_aggr_sdus", "ul_aggr_sdus",
    "dl_aggr_prb", "ul_aggr_prb", "dl_harq_round0", "ul_harq_round0"
]
RLC_COUNTERS = [
    "txsdu_bytes", "rxsdu_bytes", "txsdu_pkts", "rxsdu_pkts",
    "txpdu_bytes", "rxpdu_bytes", "txpdu_retx_pkts"
]
PDCP_COUNTERS = [
    "txpdu_bytes", "rxpdu_bytes", "txpdu_pkts", "rxpdu_pkts"
]

BURSTINESS_COLUMNS = [
    "b_std_dl", "b_std_ul",
    "b_cv_dl", "b_cv_ul",
    "b_zero_frac_dl", "b_zero_frac_ul",
    "b_p95_over_mean_dl", "b_p95_over_mean_ul",
    "b_max_slot_dl", "b_max_slot_ul",
    "b_n_active_slots_dl", "b_n_active_slots_ul",
    "b_dt_ok"
]

CSV_HEADER = [
    # Identifiers
    "run_dir", "window_start_utc", "cu_ue_id", "rnti_dec", "amf_ue_ngap_id",
    # Labels & Metadata
    "label_manifest", "label_sst", "label_5qi", "label_agree", "profile", "phase",
    # Sample counts
    "n_samples_mac", "n_samples_rlc", "n_samples_pdcp",
    # MAC Features
    "d_dl_aggr_tbs", "d_ul_aggr_tbs", "d_dl_aggr_sdus", "d_ul_aggr_sdus",
    "d_dl_aggr_prb", "d_ul_aggr_prb", "d_dl_harq_round0", "d_ul_harq_round0",
    "phr_mean", "bsr_mean", "bsr_max",
    "dl_curr_tbs_mean", "dl_curr_tbs_max", "dl_sched_rb_mean",
    # RLC Features
    "d_txsdu_bytes", "d_rxsdu_bytes", "d_txsdu_pkts", "d_rxsdu_pkts",
    "d_txpdu_bytes_rlc", "d_rxpdu_bytes_rlc", "d_txpdu_retx_pkts",
    "txbuf_occ_bytes_mean", "txbuf_occ_bytes_max",
    # PDCP Features
    "d_txpdu_bytes_pdcp", "d_rxpdu_bytes_pdcp", "d_txpdu_pkts_pdcp", "d_rxpdu_pkts_pdcp",
    # Derived Features (from PDCP)
    "dl_bytes_per_s", "ul_bytes_per_s", "dl_pkt_per_s", "ul_pkt_per_s",
    "dl_mean_pkt_size", "ul_mean_pkt_size", "dl_ul_ratio",
    # Metadata parameters from manifest
    "meta_rate_kbps", "meta_pkt_len", "meta_direction",
    # Burstiness Features (10 ms PDCP slots)
    *BURSTINESS_COLUMNS
]


def calc_percentile(data: list[float], p: float) -> float:
    """Calculate p-th percentile (0 <= p <= 100) using linear interpolation."""
    if not data:
        return float("nan")
    s_data = sorted(data)
    n = len(s_data)
    if n == 1:
        return float(s_data[0])
    rank = (p / 100.0) * (n - 1)
    k = int(rank)
    d = rank - k
    if k >= n - 1:
        return float(s_data[-1])
    return float(s_data[k] + d * (s_data[k + 1] - s_data[k]))


def parse_bsr(val: Any) -> int | None:
    """Clamp BSR to int32, treating negative or 4294967295 as missing."""
    if val is None:
        return None
    try:
        int_val = int(val)
    except (ValueError, TypeError):
        return None
    if int_val == 4294967295:
        return None
    v = ctypes.c_int32(int_val).value
    if v < 0:
        return None
    return v


def parse_ran_ue_id(val: Any) -> int:
    """Parse ran_ue_id from DB, handling string/int/hex representations."""
    if isinstance(val, int):
        return val
    s = str(val).strip()
    if s.lower().startswith("0x"):
        return int(s, 16)
    return int(s, 10)


def parse_gnb_log(log_path: str) -> list[dict]:
    """Parse gnb.log to extract (cu_ue_id, rnti_dec, t_start, t_end)."""
    intervals = []
    log_end_time = None
    if not os.path.exists(log_path):
        return intervals

    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m_time = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
            if not m_time:
                continue
            dt = datetime.strptime(m_time.group(1), "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=ZoneInfo("Asia/Ho_Chi_Minh")
            )
            t_utc = dt.timestamp()
            log_end_time = t_utc

            # Create context regex
            m_create = re.search(
                r"Create UE context: CU UE ID (\d+) DU UE ID (\d+) \(rnti: ([0-9a-fA-F]+)",
                line
            )
            if m_create:
                cu_id = int(m_create.group(1))
                rnti_dec = int(m_create.group(3), 16)
                intervals.append({
                    "cu_ue_id": cu_id,
                    "rnti_dec": rnti_dec,
                    "t_start": t_utc,
                    "t_end": None
                })

            # Removed context regex
            m_rem = re.search(r"removed UE CU UE ID (\d+)/RNTI ([0-9a-fA-F]+)", line)
            if m_rem:
                cu_id = int(m_rem.group(1))
                for item in reversed(intervals):
                    if item["cu_ue_id"] == cu_id and item["t_end"] is None:
                        item["t_end"] = t_utc
                        break

    for item in intervals:
        if item["t_end"] is None:
            item["t_end"] = log_end_time
    return intervals


def map_rnti_to_cu_ue_id(rnti: int, tstamp_s: float, intervals: list[dict]) -> tuple[int, int] | None:
    """Map C-RNTI + tstamp to (cu_ue_id, rnti_dec)."""
    for item in intervals:
        if item["rnti_dec"] == rnti and item["t_start"] <= tstamp_s <= (item["t_end"] + 1.0):
            return item["cu_ue_id"], item["rnti_dec"]
    # Fallback if within bounds without strict rnti
    for item in intervals:
        if item["t_start"] <= tstamp_s <= (item["t_end"] + 1.0):
            return item["cu_ue_id"], item["rnti_dec"]
    if intervals:
        return intervals[0]["cu_ue_id"], intervals[0]["rnti_dec"]
    return None


def map_manifest_entries(manifest_raw: Any, ue_intervals: list[dict]) -> list[dict]:
    """Normalize manifest to a list of dicts and assign cu_ue_id to each element."""
    if isinstance(manifest_raw, dict):
        manifest_list = [manifest_raw]
    elif isinstance(manifest_raw, list):
        manifest_list = [dict(item) for item in manifest_raw]
    else:
        manifest_list = [{}]

    # Ghep theo thu tu attach: UE bat thu i <-> Create UE context thu i (UE bat tuan tu)
    if len(manifest_list) > 1 and all(e.get("ue_start_ts") for e in manifest_list):
        seen, ivs = set(), []
        for it in sorted(ue_intervals, key=lambda x: x["t_start"]):
            if it["cu_ue_id"] not in seen:
                seen.add(it["cu_ue_id"]); ivs.append(it)
        if len(ivs) >= len(manifest_list):
            manifest_list.sort(key=lambda x: x["ue_start_ts"])
            for elem, it in zip(manifest_list, ivs):
                elem["cu_ue_id"] = it["cu_ue_id"]
                elem["rnti_dec"] = it["rnti_dec"]
            return manifest_list

    has_start_ts = any("ue_start_ts" in elem and elem["ue_start_ts"] for elem in manifest_list)

    if has_start_ts:
        # Sort by startup timestamp
        manifest_list.sort(key=lambda x: x.get("ue_start_ts", 0))
        for idx, elem in enumerate(manifest_list):
            u_start = elem.get("ue_start_ts", 0)
            next_u_start = (
                manifest_list[idx + 1].get("ue_start_ts", float("inf"))
                if idx + 1 < len(manifest_list)
                else float("inf")
            )
            # Find first "Create UE context" with t_start >= u_start and t_start < next_u_start
            matched = False
            for item in ue_intervals:
                if u_start <= item["t_start"] < next_u_start:
                    elem["cu_ue_id"] = item["cu_ue_id"]
                    elem["rnti_dec"] = item["rnti_dec"]
                    matched = True
                    break
            if not matched:
                if idx < len(ue_intervals):
                    elem["cu_ue_id"] = ue_intervals[idx]["cu_ue_id"]
                    elem["rnti_dec"] = ue_intervals[idx]["rnti_dec"]
                else:
                    elem["cu_ue_id"] = idx + 1
                    elem["rnti_dec"] = 0
    else:
        # Single element or manifest without ue_start_ts (old runs)
        for idx, elem in enumerate(manifest_list):
            if idx < len(ue_intervals):
                elem["cu_ue_id"] = ue_intervals[idx]["cu_ue_id"]
                elem["rnti_dec"] = ue_intervals[idx]["rnti_dec"]
            else:
                elem["cu_ue_id"] = 1
                elem["rnti_dec"] = 0

    return manifest_list


def process_run(run_dir: str, window_s: float = 1.0) -> tuple[list[dict], dict]:
    """Process a single run directory and return (window_rows, run_stats)."""
    run_dir = os.path.abspath(run_dir)
    run_name = os.path.basename(run_dir)

    # 1. Manifest
    manifest_path = os.path.join(run_dir, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest_raw = json.load(f)

    # 2. gnb.log UE intervals
    log_path = os.path.join(run_dir, "gnb.log")
    ue_intervals = parse_gnb_log(log_path)

    # Normalize manifest list with mapped cu_ue_id
    manifest_entries = map_manifest_entries(manifest_raw, ue_intervals)
    manifest_by_cu_id = {elem["cu_ue_id"]: elem for elem in manifest_entries}

    # 3. KPM databases (sst1, sst2, sst3)
    kpm_records = []
    for sst in [1, 2, 3]:
        kpm_path = os.path.join(run_dir, f"kpm_sst{sst}.db")
        if not os.path.exists(kpm_path):
            continue
        conn = sqlite3.connect(f"file:{kpm_path}?mode=ro", uri=True)
        c = conn.cursor()
        c.execute("SELECT tstamp, ue_id, ran_ue_id FROM KPM_MeasRecord WHERE ue_id != '(null)'")
        for tstamp, ue_id, ran_ue_id in c.fetchall():
            try:
                parsed_ran_id = parse_ran_ue_id(ran_ue_id)
            except Exception:
                continue
            kpm_records.append({
                "sst": sst,
                "tstamp": float(tstamp),
                "ue_id": str(ue_id),
                "ran_ue_id": parsed_ran_id
            })
        conn.close()

    # 4. GMRP Database
    gmrp_path = os.path.join(run_dir, "gmrp.db")
    conn = sqlite3.connect(f"file:{gmrp_path}?mode=ro", uri=True)
    c = conn.cursor()

    # MAC
    c.execute(
        "SELECT tstamp/1e6, rnti, dl_aggr_tbs, ul_aggr_tbs, dl_aggr_sdus, ul_aggr_sdus, "
        "dl_aggr_prb, ul_aggr_prb, dl_harq_round0, ul_harq_round0, phr, bsr, "
        "dl_curr_tbs, dl_sched_rb FROM MAC_UE ORDER BY tstamp ASC"
    )
    mac_raw = c.fetchall()

    # RLC
    c.execute(
        "SELECT tstamp/1e6, rnti, txsdu_bytes, rxsdu_bytes, txsdu_pkts, rxsdu_pkts, "
        "txpdu_bytes, rxpdu_bytes, txpdu_retx_pkts, txbuf_occ_bytes FROM RLC_bearer ORDER BY tstamp ASC"
    )
    rlc_raw = c.fetchall()

    # PDCP
    c.execute(
        "SELECT tstamp/1e6, rnti, txpdu_bytes, rxpdu_bytes, txpdu_pkts, rxpdu_pkts, tstamp FROM PDCP_bearer ORDER BY tstamp ASC"
    )
    pdcp_raw = c.fetchall()
    conn.close()

    if not mac_raw or not rlc_raw or not pdcp_raw:
        return [], {"error": "Missing table data"}

    # Determine global time range
    all_tstamps = [r[0] for r in mac_raw] + [r[0] for r in rlc_raw] + [r[0] for r in pdcp_raw]
    min_t = min(all_tstamps)
    max_t = max(all_tstamps)

    w_start = math.floor(min_t)
    windows = []
    while w_start < max_t:
        windows.append((w_start, w_start + window_s))
        w_start += window_s

    # Track counter states per (cu_ue_id, col)
    prev_mac_last: dict[tuple[int, str], Any] = {}
    prev_rlc_last: dict[tuple[int, str], Any] = {}
    prev_pdcp_last: dict[tuple[int, str], Any] = {}
    prev_pdcp_slot_last: dict[int, tuple] = {}

    run_rows = []
    counter_resets = 0
    nan_counts: dict[str, int] = {k: 0 for k in CSV_HEADER}
    phase_counts = {"traffic": 0, "edge": 0}
    label_agree_counts = {"True": 0, "False": 0, "None": 0}
    full_triple_windows = 0

    # Determine all active CU UE IDs in this run
    active_cu_ids = sorted(list(set(m["cu_ue_id"] for m in manifest_entries)))
    if not active_cu_ids:
        active_cu_ids = [1]

    # Process windows
    for ws, we in windows:
        # Window-level presence check across all UEs
        w_mac_any = [r for r in mac_raw if ws <= r[0] < we]
        w_rlc_any = [r for r in rlc_raw if ws <= r[0] < we]
        w_pdcp_any = [r for r in pdcp_raw if ws <= r[0] < we]
        if w_mac_any and w_rlc_any and w_pdcp_any:
            full_triple_windows += 1

        for cu_ue_id in active_cu_ids:
            mani_elem = manifest_by_cu_id.get(cu_ue_id, manifest_entries[0])

            label_manifest = mani_elem["sst"]
            profile = mani_elem["profile"]
            label_5qi = FIVE_QI_MAP.get(label_manifest, 9)
            traffic_start = mani_elem.get("traffic_start", 0)
            traffic_stop = mani_elem.get("traffic_stop", 0)
            t_traffic_start_clean = traffic_start + 3
            t_traffic_stop_clean = traffic_stop - 3

            # Metadata parameters
            params = mani_elem.get("params", {})
            meta_rate_kbps = params.get("rate_kbps", "")
            meta_pkt_len = params.get("pkt_len", "")
            meta_direction = params.get("direction", "")

            # Filter samples for this cu_ue_id
            pdcp_samples = [r for r in pdcp_raw if ws <= r[0] < we and r[1] == cu_ue_id]

            # MAC & RLC samples mapping
            mac_samples = []
            for r in mac_raw:
                if ws <= r[0] < we:
                    mapping = map_rnti_to_cu_ue_id(r[1], r[0], ue_intervals)
                    mapped_cu_id = mapping[0] if mapping else 1
                    if mapped_cu_id == cu_ue_id:
                        mac_samples.append(r)

            rlc_samples = []
            for r in rlc_raw:
                if ws <= r[0] < we:
                    mapping = map_rnti_to_cu_ue_id(r[1], r[0], ue_intervals)
                    mapped_cu_id = mapping[0] if mapping else 1
                    if mapped_cu_id == cu_ue_id:
                        rlc_samples.append(r)

            n_mac = len(mac_samples)
            n_rlc = len(rlc_samples)
            n_pdcp = len(pdcp_samples)

            # RNTI dec
            if mac_samples:
                mapping = map_rnti_to_cu_ue_id(mac_samples[0][1], ws, ue_intervals)
                rnti_dec = mapping[1] if mapping else mac_samples[0][1]
            else:
                rnti_dec = mani_elem.get("rnti_dec", "")

            # Phase
            is_traffic = (ws >= t_traffic_start_clean and we <= t_traffic_stop_clean)
            phase = "traffic" if is_traffic else "edge"
            phase_counts[phase] += 1

            # KPM Slice Label
            detected_sst = None
            amf_id = ""
            for krec in kpm_records:
                if krec["ran_ue_id"] == cu_ue_id:
                    kt = krec["tstamp"]
                    if (ws <= kt < we) or (abs(kt - ws) < 1.0 and math.floor(ws) <= kt <= math.ceil(we)):
                        detected_sst = krec["sst"]
                        amf_id = krec["ue_id"]
                        break

            if detected_sst is not None:
                label_sst: int | str = detected_sst
                agree = (label_sst == label_manifest)
                label_agree_str = "True" if agree else "False"
            else:
                label_sst = ""
                label_agree_str = "None"

            label_agree_counts[label_agree_str] += 1

            # ── Compute MAC features ──
            mac_feats = {}
            if mac_samples:
                for idx, col in enumerate(MAC_COUNTERS):
                    first_v = mac_samples[0][2 + idx]
                    last_v = mac_samples[-1][2 + idx]
                    key = (cu_ue_id, col)
                    if key not in prev_mac_last:
                        delta = last_v - first_v
                    else:
                        delta = last_v - prev_mac_last[key]
                    prev_mac_last[key] = last_v
                    if delta < 0:
                        mac_feats[f"d_{col}"] = float("nan")
                        counter_resets += 1
                    else:
                        mac_feats[f"d_{col}"] = delta

                phrs = [r[10] for r in mac_samples if r[10] is not None]
                mac_feats["phr_mean"] = sum(phrs) / len(phrs) if phrs else float("nan")

                bsrs = [parse_bsr(r[11]) for r in mac_samples]
                valid_bsrs = [b for b in bsrs if b is not None]
                mac_feats["bsr_mean"] = sum(valid_bsrs) / len(valid_bsrs) if valid_bsrs else float("nan")
                mac_feats["bsr_max"] = max(valid_bsrs) if valid_bsrs else float("nan")

                dl_tbss = [r[12] for r in mac_samples if r[12] is not None]
                mac_feats["dl_curr_tbs_mean"] = sum(dl_tbss) / len(dl_tbss) if dl_tbss else float("nan")
                mac_feats["dl_curr_tbs_max"] = max(dl_tbss) if dl_tbss else float("nan")

                dl_rbs = [r[13] for r in mac_samples if r[13] is not None]
                mac_feats["dl_sched_rb_mean"] = sum(dl_rbs) / len(dl_rbs) if dl_rbs else float("nan")
            else:
                for col in MAC_COUNTERS:
                    mac_feats[f"d_{col}"] = float("nan")
                mac_feats["phr_mean"] = float("nan")
                mac_feats["bsr_mean"] = float("nan")
                mac_feats["bsr_max"] = float("nan")
                mac_feats["dl_curr_tbs_mean"] = float("nan")
                mac_feats["dl_curr_tbs_max"] = float("nan")
                mac_feats["dl_sched_rb_mean"] = float("nan")

            # ── Compute RLC features ──
            rlc_feats = {}
            if rlc_samples:
                for idx, col in enumerate(RLC_COUNTERS):
                    first_v = rlc_samples[0][2 + idx]
                    last_v = rlc_samples[-1][2 + idx]
                    key = (cu_ue_id, col)
                    if key not in prev_rlc_last:
                        delta = last_v - first_v
                    else:
                        delta = last_v - prev_rlc_last[key]
                    prev_rlc_last[key] = last_v

                    out_key = f"d_{col}_rlc" if col in ["txpdu_bytes", "rxpdu_bytes"] else f"d_{col}"
                    if delta < 0:
                        rlc_feats[out_key] = float("nan")
                        counter_resets += 1
                    else:
                        rlc_feats[out_key] = delta

                txbufs = [r[9] for r in rlc_samples if r[9] is not None]
                rlc_feats["txbuf_occ_bytes_mean"] = sum(txbufs) / len(txbufs) if txbufs else float("nan")
                rlc_feats["txbuf_occ_bytes_max"] = max(txbufs) if txbufs else float("nan")
            else:
                for col in RLC_COUNTERS:
                    out_key = f"d_{col}_rlc" if col in ["txpdu_bytes", "rxpdu_bytes"] else f"d_{col}"
                    rlc_feats[out_key] = float("nan")
                rlc_feats["txbuf_occ_bytes_mean"] = float("nan")
                rlc_feats["txbuf_occ_bytes_max"] = float("nan")

            # ── Compute PDCP features ──
            pdcp_feats = {}
            if pdcp_samples:
                for idx, col in enumerate(PDCP_COUNTERS):
                    first_v = pdcp_samples[0][2 + idx]
                    last_v = pdcp_samples[-1][2 + idx]
                    key = (cu_ue_id, col)
                    if key not in prev_pdcp_last:
                        delta = last_v - first_v
                    else:
                        delta = last_v - prev_pdcp_last[key]
                    prev_pdcp_last[key] = last_v

                    out_key = f"d_{col}_pdcp"
                    if delta < 0:
                        pdcp_feats[out_key] = float("nan")
                        counter_resets += 1
                    else:
                        pdcp_feats[out_key] = delta
            else:
                for col in PDCP_COUNTERS:
                    pdcp_feats[f"d_{col}_pdcp"] = float("nan")

            # ── Derived Features ──
            d_tx_b = pdcp_feats.get("d_txpdu_bytes_pdcp", float("nan"))
            d_rx_b = pdcp_feats.get("d_rxpdu_bytes_pdcp", float("nan"))
            d_tx_p = pdcp_feats.get("d_txpdu_pkts_pdcp", float("nan"))
            d_rx_p = pdcp_feats.get("d_rxpdu_pkts_pdcp", float("nan"))

            dl_bps = d_tx_b / window_s if not math.isnan(d_tx_b) else float("nan")
            ul_bps = d_rx_b / window_s if not math.isnan(d_rx_b) else float("nan")
            dl_pps = d_tx_p / window_s if not math.isnan(d_tx_p) else float("nan")
            ul_pps = d_rx_p / window_s if not math.isnan(d_rx_p) else float("nan")

            dl_mean_sz = (d_tx_b / d_tx_p) if (not math.isnan(d_tx_b) and not math.isnan(d_tx_p) and d_tx_p > 0) else float("nan")
            ul_mean_sz = (d_rx_b / d_rx_p) if (not math.isnan(d_rx_b) and not math.isnan(d_rx_p) and d_rx_p > 0) else float("nan")

            if not math.isnan(dl_bps) and not math.isnan(ul_bps) and ul_bps > 0:
                dl_ul_ratio = dl_bps / ul_bps
            else:
                dl_ul_ratio = float("nan")

            derived_feats = {
                "dl_bytes_per_s": dl_bps,
                "ul_bytes_per_s": ul_bps,
                "dl_pkt_per_s": dl_pps,
                "ul_pkt_per_s": ul_pps,
                "dl_mean_pkt_size": dl_mean_sz,
                "ul_mean_pkt_size": ul_mean_sz,
                "dl_ul_ratio": dl_ul_ratio
            }

            # ── Burstiness Features (10 ms PDCP slots) ──
            slots_dl = []
            slots_ul = []
            slots_dt = []

            prev_s = prev_pdcp_slot_last.get(cu_ue_id)
            if pdcp_samples:
                if prev_s is not None:
                    dt_us = pdcp_samples[0][6] - prev_s[6]
                    slots_dt.append(dt_us)
                    slots_dl.append(max(0, pdcp_samples[0][2] - prev_s[2]))
                    slots_ul.append(max(0, pdcp_samples[0][3] - prev_s[3]))
                for i in range(1, len(pdcp_samples)):
                    dt_us = pdcp_samples[i][6] - pdcp_samples[i - 1][6]
                    slots_dt.append(dt_us)
                    slots_dl.append(max(0, pdcp_samples[i][2] - pdcp_samples[i - 1][2]))
                    slots_ul.append(max(0, pdcp_samples[i][3] - pdcp_samples[i - 1][3]))

                prev_pdcp_slot_last[cu_ue_id] = pdcp_samples[-1]

            k_slots = len(slots_dl)
            if k_slots > 0:
                # dt within 20% of 10 ms (10,000 us) -> [8000, 12000] us
                b_dt_ok = bool(all(8000 <= dt <= 12000 for dt in slots_dt))

                b_std_dl = statistics.stdev(slots_dl) if k_slots >= 2 else float("nan")
                b_std_ul = statistics.stdev(slots_ul) if k_slots >= 2 else float("nan")

                mean_dl = sum(slots_dl) / k_slots
                mean_ul = sum(slots_ul) / k_slots

                b_cv_dl = (b_std_dl / mean_dl) if (mean_dl > 0 and not math.isnan(b_std_dl)) else float("nan")
                b_cv_ul = (b_std_ul / mean_ul) if (mean_ul > 0 and not math.isnan(b_std_ul)) else float("nan")

                b_zero_frac_dl = sum(1 for x in slots_dl if x == 0) / k_slots
                b_zero_frac_ul = sum(1 for x in slots_ul if x == 0) / k_slots

                p95_dl = calc_percentile(slots_dl, 95.0)
                p95_ul = calc_percentile(slots_ul, 95.0)

                b_p95_over_mean_dl = (p95_dl / mean_dl) if mean_dl > 0 else float("nan")
                b_p95_over_mean_ul = (p95_ul / mean_ul) if mean_ul > 0 else float("nan")

                b_max_slot_dl = max(slots_dl)
                b_max_slot_ul = max(slots_ul)

                b_n_active_slots_dl = sum(1 for x in slots_dl if x > 0)
                b_n_active_slots_ul = sum(1 for x in slots_ul if x > 0)
            else:
                b_dt_ok = False
                b_std_dl = float("nan")
                b_std_ul = float("nan")
                b_cv_dl = float("nan")
                b_cv_ul = float("nan")
                b_zero_frac_dl = float("nan")
                b_zero_frac_ul = float("nan")
                b_p95_over_mean_dl = float("nan")
                b_p95_over_mean_ul = float("nan")
                b_max_slot_dl = float("nan")
                b_max_slot_ul = float("nan")
                b_n_active_slots_dl = float("nan")
                b_n_active_slots_ul = float("nan")

            burst_feats = {
                "b_std_dl": b_std_dl,
                "b_std_ul": b_std_ul,
                "b_cv_dl": b_cv_dl,
                "b_cv_ul": b_cv_ul,
                "b_zero_frac_dl": b_zero_frac_dl,
                "b_zero_frac_ul": b_zero_frac_ul,
                "b_p95_over_mean_dl": b_p95_over_mean_dl,
                "b_p95_over_mean_ul": b_p95_over_mean_ul,
                "b_max_slot_dl": b_max_slot_dl,
                "b_max_slot_ul": b_max_slot_ul,
                "b_n_active_slots_dl": b_n_active_slots_dl,
                "b_n_active_slots_ul": b_n_active_slots_ul,
                "b_dt_ok": b_dt_ok
            }

            row = {
                "run_dir": run_name,
                "window_start_utc": int(ws),
                "cu_ue_id": cu_ue_id,
                "rnti_dec": rnti_dec,
                "amf_ue_ngap_id": amf_id,
                "label_manifest": label_manifest,
                "label_sst": label_sst,
                "label_5qi": label_5qi,
                "label_agree": label_agree_str,
                "profile": profile,
                "phase": phase,
                "n_samples_mac": n_mac,
                "n_samples_rlc": n_rlc,
                "n_samples_pdcp": n_pdcp,
                **mac_feats,
                **rlc_feats,
                **pdcp_feats,
                **derived_feats,
                "meta_rate_kbps": meta_rate_kbps,
                "meta_pkt_len": meta_pkt_len,
                "meta_direction": meta_direction,
                **burst_feats
            }

            for col_name, val in row.items():
                if val is None or (isinstance(val, float) and math.isnan(val)) or val == "":
                    nan_counts[col_name] = nan_counts.get(col_name, 0) + 1

            run_rows.append(row)

    primary_profile = manifest_entries[0]["profile"] if manifest_entries else "unknown"
    dt_false_count = sum(1 for r in run_rows if r.get("b_dt_ok") is False)
    stats = {
        "run_name": run_name,
        "profile": primary_profile,
        "total_windows": len(windows),
        "total_rows": len(run_rows),
        "phase_counts": phase_counts,
        "counter_resets": counter_resets,
        "full_triple_windows": full_triple_windows,
        "triple_ratio": (full_triple_windows / len(windows) * 100) if windows else 0.0,
        "label_agree_counts": label_agree_counts,
        "nan_counts": nan_counts,
        "dt_false_count": dt_false_count
    }
    return run_rows, stats


def main():
    parser = argparse.ArgumentParser(
        description="Build labelled time-windowed dataset from FlexRIC + OAI runs."
    )
    parser.add_argument(
        "--run-dir",
        action="append",
        required=True,
        help="Path to run directory (can specify multiple times)"
    )
    parser.add_argument("--out", required=True, help="Output CSV path")
    parser.add_argument("--report", required=True, help="Output report TXT path")
    parser.add_argument("--window-s", type=float, default=1.0, help="Window length in seconds (default: 1.0)")
    args = parser.parse_args()

    run_dirs = []
    for rd in args.run_dir:
        if isinstance(rd, list):
            run_dirs.extend(rd)
        else:
            run_dirs.append(rd)

    all_rows = []
    run_stats_list = []

    for rdir in run_dirs:
        rows, stats = process_run(rdir, window_s=args.window_s)
        all_rows.extend(rows)
        run_stats_list.append(stats)

    # Write CSV
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
        writer.writeheader()
        for r in all_rows:
            formatted = {}
            for k, v in r.items():
                if isinstance(v, float):
                    formatted[k] = "" if math.isnan(v) else f"{v:.6g}"
                else:
                    formatted[k] = v
            writer.writerow(formatted)

    # Generate Report
    total_dt_false = sum(st['dt_false_count'] for st in run_stats_list)
    dt_false_pct = (total_dt_false / len(all_rows) * 100) if all_rows else 0.0

    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("BÁO CÁO TỔNG HỢP XỬ LÝ DATASET (build_dataset.py)")
    report_lines.append("=" * 80)
    report_lines.append(f"Số lượng run đã xử lý: {len(run_dirs)}")
    report_lines.append(f"Tổng số hàng (cửa sổ UE): {len(all_rows)}")
    report_lines.append(f"Kích thước cửa sổ: {args.window_s} giây")
    report_lines.append(f"Tổng số hàng có b_dt_ok = False: {total_dt_false}/{len(all_rows)} ({dt_false_pct:.2f}%)")
    report_lines.append(f"File CSV xuất ra: {args.out}")
    report_lines.append(f"File Báo cáo: {args.report}")
    report_lines.append("")

    report_lines.append("1. THỐNG KÊ CHI TIẾT THEO TỪNG RUN:")
    report_lines.append("-" * 80)

    for st in run_stats_list:
        report_lines.append(f"Run: {st['run_name']} (Profile: {st['profile']})")
        report_lines.append(f"  - Số cửa sổ: {st['total_windows']} (Tổng hàng UE: {st['total_rows']})")
        report_lines.append(f"  - Số cửa sổ theo phase: traffic = {st['phase_counts']['traffic']}, edge = {st['phase_counts']['edge']}")
        report_lines.append(f"  - Tỉ lệ ghép đủ MAC+RLC+PDCP: {st['full_triple_windows']}/{st['total_windows']} ({st['triple_ratio']:.2f}%)")
        report_lines.append(f"  - Số lần counter reset: {st['counter_resets']}")
        report_lines.append(f"  - b_dt_ok: False = {st['dt_false_count']}/{st['total_rows']} ({st['dt_false_count']/st['total_rows']*100:.2f}%)")
        agree_c = st['label_agree_counts']
        agree_pct = (agree_c['True'] / (agree_c['True'] + agree_c['False']) * 100) if (agree_c['True'] + agree_c['False']) > 0 else 0
        report_lines.append(f"  - label_agree: True = {agree_c['True']}, False = {agree_c['False']}, None = {agree_c['None']} (Độ khớp: {agree_pct:.1f}%)")

        nans = {k: v for k, v in st['nan_counts'].items() if v > 0}
        if nans:
            nan_summary = ", ".join([f"{k}: {v}" for k, v in sorted(nans.items(), key=lambda x: -x[1])[:8]])
            report_lines.append(f"  - Số NaN theo cột (top): {nan_summary}")
        else:
            report_lines.append("  - Số NaN theo cột: Không có")
        report_lines.append("")

    report_lines.append("2. BẢNG TRUNG BÌNH THEO PROFILE (PHASE = TRAFFIC):")
    report_lines.append("-" * 80)
    fmt_hdr = f"{'Profile':<10} {'dl_bytes_per_s':>16} {'ul_bytes_per_s':>16} {'dl_pkt_size':>14} {'ul_pkt_size':>14} {'d_dl_prb':>12} {'d_ul_prb':>12}"
    report_lines.append(fmt_hdr)
    report_lines.append("-" * len(fmt_hdr))

    for prof in ["embb", "urllc", "mmtc"]:
        prof_rows = [r for r in all_rows if r["profile"] == prof and r["phase"] == "traffic"]
        if not prof_rows:
            continue
        def get_mean(key):
            vals = [r[key] for r in prof_rows if not (isinstance(r[key], float) and math.isnan(r[key])) and r[key] != ""]
            return sum(vals) / len(vals) if vals else float("nan")

        dl_b = get_mean("dl_bytes_per_s")
        ul_b = get_mean("ul_bytes_per_s")
        dl_sz = get_mean("dl_mean_pkt_size")
        ul_sz = get_mean("ul_mean_pkt_size")
        dl_prb = get_mean("d_dl_aggr_prb")
        ul_prb = get_mean("d_ul_aggr_prb")

        report_lines.append(
            f"{prof:<10} {dl_b:>16.2f} {ul_b:>16.2f} {dl_sz:>14.2f} {ul_sz:>14.2f} {dl_prb:>12.2f} {ul_prb:>12.2f}"
        )
    report_lines.append("")

    report_lines.append("3. KIỂM SANITY: TỔNG d_txpdu_bytes_pdcp (TRAFFIC PHASE) SO VỚI traffic.txt:")
    report_lines.append("-" * 80)

    for st in run_stats_list:
        rdir = [d for d in run_dirs if os.path.basename(d) == st['run_name']][0]
        prof = st['profile']
        t_rows = [r for r in all_rows if r["run_dir"] == st["run_name"] and r["phase"] == "traffic"]
        all_run_rows = [r for r in all_rows if r["run_dir"] == st["run_name"]]

        sum_traffic_bytes = sum(r["d_txpdu_bytes_pdcp"] for r in t_rows if not math.isnan(r["d_txpdu_bytes_pdcp"]))
        sum_total_bytes = sum(r["d_txpdu_bytes_pdcp"] for r in all_run_rows if not math.isnan(r["d_txpdu_bytes_pdcp"]))

        target_bytes = 0.0
        traffic_info = "N/A"
        if prof == "embb":
            target_mb = 71.6
            target_bytes = target_mb * 1024 * 1024
            traffic_info = f"{target_mb:.1f} MBytes (iperf 60s)"
        elif prof == "urllc":
            target_mb = 2.15
            target_bytes = target_mb * 1024 * 1024
            traffic_info = f"{target_mb:.2f} MBytes (iperf 60s bidirectional)"
        elif prof == "mmtc":
            target_bytes = 60 * 64
            traffic_info = "60 packets * 64B (ping 60s)"

        diff_pct_traffic = ((sum_traffic_bytes - (target_bytes * 54.0 / 60.0)) / (target_bytes * 54.0 / 60.0) * 100) if target_bytes > 0 else 0
        diff_pct_total = ((sum_total_bytes - target_bytes) / target_bytes * 100) if target_bytes > 0 else 0

        report_lines.append(f"Profile {prof} ({st['run_name']}):")
        report_lines.append(f"  - Kì vọng trong traffic.txt: {traffic_info} (~{target_bytes:,.0f} bytes trong 60s)")
        report_lines.append(f"  - Tổng d_txpdu_bytes PDCP phase traffic (54s): {sum_traffic_bytes:,.0f} bytes ({sum_traffic_bytes/(1024*1024):.2f} MB)")
        report_lines.append(f"    -> So với kì vọng tỷ lệ 54s ({target_bytes*54/60:,.0f} B): lệch {diff_pct_traffic:+.2f}%")
        report_lines.append(f"  - Tổng d_txpdu_bytes PDCP toàn bộ run (70s): {sum_total_bytes:,.0f} bytes ({sum_total_bytes/(1024*1024):.2f} MB)")
        report_lines.append(f"    -> So với kì vọng 60s ({target_bytes:,.0f} B): lệch {diff_pct_total:+.2f}%")
        report_lines.append("")

    report_text = "\n".join(report_lines)

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(report_text)


if __name__ == "__main__":
    main()
