"""Original charging-pin artwork; no third-party or official brand assets."""

from pathlib import Path
from PIL import Image, ImageDraw

folder = Path(__file__).resolve().parents[1] / "custom_components" / "mobidata" / "brand"
folder.mkdir(exist_ok=True)
for size, filename in ((256, "icon.png"), (512, "icon@2x.png")):
    image = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((35, 0, 477, 442), fill="#116b67")
    draw.polygon([(68, 330), (444, 330), (256, 511)], fill="#116b67")
    draw.rounded_rectangle((151, 77, 343, 332), radius=25, fill="white")
    draw.rectangle((174, 302, 320, 332), fill="#116b67")
    draw.polygon([(266, 104), (205, 213), (250, 213), (229, 279), (304, 169), (260, 169)], fill="#17a08a")
    image.resize((size, size), Image.Resampling.LANCZOS).save(folder / filename, optimize=True)
