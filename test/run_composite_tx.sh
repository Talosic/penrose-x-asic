#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
export PDK_ROOT="${PDK_ROOT:-$HOME/PENROSE-X/physical/pdk/IHP-Open-PDK}"
export PDK=ihp-sg13cmos5l
cmp research/signoff/final_submission/tt_submission/tt_um_pranav_maheshwaran_penrose_x.v test/gate_level_netlist.v
E="$PWD/docs/verification/protocol_composition"
mkdir -p "$E"
for MODE in rtl gatelevel; do
    GATES=no
    if [ "$MODE" = gatelevel ]; then GATES=yes; fi
    (cd test && rm -f results.xml && make GATES="$GATES" COCOTB_TEST_MODULES=test_composite_tx) | tee "$E/$MODE.log"
    cp test/results.xml "$E/${MODE}_results.xml"
done
python3 - "$E" <<'PY'
import sys,hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
p=Path(sys.argv[1]);rows=[]
for m in ("rtl","gatelevel"):
    c=ET.parse(p/f"{m}_results.xml").findall(".//testcase")
    assert len(c)==1 and not any(c[0].find(k) is not None for k in ("failure","error","skipped"))
    lines=[line.split("COMPOSITION,")[1].strip() for line in (p/f"{m}.log").read_text().splitlines() if "COMPOSITION," in line]
    assert len(lines)==1
    rows.append(lines[0])
assert rows[0]==rows[1]
print("PASS matched composition results:",rows[0])
(p/"summary.csv").write_text("cases,cycle_samples,spi_rising_edges,min_descriptors,max_descriptors\n"+rows[0]+"\n")
files=sorted(x for x in p.iterdir() if x.is_file() and x.name!="SHA256SUMS.txt")
(p/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.name}\n" for x in files))
PY
(cd "$E" && shasum -a 256 -c SHA256SUMS.txt)
git diff --exit-code d5ceec4 -- src info.yaml
echo "PASS: frozen hardware unchanged"
