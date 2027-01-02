
# Experimental SRAM physical implementation

The original PENROSE-X latch-based submission remains unchanged.

This candidate uses an IHP 64x64 SRAM macro with event-selective
descriptor retrieval.

The SRAM power-grid script is adapted from the Apache-2.0
implementation in PEmu, revision 0ef23261528b127ee51fba3d04820d202c7a0528, itself derived
from 2AMLogic's SRAM integration work.

Original source:
https://github.com/devanandanj/protocol-emulator-asic

Changes include macro placement, power strap pitch, spacing,
offset and external power-pin strap selection.

The geometric screening estimated 1.94 um minimum clearance.
Actual physical connectivity, DRC, LVS, timing and hosted
precheck must still be established.

The Penrose triangle-inspired floorplan remains optional
until an electrically valid physical implementation exists.
