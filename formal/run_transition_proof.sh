#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

git diff --exit-code d5ceec4 -- src info.yaml

E="$PWD/docs/verification/transition_proof"
mkdir -p "$E"

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

python3 - "$T" <<'PY'
from pathlib import Path
import sys

core = Path("src/penrose_core.v").read_text()
props = Path("formal/penrose_transition_properties.sv").read_text()

assert core.count("endmodule") == 1

Path(sys.argv[1], "core_with_properties.sv").write_text(
    core.replace("endmodule", props + "\nendmodule")
)
PY

yosys -Q -T -p "
read_verilog -formal -sv \
test/penrose_icg_sim.v \
$T/core_with_properties.sv \
formal/penrose_formal_top.sv
prep -top penrose_formal_top
flatten
memory_map
clk2fflogic
opt
write_smt2 -wires $T/model.smt2
" | tee "$E/yosys.log"

yosys-smtbmc --presat -s z3 -t 24 \
    --dump-vcd "$E/base_counterexample.vcd" \
    "$T/model.smt2" | tee "$E/base_case.log"

yosys-smtbmc -s z3 -i -t 12 \
    --dump-vcd "$E/induction_counterexample.vcd" \
    "$T/model.smt2" | tee "$E/induction.log"

yosys-smtbmc -c -s z3 -t 24 \
    --dump-vcd "$E/cover%.vcd" \
    "$T/model.smt2" | tee "$E/cover.log"

echo "=== FINAL RESULTS ==="

grep 'Status:' "$E"/*.log

echo "Reached coverage targets:"
grep -c 'Reached cover statement' "$E/cover.log"

git diff --exit-code d5ceec4 -- src info.yaml

