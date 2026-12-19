from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont


def load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parent / "figures" / "prisma_flow_provisional.png"


def main() -> None:
    width, height = 1500, 2050
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    font = load_font(28)
    count_font = load_font(27, bold=True)
    title_font = load_font(31, bold=True)
    note_font = load_font(23)
    boxes = [
        ("Records retrieved across eight OpenAlex query families", "n = 796"),
        ("Duplicate DOI/title records removed", "n = 109"),
        ("Deduplicated records screened", "n = 687"),
        ("Excluded across cascading title/abstract eligibility rules", "n = 586"),
        ("Reports sought for retrieval", "n = 101"),
        ("Reports not retrieved after direct and fallback attempts", "n = 42"),
        ("Full-text reports assessed", "n = 59"),
        ("Low empirical signal; pending human exclusion confirmation", "n = 6"),
        ("Provisionally eligible for expanded evidence charting", "n = 53"),
    ]
    left, box_w, box_h, gap = 180, 1140, 150, 55
    y = 105
    title = "Provisional PRISMA-ScR Flow (Human Validation Pending)"
    title_box = draw.textbbox((0, 0), title, font=title_font)
    draw.text(((width - (title_box[2] - title_box[0])) / 2, 35), title, fill="black", font=title_font)
    for index, (label, count) in enumerate(boxes):
        draw.rounded_rectangle((left, y, left + box_w, y + box_h), radius=8, outline="black", width=3, fill=(248, 250, 252))
        wrapped = textwrap.wrap(label, width=64)
        draw.multiline_text((left + 35, y + 25), "\n".join(wrapped), fill="black", font=font, spacing=4)
        draw.text((left + 35, y + 105), count, fill="black", font=count_font)
        if index < len(boxes) - 1:
            x = width // 2
            draw.line((x, y + box_h, x, y + box_h + gap - 12), fill="black", width=3)
            draw.polygon([(x - 8, y + box_h + gap - 20), (x + 8, y + box_h + gap - 20), (x, y + box_h + gap - 5)], fill="black")
        y += box_h + gap
    note = "Counts are generated from archived search, retrieval, and evidence-scan logs. Final inclusion requires two-author consensus."
    draw.multiline_text((180, height - 80), "\n".join(textwrap.wrap(note, width=104)), fill="black", font=note_font, spacing=3)
    image.save(OUTPUT, dpi=(300, 300))
    print(OUTPUT)


if __name__ == "__main__":
    main()
