#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
for cmd in yosys yosys-smtbmc z3; do
  if ! command -v "$cmd" >/dev/null; then
    echo "Missing $cmd: install/use a Yosys + Z3 formal environment, then rerun." >&2
    exit 2
  fi
done
E="$PWD/docs/verification/protocol_frontier/formal"
mkdir -p "$E"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
python3 - "$T" <<'PY'
from pathlib import Path
import sys
core=Path("src/penrose_core.v").read_text()
assert core.count("endmodule")==1
Path(sys.argv[1],"core_with_properties.sv").write_text(core.replace("endmodule",
    Path("formal/penrose_properties.sv").read_text()+"\nendmodule"))
PY
yosys -Q -T -p "read_verilog -formal -sv test/penrose_icg_sim.v $T/core_with_properties.sv formal/penrose_formal_top.sv; prep -top penrose_formal_top; flatten; memory_map; clk2fflogic; opt; write_smt2 -wires $T/model.smt2" | tee "$E/yosys.log"
# 40 global clock steps = approximately 20 rising edges.
yosys-smtbmc --presat -s z3 -t 40 --dump-vcd "$E/counterexample.vcd" "$T/model.smt2" | tee "$E/bounded.log"
# Cover is independent of the proof; do not report coverage unless it passes.
yosys-smtbmc -c -s z3 -t 40 --dump-vcd "$E/cover%.vcd" "$T/model.smt2" | tee "$E/cover.log"
echo "Formal commands completed. Review exact status, bounds and reached covers."
