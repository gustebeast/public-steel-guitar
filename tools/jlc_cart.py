"""The JLC cart for ten instruments, built by one command through the JLCONE desktop app.

    python3 tools/jlc_cart.py                  clear the carts, add every board and metal part, print the totals
    python3 tools/jlc_cart.py --list           the items and where each comes from
    python3 tools/jlc_cart.py --only fret_led,nut_datum     just these (the carts are still cleared first)
    python3 tools/jlc_cart.py --skip wall_bar  everything but these
    python3 tools/jlc_cart.py --no-pcb / --no-metal / --no-mc
    python3 tools/jlc_cart.py --keep           do not clear first (add to what is there)
    python3 tools/jlc_cart.py --totals         change nothing: read the cart as it stands
    python3 tools/jlc_cart.py --clear          empty the carts and stop
    python3 tools/jlc_cart.py --steps          ... and print every page action with its seconds (slow ones always print)
    python3 tools/jlc_cart.py --where          where a running one is: the item, the step and since when

IT NEVER ORDERS. The only buttons it presses are the quote forms' own, "Save To Cart", and the
cart's "Delete". "Submit Order", "Secure Checkout" and anything after them are not in this file.

JLCONE runs on the owner's screen, always: if it is not running, the owner's helper starts it
(jlc.py start; debugging port 9333, this PC only). The owner's JLCONE is patched not to raise or
focus its window on page loads, so the script works behind other windows. The cart it fills is
the one the owner sees in that same window (Cart, top right) and pays from.
The script talks to the app's own pages, so it sees the owner's account as the app does. Every step waits on what the page shows and stops with the page's text if a step does
not arrive: a site change shows as a named step failing, never as a wrong cart.

The boards come from elec/out/fab/<board>/ (fab.py's packages: the zip, -bom.csv, -cpl.csv);
the metal from --steel DIR (STEP files exported from the model on request -- they are not kept
in the repository); the motors and lever hardware are JLCMC catalogue parts, by part number. Quantities are for TEN instruments.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("JLC_PORT", "9333"))
INSTRUMENTS = 10
FAB = os.path.join(ROOT, "elec", "out", "fab")

QUOTE = "https://cart.jlcpcb.com/quote?orderType=1"
CART = "https://cart.jlcpcb.com/shopcart/cart/"
CNC = "https://jlccnc.com/cnc-machining-quote"
SHEET = "https://jlccnc.com/sheet-metal-quote"

# Customs descriptions, as the forms offer them (the first level, then a prefix of the second).
DESC_PCB = ("musical instruments", "Guitar")
DESC_CNC = ("Board & Block Category", "Irregular Board")
DESC_SHEET = {"Stainless Steel": ("Sheet Metal Flat Category", "Irregular Board"),
              "Steel Alloy": ("Sheet Metal Flat Category", "Irregular Board"),
              "bent": ("Sheet Metal Bending/Welding Category", "HS Code")}

# ── the items ────────────────────────────────────────────────────────────────────────────
# A board: per instrument, the assembly tier (the sides are read from its placement file), and the form options its ORDER.txt
# names that are not the form's defaults ((label, option) pairs, pressed in this order).
PCBS = {
    "brain_board": dict(per=1, tier="Standard",
                        form=(("Surface Finish", "ENIG"), ("Via Covering", "Epoxy Filled & Capped"))),
    "connector_board": dict(per=1, tier="Economic", form=()),
    "fret_led": dict(per=1, tier="Economic", form=()),
    "lever_sensor": dict(per=10, tier="Economic", form=()),
    "optical_board": dict(per=1, tier="Economic",
                          form=(("Surface Finish", "ENIG"), ("Via Covering", "Epoxy Filled & Capped"))),
    "floor_led": dict(per=2, tier="Economic", form=()),
}
# A metal part: per instrument, which JLCCNC form, the material group and a word of its type.
METAL = {
    "nut_datum": dict(per=1, form="cnc", group="Stainless Steel", type="304"),
    "nut_floor": dict(per=1, form="cnc", group="Stainless Steel", type="304"),
    "wall_bar": dict(per=2, form="sheet", group="Steel Alloy", type="old"),      # cold rolled
    "anchor": dict(per=1, form="sheet", group="Steel Alloy", type="old", bent=True),
    "keyhole_plate": dict(per=10, form="sheet", group="Stainless Steel", type="304"),
    "key_seat_plate": dict(per=10, form="sheet", group="Stainless Steel", type="304"),
    "nut_insert": dict(per=10, form="sheet", group="Stainless Steel", type="304"),
    "nut_shoe": dict(per=10, form="sheet", group="Stainless Steel", type="304"),
    "nut_head_plate": dict(per=1, form="sheet", group="Stainless Steel", type="304"),
}


# A catalogue part from JLCMC (motors, lever hardware): per instrument, its page, its part number, and the choices
# the page does not take from the part number in the address ((section title, value): a listed value is pressed,
# a free one typed). The lever hardware is the best guess of 2026-12-18 (elec/prices.json): the spring class is
# not chosen yet (green J-ATHE is the target).
MC_BASE = "https://jlcmc.com/product/"
_SHAFT = "s/B08/BACA/linear-shaft-solid-straight-g6-tolerance"
MC = {
    "motor": dict(per=10, page="b/K01/BR1841/leadshine-open-loop-stepper-motor-nema-17-42mm-2-phase", part="42CM06"),
    "lever_shaft": dict(per=10, page=_SHAFT, part="BACA-S6W-D5-L41", code="BACA-S6W",
                        specs=(("Shaft Outer Diameter", "5"), ("Shaft Length", "41"))),
    "lever_pin": dict(per=10, page=_SHAFT, part="BACA-S6W-D4-L29", code="BACA-S6W",
                      specs=(("Shaft Outer Diameter", "4"), ("Shaft Length", "29"))),
    "roller_pin": dict(per=20, page=_SHAFT, part="BACA-S6W-D5-L10", code="BACA-S6W",
                       specs=(("Shaft Outer Diameter", "5"), ("Shaft Length", "10"))),
    "die_spring": dict(per=20, page="s/A04/ATHE/die-springs-heavy-load-green", part="J-ATHE-M-D10-L30", code="J-ATHE-M"),
}


class Stop(Exception):
    """A step did not arrive: its name and what the page showed."""


ANSWERED = 12     # seconds a question may stay up after its answer (the page works on it) before it is answered again
SHORT = 4         # seconds any page action may take, unless the call says longer (an upload, the parts match)


class Clock:
    """Where the run is, to the page action. Every action (a button, a wait, a question, a file) is a step with
    its own time allowance: past it the item stops with STALLED and the step's name. STATUS (one line, rewritten
    at each step) says from outside where the run is and since when; --steps prints each step and its seconds."""
    item, step_name, since, allow, item_by = "", "", 0.0, None, None
    limit = {"pcb": 240, "metal": 90, "mc": 90}                        # and the whole item (seen: 55-117 s, 29-34 s)
    show = False
    times = []                                               # (item, step, seconds, allowed): the run's record
    slack = float(os.environ.get("JLC_SLACK", "1"))          # JLC_SLACK=10: measure, with every allowance ten times over
    log = print
    status = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "jlc_cart.status")

    @classmethod
    def start(cls, item, kind):
        cls.item, cls.item_by, cls.step_name = item, time.time() + cls.limit[kind], ""
        cls.step("start")

    @classmethod
    def done(cls):
        cls._close()
        cls.item_by = cls.allow = None
        cls.step_name = ""

    @classmethod
    def _close(cls):
        if cls.step_name and cls.allow:
            took = time.time() - cls.since
            cls.times.append((cls.item, cls.step_name, round(took, 2), cls.allow))
            if cls.step_name.startswith(("settle", "after settling")):
                return
            if cls.show or took > 0.6 * cls.allow:
                cls.log("    %-16s %5.1f s  %s%s" % (cls.item, took, cls.step_name,
                                                    "   (slow: allowed %d s)" % cls.allow if took > 0.6 * cls.allow else ""))

    @classmethod
    def step(cls, name, allow=None):
        """A new action begins; it may take `allow` seconds."""
        cls._close()
        cls.step_name, cls.since, cls.allow = name, time.time(), allow or SHORT
        try:
            with open(cls.status, "w") as f:
                f.write("%s  %s: %s (allowed %d s)\n" % (time.strftime("%H:%M:%S"), cls.item, name, cls.allow))
        except OSError:
            pass

    @classmethod
    def check(cls):
        now = time.time()
        if cls.allow and now - cls.since > cls.allow * cls.slack:
            step, took = cls.step_name, now - cls.since
            cls.allow = cls.item_by = None
            raise Stop("STALLED at '%s': %d s, over the step's allowance" % (step, took))
        if cls.item_by and now > cls.item_by + (cls.slack - 1) * 300:
            step = cls.step_name
            cls.allow = cls.item_by = None
            raise Stop("STALLED: %s is over its whole time, at the step '%s'" % (cls.item, step))


# ── the app's pages ──────────────────────────────────────────────────────────────────────
HELPER = os.environ.get("JLC_HELPER", os.path.expanduser("~/Sync/Documents/Scripts/shawn/jlcone-agent/jlc.py"))


def _port_open():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=3):
            return True
    except OSError:
        return False


def ensure_app(log):
    """JLCONE on the owner's screen with its port: the running one, or the owner's helper starts it.
    Never any other way (no other display, no other profile): the app allows one instance, and one
    the owner cannot see locks them out of it."""
    if _port_open():
        return
    r = subprocess.run([sys.executable, HELPER, "start"], capture_output=True, text=True)
    for _ in range(60):
        if _port_open() and any("jlcpcb.com" in t["url"] for t in pages()):
            time.sleep(4)
            log("JLCONE started (jlc.py start)")
            return
        time.sleep(1)
    raise SystemExit("JLCONE's port %d is not open after jlc.py start: %s\n(if JLCONE is running without the "
                     "port, the owner quits it; this script does not)" % (PORT, (r.stdout + r.stderr).strip()[:400]))


def pages():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/json/list" % PORT, timeout=5) as r:
            return [t for t in json.load(r) if t["type"] in ("page", "webview", "iframe")]
    except OSError:
        raise SystemExit("JLCONE's port %d is not open" % PORT)


class Page:
    """One page held open: file inputs need several DevTools commands on one socket."""

    def __init__(self, part):
        t = next((t for t in pages() if part in t["url"]), None)
        if t is None:
            raise Stop("no JLCONE page matches %r" % part)
        path = "/" + t["webSocketDebuggerUrl"].split("/", 3)[3]
        s = self.s = socket.create_connection(("127.0.0.1", PORT), timeout=180)
        key = base64.b64encode(os.urandom(16)).decode()
        s.sendall(("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                   "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, PORT, key)).encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += s.recv(4096)
        self.buf = buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0

    def _need(self, k):
        while len(self.buf) < k:
            c = self.s.recv(65536)
            if not c:
                raise Stop("JLCONE closed the connection")
            self.buf += c
        out, self.buf = self.buf[:k], self.buf[k:]
        return out

    def call(self, method, **params):
        self.n += 1
        data = json.dumps({"id": self.n, "method": method, "params": params}).encode()
        n, mask = len(data), os.urandom(4)
        head = (bytes([0x81, 0x80 | n]) if n < 126 else
                bytes([0x81, 0xFE]) + struct.pack(">H", n) if n < 65536 else
                bytes([0x81, 0xFF]) + struct.pack(">Q", n))
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            msg = b""
            while True:
                h = self._need(2)
                ln = h[1] & 0x7F
                if ln == 126:
                    ln = struct.unpack(">H", self._need(2))[0]
                elif ln == 127:
                    ln = struct.unpack(">Q", self._need(8))[0]
                msg += self._need(ln)
                if h[0] & 0x80:
                    break
            if h[0] & 0x0F in (0, 1):
                j = json.loads(msg)
                if j.get("id") == self.n:
                    if "error" in j:
                        raise Stop("%s: %s" % (method, j["error"]))
                    return j["result"]

    def js(self, expr):
        for _ in range(12):
            Clock.check()
            r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
            d = str(r.get("exceptionDetails", {}).get("exception", {}).get("description", ""))
            if "of null (reading 'innerText')" not in d and "Cannot find context" not in d:
                break
            time.sleep(0.4)                                  # between two documents: no body yet
        if "exceptionDetails" in r:
            raise Stop("JavaScript: " + str(r["exceptionDetails"].get("exception", {}).get("description"))[:300])
        return r["result"].get("value")

    def files(self, expr, paths):
        """Give the file input `expr` evaluates to these files."""
        oid = self.call("Runtime.evaluate", expression=expr)["result"].get("objectId")
        if not oid:
            raise Stop("no file input: " + expr)
        self.call("DOM.setFileInputFiles", files=list(paths), objectId=oid)

    def text(self):
        return re.sub(r"\n\s*\n*", " | ", self.js("document.body?document.body.innerText:''") or "")

    def wait(self, what, expr, timeout=SHORT, every=0.7):
        Clock.step(what, timeout)
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                v = self.js(expr)
            except Stop:                                    # the page is between documents: no body yet
                v = None
            if v:
                return v
            time.sleep(every)
        raise Stop("%s: not seen in %d s. The page: %s" % (what, timeout, self.text()[-600:]))

    def type(self, text):
        self.call("Input.insertText", text=str(text))


def rest(sec):
    """A pause the script takes on purpose (the page settling). Its own step: not the action's time, nor the next one's."""
    Clock.step("settle %.1f s" % sec, sec + SHORT)
    time.sleep(sec)
    Clock.step("after settling")


def open_at(url, part, settle=6.0):
    """Take any jlc page of the app to `url` and hold it. `part` names the page once it is there."""
    Clock.step("open " + part)
    for t in pages():
        if any(h in t["url"] for h in ("jlcpcb.com", "jlccnc.com")) and "shopcart" not in t["url"] \
                and "user-center" not in t["url"]:
            src = t["url"]
            break
    else:
        src = next(t["url"] for t in pages() if "jlcpcb.com" in t["url"] or "jlccnc.com" in t["url"])
    p = Page(src)
    p.js("location.href=%s" % json.dumps(url))
    rest(settle)
    return Page(part)


# small pieces of page script, shared by the forms
_VIS = "e.offsetParent"
BUTTON = ("(()=>{const b=[...(%s).querySelectorAll('button')].filter(b=>b.offsetParent&&b.innerText.trim()==%s);"
          " if(b.length!=1) return 'n='+b.length; b[0].click(); return 'ok'})()")
CHOOSE = ("(()=>{const d=%s; const labs=[...d.querySelectorAll('*')].filter(e=>e.offsetParent&&e.innerText&&"
          "e.innerText.trim().split('\\n')[0].trim()==%s&&e.innerText.length<600).reverse(); if(!labs.length) return 'no label';"
          " let seen='no option'; for(const lab of labs){ let row=lab; for(let k=0;k<5&&row;k++){ const b=[...row.querySelectorAll('button')]"
          ".filter(b=>b.offsetParent&&b.innerText.trim().startsWith(%s)); if(b.length){ if(/disab/.test(b[0].className)||b[0].disabled)"
          "{seen='disabled'; break} b[0].click(); return 'ok'} row=row.parentElement} } return seen})()")
OPTS = "[...document.querySelectorAll('.el-cascader-node,.el-select-dropdown__item')].filter(e=>e.offsetParent)"


def press(p, text, scope="document", what=None):
    Clock.step(what or text)
    r = p.js(BUTTON % (scope, json.dumps(text)))
    if r != "ok":
        raise Stop("%s: the button %r (%s). The page: %s" % (what or text, text, r, p.text()[-500:]))


def choose(p, label, option, scope="document"):
    Clock.step("%s -> %s" % (label, option))
    r = p.js(CHOOSE % (scope, json.dumps(label), json.dumps(option)))
    if r != "ok":
        raise Stop("%s -> %s: %s" % (label, option, r))
    rest(0.9)


def pick_option(p, starts, what):
    """Click the open drop-down's first entry that contains `starts`."""
    p.wait(what + ": list", OPTS + ".length>0", 15)
    r = p.js("(()=>{const e=%s.filter(e=>e.innerText.trim().includes(%s)).shift(); if(!e) return %s.map(e=>e.innerText.trim()).join(' ; ');"
             " e.click(); return 'ok'})()" % (OPTS, json.dumps(starts), OPTS))
    if r != "ok":
        raise Stop("%s: no entry with %r among: %s" % (what, starts, r))
    rest(0.9)


def describe(p, input_expr, levels, what):
    Clock.step(what)
    p.js("(%s).click()" % input_expr)
    for lv in levels:
        pick_option(p, lv or "", what)
    p.js("document.body.click()")


def money(s):
    m = re.search(r"\$([0-9][0-9,]*\.[0-9]+)", s or "")
    return float(m.group(1).replace(",", "")) if m else None


# ── a board, assembled ───────────────────────────────────────────────────────────────────
def add_pcb(name, cfg, log):
    d = os.path.join(FAB, name)
    zf, bom, cpl = (os.path.join(FAB, name + ".zip"), os.path.join(d, name + "-bom.csv"),
                    os.path.join(d, name + "-cpl.csv"))
    for f in (zf, bom, cpl):
        if not os.path.isfile(f):
            raise Stop("no fab package file %s (run elec/fab.py %s)" % (os.path.relpath(f, ROOT), name))
    qty = cfg["per"] * INSTRUMENTS
    with open(cpl) as fh:
        layers = set(re.findall(r",(top|bottom)(?=,|\s*$)", fh.read().lower(), re.M))
    side = {("top",): "Top Side", ("bottom",): "Bottom Side"}.get(tuple(sorted(layers)), "Both Sides")
    p = open_at(QUOTE + "&t=%d" % time.time(), "cart.jlcpcb.com/quote")
    p.wait("quote form", "document.querySelectorAll('input[type=file]').length==1", 15)
    Clock.step("give the gerber file")
    p.files("document.querySelector('input[type=file]')", [zf])
    det = p.wait("gerber read", "(document.body.innerText.match(/Detected[^\\n]*/)||[''])[0]", 100)      # seen 11-63 s
    rest(2.5)
    r = p.js("(()=>{const b=[...document.querySelectorAll('.qty-select-list button')].find(b=>b.innerText.trim()==%s);"
             " if(!b) return 'none'; b.click(); return 'ok'})()" % json.dumps(str(qty)))
    if r != "ok":
        raise Stop("PCB Qty %d is not one of the form's quantities" % qty)
    rest(1.2)
    Clock.step("board options")
    for label, option in tuple(cfg["form"]) + (("Mark on PCB", "Remove Mark"),):
        choose(p, label, option)
    sw = "document.querySelector('#smtQuoteRef')"
    if not p.js("/PCBA Type/.test(%s.innerText)" % sw):
        p.js(sw + ".querySelector('.switch-btn').click()")
    p.wait("assembly options", "/PCBA Type/.test(%s.innerText)" % sw, 20)
    if not p.js("(()=>{const c=%s.querySelector('.el-checkbox'); return !!c&&c.classList.contains('is-checked')})()" % sw):
        raise Stop("the assembly terms box is not ticked on this account: tick it once by hand "
                   "(this script does not accept terms)")
    tier = "Standard" if side == "Both Sides" else cfg["tier"]      # the page offers two sides under Standard only
    choose(p, "PCBA Type", tier, sw)
    choose(p, "Assembly Side", side, sw)
    choose(p, "Confirm Parts Placement", "Yes", sw)
    rest(1.5)
    pq = p.js("(()=>{const m=%s.innerText.match(/PCBA Qty\\s*\\n?\\s*(\\d+)/); return m?m[1]:''})()" % sw)
    press(p, "NEXT", what="quote form's NEXT")
    p = _arrive("cart.jlcpcb.com/smt-order", "Change PCB specifications")
    press(p, "NEXT", what="PCB step's NEXT")
    p.wait("BOM step", "document.querySelectorAll('input[type=file]').length>=2", 15)
    Clock.step("give the BOM and placement files")
    p.files("document.querySelectorAll('input[type=file]')[0]", [bom])
    rest(1.5)
    p.files("document.querySelectorAll('input[type=file]')[1]", [cpl])
    rest(2.5)
    press(p, "Process BOM & CPL")
    got = p.wait("parts matched", "(document.body.innerText.replace(/\\s+/g,' ').match(/Total (\\d+) parts detected (\\d+) Parts confirmed/)||[''])[0]", 20)     # seen 3-10 s
    m = re.search(r"Total (\d+) parts detected (\d+) Parts confirmed", got)
    detected, confirmed = int(m.group(1)), int(m.group(2))
    rest(2)
    # Rows that arrive unticked at quantity 0 (ORDER.txt: 'multiple types of parts'): tick each one.
    ROWS = "[...document.querySelectorAll('tr.el-table__row')].filter(r=>r.offsetParent&&r.querySelector('.el-checkbox'))"
    OFF = ROWS + ".filter(r=>!r.querySelector('.el-checkbox').classList.contains('is-checked'))"
    ticked = 0
    Clock.step("tick unticked part rows", 150)
    n_off = lambda: int(p.js(OFF + ".length"))                  # noqa: E731
    if n_off():                                              # the header's box ticks them all at once
        before = n_off()
        HEAD = ("[...document.querySelectorAll('th .el-checkbox')].filter(c=>c.offsetParent&&"
                "/Select/.test(c.closest('th').innerText))[0]")
        for _ in range(2):                                   # a half-ticked box may clear the rows first: press again
            if not n_off() or not p.js("(()=>{const c=%s; if(!c) return false; c.click(); return true})()" % HEAD):
                break
            rest(2.0)
        ticked = max(0, before - n_off())
    for _ in range(80):                                      # and any row the header's box left
        r = p.js("(()=>{const r=%s.filter(r=>!r.querySelector('.el-checkbox').classList.contains('is-disabled')&&!r.__tried)[0];"
                 " if(!r) return ''; r.__tried=1; r.scrollIntoView({block:'center'}); r.querySelector('.el-checkbox').click(); return 'ok'})()" % OFF)
        if not r:
            break
        ticked += 1
        rest(1.2)
    left = p.js(OFF + ".map(r=>r.innerText.replace(/\\s+/g,' ').slice(0,60)+' … '+(r.innerText.match(/C\\d{4,}/)||[''])[0]).join(' ; ')") or ""
    got = p.js("(document.body.innerText.replace(/\\s+/g,' ').match(/Total (\\d+) parts detected (\\d+) Parts confirmed( \\d+ parts Inventory shortage)?/)||[''])[0]")
    short = (re.search(r"(\d+) parts Inventory shortage", got) or [0, "0"])[1]
    names = p.js("[...document.querySelectorAll('tr.el-table__row')].filter(r=>r.offsetParent&&(!r.querySelector('.el-checkbox')"
                 "||/\\d+ shortfall/.test(r.innerText))).map(r=>((r.innerText.match(/\\bC\\d{4,}\\b/)||['?'])[0])+' '"
                 "+[...r.querySelectorAll('td')].map(t=>t.innerText.trim()).filter(x=>x)[1].slice(0,24)+' '"
                 "+((r.innerText.match(/\\d+ shortfall/)||[''])[0])).join(', ')") or ""
    if short != "0" or names:
        short = "%s (%s)" % (short, names or "row not named by the page")
    if ticked or left or short != "0":
        log("  %s: ticked %d unticked row(s); still unticked: %s; short of stock: %s" % (name, ticked, left or "none", short))
    if os.environ.get("JLC_STOP_AT_PARTS"):
        raise Stop("stopped at the parts step, as asked: %d of %d rows confirmed" % (confirmed, detected))
    press(p, "NEXT", what="parts step's NEXT")
    advance(p, "placement step", "/Select all top parts|Simplify Model/.test(document.body.innerText)&&!/parts detected/.test(document.body.innerText)", 60, log)    # seen 2-36 s
    rest(2)
    press(p, "NEXT", what="placement step's NEXT")
    advance(p, "quote step", "/Total Price:\\s*\\$(?!0\\.00)[0-9]/.test(document.body.innerText)&&/SAVE TO CART/.test(document.body.innerText)", 45, log)
    rest(2)
    t = p.text()
    q = t[t.find("Charge Details"):]
    form = "[...document.querySelectorAll('form.el-form')].find(f=>/Product Description/.test(f.innerText))"
    describe(p, form + ".querySelector('input')", DESC_PCB, "product description")
    press(p, "SAVE TO CART")
    _in_cart(name)
    out = dict(item=name, qty=qty, pcba_qty=pq, tier=tier, side=side, unticked=left, short=short, read=det.replace("Detected ", ""),
               parts=(confirmed, detected), pcb=money(re.search(r"PCB Price \| (\$[0-9.,]+)", q).group(1)),
               pcba=money(re.search(r"PCBA Price \| (\$[0-9.,]+)", q).group(1)),
               total=money(re.search(r"Total Price: \| (\$[0-9.,]+)", q).group(1)),
               lines=re.sub(r" \| Product Description.*", "", q)[:900])
    if left or short != "0":
        log("  ! %s: NOT in this price -- unticked: %s; short of stock: %s row(s)" % (name, left or "none", short))
    return out


def _arrive(part, phrase, timeout=12):                      # seen 2-4 s
    Clock.step("page opens: " + phrase, timeout)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if any(part in t["url"] for t in pages()):
            p = Page(part)
            if p.js("document.body&&document.body.innerText.includes(%s)" % json.dumps(phrase)):
                return p
        time.sleep(1.0)
    raise Stop("the page %s with %r did not open" % (part, phrase))


# A box that has been answered is closed for us once its wrapper is LEAVING: behind other windows the app does not
# run the fade to its end, and the box stays in the page, drawn, for as long as the window is covered.
OPEN = "e.offsetParent&&e.innerText.trim()&&!/-leave/.test(e.parentElement.className+' '+e.className)"
DIALOGS = ("[...document.querySelectorAll('.el-dialog,.el-message-box')].filter(e=>" + OPEN + ")"
           ".map(e=>e.innerText.replace(/\\n+/g,' | ').slice(0,400)+' ## '+[...e.querySelectorAll('button')]"
           ".filter(b=>b.offsetParent&&b.innerText.trim()).map(b=>b.innerText.trim()).join(',')).join(' @@ ')")


def _answer(body, buttons):
    """What to press on a question of the assembly steps, as ORDER.txt has it; None when this script has no answer."""
    if re.search(r"Internal Server Error", body) and "OK" in buttons:
        return "OK"           # the site's own trouble (2026-12-18: on these pages every few seconds); the step is still waited for
    if re.search(r"align", body, re.I) and "Cancel" in buttons:
        return "Cancel"       # the placement file is already in the fab's frames
    if body.startswith("Confirm Parts Placement") and "auto-selected" in body and buttons[-1:] == ["OK"]:
        return "OK"           # a notice: on a high-value order the fab selects the two confirmations itself, at no charge
    if re.search(r"unselected parts|no parts selected", body, re.I) and "Do not place" in buttons:
        return "Do not place"  # rows short of stock cannot be ticked; add_pcb has named them and says the price lacks them
    return None


def advance(p, what, until, timeout, log):
    """Wait for the page to show `until`, answering the questions it puts on the way. A question is answered once:
    it then has ANSWERED seconds to go away, and one that returns is answered again at most three times."""
    Clock.step(what, timeout)
    t0, asked, noise = time.time(), {}, 0
    while time.time() - t0 < timeout:
        d = p.js(DIALOGS)
        if not d:
            if p.js(until):
                return
            time.sleep(0.4)
            continue
        body, _sep, buttons = d.split(" @@ ")[0].partition(" ## ")
        buttons = [b for b in buttons.split(",") if b]
        ans = _answer(body, buttons)
        if ans is None:
            raise Stop("%s: a question this script has no answer for: %s [%s]" % (what, body, ", ".join(buttons)))
        if "Internal Server Error" in body:
            noise += 1
            log("  ? the site says Internal Server Error -> OK   (%.1f s into '%s')" % (time.time() - t0, what))
        else:
            asked[body] = asked.get(body, 0) + 1
            if asked[body] > 3:
                raise Stop("%s: the question keeps coming back after '%s': %s" % (what, ans, body[:300]))
            log("  ? %s -> %s   (%.1f s into '%s')" % (body[:110], ans, time.time() - t0, what))
        click = ("(()=>{const d=[...document.querySelectorAll('.el-dialog,.el-message-box')].filter(e=>" + OPEN + ")[0];"
                 " if(!d) return 'gone'; const b=[...d.querySelectorAll('button')].filter(b=>b.offsetParent&&b.innerText.trim()==%s).pop();"
                 " if(!b) return 'no button'; b.click(); return 'ok'})()" % json.dumps(ans))     # the box that was read, no other
        t1, k = time.time(), 0
        while time.time() - t1 < ANSWERED:
            if k % 6 == 0:                                   # a press on a box still fading in is lost: press again every 2 s
                p.js(click)
            k += 1
            time.sleep(0.33)
            if not (p.js(DIALOGS) or "").startswith(body[:80]):
                break
    raise Stop("%s: not seen in %d s%s. The page: %s" % (what, timeout, " (%d server errors dismissed)" % noise if noise else "", p.text()[-500:]))


def _in_cart(name, timeout=30):                             # seen 3-15 s
    """After a save: the cart lists the item. (The forms open or re-use a cart page.)"""
    Clock.step("cart lists it", timeout)
    t0 = time.time()
    stem = os.path.splitext(name)[0]
    while time.time() - t0 < timeout:
        for t in pages():
            if "shopcart" in t["url"]:
                p = Page("shopcart")
                if stem in (p.js("document.body.innerText") or ""):
                    return
        for t in pages():                                  # the JLCCNC form stays put and says so in its header
            if "jlccnc.com" in t["url"]:
                p = Page(t["url"])
                if re.search(re.escape(stem) + r"[^|]*\|\s*\d+pcs", p.text()):
                    return
        time.sleep(1.5)
    raise Stop("%s: saved, but the cart does not list it" % name)


# ── a metal part ─────────────────────────────────────────────────────────────────────────
def _empty_form(p, log):
    """A JLCCNC quote form keeps the parts of an unfinished quote. Drop them (the form's own list, not the cart)."""
    for _ in range(3):
        if not p.js("/Select All \\([1-9]/.test(document.body.innerText)"):
            return
        p.js("(()=>{const c=[...document.querySelectorAll('.el-checkbox')].find(e=>e.offsetParent&&/Select All/.test(e.innerText));"
             " if(c&&!c.classList.contains('is-checked')) c.click()})()")
        rest(1)
        r = p.js("(()=>{const e=[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&e.children.length==0&&e.innerText&&e.innerText.trim()=='Delete');"
                 " if(!e.length) return 'none'; e[0].click(); return 'ok'})()")
        rest(1.5)
        q = p.js("(()=>{const d=[...document.querySelectorAll('.el-message-box,.el-popconfirm,.el-dialog')].filter(e=>e.offsetParent&&/delete|remove|sure/i.test(e.innerText))[0];"
                 " if(!d) return 'no question'; const b=[...d.querySelectorAll('button')].filter(b=>b.offsetParent&&/^(delete|ok|confirm|yes)$/i.test(b.innerText.trim()))[0];"
                 " if(!b) return 'no button: '+d.innerText.slice(0,200); b.click(); return 'ok'})()")
        log("  form held an unfinished quote: dropped (%s, %s)" % (r, q))
        rest(3)
    raise Stop("the JLCCNC form still holds an earlier part and it would not delete")


def add_metal(name, cfg, steel, log):
    f = os.path.join(steel, name + ".step")
    if not os.path.isfile(f):
        raise Stop("no %s.step in %s" % (name, steel))
    qty = cfg["per"] * INSTRUMENTS
    cnc = cfg["form"] == "cnc"
    url, part = (CNC, "cnc-machining-quote") if cnc else (SHEET, "sheet-metal-quote")
    p = open_at(url + "?t=%d" % time.time(), part, 8)
    p.wait("upload form", "document.querySelectorAll('input[type=file]').length>=1", 15)
    _empty_form(p, log)
    Clock.step("give the STEP file")
    p.files("document.querySelector('input[type=file]')", [f])
    p.wait("model read", "/Select All \\(1\\)/.test(document.body.innerText)&&/Edit Specifications/.test(document.body.innerText)", 20)     # seen 4-5 s
    rest(2)
    size = p.js("(document.body.innerText.match(/[0-9.]+ × [0-9.]+ × [0-9.]+ mm/)||[''])[0]")
    press(p, "Edit Specifications")
    dlg = "document.querySelector('.%s-quote-goods_edit-dialog')" % ("cnc" if cnc else "sheet")
    p.wait("specification editor", "!!(%s)&&(%s).querySelectorAll('input').length>0&&/Material/.test((%s).innerText)" % (dlg, dlg, dlg), 30)
    rest(2.5)                                         # the editor settles on its defaults first
    for _ in range(4):
        press(p, cfg["group"], dlg, "material group")
        rest(1.8)
        if p.js("(()=>{const b=[...(%s).querySelectorAll('button')].find(b=>b.offsetParent&&b.innerText.trim()==%s);"
                " return /cur/.test(b.className)})()" % (dlg, json.dumps(cfg["group"]))):
            break
    else:
        raise Stop("%s: the material group %s did not take" % (name, cfg["group"]))
    Clock.step("material, finish, quantity")
    cur = p.js("(%s).querySelectorAll('input')[0].value" % dlg) or ""
    if cfg["type"].lower() not in cur.lower():
        p.js("(%s).querySelectorAll('input')[0].click()" % dlg)
        p.wait("material types", OPTS + ".length>0", 15)
        r = p.js("(()=>{const o=%s; const e=o.find(e=>e.innerText.toLowerCase().includes(%s)); if(!e) return o.map(e=>e.innerText.trim()).join(' ; ');"
                 " e.click(); return 'ok'})()" % (OPTS, json.dumps(cfg["type"].lower())))
        if r != "ok":
            raise Stop("%s: no %s type with %r among: %s" % (name, cfg["group"], cfg["type"], r))
        rest(1.2)
    material = p.js("(%s).querySelectorAll('input')[0].value" % dlg)
    choose(p, "Surface Finish", "No", dlg)
    qi = 3 if cnc else 1                                    # the editor's inputs: type, (two files,) qty, description
    p.js("(()=>{const i=(%s).querySelectorAll('input')[%d]; i.focus(); i.select()})()" % (dlg, qi))
    p.type(qty)
    p.js("document.activeElement.blur()")
    rest(2.5)
    if p.js("(%s).querySelectorAll('input')[%d].value" % (dlg, qi)) != str(qty):
        raise Stop("%s: the quantity field did not take %d" % (name, qty))
    levels = DESC_CNC if cnc else DESC_SHEET["bent" if cfg.get("bent") else cfg["group"]]
    describe(p, "(%s).querySelectorAll('input')[%d]" % (dlg, qi + 1), levels, "product description")
    rest(1.5)
    price = p.js("(()=>{const m=(%s).innerText.match(/Price\\s*\\n?\\s*(\\$[0-9.,]+|Manual Quote[^\\n]*)/); return m?m[1]:''})()" % dlg)
    desc = p.js("(%s).querySelectorAll('input')[%d].value" % (dlg, qi + 1))
    if not desc:
        raise Stop("%s: the product description did not take" % name)
    press(p, "Save", dlg, "editor's Save")
    p.wait("editor closed", "!(%s)||(%s).querySelectorAll('input').length==0" % (dlg, dlg), 30)
    rest(3)
    row = p.text()
    row = row[row.find("Select All"):row.find("Charge Details")]
    if "Please select product desc" in row or material.split()[-1] not in row:
        raise Stop("%s: the form's row does not show what the editor saved: %s" % (name, row[:400]))
    if not p.js("(()=>{const c=[...document.querySelectorAll('.el-checkbox')].filter(e=>e.offsetParent&&!/Select All/.test(e.innerText)); "
                "return c.length>0&&c.every(e=>e.classList.contains('is-checked'))})()"):
        raise Stop("JLCCNC's terms box is not ticked on this account: tick it once by hand "
                   "(this script does not accept terms)")
    t = p.text()
    side = t[t.find("Charge Details"):][:500]
    press(p, "Save To Cart")                               # NOT "Submit Order", which stands beside it
    _in_cart(name + ".step")
    out = dict(item=name, qty=qty, read=size, material=material, total=money(price), price_text=price, lines=side)
    if money(price) is None:
        log("  ! %s: no instant price (%s) -- the cart holds it for a manual quote" % (name, price))
    return out


# ── a catalogue part (JLCMC) ─────────────────────────────────────────────────────────────
MC_LINE = ("(()=>{const e=[...document.querySelectorAll('*')].filter(e=>e.children.length==0&&(e.innerText||'').trim()==%s)[0];"
           " if(!e) return null; let r=e; for(let k=0;k<12&&r;k++){ if(r.querySelector('i.icon-remove_icon')&&r.querySelector('input[role=spinbutton]')) return r;"
           " r=r.parentElement } return null})()")


def _mc_line(c, part):
    """The cart's line for a catalogue part: (quantity, total) or None."""
    v = c.js("(()=>{const r=%s; if(!r) return ''; const t=r.innerText.replace(/\\s+/g,' '); return r.querySelector('input[role=spinbutton]').value+'|'"
             "+((t.match(/Total \\$([0-9.,]+)/)||['',''])[1])})()" % (MC_LINE % json.dumps(part)))
    if not v:
        return None
    q, _sep, t = v.partition("|")
    return int(q), float(t.replace(",", "") or 0)


def _mc_drop(c, part, log):
    """Delete the cart's line for a part (a line left by an earlier run: adding again would add to its quantity)."""
    Clock.step("delete the old line", 15)
    c.js("(()=>{const r=%s; r.scrollIntoView({block:'center'}); r.querySelector('i.icon-remove_icon').parentElement.click()})()" % (MC_LINE % json.dumps(part)))
    c.wait("delete question", "[...document.querySelectorAll('.el-popconfirm')].filter(e=>e.offsetParent).length>0", 10)
    c.js("(()=>{const d=[...document.querySelectorAll('.el-popconfirm')].filter(e=>e.offsetParent)[0];"
         " [...d.querySelectorAll('button')].find(b=>b.innerText.trim()=='Delete').click()})()")
    c.wait("line gone", "!(%s)" % (MC_LINE % json.dumps(part)), 15)
    log("  %s: an earlier line of it in the cart was deleted first" % part)


def add_mc(name, cfg, log):
    qty = cfg["per"] * INSTRUMENTS
    part = cfg["part"]
    c = cart_page()
    if _mc_line(c, part):
        _mc_drop(c, part, log)
    url = MC_BASE + cfg["page"] + "?productModelNumber=" + part + ("&productCode=" + cfg["code"] if cfg.get("code") else "")
    p = open_at(url, "jlcmc.com/product", 8)
    NUM = "(document.body.innerText.replace(/\\s*\\n\\s*/g,' | ').match(/Part Number: \\| ([^|]+) \\|/)||['',''])[1].trim()"
    p.wait("product page", "/Add To Cart/.test(document.body.innerText)&&/Part Number:/.test(document.body.innerText)", 20)
    rest(1.5)
    SEC = ("[...document.querySelectorAll('.el-collapse-item')].find(e=>e.querySelector('.param-title-clamp')&&"
           "e.querySelector('.param-title-clamp').innerText.trim().startsWith(%s))")
    if p.js(NUM) != part:
        for title, value in cfg.get("specs", ()):
            Clock.step("%s -> %s" % (title, value))
            sec = SEC % json.dumps(title)
            r = p.js("(()=>{const s=%s; if(!s) return 'no section'; const li=s.querySelector('li[data-value=%s]'); if(li){li.click(); return 'ok'}"
                     " const i=s.querySelector('input'); if(!i) return 'no value'; i.focus(); i.select(); return 'type'})()" % (sec, json.dumps(value)))
            if r == "type":
                p.type(value)
                for typ in ("keyDown", "keyUp"):
                    p.call("Input.dispatchKeyEvent", type=typ, key="Enter", code="Enter", windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
                p.js("document.activeElement.blur()")
            elif r != "ok":
                raise Stop("%s: %s -> %s: %s" % (name, title, value, r))
            rest(2.0)
    p.wait("part number " + part, NUM + "==" + json.dumps(part), 10)
    QTY = ("[...document.querySelectorAll('input')].filter(i=>i.offsetParent&&/^\\d+$/.test(i.value)&&i.parentElement.className.trim()=='el-input')")
    p.wait("quantity field", QTY + ".length==1", 10)
    Clock.step("quantity")
    p.js("(()=>{const i=%s[0]; i.focus(); i.select()})()" % QTY)
    p.type(qty)
    p.js("document.activeElement.blur()")
    TOTAL = "(document.body.innerText.replace(/\\s+/g,'').match(/TotalPrice:\\|?\\$([0-9,]+\\.[0-9]+)/)||['',''])[1]"
    UNIT = "(document.body.innerText.match(/Unit Price: \\$([0-9.,]+)/)||['',''])[1]"
    p.wait("price at %d" % qty, "(()=>{const u=parseFloat(%s.replace(/,/g,'')), t=parseFloat(%s.replace(/,/g,'')); return %s[0].value==%s&&u>0&&Math.abs(t-u*%d)<0.02*t+0.02})()"
           % (UNIT, TOTAL, QTY, json.dumps(str(qty)), qty), 10)
    unit, total = p.js(UNIT), p.js(TOTAL)
    stock = p.js("(document.body.innerText.match(/\\n\\s*(In Stock|Backorder)\\s*\\n/)||['',''])[1]") or "?"
    press(p, "Add To Cart")
    rest(2.5)
    line = None
    for _ in range(4):                                       # the cart takes a moment to list it
        c = cart_page()
        Clock.step("cart lists it", 20)
        line = _mc_line(c, part)
        if line:
            break
    if not line:
        raise Stop("%s: added, but the cart does not list %s" % (name, part))
    if line[0] != qty:
        raise Stop("%s: the cart lists %d of %s, not %d" % (name, line[0], part, qty))
    total = "%.2f" % line[1]                                 # the cart's price: the quantity tier is applied there
    unit = "%.4f" % (line[1] / qty)
    return dict(item=name, qty=qty, part=part, unit=float(unit.replace(",", "")), total=float(total.replace(",", "")), stock=stock)


# ── the cart ─────────────────────────────────────────────────────────────────────────────
def cart_page():
    for t in pages():
        if "shopcart" in t["url"]:
            p = Page("shopcart")
            p.js("location.href=%s" % json.dumps(CART))
            break
    else:
        p = open_at(CART, "shopcart")
    rest(7)
    p = Page("shopcart")
    p.wait("cart", "/SHOPPING CART/.test(document.body.innerText)", 40)
    return p


def clear(log):
    """Delete every line of every cart. An assembled board's bare line goes with its assembly line."""
    n = 0
    p = cart_page()
    for k in range(80):
        if k % 8 == 7:                                       # a fresh page now and then, in case the list went stale
            p = cart_page()
        left = int(p.js("(document.body.innerText.match(/All \\((\\d+)\\)/)||[0,'0'])[1]"))
        if left == 0:
            log("carts: empty (%d line(s) deleted)" % n)
            return n
        r = p.js("(()=>{const e=[...document.querySelectorAll('i.icon-remove_icon')].filter(e=>e.offsetParent&&"
                 "!e.parentElement.className.includes('not-allowed')); if(!e.length) return 'none'; e[e.length-1].parentElement.click(); return 'ok'})()")
        if r != "ok":
            raise Stop("the cart holds %d item(s) and none can be deleted. The page: %s" % (left, p.text()[:600]))
        p.wait("delete question", "[...document.querySelectorAll('.el-popconfirm')].filter(e=>e.offsetParent).length>0", 10)
        p.js("(()=>{const d=[...document.querySelectorAll('.el-popconfirm')].filter(e=>e.offsetParent)[0];"
             " [...d.querySelectorAll('button')].find(b=>b.innerText.trim()=='Delete').click()})()")
        n += 1
        rest(3)
    raise Stop("the cart did not empty")


def totals(log):
    """Tick every line and read the cart's own summary."""
    p = cart_page()
    p.js("(()=>{for(const c of document.querySelectorAll('.el-checkbox')){ if(c.offsetParent&&!c.classList.contains('is-checked')"
         "&&!c.classList.contains('is-disabled')){ c.click(); } } })()")
    rest(6)
    t = p.text()
    i, j = t.find("SHOPPING CART"), t.find("SUMMARY")
    lines = re.sub(r"Recommended Deals For You.*", "", t[i:j])
    summ = t[j:j + 500]
    out = dict(lines=lines.strip(), merchandise=money((re.search(r"Merchandise Total \| (\S+)", summ) or [0, ""])[1]),
               shipping=money((re.search(r"Shipping Estimated \| (\S+)", summ) or [0, ""])[1]),
               weight=(re.search(r"Weight \| ([0-9.]+ ?kg)", summ) or [0, "?"])[1], summary=summ)
    log("cart: merchandise %s, shipping estimate %s, weight %s" % (out["merchandise"], out["shipping"], out["weight"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", default="", help="comma-separated items: just these")
    ap.add_argument("--skip", default="", help="comma-separated items to leave out")
    ap.add_argument("--no-pcb", action="store_true")
    ap.add_argument("--no-metal", action="store_true")
    ap.add_argument("--no-mc", action="store_true", help="leave out the JLCMC catalogue parts (motors, lever hardware)")
    ap.add_argument("--keep", action="store_true", help="do not clear the carts first")
    ap.add_argument("--clear", action="store_true", help="empty the carts and stop")
    ap.add_argument("--totals", action="store_true", help="read the cart as it stands and stop")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--steps", action="store_true", help="print every page action and its seconds")
    ap.add_argument("--where", action="store_true", help="the item and step a running script is at")
    ap.add_argument("--steel", default=os.environ.get("JLC_STEEL", ""), help="folder of the metal parts' STEP files")
    ap.add_argument("--json", default="", help="write the run's record to this file")
    a = ap.parse_args(argv)
    items = ([(n, "pcb", c) for n, c in PCBS.items()] + [(n, "metal", c) for n, c in METAL.items()]
             + [(n, "mc", c) for n, c in MC.items()])
    if a.where:
        try:
            print(open(Clock.status).read().strip(), "(now %s)" % time.strftime("%H:%M:%S"))
        except OSError:
            print("no run has written its place yet")
        return 0
    if a.list:
        for n, kind, c in items:
            src = (os.path.join("elec/out/fab", n + ".zip") if kind == "pcb" else "<--steel>/%s.step" % n if kind == "metal"
                   else "JLCMC " + c["part"])
            have = os.path.isfile(os.path.join(ROOT, src)) if kind == "pcb" else None
            print("%-16s %-5s x%-4d %s%s" % (n, kind, c["per"] * INSTRUMENTS, src,
                                             "" if have in (True, None) else "   (no package yet)"))
        return 0
    known = {n for n, _k, _c in items}
    only = {s for s in a.only.split(",") if s}
    skip = {s for s in a.skip.split(",") if s}
    if (only | skip) - known:
        raise SystemExit("not an item: %s (see --list)" % ", ".join(sorted((only | skip) - known)))
    todo = [(n, k, c) for n, k, c in items
            if (not only or n in only) and n not in skip
            and not (a.no_pcb and k == "pcb") and not (a.no_metal and k == "metal") and not (a.no_mc and k == "mc")]
    log = lambda s: print(s, flush=True)                    # noqa: E731
    Clock.show, Clock.log = a.steps, log
    rec = dict(when=time.strftime("%Y-%m-%d %H:%M"), instruments=INSTRUMENTS, added=[], failed=[])
    ensure_app(log)
    try:
        if a.totals:
            rec["cart"] = totals(log)
            print(rec["cart"]["lines"])
            return 0
        if not a.keep or a.clear:
            clear(log)
        if a.clear:
            return 0
        if any(k == "metal" for _n, k, _c in todo) and not os.path.isdir(a.steel):
            raise SystemExit("metal parts need --steel DIR (the STEP files; ask for an export of the current set)")
        for n, kind, c in todo:
            t0 = time.time()
            for attempt in (1, 2):
                Clock.start(n, kind)
                try:
                    r = (add_pcb(n, c, log) if kind == "pcb" else add_metal(n, c, a.steel, log) if kind == "metal"
                         else add_mc(n, c, log))
                    break
                except Stop as e:
                    Clock.done()
                    if attempt == 1 and "no answer for" not in str(e) and "as asked" not in str(e):
                        log("  again %-14s after: %s" % (n, str(e)[:200]))
                        continue
                    r, why = None, e
            if r is None:
                e = why
                rec["failed"].append(dict(item=n, why=str(e)))
                log("FAILED %-16s %s" % (n, str(e)[:700]))
                continue
            Clock.done()
            rec["added"].append(r)
            extra = ("%s, %s, parts %d/%d, board %s + assembly %s" % ((r["tier"], r["side"]) + r["parts"] + (r["pcb"], r["pcba"]))
                     if kind == "pcb" else "%s, %s" % (r["material"], r["read"]) if kind == "metal"
                     else "%s at $%s, %s" % (r["part"], r["unit"], r["stock"]))
            log("added  %-16s x%-4d $%-9s %s  (%d s)" % (n, r["qty"], r["total"], extra, time.time() - t0))
        rec["cart"] = totals(log)
    finally:
        Clock.done()
        rec["steps"] = Clock.times
        if a.json:
            with open(a.json, "w") as f:
                json.dump(rec, f, indent=1)
    return 1 if rec["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
