#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
export PDK_ROOT="${PDK_ROOT:-$HOME/PENROSE-X/physical/pdk/IHP-Open-PDK}"
export PDK=ihp-sg13cmos5l
cmp research/signoff/final_submission/tt_submission/tt_um_pranav_maheshwaran_penrose_x.v test/gate_level_netlist.v
E="$PWD/docs/verification/graph_optimizer"
mkdir -p "$E"
python3 test/check_graph_optimizer.py | tee "$E/compiler_checks.txt"
(cd test && rm -f results.xml && make COCOTB_TEST_MODULES=test_graph_optimizer) | tee "$E/rtl.log"
cp test/results.xml "$E/rtl_results.xml"
(cd test && rm -f results.xml && make GATES=yes COCOTB_TEST_MODULES=test_graph_optimizer) | tee "$E/gatelevel.log"
cp test/results.xml "$E/gatelevel_results.xml"
python3 - "$E" <<'PY'
import sys,pathlib,xml.etree.ElementTree as ET
p=pathlib.Path(sys.argv[1])
for name in ("rtl_results.xml","gatelevel_results.xml"):
    cases=ET.parse(p/name).findall(".//testcase")
    assert len(cases)==1 and not any(t.find(k) is not None for t in cases for k in ("failure","error","skipped")),name
    print(f"PASS {name}: 1/1")
PY
(cd "$E" && shasum -a 256 compiler_checks.txt rtl.log gatelevel.log rtl_results.xml gatelevel_results.xml > SHA256SUMS.txt && shasum -a 256 -c SHA256SUMS.txt)
echo "Evidence saved. No commit or push performed."
