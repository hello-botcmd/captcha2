import io
import secrets

from PIL import Image, ImageDraw, ImageFilter, ImageFont

_rand = secrets.SystemRandom()


def new_answer(length: int = 5) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(length))


def render(answer: str) -> bytes:
    """Distorted digits with noise, as PNG bytes."""
    width, height = 60 * len(answer) + 40, 110
    img = Image.new("RGB", (width, height), (245, 245, 240))
    font = ImageFont.load_default(size=58)
    for i, ch in enumerate(answer):
        tile = Image.new("RGBA", (70, 90), (0, 0, 0, 0))
        color = tuple(_rand.randint(10, 110) for _ in range(3))
        ImageDraw.Draw(tile).text((18, 10), ch, font=font, fill=color)
        tile = tile.rotate(_rand.uniform(-28, 28), resample=Image.Resampling.BICUBIC, expand=False)
        img.paste(tile, (15 + i * 60, _rand.randint(5, 18)), tile)
    draw = ImageDraw.Draw(img)
    for _ in range(7):
        draw.line([(_rand.randint(0, width), _rand.randint(0, height)) for _ in range(2)],
                  fill=tuple(_rand.randint(80, 190) for _ in range(3)), width=2)
    for _ in range(900):
        draw.point((_rand.randrange(width), _rand.randrange(height)), fill=(90, 90, 90))
    out = io.BytesIO()
    img.filter(ImageFilter.SMOOTH).save(out, "PNG")
    return out.getvalue()
