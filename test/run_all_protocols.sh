#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 check_extension_programs.py
python3 check_stretch_programs.py
make COCOTB_TEST_MODULES=test,test_extension,test_protocol_stretch "$@"
python3 -m cocotb_tools.check_results results.xml
