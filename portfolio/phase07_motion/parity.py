"""Frame parity between the Python MP4 and the HyperFrames MP4 (mean abs error per sampled time)."""

import io
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).resolve().parent
TS = [0.2, 2.0, 3.3, 4.3, 6.0, 7.5, 9.5, 11.5]


def grab(f: Path, t: float) -> Image.Image:
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(b)).convert("RGB")


def main() -> None:
    sheet = Image.new("RGB", (2 * 480 + 30, len(TS) * 280 + 30), "#111111")
    d = ImageDraw.Draw(sheet)
    rows = []
    for i, t in enumerate(TS):
        a, b = grab(HERE / "film_python.mp4", t), grab(HERE / "film_hyperframes.mp4", t)
        mae = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3 / 255
        rows.append({"t": t, "mae": round(mae, 4)})
        sheet.paste(a.resize((480, 270)), (10, 20 + i * 280))
        sheet.paste(b.resize((480, 270)), (500, 20 + i * 280))
        d.text((14, 22 + i * 280), f"python t={t}", fill="white")
        d.text((504, 22 + i * 280), f"hyperframes t={t} mae={mae:.3f}", fill="white")
    sheet.save(HERE / "parity_python_vs_hyperframes.png")
    (HERE / "parity.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(rows)


if __name__ == "__main__":
    main()
