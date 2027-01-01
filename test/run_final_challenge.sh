#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
command -v cocotb-config >/dev/null
export PDK_ROOT="${PDK_ROOT:-$HOME/PENROSE-X/physical/pdk/IHP-Open-PDK}"
export PDK=ihp-sg13cmos5l
NETLIST=research/signoff/final_submission/tt_submission/tt_um_pranav_maheshwaran_penrose_x.v
test -f "$NETLIST"
cmp "$NETLIST" test/gate_level_netlist.v
E="$PWD/docs/verification/final_challenge"
mkdir -p "$E"
python3 test/test_final_challenge.py | tee "$E/corpus.txt"
(cd test && rm -f results.xml && make COCOTB_TEST_MODULES=test_final_challenge)
cp test/results.xml "$E/rtl_results.xml"
(cd test && rm -f results.xml && make GATES=yes COCOTB_TEST_MODULES=test_final_challenge)
cp test/results.xml "$E/gatelevel_results.xml"
python3 - "$E" <<'PY'
import sys, pathlib, xml.etree.ElementTree as ET
p = pathlib.Path(sys.argv[1])
for name in ('rtl_results.xml','gatelevel_results.xml'):
    tests=ET.parse(p/name).findall('.//testcase')
    assert len(tests)==3 and not any(t.find(k) is not None for t in tests
        for k in ('failure','error','skipped')), name
    print(f'PASS {name}: 3/3 suites')
PY
(cd "$E" && shasum -a 256 corpus.txt rtl_results.xml gatelevel_results.xml > SHA256SUMS.txt)
echo "Challenge evidence saved; no commit or push performed."
