#!/bin/bash
# requal.sh: regenerate the notes, patch manual / alternates / order options into ob185 and elec/out, re-run quality in ob185
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; W=/c/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-bronner; D=$S0/bb/ob185
source $S0/bb/env.sh; export PCBFLOW_PROJECT="$(cygpath -w $W/elec)"; cd $W
OPTICAL_BOARD_OUT=$S0/bb/notes1 python3.12 elec/optical_board.py 2>&1 | tail -1
for t in "$D" "$W/elec/out"; do python3.12 $S0/patch_notes.py "$(cygpath -w $S0/bb/notes1/optical_board.board.json)" "$(cygpath -w $t/optical_board.board.json)"; done
"$KPY" elec/fab.py optical_board 2>&1 | grep -c "LOOK AT"
mkdir -p $D/fab; cp elec/out/fab/optical_board.fab.json $D/fab/; cp elec/out/optical_board.order.json $D/
cd cadkit/pcbflow; python3.12 -c "import build_stamp; build_stamp.restamp(r'$(cygpath -w $D/optical_board)','notes')"
"$KPY" quality.py --brief "$(cygpath -w $D/optical_board)" 2>&1 | grep -v "image handler" | grep "FAIL\|OPEN\|STALE\|quality" | cut -c1-260
cp $D/optical_board.quality.json $D/optical_board.build.json $W/elec/out/ 2>/dev/null; ls $D | grep -i "quality"
