#!/bin/bash
# pair.sh <pair cu.json> : route one converter pair's own nets on the bench (strings 5, 6 and converter 3)
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; cd $S0
export PLANE_YMAX=9.37 MAZE_VIA=0.45 MAZE_LOCK_PREFIX=TIA_IN MAZE_EDGE=0.22 MAZE_HX=8.13 MAZE_HY=14.6 MAZE_LAYERS=F.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,B.Cu MAZE_CS=0.19 MAZE_LOCK="GND,+3V3A"
b=nw/$(basename $1 .json); R=${RIPS:-6}; k=0
LOC='^(TIA_(IN|OUT)_[56][AB]|DRAIN_[SG]_[56][AB]|LED_[KA][56]|EMIT_EN[56]|ADC3_.*)$'
mg() { python3.12 mzmerge.py ${cur} ${b}_g$k.json ${b}_s$k.json; cur=${b}_s$k.json; python3.12 nw/ghost.py $B0 ${cur} ${cur} add > /dev/null; python3.12 nw/fence.py ${cur} add; }
esc() { k=$((k+1)); python3.12 nw/pinjobs.py ${cur} ${b}_pj.json "$1" "$2" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json ${3:-0} 2>&1 | tail -1; mg; }
sig() { k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_MAXSPAN=${3:-999} python3.12 maze3.py ${cur} ${b}_g$k.json "$1" $2 2>&1 | tail -1 | cut -c1-500; mg; }
B0=$1; python3.12 nw/cell_pre.py $1 ${b}_p.json U16,D5,D6; cur=${b}_p.json; python3.12 nw/ghost.py $B0 ${cur} ${cur} add; python3.12 nw/fence.py ${cur} add
for pl in +3V3A; do k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json $pl "^Qd" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
esc '^(U25|U26)$' '^(TIA_|MID)'
sig '^TIA_IN_[56]' 0
esc '^U16$' '^(SAI_|\+3V3D)'
for bn in ADC_SCL0 ADC_SDA0 SHDNZ SAI_FS SAI_SCK; do sig "^$bn\$" 0; done    # one a step: the mirror must see each before the next
esc '^(Q1[56]|R1[56]|PD[56][AB]?|U2[56])$' '^(EMIT_EN[56]|MID)$'
sig '^(DRAIN_G|TIA_OUT)_[56][AB]$' 2
for rn in V_LED LED_ROW '\+3V3D'; do k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_WIDTHS='LED_ROW=0.3,V_LED=0.3,+3V3D=0.2' python3.12 maze3.py ${cur} ${b}_g$k.json "^$rn\$" 4 2>&1 | tail -1 | cut -c1-300; mg; done
for pl in GND +3V3A; do k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json $pl "^(U|Cd|Cs|Cm|Ci|Qd|C[0-9])" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
sig "$LOC" 0 6
for pl in GND +3V3A; do k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json $pl | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
sig "$LOC|^(ADC_SCL0|ADC_SDA0|SHDNZ|SAI_FS|SAI_SCK)\$" $R
sig "$LOC|^(ADC_SCL0|ADC_SDA0|SHDNZ|SAI_FS|SAI_SCK)\$" 2
for rn in V_LED LED_ROW '\+3V3D'; do k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_WIDTHS='LED_ROW=0.3,V_LED=0.3,+3V3D=0.2' python3.12 maze3.py ${cur} ${b}_g$k.json "^$rn\$" 4 2>&1 | tail -1 | cut -c1-300; mg; done
python3.12 nw/ghost.py $B0 ${cur} ${cur} drop; python3.12 nw/fence.py ${cur} drop
cp ${cur} ${b}_fin.json; python3.12 viascan.py ${b}_fin.json | tail -1
