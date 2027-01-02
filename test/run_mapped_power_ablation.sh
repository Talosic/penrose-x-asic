#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
ROOT="$(cd .. && pwd)"
PDK="$ROOT/physical/pdk/IHP-Open-PDK/ihp-sg13cmos5l"
LIB="$PDK/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib"
MODELS="$PDK/libs.ref/sg13cmos5l_stdcell/verilog"
W="$PWD/research/mapped_ablation"
E="$PWD/docs/verification/mapped_ablation"
mkdir -p "$W" "$E"
test -f "$LIB"
# Require a unique technology LEF; override with a full path if needed.
TECH="${TECH_LEF:-$(find "$PDK" -name 'sg13cmos5l_tech.lef' | sed -n '1p')}"
if [ -z "$TECH" ]; then
    CANDIDATES="$(find "$PDK" -name '*tech*.lef')"
    if [ "$(printf '%s\n' "$CANDIDATES" | grep -c . || true)" = 1 ]; then
        TECH="$CANDIDATES"
    fi
fi
CELL="${CELL_LEF:-$(find "$PDK/libs.ref/sg13cmos5l_stdcell" -name 'sg13cmos5l_stdcell.lef' | sed -n '1p')}"
if [ ! -f "$TECH" ] || [ ! -f "$CELL" ]; then
    echo "Cannot resolve LEFs. Available candidates:"
    find "$PDK" -name '*.lef'
    echo "Set TECH_LEF and CELL_LEF to compatible full paths within $ROOT and rerun."
    exit 2
fi
case "$TECH" in "$ROOT"/*) ;; *) echo "TECH_LEF must be below $ROOT"; exit 2;; esac
case "$CELL" in "$ROOT"/*) ;; *) echo "CELL_LEF must be below $ROOT"; exit 2;; esac
docker info >/dev/null
echo "TECH=$TECH"
echo "CELL=$CELL"
shasum -a 256 "$LIB" "$TECH" "$CELL" > "$E/library_hashes.txt"
python3 test/build_clock_ablation.py "$W"
python3 test/prepare_mapped_ablation.py "$W"
for M in root busy event; do
    yosys -Q -T -p "
read_liberty -lib $LIB;
read_verilog $W/$M.v;
synth -top wrapper_$M -flatten -noabc;
techmap -map $W/latch_map.v;
dfflibmap -liberty $LIB;
abc -liberty $LIB;
clean;
check -assert;
select -assert-none t:\$_DLATCH_* t:\$_DFF* t:\$_SDFF*;
stat -liberty $LIB;
write_verilog -noattr $W/${M}_mapped.v;
" > "$E/synth_$M.log" 2>&1 || { tail -60 "$E/synth_$M.log"; exit 1; }
    grep 'Chip area' "$E/synth_$M.log" || true
done
# Same cell model family as the Tiny Tapeout functional gate-level simulation.
MODEL_FILES=("$MODELS/sg13cmos5l_stdcell.v")
for UDP in "$MODELS/sg13cmos5l_udp.v" "$MODELS/sg13cmos5l_stdcell_udp.v"; do
    if [ -f "$UDP" ]; then
        MODEL_FILES=("$UDP" "${MODEL_FILES[@]}")
        break
    fi
done
(
cd "$W"
rm -f mapped_activity.vcd
iverilog -g2012 -DFUNCTIONAL -DSIM -s tb_clock_ablation -I "$W" -o mapped.vvp \
    "${MODEL_FILES[@]}" root_mapped.v busy_mapped.v event_mapped.v mapped_tb.v
vvp mapped.vvp | tee "$E/mapped_sim.log"
)
grep -q '^PASS external cycle comparisons: 5291$' "$E/mapped_sim.log"
python3 test/slice_mapped_vcd.py "$W/mapped_activity.vcd" "$E/mapped_sim.log" "$W"
# Use the established ORFS Docker image, but target the user's CMOS5L PDK.
# Paths relative to the mounted project root.
for M in root busy event; do
  case "$M" in root) S=r;; busy) S=b;; event) S=e;; esac
  for P in uart_16_transactions idle_1000 external_wait_1000; do
    echo "=== POWER $M / $P ==="
    docker run --rm --platform linux/amd64 -v "$ROOT:/work" --entrypoint bash \
      -e TECH_LEF="/work/${TECH#$ROOT/}" -e CELL_LEF="/work/${CELL#$ROOT/}" \
      -e LIBERTY="/work/${LIB#$ROOT/}" -e NETLIST="/work/asic/research/mapped_ablation/${M}_mapped.v" \
      -e TOP="wrapper_$M" -e SCOPE="tb_clock_ablation/$S" \
      -e VCD="/work/asic/research/mapped_ablation/$P.vcd" openroad/orfs:latest -lc \
      'source /OpenROAD-flow-scripts/env.sh; openroad -exit /work/asic/test/mapped_power_ablation.tcl' \
      > "$E/power_${M}_${P}.log" 2>&1 || { tail -70 "$E/power_${M}_${P}.log"; exit 1; }
    grep -Ei 'annotated|^Total' "$E/power_${M}_${P}.log" || true
  done
done
echo "Review activity annotation and power reports before claiming comparisons."
git diff --exit-code d5ceec4 -- src info.yaml
