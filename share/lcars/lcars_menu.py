"""LCARS overlay menu (bound to Super+R through ~/.local/bin/lcars-menu).

Up/Down select · Right opens a submenu · Left goes back up · Enter executes · Esc closes.
Pressing Super+R again while the menu is open closes it.

The menu stays running in the background with its window hidden, so Super+R only has to show
it: starting Python and GTK on every press took most of a second. It is started at login
(--gapplication-service) and by D-Bus on demand; lcars-menu sends it Activate, which toggles.
Debug: lcars-menu --screenshot FILE.png [PATH...]  renders the menu to a PNG and exits
(PATH = item indices to descend into, e.g. 0 5 for Command ▸ Self-Destruct).
"""
import os, subprocess, sys, time
# Skip GTK's start-up queries to xdg-desktop-portal (dark mode, fonts, ...): the menu styles
# itself, and those blocking D-Bus calls cost ~400 ms before the window can appear.
_gdk_debug = os.environ.get("GDK_DEBUG")
os.environ["GDK_DEBUG"] = ",".join(filter(None, [_gdk_debug, "no-portals"]))
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk

HOME = os.path.expanduser("~")
LCARS = os.path.join(HOME, ".local/bin/lcars")
SND = os.path.join(HOME, ".local/share/lcars/sounds")
CF = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "lcars")

CSS = """
window.lcars-overlay { background-color: rgba(0, 0, 0, 0.62); }
.lcars, .lcars label { font-family: "Antonio", "Ubuntu Condensed", sans-serif; font-weight: 600; color: #000; }
.panel { background-color: #000; padding: 26px; border-radius: 36px; }
.elbow-top    { background-color: #ff9900; border-top-left-radius: 46px; min-width: 150px; min-height: 64px; }
.elbow-bottom { background-color: #cc99cc; border-bottom-left-radius: 46px; min-width: 150px; min-height: 48px; }
.bar-top      { background-color: #ff9900; min-height: 18px; }
.bar-bottom   { background-color: #cc99cc; min-height: 14px; }
.bar-cap      { border-top-right-radius: 9px; border-bottom-right-radius: 9px; }
.block        { min-width: 150px; padding: 4px 12px; }
.block label  { font-size: 15px; }
.c1 { background-color: #ffcc99; } .c2 { background-color: #cc6666; } .c3 { background-color: #9999ff; }
.c4 { background-color: #ff9966; } .c5 { background-color: #cc99cc; } .c6 { background-color: #ff9900; }
.lcars label.title    { color: #ff9900; font-size: 44px; letter-spacing: 3px; }
.lcars label.crumb    { color: #cc99cc; font-size: 20px; letter-spacing: 2px; }
.lcars label.stardate { color: #ffcc99; font-size: 18px; letter-spacing: 2px; }
.item     { background-color: #4a3f66; border-radius: 999px; padding: 9px 26px; margin: 4px 0; min-width: 440px; }
.lcars .item label { color: #c9b8ff; font-size: 24px; letter-spacing: 2px; }
.item.selected { background-color: #ff9900; }
.lcars .item.selected label { color: #000; }
.lcars .item.danger label { color: #ff8a7a; }
.item.danger { background-color: #4a1a1e; }
.item.danger.selected { background-color: #ff3a2a; }
.lcars .item.danger.selected label { color: #000; }
.lcars .item label.mark { color: #ffcc00; }
.lcars .item.selected label.mark { color: #000; }
.lcars label.hint { color: #ffcc99; font-size: 17px; letter-spacing: 1px; margin-top: 10px; }
.lcars label.keys { color: #9999ff; font-size: 15px; letter-spacing: 2px; }
"""


class Item:
    def __init__(self, label, cmd=None, children=None, hint="", mark=False, value=None,
                 danger=False, close=True):
        self.label, self.cmd, self.children, self.hint = label, cmd, children, hint
        self.mark, self.value, self.danger, self.close = mark, value, danger, close


def parse_status(out):
    return dict(line.split("=", 1) for line in (out or "").splitlines() if "=" in line)


def lcars_status():
    try:
        out = subprocess.run([LCARS, "status"], capture_output=True, text=True, timeout=3).stdout
    except Exception:
        out = ""
    return parse_status(out)


def build_menu(s):
    alert, helm = s.get("alert", "green"), s.get("helm", "impulse")
    cloak_on, night_on = s.get("cloak") == "on", s.get("night") == "on"
    shields_up = s.get("shields") == "up"
    sound_on = s.get("sound", "on") == "on"
    messages_on = s.get("messages", "on") == "on"
    sd_active = s.get("selfdestruct") == "on"

    def pick(key, cur, normal, label, hint):  # one of a station's settings; the active one is marked
        if cur == key and key != normal:
            hint += "  ·  ACTIVE — select again to stand down"
        return Item(label, cmd=["toggle", key], hint=hint, mark=(cur == key))

    def switch(key, on, label, hint):
        if on:
            hint += "  ·  ACTIVE — select again to switch off"
        return Item(label, cmd=["toggle", key], hint=hint, mark=on)

    return Item("MAIN", children=[
        Item("COMMAND", hint="Alert status, Captain's Log and self-destruct", children=[
            pick("green", alert, "green", "CONDITION GREEN", "Cancel the alert. Other stations keep their settings."),
            pick("yellow", alert, "green", "YELLOW ALERT", "Amber wallpaper and accent. A milder warning state."),
            pick("red", alert, "green", "RED ALERT", "Red LCARS wallpaper, pulsing red accent, klaxon."),
            Item("CAPTAIN'S LOG", cmd=["log"], hint="Write a stardated entry to ~/captains-log.md"),
            Item("READ CAPTAIN'S LOG", cmd=["log-open"], hint="Open ~/captains-log.md"),
            Item("SELF-DESTRUCT", danger=True, hint="10 second countdown, then power off. Can be aborted.", children=[
                Item("CODE 0-0-0-DESTRUCT-0", cmd=["self-destruct", "start"], danger=True,
                     hint="Starts the countdown. Shutdown in 10 seconds unless aborted."),
                Item("ABORT SELF-DESTRUCT", cmd=["self-destruct", "abort"], mark=sd_active,
                     hint="Countdown running!" if sd_active else "Stops a running countdown."),
            ]),
            Item("ALL STATIONS STAND DOWN", cmd=["stand-down"],
                 hint="Condition green, full impulse, cloak and ship's night off. Shields stay as they are."),
        ]),
        Item("HELM", hint="Speed: the power profile", children=[
            pick("stop", helm, "impulse", "ALL STOP", "Power-saver profile."),
            pick("impulse", helm, "impulse", "FULL IMPULSE", "Normal cruising: your own power profile."),
            pick("warp", helm, "impulse", "WARP 9", "Performance profile and the blue warp wallpaper."),
        ]),
        Item("TACTICAL", hint="Shields and cloak", children=[
            Item("SHIELDS DOWN" if shields_up else "SHIELDS UP", cmd=["shields", "toggle"], mark=shields_up,
                 hint=("Turn Do Not Disturb off again." if shields_up
                       else "Turn Do Not Disturb on.")),
            switch("cloak", cloak_on, "CLOAK", "Grey wallpaper, dimmed screen, sound muted, Do Not Disturb."),
        ]),
        Item("OPERATIONS", hint="Communications, transporter, reports and ship's systems", children=[
            Item("HAIL", cmd=["hail"], hint="Test the hail. From a terminal:  make; hail Build done"),
            Item("AWAY TEAM", cmd=["away-team"], hint="Transporter effect, mute, suspend (no lock screen). Sound returns on wake-up."),
            Item("DAMAGE REPORT", cmd=["damage-report"], hint="Disk, battery, memory, failed services and updates."),
            switch("night", night_on, "SHIP'S NIGHT", "Starfield wallpaper, Night Light on, dark style."),
            Item("UPDATE STARDATE", cmd=["stardate"], hint="Redraw all wallpapers with today's stardate."),
        ]),
        Item("COMPUTER", hint="Sound effects and messages", children=[
            Item("SOUND EFFECTS", cmd=["sound", "toggle"], value="ON" if sound_on else "OFF", close=False,
                 hint="Enter switches all LCARS sounds (menu beeps included) on or off."),
            Item("LCARS MESSAGES", cmd=["messages", "toggle"], value="ON" if messages_on else "OFF", close=False,
                 hint="Enter switches the status notifications on or off. "
                      "Hail, damage report and self-destruct are always shown."),
        ]),
        Item("CLOSE", cmd=[], hint="Close the menu (Esc also works)."),
    ])


def stardate():
    return f"{(time.time() - 946728000) / 1e5:.2f}"


def play(name):
    try:
        if open(os.path.join(CF, "sound")).read().strip() == "off":
            return
    except OSError:
        pass
    for ext in ("oga", "ogg", "wav", "flac"):
        f = os.path.join(SND, "custom", f"{name}.{ext}")
        if os.path.exists(f):
            break
    else:
        f = os.path.join(SND, f"{name}.wav")
    if os.path.exists(f):
        subprocess.Popen(["pw-play", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


class Menu(Gtk.ApplicationWindow):
    def __init__(self, app, path=None):
        super().__init__(application=app, title="LCARS")
        self.add_css_class("lcars-overlay")
        self.set_decorated(False)
        self.stack = []          # list of (item, selected index)
        self.status = lcars_status()
        self.root = build_menu(self.status)
        self.stack = [[self.root, 0]]
        for idx in path or []:
            node = self.current()[0].children[idx]
            self.current()[1] = idx
            self.stack.append([node, 0])
        self.was_active = False

        outer = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.panel = outer
        outer.add_css_class("lcars"); outer.add_css_class("panel")
        self.set_child(outer)

        grid = Gtk.Grid(column_spacing=14, row_spacing=8)
        outer.append(grid)
        # top: elbow + bar + title
        grid.attach(Gtk.Box(css_classes=["elbow-top"]), 0, 0, 1, 1)
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tb = Gtk.Box(spacing=6)
        for cls, w in (("c6", 0), ("c3", 60), ("c1", 30)):
            b = Gtk.Box(css_classes=["bar-top", cls] + (["bar-cap"] if cls == "c1" else []), hexpand=(w == 0))
            if w: b.set_size_request(w, -1)
            tb.append(b)
        top.append(tb)
        hdr = Gtk.Box()
        self.crumb = Gtk.Label(xalign=0, css_classes=["crumb"], hexpand=True, valign=Gtk.Align.END)
        hdr.append(self.crumb)
        hdr.append(Gtk.Label(label="LCARS", css_classes=["title"]))
        top.append(hdr)
        grid.attach(top, 1, 0, 1, 1)
        # left column blocks
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for cls, h, num in (("c1", 70, "02-7719"), ("c2", 140, "03-1138"), ("c3", 50, "04-2246"), ("c4", 110, "05-9862")):
            b = Gtk.Box(css_classes=["block", cls], vexpand=(cls == "c2"))
            b.set_size_request(-1, h)
            b.append(Gtk.Label(label=num, hexpand=True, xalign=1, valign=Gtk.Align.END))
            col.append(b)
        grid.attach(col, 0, 1, 1, 1)
        # items
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(self.list)
        self.hint = Gtk.Label(xalign=0, css_classes=["hint"], wrap=True, max_width_chars=48)
        body.append(self.hint)
        grid.attach(body, 1, 1, 1, 1)
        # bottom: elbow + bar + key help
        grid.attach(Gtk.Box(css_classes=["elbow-bottom"]), 0, 2, 1, 1)
        bot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        bb = Gtk.Box(spacing=6)
        for cls, w in (("c5", 0), ("c4", 40), ("c2", 90), ("c5", 30)):
            b = Gtk.Box(css_classes=["bar-bottom", cls] + (["bar-cap"] if w == 30 else []), hexpand=(w == 0))
            if w: b.set_size_request(w, -1)
            bb.append(b)
        bot.append(bb)
        foot = Gtk.Box(spacing=28)
        foot.append(Gtk.Label(label="↑↓ SELECT   → OPEN   ← BACK   ⏎ EXECUTE   ESC CLOSE",
                              css_classes=["keys"], hexpand=True, xalign=0))
        self.sd_label = Gtk.Label(label=f"STARDATE {stardate()}", css_classes=["stardate"])
        foot.append(self.sd_label)
        bot.append(foot)
        grid.attach(bot, 1, 2, 1, 1)

        if app.shot:             # screenshot mode: ignore the keyboard
            self.render(); return
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)
        self.connect("notify::is-active", self.on_active)
        self.connect("close-request", self.on_close)
        self.render()

    # ---- state helpers ----
    def current(self):
        return self.stack[-1]

    def render(self):
        node, sel = self.current()
        child = self.list.get_first_child()
        while child:
            nxt = child.get_next_sibling(); self.list.remove(child); child = nxt
        for i, it in enumerate(node.children):
            row = Gtk.Box(css_classes=["item"] + (["selected"] if i == sel else []) + (["danger"] if it.danger else []))
            mark = Gtk.Label(label="●" if it.mark else "", css_classes=["mark"], xalign=0)
            mark.set_size_request(30, -1)
            row.append(mark)
            row.append(Gtk.Label(label=it.label, xalign=0, hexpand=True))
            right = "▸" if it.children else (it.value or "")
            row.append(Gtk.Label(label=right))
            self.list.append(row)
        names = [n.label for n, _ in self.stack[1:]]
        self.crumb.set_label(" ▸ ".join(["MAIN MENU"] + names))
        self.hint.set_label(node.children[sel].hint)

    def refresh(self, status=None):
        """Rebuild the tree from fresh status, keeping the position."""
        positions = [s for _, s in self.stack]
        self.status = lcars_status() if status is None else status
        root = build_menu(self.status)
        self.stack = [[root, positions[0]]]
        for p in positions[1:]:
            parent, psel = self.stack[-1]
            self.stack.append([parent.children[psel], p])
        self.render()

    # ---- input ----
    def on_key(self, _ctrl, keyval, _code, _state):
        node, sel = self.current()
        n = len(node.children)
        name = Gdk.keyval_name(keyval)
        if name == "Up":
            self.current()[1] = (sel - 1) % n; play("beep-move")
        elif name == "Down":
            self.current()[1] = (sel + 1) % n; play("beep-move")
        elif name == "Right":
            if node.children[sel].children:
                self.stack.append([node.children[sel], 0]); play("beep-enter")
            else:
                play("beep-error")
        elif name == "Left":
            if len(self.stack) > 1:
                self.stack.pop(); play("beep-back")
            else:
                play("beep-error")
        elif name in ("Return", "KP_Enter"):
            it = node.children[sel]
            if it.children:
                self.stack.append([it, 0]); play("beep-enter")
            else:
                self.execute(it); return True
        elif name == "Escape":
            self.close(); return True
        else:
            return False
        self.render()
        return True

    def execute(self, it):
        if not it.cmd:
            self.close(); return
        if it.close:
            play("beep-select")
            subprocess.Popen([LCARS, *it.cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL, start_new_session=True)
            self.close()
        else:
            subprocess.run([LCARS, *it.cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.refresh()

    def on_active(self, *_):
        if self.is_active():
            self.was_active = True
        elif self.was_active:
            self.close()   # clicked elsewhere / switched away

    def on_close(self, *_):
        """Hide instead of destroying, so the next Super+R is instant."""
        self.set_visible(False)
        return True

    def show_fresh(self):
        """Open at the main menu. It shows the last known state of the stations at once and
        then asks `lcars status` in the background, updating the marks if anything changed
        (e.g. a command run from a terminal) -- waiting for it first would delay the window."""
        self.was_active = False
        self.stack = [[build_menu(self.status), 0]]
        self.sd_label.set_label(f"STARDATE {stardate()}")
        self.render()
        self.fullscreen()
        self.present()
        try:
            proc = Gio.Subprocess.new([LCARS, "status"], Gio.SubprocessFlags.STDOUT_PIPE
                                      | Gio.SubprocessFlags.STDERR_SILENCE)
            proc.communicate_utf8_async(None, None, self.on_status)
        except GLib.Error:
            pass

    def on_status(self, proc, res):
        try:
            _, out, _ = proc.communicate_utf8_finish(res)
        except GLib.Error:
            return
        status = parse_status(out)
        if status != self.status:
            self.refresh(status)


class App(Gtk.Application):
    def __init__(self, shot=None, path=None):
        flags = Gio.ApplicationFlags.NON_UNIQUE if shot else Gio.ApplicationFlags.DEFAULT_FLAGS
        super().__init__(application_id="local.lcars.Menu", flags=flags)
        self.win, self.shot, self.path = None, shot, path

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # GTK is initialised by now: don't pass the debug flag on to the commands we run
        if _gdk_debug is None: os.environ.pop("GDK_DEBUG", None)
        else: os.environ["GDK_DEBUG"] = _gdk_debug
        prov = Gtk.CssProvider()
        prov.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        if self.shot:
            return
        quit_ = Gio.SimpleAction.new("quit", None)    # used by install.sh to restart a new version
        quit_.connect("activate", lambda *_: self.quit())
        self.add_action(quit_)
        self.hold()                                   # stay running with no window shown
        self.win = Menu(self)                         # built now, so showing it later is quick
        self.win.realize()

    def do_activate(self):
        if self.shot:
            self.win = Menu(self, self.path)
            self.win.set_default_size(1400, 900)
            self.win.present()
            GLib.timeout_add(700, self.save_shot)
        elif self.win.get_visible():                  # second Super+R press: toggle closed
            self.win.close()
        else:
            self.win.show_fresh()

    def save_shot(self):
        w = self.win
        paint = Gtk.WidgetPaintable.new(w)
        snap = Gtk.Snapshot()
        paint.snapshot(snap, w.get_width(), w.get_height())
        node = snap.to_node()
        tex = w.get_native().get_renderer().render_texture(node, None)
        tex.save_to_png(self.shot)
        print("saved", self.shot)
        self.quit()
        return False


if __name__ == "__main__":
    shot, path = None, []
    if len(sys.argv) > 2 and sys.argv[1] == "--screenshot":
        shot, path = sys.argv[2], [int(x) for x in sys.argv[3:]]
    service = "--gapplication-service" in sys.argv[1:]
    sys.exit(App(shot, path).run([sys.argv[0]] + (["--gapplication-service"] if service else [])))
