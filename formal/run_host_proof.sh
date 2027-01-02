#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
E="$PWD/docs/verification/host_proof"
mkdir -p "$E"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
python3 - "$T" <<'PY'
from pathlib import Path
import sys
for src,props,out in (
    ("src/project.v","formal/penrose_host_properties.sv","wrapper.sv"),
    ("src/penrose_core.v","formal/penrose_storage_properties.sv","core.sv")):
    s=Path(src).read_text()
    assert s.count("endmodule")==1
    Path(sys.argv[1],out).write_text(s.replace("endmodule",Path(props).read_text()+"\nendmodule"))
PY
yosys -Q -T -p "read_verilog -formal -sv test/penrose_icg_sim.v $T/wrapper.sv $T/core.sv formal/penrose_host_top.sv; prep -top penrose_host_top; flatten; memory_map; clk2fflogic; opt; write_smt2 -wires $T/model.smt2" | tee "$E/yosys.log"
yosys-smtbmc --presat -s z3 -t 32 --dump-vcd "$E/base_counterexample.vcd" "$T/model.smt2" | tee "$E/base_case.log"
yosys-smtbmc -s z3 -i -t 16 --dump-vcd "$E/induction_counterexample.vcd" "$T/model.smt2" | tee "$E/induction.log"
# Coverage of a complete 16-nibble write requires more steps than core opcode coverage.
yosys-smtbmc -c -s z3 -t 64 --dump-vcd "$E/cover%.vcd" "$T/model.smt2" | tee "$E/cover.log"
grep 'Status:' "$E"/base_case.log "$E"/induction.log "$E"/cover.log
echo "Reached cover statements:"
grep -c 'Reached cover statement' "$E/cover.log"
git diff --exit-code d5ceec4 -- src info.yaml
