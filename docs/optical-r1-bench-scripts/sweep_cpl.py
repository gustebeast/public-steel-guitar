import time
from src import direct_bench as DB
from tools import check_sweep as CS
comps = []
for i in (3, 1):
    comps += [(f"coupler_{i}", DB._coupler(i).val()), (f"mplate_{i}", DB._mplate(i).val())]
t = time.time(); print("gate ->", CS.gate(comps), "%.1fs" % (time.time() - t))
