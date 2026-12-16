#!/bin/bash
# global.sh <cu.json with the pairs' copper>: the rest of the board: end chips' pin escapes, short links, plane vias, buses, rails
S0=/c/Users/gus/AppData/Local/Temp/claude/d7c5053f615b294d/11eba392-9443-4a32-bb35-73391c2d652f/scratchpad; cd $S0
export MAZE_VIA=0.45 MAZE_HOLD=1 MAZE_LOCK_PREFIX=TIA_IN MAZE_EDGE=0.22 MAZE_HX=8.13 MAZE_LAYERS=F.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,B.Cu MAZE_CS=0.19 MAZE_LOCK="GND,+3V3A"
b=nw/$(basename $1 .json); R=${RIPS:-6}; k=0; cur=$1
mg() { python3.12 mzmerge.py ${cur} ${b}_g$k.json ${b}_s$k.json; cur=${b}_s$k.json; }
esc() { k=$((k+1)); python3.12 nw/pinjobs.py ${cur} ${b}_pj.json "$1" "$2" | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json ${3:-0} 2>&1 | tail -1; mg; }
sig() { k=$((k+1)); MAZE_SKIP='^(GND|\+3V3A)$' MAZE_MAXSPAN=${3:-999} python3.12 maze3.py ${cur} ${b}_g$k.json "$1" $2 2>&1 | tail -1 | cut -c1-700; mg; }
SIGS='^(?!(V_LED|LED_ROW|\+5V|\+5V_A|\+3V3D|MID)$)'
esc '^(U4|U5|U6|U8|U9|U11|R[3-6]\d|R42|C\d\d?\d?|Q1|J4|TP2\d)$' '^(?!(GND|\+3V3A|LED_DAC|LED_ADJ|LED_EN|I2C2_SCL)$).+' 4
sig '^(EMIT_EN\d+|I2C2_S..|LED_EN|SHDNZ|ADC_S..\d|LED_ADJ|SAI_.*|MID_RAW|LED_DAC.*)$' 6
unset MAZE_HOLD
sig "$SIGS" 0 6
for pl in GND +3V3A; do k=$((k+1)); python3.12 planejobs.py ${cur} ${b}_pj.json $pl | tail -1; python3.12 maze2.py ${cur} ${b}_pj.json ${b}_g$k.json 0 2>&1 | tail -1; mg; done
sig '^(TIA_|DRAIN_|LED_K|LED_A|ADC\d_)' $R
sig "$SIGS" $R
k=$((k+1)); python3.12 mzpow.py ${cur} ${b}_g$k.json $R LED_ROW=0.4 V_LED=0.45 +5V=0.3 +5V_A=0.3 +3V3D=0.2 MID=0.2 2>&1 | tail -1; mg
sig "." $R
cp ${cur} ${b}_fin.json; python3.12 viascan.py ${b}_fin.json | tail -1
