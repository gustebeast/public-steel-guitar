# Pre-lay tools (optical board R2)

A small grid maze router (0.05 mm, rip-up) used to pre-lay copper that the board flow then takes
as declared copper (`elec/optical_board_prelaid.json`, read by `prelaid()` in `elec/optical_board.py`).
Written for the optical board: `maze2.py` holds its outline (`HX`, `HY`) and layer list.

Run from this folder. KiCad's python for `cudump.py` and `mazeapply.py`, plain python for the rest.

- `cudump.py <pcb> <cu.json>`: pads, tracks, vias in board frame.
- `maze3.py <cu.json> <out.json> [regex] [max_rips]`: lay whole nets, shortest span first.
  Environment: `MAZE_CS` (clearance + raster slack, 0.165 least), `MAZE_LOCK` (nets never taken up),
  `MAZE_PRIO` (json list laid first), `MAZE_SKIP`, `MAZE_WIDTHS`, `MAZE_TRY`,
  `MAZE_LAYERS` (add `In4.Cu` to use the +3V3A pour layer for short tracks).
- `maze2.py <cu.json> <jobs.json> <out.json> [max_rips]`: single connections; `"b": "plane"` drops a via.
- `mzpow.py`: maze3 on named nets at given widths (power nets).
- `mzmerge.py <cu> <pre> <out cu>`, `mzdiff.py <base cu> <final cu> <pre.json>`: apply / extract a pre-lay.
- `mazeapply.py <pcb> <pre.json>`: lay a pre-lay on a board (then run kicad-cli DRC).
- `mzcomp.py <cu> NET...`: pads per connected piece. `cuplot.py`: picture of a window.
- `ampeco.py`, `pieceeco.py`, `forcevia.py`: take nets up whole and re-lay them around a join.

The placement the copper was drawn on is `elec/optical_board_placement.json`; the intent holds it.

Later additions: `cleanjoin.py` (join a net's pieces only by paths that cross nothing, any length),
`localeco.py` (take up only the copper near a crossing), `stitchkeep.py` (copy the placed board's own
stub and ground via of named pads into the pre-lay and list them under `"stitched"`, which the
generator reads into `stitch_exceptions`). Use `MAZE_CS=0.19`: 0.165 fails the flow's pad check.
