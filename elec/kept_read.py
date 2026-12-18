"""Read a routed board file as its netlist, for the tests that walk the ORDERED copper.

    from kept_read import load
    pin, val = load("elec/kept/brain_board.kicad_pcb")     # {(ref, pad): net}, {ref: value}

Plain text, no pcbnew: the tests in this folder (test_brain_*.py, test_connector_board.py,
test_far_board_power.py, test_flash_paths.py) run under any Python. Six of them each had this
reader typed out word for word until 2026-12-17; it is here once, so a change in KiCad's file
format is mended in one place.

⚠ THE TESTS FIND PARTS BY THEIR VALUE (a choke by "ACM90V", a clamp by "1N5819"). A part swap on
the board has to be followed in them: two stood failing for a week on the names of parts that
had been swapped (the Wurth choke, the JCET diode), reading as 24 faults in boards that had none.
`python3.12 -m tools.selftest` runs them all.
"""
import re


def load(path):
    """{(ref, pad): net}, {ref: value} from the board file."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    pin, val = {}, {}
    for blk in text.split("\n\t(footprint ")[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if not ref:
            continue
        ref = ref.group(1)
        v = re.search(r'\(property "Value" "([^"]*)"', blk)
        val[ref] = v.group(1) if v else ""
        for pad in blk.split("\n\t\t(pad ")[1:]:
            num = re.match(r'"([^"]*)"', pad)
            net = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', pad)
            if num and net and num.group(1):
                pin[(ref, num.group(1))] = net.group(1)
    return pin, val
