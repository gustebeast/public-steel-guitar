"""The nut end's steel AS ORDERED (owner, 2026-12-10: render the datum, floor, shoes and inserts
as ordered): the four STEP files put in the JLCCNC cart that day, read back from
steel/ordered_2026-12-10/ (not regenerated), posed where direct_bench puts the model's own,
with the rest of the nut end (endplate, head plate, standoffs, ties, screws, nuts, discs) around
them from direct_bench.nut_end_parts.

Scratch view: scope src.test.nut_as_ordered --attr parts --replaced nut_datum,nut_floor,nut_insert,
nut_shoe, rendered --solo.
"""
import os

import cadquery as cq

from src import dimensions as D
from src import direct_bench as DB
from src.test import nut_endplate_study as E
from src.test import nut_flex_study as S

ORDERED = os.path.join(os.path.dirname(__file__), "..", "..", "steel", "ordered_2026-12-10")
MINE = ("nut_datum", "nut_floor", "nut_insert", "nut_shoe")


def _step(name):
    return cq.importers.importStep(os.path.join(ORDERED, name + ".step"))


def parts():
    out = []
    datum, floor, insert, shoe = (_step(n) for n in MINE)
    out.append(("nut_datum", datum.translate(E.AT)))
    out.append(("nut_floor", floor.translate(E.AT)))
    for i in range(D.N_STRINGS):
        y, g = D.nut_y(i), D.STRING_GAUGE[i]
        s = S.shoe_x(S.contact_z(g, "op"))
        out.append((f"nut_insert_{i}", insert.translate((0.0, y, -g)).translate(E.AT)))
        out.append((f"nut_shoe_{i}", shoe.translate((s, y, 0.0)).translate(E.AT)))
    # THE MODEL'S OWN NAMES (the project's materials answer by name): the tab is rendered --solo, so
    # nothing of the model's own steel is drawn beside these
    out = [(n, DB._made(n, w)) for n, w in out]
    out += [(n, DB._made(n, w)) for n, w in DB.nut_end_parts() if not n.startswith(MINE)]
    return out


if __name__ == "__main__":       # the as-ordered solids sit exactly where the model's own do
    mine = dict(DB.nut_end_parts())
    for n, w in parts():
        if n.startswith(MINE):
            a, b = mine[n].val(), w.val()
            d = a.cut(b).Volume() + b.cut(a).Volume()
            print(f"{'OK ' if d < 1.0 else 'BAD'} {n} as ordered: {d:.3f} mm3 differ from the model's")
