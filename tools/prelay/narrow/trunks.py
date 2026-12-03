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
if not B and all((r,n) in P for r in("R60","R61","R62","R63") for n in "12") and ("U5","1") in P and ("U4","3") in P:
    # the emitter rail's set resistors stand on top over the ribbon header's lands (no via sites there): their
    # links by hand on F.Cu -- the feedback node R60.2 - R62.2 - R61.1 - U4.3, the DAC's output up the middle of
    # U5 to R62.1, and the enable pull-down's one via in the gap beside it
    q=lambda r,n:(P[(r,n)][3][0],P[(r,n)][3][1]); o=lambda p,dx,dy:[round(p[0]+dx,4),round(p[1]+dy,4)]
    def T(net,pts):
        for a_,b_ in zip(pts,pts[1:]): d["tracks"].append([net,"F.Cu",list(a_),list(b_),0.15])
    a2,b2,c1,e1,u43,u51,dac=q("R60","2"),q("R62","2"),q("R61","1"),q("R63","1"),q("U4","3"),q("U5","1"),q("R62","1")
    assert P[("R62","2")][2]=="LED_ADJ" and abs(b2[0]-a2[0]-1.25)<0.02 and abs(c1[0]-b2[0]-1.02)<0.02 and abs(b2[1]-c1[1]-0.94)<0.02, "north block moved: redraw trunks.py's hand links"
    assert abs(u43[0]-c1[0]-2.57)<0.03 and abs(u43[1]-c1[1]-2.38)<0.03 and abs(u51[0]-dac[0]+1.72)<0.03 and abs(u51[1]-dac[1]-3.14)<0.03
    T("LED_ADJ",[a2,b2]); T("LED_ADJ",[b2,o(b2,0.27,-0.19),o(b2,0.84,-0.76),c1])
    T("LED_ADJ",[c1,o(c1,0.14,0.06),o(c1,0.57,0.49),o(c1,0.57,0.94),o(c1,0.84,1.21),o(c1,1.8,1.21),o(c1,2.57,1.98),u43])
    # the DAC's output: a via each end in the gap between the header's two columns of lands and In5 between them
    # (the top layer's run up the middle of U5 shut its clock pin in), and the clock pin's own via in that gap
    T("LED_DAC",[dac,o(dac,0,0.15),o(dac,-0.5,0.65)]); d["vias"].append(["LED_DAC",o(dac,-0.5,0.65),0.45])
    d["tracks"]+=[["LED_DAC","In5.Cu",a_,b_,0.15] for a_,b_ in zip(*[[o(dac,-0.5,0.65),o(dac,-0.93,1.08),o(u51,0.79,-0.15),o(u51,0.94,0)][i:] for i in (0,1)])]
    d["vias"].append(["LED_DAC",o(u51,0.94,0),0.45]); T("LED_DAC",[o(u51,0.94,0),u51])
    scl=q("U5","5"); assert P[("U5","5")][2]=="I2C2_SCL" and abs(scl[0]-dac[0]-0.56)<0.03
    T("I2C2_SCL",[scl,o(scl,-1.01,0)]); d["vias"].append(["I2C2_SCL",o(scl,-1.01,0),0.45])
    T("LED_EN",[e1,o(e1,0.625,0)]); d["vias"].append(["LED_EN",o(e1,0.625,0),0.45])
json.dump(d,open(sys.argv[2],"w")); print(len(L),"lanes")
