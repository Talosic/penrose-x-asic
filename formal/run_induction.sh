#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

git diff --exit-code d5ceec4 -- src info.yaml

E="$PWD/docs/verification/induction"
mkdir -p "$E"

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

python3 - "$T" <<'PY'
from pathlib import Path
import sys

core = Path("src/penrose_core.v").read_text()
properties = Path("formal/penrose_properties.sv").read_text()

assert core.count("endmodule") == 1

Path(sys.argv[1], "core_with_properties.sv").write_text(
    core.replace("endmodule", properties + "\nendmodule")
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

yosys-smtbmc \
    --presat -s z3 -t 40 \
    "$T/model.smt2" \
    | tee "$E/base_case.log"

yosys-smtbmc \
    -s z3 -i -t 12 \
    "$T/model.smt2" \
    | tee "$E/induction.log"

echo "=== FORMAL RESULTS ==="

grep 'Status:' "$E/base_case.log" "$E/induction.log"

