"""Render the LCARS wallpapers to PNG at the size of the largest screen.

    render_wall.py STARDATE OUTDIR GENERATOR:NAME [GENERATOR:NAME ...]

Each generator (wall_*.py) writes a 3840x2160 SVG in which only the STARDATE text changes from
run to run. The expensive part, the starfield with its blurs and gradients, is rendered once per
screen size and kept in ~/.cache/lcars/walls; after that a refresh only draws the stardate text
on top of the cached background, which takes a fraction of a second instead of several seconds.
"""
import hashlib, math, os, re, subprocess, sys, tempfile
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

SVG_W, SVG_H = 3840, 2160
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "lcars", "walls")
STARDATE_LINE = re.compile(r'^<text [^\n]*\by="([\d.]+)"[^\n]*font-size="([\d.]+)"[^\n]*>STARDATE [^<]*</text>$', re.M)


def screen_size():
    """Largest current monitor mode in pixels, from Mutter; None if it can't be asked."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        res = bus.call_sync("org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig",
                            "org.gnome.Mutter.DisplayConfig", "GetCurrentState", None, None,
                            Gio.DBusCallFlags.NONE, 3000, None).unpack()
        sizes = [(m[1], m[2]) for mon in res[1] for m in mon[1] if m[6].get("is-current")]
        return (max(w for w, _ in sizes), max(h for _, h in sizes)) if sizes else None
    except (GLib.Error, IndexError, TypeError):
        return None


def output_size():
    """The wallpapers are 16:9; scale them to cover the largest screen, never above 4K."""
    size = screen_size()
    if not size:
        return SVG_W, SVG_H
    s = min(1.0, max(size[0] / SVG_W, size[1] / SVG_H))
    return round(SVG_W * s), round(SVG_H * s)


def render_svg(svg, w, h):
    stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
    return GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, w, h, False, None)


def save_png(pixbuf, path):
    tmp = os.path.join(os.path.dirname(path), "." + os.path.basename(path) + ".tmp")
    pixbuf.savev(tmp, "png", ["compression"], ["1"])   # fast; the files are only read back locally
    os.replace(tmp, path)


def background(name, svg, w, h):
    """The wallpaper without its stardate, from the cache or freshly rendered."""
    key = hashlib.sha1(f"{w}x{h}\n{svg}".encode()).hexdigest()[:16]
    path = os.path.join(CACHE, f"{name}-{key}.png")
    if os.path.exists(path):
        return GdkPixbuf.Pixbuf.new_from_file(path)
    pb = render_svg(svg, w, h)
    os.makedirs(CACHE, exist_ok=True)
    for old in os.listdir(CACHE):          # drop backgrounds from older versions / screen sizes
        if old.startswith(name + "-") and old.endswith(".png"):
            os.remove(os.path.join(CACHE, old))
    save_png(pb, path)
    return pb


def render(gen, name, sd, outdir, w, h):
    with tempfile.NamedTemporaryFile("r", suffix=".svg") as f:
        subprocess.run([sys.executable, "-I", os.path.join(HERE, gen), sd, f.name], check=True)
        svg = f.read()
    m = STARDATE_LINE.search(svg)
    if not m:                              # unknown layout: render the whole thing every time
        save_png(render_svg(svg, w, h), os.path.join(outdir, f"{name}.png"))
        return
    pb = background(name, svg[:m.start()] + svg[m.end():], w, h).copy()
    # Draw only the strip of the picture that holds the stardate text: a whole-screen pass
    # would cost more than everything else together. Same translucent group as the frame.
    s = w / SVG_W
    y, size = float(m.group(1)), float(m.group(2))
    top, bot = max(0, math.floor((y - 1.3 * size) * s)), min(h, math.ceil((y + 0.5 * size) * s))
    vy, vh = top / s, (bot - top) / s
    strip = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SVG_W}" height="{vh}" '
             f'viewBox="0 {vy} {SVG_W} {vh}">\n<g opacity="0.92">\n{m.group(0)}\n</g>\n</svg>')
    text = render_svg(strip, w, bot - top)     # transparent except for the text
    text.composite(pb, 0, top, w, bot - top, 0, top, 1, 1, GdkPixbuf.InterpType.NEAREST, 255)
    save_png(pb, os.path.join(outdir, f"{name}.png"))


def main():
    sd, outdir, jobs = sys.argv[1], sys.argv[2], sys.argv[3:]
    w, h = output_size()
    for job in jobs:
        gen, name = job.split(":", 1)
        render(gen, name, sd, outdir, w, h)


if __name__ == "__main__":
    main()
