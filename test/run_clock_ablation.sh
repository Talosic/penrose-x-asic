#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
E="$PWD/docs/verification/clock_ablation"
mkdir -p "$E"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
python3 test/build_clock_ablation.py "$T"
iverilog -g2012 -s tb_clock_ablation -I "$T" -o "$T/ablation.vvp" \
  test/penrose_icg_sim.v "$T/root.v" "$T/busy.v" "$T/event.v" test/tb_clock_ablation.v
vvp "$T/ablation.vvp" | tee "$E/simulation.log"
python3 - "$E" <<'PY'
import csv,sys
from pathlib import Path
p=Path(sys.argv[1])
lines=(p/"simulation.log").read_text().splitlines()
assert any(x.startswith("PASS external cycle comparisons:") for x in lines)
rows=[x.split(",")[1:] for x in lines if x.startswith("ACTIVITY,")]
assert len(rows)==6
with (p/"clock_edges.csv").open("w") as f:
    w=csv.writer(f)
    w.writerow(["window","root_cycles","root_ctrl","root_timer","busy_ctrl","busy_timer","event_ctrl","event_timer",
                "event_vs_root_edge_reduction_pct","event_vs_busy_edge_reduction_pct"])
    for name,*v in rows:
        cycles,rc,rt,bc,bt,ec,et=map(int,v)
        assert rc==rt==cycles
        assert 0<=ec<=bc<=rc and 0<=et<=bt<=rt
        a=100*(1-(ec+et)/(rc+rt))
        b="" if bc+bt==0 else f"{100*(1-(ec+et)/(bc+bt)):.3f}"
        w.writerow([name,*v,f"{a:.3f}",b])
        print(f"{name}: event-clock edges {ec+et}/{rc+rt} root, {ec+et}/{bc+bt} busy")
print("PASS: matched external traces, clock-edge activity comparison (not power)")
PY
(cd "$E" && shasum -a 256 simulation.log clock_edges.csv > SHA256SUMS.txt && shasum -a 256 -c SHA256SUMS.txt)
git diff --exit-code d5ceec4 -- src info.yaml
