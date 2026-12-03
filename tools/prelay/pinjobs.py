"""pinjobs.py <cu.json> <jobs.json> <ref regex> <net regex>: one escape job (pad -> nearest free via site) for each
pin of the matching parts on a matching net: a chip's bus pins get their vias before anything else wants the sites"""
import json, sys, re
d = json.load(open(sys.argv[1])); rr, nr = re.compile(sys.argv[3]), re.compile(sys.argv[4])
jobs = [{"net": p[2], "a": [p[3][0], p[3][1], p[6]], "b": "plane", "w": 0.15}
        for p in d["pads"] if p[2] and rr.match(p[0]) and nr.match(p[2]) and p[6] in ("F.Cu", "B.Cu")]
json.dump(jobs, open(sys.argv[2], "w")); print(len(jobs), "pin escape job(s)")
