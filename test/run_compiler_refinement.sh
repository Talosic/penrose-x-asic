#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --exit-code d5ceec4 -- src info.yaml
E="$PWD/docs/verification/compiler_refinement"
mkdir -p "$E"
python3 test/check_compiler_refinement.py | tee "$E/checks.log"
python3 - "$E" <<'PY'
from pathlib import Path
import sys, hashlib
e=Path(sys.argv[1])
files=["src/penrose_core.v","src/project.v","software/protocol_optimize.py",
       "software/protocol_compile.py","software/assemble.py",
       "software/verify_firmware_image.py","test/check_graph_optimizer.py",
       "test/check_compiler_refinement.py","test/run_compiler_refinement.sh"]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
(e/"source_hashes.txt").write_text("".join(f"{digest(Path(p))}  {p}\n" for p in files))
(e/"SHA256SUMS.txt").write_text("".join(f"{digest(e/p)}  {p}\n" for p in ("checks.log","source_hashes.txt")))
PY
(cd "$E" && shasum -a 256 -c SHA256SUMS.txt)
git diff --exit-code d5ceec4 -- src info.yaml
echo "PASS: frozen hardware unchanged; no commit or push performed"
