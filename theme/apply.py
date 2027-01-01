#!/usr/bin/env python3
"""Put the Auxbox theme and logo on the web interface. Safe to run again, also after reinstalling it.
`apply.py --restore` restores the original look. Icons come from icons/ (rendered once from logo/*.svg)."""
import hashlib, json, pathlib, re, shutil, sys
from urllib.parse import quote
here = pathlib.Path(__file__).resolve().parent
dist = here.parent / "ui/node_modules/@cloudcli-ai/cloudcli/dist"
original = here / "original"
if not original.exists():
    original.mkdir()
    for name in ("index.html", "manifest.json", "logo.svg", "favicon.svg", "favicon.png", *(f"logo-{s}.png" for s in (32, 64, 128, 256, 512))): shutil.copy2(dist / name, original / name)
    shutil.copytree(dist / "icons", original / "icons")
for old in (dist / "assets").glob("auxbox-*.css"): old.unlink()
if "--restore" in sys.argv:
    shutil.copytree(original, dist, dirs_exist_ok=True); shutil.rmtree(dist / "theme", ignore_errors=True); print("original look restored"); raise SystemExit

# The app also uses fixed Tailwind grays, blues and purples. Move them into the graphite and cobalt family.
BLUE = ["#eef1ff", "#dfe4ff", "#c3cbff", "#9fadff", "#8394ff", "#5468f5", "#2f43e0", "#2231ce", "#1c29a6", "#1a2480"]
GRAPHITE = ["#f5f6f7", "#e9ebed", "#d8dbdf", "#bec2c8", "#a3a8b0", "#696e77", "#4c5058", "#34373d", "#202226", "#15161a"]
TW = {
  "blue": "239 246 255|219 234 254|191 219 254|147 197 253|96 165 250|59 130 246|37 99 235|29 78 216|30 64 175|30 58 138",
  "purple": "250 245 255|243 232 255|233 213 255|216 180 254|192 132 252|168 85 247|147 51 234|126 34 206|107 33 168|88 28 135",
  "indigo": "238 242 255|224 231 255|199 210 254|165 180 252|129 140 248|99 102 241|79 70 229|67 56 202|55 48 163|49 46 129",
  "gray": "249 250 251|243 244 246|229 231 235|209 213 219|156 163 175|107 114 128|75 85 99|55 65 81|31 41 55|17 24 39",
  "neutral": "250 250 250|245 245 245|229 229 229|212 212 212|163 163 163|115 115 115|82 82 82|64 64 64|38 38 38|23 23 23"}
swap = {}
for family, steps in TW.items():
    for old, new in zip(steps.split("|"), GRAPHITE if family in ("gray", "neutral") else BLUE):
        rgb = tuple(map(int, old.split()))
        swap[rgb] = tuple(int(new[i:i + 2], 16) for i in (1, 3, 5))
css = next((dist / "assets").glob("index-*.css")).read_text()
def triple(m):
    new = swap.get(tuple(map(int, m.group(2, 4, 5))))
    return m.group(0) if not new else m.group(1) + m.group(3).join(map(str, new))
css = re.sub(r"(rgba?\()(\d+)([ ,]+)(\d+)[ ,]+(\d+)", triple, css)
def hexa(m):
    new = swap.get(tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)))
    return m.group(0) if not new else "#%02x%02x%02x" % new + m.group(2)
css = re.sub(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?\b", lambda m: hexa(re.match(r"#(.{6})(.*)", m.group(0))), css)
# glyphs.json holds solid icons by lucide name. Each one replaces the line icon through a mask, so it keeps the text colour.
glyphs = json.loads((here / "glyphs.json").read_text())
def mask(d): return "url(\"data:image/svg+xml," + quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill-rule="evenodd" d="{d}"/></svg>', safe="=:/ '") + "\")"
every = ", ".join(f".lucide-{n}" for n in glyphs)
css += f"\nsvg:is({every}) {{ background: currentColor; -webkit-mask: var(--glyph) center / contain no-repeat; mask: var(--glyph) center / contain no-repeat; }}\nsvg:is({every}) > * {{ display: none; }}\n"
css += "".join(f"svg.lucide-{n} {{ --glyph: {mask(d)}; }}\n" for n, d in glyphs.items())
css += (here / "theme.css").read_text()
name = f"auxbox-{hashlib.sha256(css.encode()).hexdigest()[:10]}.css"  # new name per change, browsers keep assets for a year
(dist / "assets" / name).write_text(css)

html = (original / "index.html").read_text()
# The original stays first: diagram pages load it on demand and would otherwise put it after the theme.
html, n = re.subn(r'( *<link rel="stylesheet" crossorigin href=")/assets/index-[\w-]+\.css(">)', lambda m: m.group(0) + "\n" + m.group(1) + f"/assets/{name}" + m.group(2), html)
assert n == 1, "index.html changed, check by hand"
v = hashlib.sha256((here / "logo/logo.svg").read_bytes()).hexdigest()[:6]
for a, b in (("CloudCLI UI", "Auxbox"), ("Claude UI", "Auxbox"), ("#ffffff", "#18191b"), ("/favicon.svg", f"/favicon.svg?{v}"), ("/favicon.png", f"/favicon.png?{v}"), (".png\" />\n    <link rel=\"apple", f".png?{v}\" />\n    <link rel=\"apple")):
    html = html.replace(a, b)
(dist / "index.html").write_text(html)
m = json.loads((original / "manifest.json").read_text())
m.update(name="Auxbox", short_name="Auxbox", description="Your AI coding agents in the browser", background_color="#18191b", theme_color="#18191b")
m["icons"] = [{"src": f"/icons/icon-{s}x{s}.png?{v}", "sizes": f"{s}x{s}", "type": "image/png", "purpose": "any"} for s in (192, 512)]
m["icons"] += [{"src": f"/theme/maskable.png?{v}", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]
(dist / "manifest.json").write_text(json.dumps(m, indent=2))
(dist / "theme").mkdir(exist_ok=True)
for f in ("krona.woff2", "logo/mark-login.svg"): shutil.copy2(here / f, dist / "theme")
for svg in ("logo.svg", "favicon.svg"): shutil.copy2(here / "logo/logo.svg", dist / svg)
if (here / "icons").exists():
    for png in (here / "icons").glob("icon-*.png"): shutil.copy2(png, dist / "icons" / png.name)
    shutil.copy2(here / "icons/maskable.png", dist / "theme"); shutil.copy2(here / "icons/favicon.png", dist)
    for s, source in ((32, 72), (64, 72), (128, 128), (256, 384), (512, 512)): shutil.copy2(here / f"icons/icon-{source}x{source}.png", dist / f"logo-{s}.png")  # notification icon in sw.js
print("theme installed:", name)
