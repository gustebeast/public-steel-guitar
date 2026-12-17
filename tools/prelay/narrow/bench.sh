#!/bin/bash
# bench.sh <name>: placement table (narrow_place.py) -> pads -> the middle pair's cell -> route it
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; W=/c/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-bronner
cd $W; python3.12 tools/prelay/narrow_place.py $S0/bb/ob142 --dump $S0/nw/np.json | head -4 | cut -c1-150
cd $S0; cp $W/tools/prelay/cell_pre.py nw/; python3.12 nw/tab2cu.py nw/np.json bb/ob142 nw/t_$1.json; python3.12 nw/paircut.py nw/t_$1.json 2 nw/$1.json; ./nw/pair.sh nw/$1.json 2>&1 | cut -c1-400
