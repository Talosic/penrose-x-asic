#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
export PDK_ROOT="${PDK_ROOT:-$HOME/PENROSE-X/physical/pdk/IHP-Open-PDK}"
export PDK=ihp-sg13cmos5l
cmp research/signoff/final_submission/tt_submission/tt_um_pranav_maheshwaran_penrose_x.v test/gate_level_netlist.v
E="$PWD/docs/verification/performance_envelope"
mkdir -p "$E"
for MODE in rtl gatelevel; do
    GATES=no
    if [ "$MODE" = gatelevel ]; then GATES=yes; fi
    (cd test && rm -f results.xml && make GATES="$GATES" COCOTB_TEST_MODULES=test_performance_envelope) | tee "$E/$MODE.log"
    cp test/results.xml "$E/${MODE}_results.xml"
done
python3 - "$E" <<'PY'
import sys, re, csv, hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
e=Path(sys.argv[1])
readings={}
for mode in ("rtl","gatelevel"):
    cases=ET.parse(e/f"{mode}_results.xml").findall(".//testcase")
    assert len(cases)==3 and not any(c.find(k) is not None for c in cases for k in ("failure","error","skipped")),mode
    rows=[line.split("PERF,",1)[1].strip().split(",") for line in (e/f"{mode}.log").read_text().splitlines() if "PERF," in line]
    assert len(rows)==16, (mode,len(rows))
    readings[mode]=rows
    print("PASS",mode,"3/3; 16 measurements")
assert readings["rtl"]==readings["gatelevel"],"RTL/GL measurement mismatch; investigate instead of claiming agreement"
print("PASS: RTL and functional gate-level measurements agree")
headers={
    "HOST_LOAD":["descriptors","host_records","load_cycles"],
    "TOGGLE":["half_period_cycles","observed_edges","logical_frequency_hz"],
    "UART_TX":["bit_period_cycles","payloads","logical_bit_rate_bps","load_cycles","first_pin_min_cycles","first_pin_max_cycles","transaction_min_cycles","transaction_max_cycles"]
}
for metric,cols in headers.items():
    with (e/(metric.lower()+".csv")).open("w",newline="") as f:
        w=csv.writer(f); w.writerow(cols)
        w.writerows(row[1:] for row in readings["rtl"] if row[0]==metric)
files=sorted(p for p in e.iterdir() if p.is_file() and p.name!="SHA256SUMS.txt")
(e/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
PY
(cd "$E" && shasum -a 256 -c SHA256SUMS.txt)
git diff --exit-code d5ceec4 -- src info.yaml
echo "PASS: frozen ASIC unchanged"
