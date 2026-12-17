#!/bin/bash
# pair.sh <pair cu.json> : route one converter pair's own nets on the bench (strings 5, 6 and converter 3)
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; cd $S0
export MAZE_VIA=0.45 MAZE_LOCK_PREFIX=TIA_IN MAZE_EDGE=0.22 MAZE_HX=8.13 MAZE_HY=14.6 MAZE_LAYERS=F.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,B.Cu MAZE_CS=0.19 MAZE_LOCK="GND,+3V3A"
b=nw/$(basename $1 .json); R=${RIPS:-6}; k=0
LOC='^(TIA_(IN|OUT)_(9|10)[AB]|DRAIN_[SG]_(9|10)[AB]|LED_[KA](9|10)|ADC5_.*)$'
mg() { python3.12 mzmerge.py ${cur} ${b}_g$k.json ${b}_s$k.json; cur=${b}_s$k.json; }
esc() { k=$((k+1)); python3.12 nw/pinjobs.py ${cur} ${b}_pj.json "$1" "$2" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json ${3:-0} 2>&1 | tail -1; mg; }
sig() { k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_MAXSPAN=${3:-999} python3.12 maze3.py ${cur} ${b}_g$k.json "$1" $2 2>&1 | tail -1 | cut -c1-500; mg; }
python3.12 nw/cell_pre.py $1 ${b}_p.json U18,D9,D10,U3; cur=${b}_p.json
sig '^(EMIT_EN\d+|I2C2_S..|LED_EN)$' 6
k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json +3V3A "^Qd" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg
sig '^(LED_K10|DRAIN_G_10[AB]|LED_A10)$' 0
esc '^(C14|PD10A)$' '^(.3V3D|MID)$'
esc '^(U29|U30)$' '^(TIA_|MID)'
sig '^TIA_IN_(9|10)' 0
esc '^U18$' '^(SAI_|\+3V3D)'
sig "$LOC|^(\+3V3D)$" 0 6
sig '^(SHDNZ|ADC_S..0|SAI_.*)$' 6
esc '^(Q19|Q20|R19|R20|PD(9|10)[AB]?|U29|U30)$' '^(EMIT_EN(9|10)|MID)$'
k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_WIDTHS='LED_ROW=0.3,V_LED=0.3,+3V3D=0.2' python3.12 maze3.py ${cur} ${b}_g$k.json '^(LED_ROW|V_LED|\+3V3D)$' 4 2>&1 | tail -1 | cut -c1-300; mg
sig "$LOC" 0 6
for pl in GND +3V3A; do k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json $pl | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
sig "$LOC" $R
sig "$LOC" 2
cp ${cur} ${b}_fin.json; python3.12 viascan.py ${b}_fin.json | tail -1
