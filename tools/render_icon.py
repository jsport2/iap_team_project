"""Export the application's geometric SVG to PNG and multi-resolution Windows ICO.

Requires Pillow only when regenerating the assets. The app loads the exports.
"""
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageDraw


def main():
    assets = Path(__file__).resolve().parents[1] / "desktop" / "assets"
    scale = 8
    master = Image.new("RGBA", (128 * scale, 128 * scale))
    draw = ImageDraw.Draw(master)
    for shape in ElementTree.parse(assets / "kanana-notes.svg").getroot():
        tag = shape.tag.split("}")[-1]
        a = shape.attrib
        if tag == "polygon":
            points = [tuple(float(n) * scale for n in p.split(",")) for p in a["points"].split()]
            draw.polygon(points, fill=a["fill"])
        elif tag == "rect":
            x, y, w, h, rx = [float(a[k]) * scale for k in ("x", "y", "width", "height", "rx")]
            draw.rounded_rectangle((x, y, x+w-1, y+h-1), radius=rx, fill=a["fill"])
        elif tag != "title":
            raise ValueError(f"Unsupported icon shape: {tag}")
    icon = master.resize((256, 256), Image.Resampling.LANCZOS)
    icon.save(assets / "kanana-notes.png")
    icon.save(assets / "kanana-notes.ico", sizes=[(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])


if __name__ == "__main__":
    main()
