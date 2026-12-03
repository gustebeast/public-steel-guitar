"""trunks.py <cu in> <cu out> [bench]: the long nets of the narrow optical board as straight lanes in a via-free
corridor along the +X edge (s 8.7..10.3, over the endplate; vias stay at s <= 8.2), five lanes a layer at 0.35 (the maze's clearance).
The innermost lane of a layer is the only one a cell can tap, so: rails innermost (LED_ROW In2, V_LED In3, +3V3D
B.Cu), through nets outside them, and the ten emitter enables as two rivers (In4: 10..6, In5: 5..1, nearest the
expander innermost; a lane ends at its string, the next one steps in past it).
bench: the cell's length, the lanes that are not the cell's own as blockers (net LANE<n>)."""
import json,sys
d=json.load(open(sys.argv[1])); C=2.37; B=len(sys.argv)>3
X=[8.8,9.15,9.5,9.85,10.2]
P={(p[0],p[1]):p for p in d["pads"]}
ey=lambda i: P[("R%d"%(10+i),"1")][3][1] if ("R%d"%(10+i),"1") in P else 0.0
L=[("LED_ROW","In2.Cu",8.875,0.3,-44.3,54.0),("V_LED","In3.Cu",8.875,0.3,-54.4,54.3),
   # through nets: an outer lane runs further than the one inside it at BOTH ends, or it cannot be reached
   # converter bus 0 from the switch (+Y end) past pair 1 (bus 1, beside the switch) to pair 2's cell edge
   ("ADC_SCL0","F.Cu",X[3],0.15,20.6,48.1),("ADC_SDA0","F.Cu",X[4],0.15,20.1,48.7),
   ("+3V3D","B.Cu",X[0],0.2,-49.0,41.0),("LED_EN","B.Cu",X[2],0.15,-51.4,45.0),
   ("I2C2_SCL","B.Cu",X[3],0.15,-55.3,50.0),("I2C2_SDA","B.Cu",X[4],0.15,-55.8,50.6)]
for j,i in enumerate((10,9,8,7,6)): L.append(("EMIT_EN%d"%i,"In4.Cu",X[j],0.15,-50.0-0.5*j,ey(i)))
for j,i in enumerate((5,4,3,2,1)): L.append(("EMIT_EN%d"%i,"In5.Cu",X[j],0.15,-50.0-0.5*j,ey(i)))
for n,(net,lay,s,w,y0,y1) in enumerate(L):
    if B:
        y0,y1=-14.6,14.6
        if net not in("LED_ROW","V_LED","+3V3D"): net="LANE%d"%n
    d["tracks"].append([net,lay,[round(s-C,4),y0],[round(s-C,4),y1],w])
if not B and ("R10","1") in P:      # string 10's ballast sits over the corridor: a via in its supply pad, onto the lane under it
    # (6+ layer boards come with filled and capped vias)
    d["vias"].append(["V_LED",[round(8.875-C,4),-54.3],0.6])
json.dump(d,open(sys.argv[2],"w")); print(len(L),"lanes")
