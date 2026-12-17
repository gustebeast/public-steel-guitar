"""Refill the pours round post-route copper and move stranded stitch vias.

    python3.12 cadkit/kicad.py elec/repair_planes.py elec/out/optical

The code is cadkit's (`cadkit/pcbflow/repair_planes.py`, shared with every project -- read it
there). This file keeps the project's old entry point and `import repair_planes` working.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cadkit.pcbflow._shim import forward  # noqa: E402

forward(__name__, "repair_planes")
