"""mzpow.py <cu.json> <out.json> <rips> NET=w ...: maze3 on named nets (power included) at given widths"""
import re, sys
import maze3 as Z
nets = dict(a.split("=") for a in sys.argv[4:])
Z.SKIP = re.compile(r"^$")
Z.WIDTH.update({n: float(w) for n, w in nets.items()})
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "^(%s)$" % "|".join(re.escape(n) for n in nets), sys.argv[3]]
Z.main()
