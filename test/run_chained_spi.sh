#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
export PDK_ROOT="${PDK_ROOT:-$HOME/PENROSE-X/physical/pdk/IHP-Open-PDK}"
export PDK=ihp-sg13cmos5l
cmp research/signoff/final_submission/tt_submission/tt_um_pranav_maheshwaran_penrose_x.v test/gate_level_netlist.v
E="$PWD/docs/verification/chained_spi"
mkdir -p "$E"
(cd test && rm -f results.xml && make COCOTB_TEST_MODULES=test_spi_burst) | tee "$E/rtl.log"
cp test/results.xml "$E/rtl_results.xml"
(cd test && rm -f results.xml && make GATES=yes COCOTB_TEST_MODULES=test_spi_burst) | tee "$E/gatelevel.log"
cp test/results.xml "$E/gatelevel_results.xml"
python3 - "$E" <<'PY3'
from pathlib import Path
import sys,xml.etree.ElementTree as ET
p=Path(sys.argv[1])
for fn in ("rtl_results.xml","gatelevel_results.xml"):
    c=ET.parse(p/fn).findall(".//testcase")
    assert len(c)==1 and not any(x.find(k) is not None for x in c for k in ("failure","error","skipped")),fn
    print("PASS",fn,"1/1")
PY3
(cd "$E" && shasum -a 256 *.log *.xml > SHA256SUMS.txt && shasum -a 256 -c SHA256SUMS.txt)
git diff --exit-code d5ceec4 -- src info.yaml
