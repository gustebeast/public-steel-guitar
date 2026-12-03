#!/bin/bash
# pair.sh <pair cu.json> : route one converter pair's own nets on the bench (strings 5, 6 and converter 3)
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; cd $S0
export MAZE_EDGE=0.22 MAZE_HX=8.13 MAZE_HY=14.6 MAZE_LAYERS=F.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,B.Cu MAZE_CS=0.19 MAZE_LOCK="GND,+3V3A"
b=nw/$(basename $1 .json); R=${RIPS:-6}; k=0
LOC='^(TIA_(IN|OUT)_[56][AB]|DRAIN_[SG]_[56][AB]|LED_K[56]|ADC3_.*)$'
mg() { py -3.12 mzmerge.py ${cur} ${b}_g$k.json ${b}_s$k.json; cur=${b}_s$k.json; py -3.12 nw/ghost.py $B0 ${cur} ${cur} add > /dev/null; }
esc() { k=$((k+1)); py -3.12 nw/pinjobs.py ${cur} ${b}_pj.json "$1" "$2" | tail -1; py -3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json ${3:-0} 2>&1 | tail -1; mg; }
sig() { k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_MAXSPAN=${3:-999} py -3.12 maze3.py ${cur} ${b}_g$k.json "$1" $2 2>&1 | tail -1 | cut -c1-500; mg; }
B0=$1; py -3.12 nw/cell_pre.py $1 ${b}_p.json U16,D5,D6; cur=${b}_p.json; py -3.12 nw/ghost.py $B0 ${cur} ${cur} add
esc '^(U25|U26)$' '^(TIA_|MID)'
sig '^TIA_IN_[56]' 0
esc '^U16$' '^(ADC_S|SHDNZ)'
esc '^U16$' '^(I2C|SAI_|SHDNZ|ADC_S|\+3V3D|STRAP.*)'
esc '^(Q1[56]|R1[56]|PD[56][AB]?|U2[56]|Rg[56][AB])$' '^(EMIT_EN[56]|MID|DRAIN_G_[56][AB])$'
k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_WIDTHS='LED_ROW=0.3,V_LED=0.3,+3V3D=0.2' py -3.12 maze3.py ${cur} ${b}_g$k.json '^(LED_ROW|V_LED|\+3V3D)$' 4 2>&1 | tail -1 | cut -c1-300; mg
sig "$LOC" 0 6
sig '^(SHDNZ|SAI_FS|SAI_SCK|ADC_S[CD][LA]0)$' 4
for pl in GND +3V3A; do k=$((k+1)); py -3.12 planejobs.py ${cur} ${b}_pj.json $pl | tail -1; py -3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
sig "$LOC" $R
sig "$LOC" 2
py -3.12 nw/ghost.py $B0 ${cur} ${cur} drop
cp ${cur} ${b}_fin.json; py -3.12 viascan.py ${b}_fin.json | tail -1
