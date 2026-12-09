"""Album art for the thermostat: a media player's picture, square and small
enough for its card, as the PNG nestlocal reads on <base>/set/art/<entity>."""

from __future__ import annotations

from io import BytesIO

# How wide the thermostat shows album art, and a camera's still (the whole
# display; nestlocal takes up to 480).
SIZE = 168
SCREEN = 480
AREA_SIZE = SCREEN


def area_photo(data: bytes, size: int = AREA_SIZE) -> bytes | None:
    """A full-width room photograph fading into the screen's lower theme.

    Fit the scene into the upper 330/480 of the display, then fade between
    rows 250 and 330. The renderer clips the screen's circle and composites
    this alpha once over its selected theme. Apply EXIF orientation and retain
    existing transparency; never bake a theme or circular mask into the photo.
    """
    try:
        from PIL import Image, ImageChops, ImageOps
    except ImportError:
        return None
    try:
        with Image.open(BytesIO(data)) as image:
            image.draft("RGB", (size, size))
            height = max(1, round(size * 330 / SCREEN))
            scene = ImageOps.fit(
                ImageOps.exif_transpose(image).convert("RGBA"), (size, height), Image.Resampling.LANCZOS
            )
        fitted = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        fitted.paste(scene, (0, 0))
        fade_start = size * 250 / SCREEN
        fade_end = size * 330 / SCREEN
        values = []
        for y in range(size):
            t = max(0.0, min(1.0, (y - fade_start) / (fade_end - fade_start)))
            values.extend([round(255 * (1 - t * t * (3 - 2 * t)))] * size)
        mask = Image.new("L", (size, size))
        mask.putdata(values)
        fitted.putalpha(ImageChops.multiply(fitted.getchannel("A"), mask))
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    out = BytesIO()
    fitted.save(out, "PNG", optimize=True)
    return out.getvalue()


def thumbnail(data: bytes, size: int = SIZE) -> bytes | None:
    """The picture cropped square from its middle and scaled to `size`, as
    an RGB PNG; None if it isn't a picture Pillow reads."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    try:
        with Image.open(BytesIO(data)) as image:
            fitted = ImageOps.fit(image.convert("RGB"), (size, size), Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        return None
    out = BytesIO()
    fitted.save(out, "PNG", optimize=True)
    return out.getvalue()


# A battery face's picture: wide and low (a car side on) in the middle of a
# see-through square, as the thermostat takes any picture square.
PICTURE = (168, 75)


def cutout(data: bytes, box: tuple[int, int] = PICTURE) -> bytes | None:
    """The picture scaled to fit `box` whole, keeping where it's
    see-through, in the middle of a see-through square as wide as the box:
    an RGBA PNG; None if it isn't a picture Pillow reads."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    try:
        with Image.open(BytesIO(data)) as image:
            fitted = ImageOps.contain(image.convert("RGBA"), box, Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        return None
    side = box[0]
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(fitted, ((side - fitted.width) // 2, (side - fitted.height) // 2))
    out = BytesIO()
    square.save(out, "PNG", optimize=True)
    return out.getvalue()


def screen(data: bytes, size: int = SCREEN) -> bytes | None:
    """A camera's picture for the thermostat to fill its display with, as
    cheaply as can be: a JPEG already small enough (Home Assistant asks the
    camera for one that size) goes as it is, not even decoded; anything
    else is decoded at a fraction of its size (JPEG's own scaling), cropped
    square and sent as a JPEG. None if it isn't a picture."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format == "JPEG" and max(image.size) <= size * 5 // 3:
                return data
            image.draft("RGB", (size, size))
            fitted = ImageOps.fit(image.convert("RGB"), (size, size), Image.Resampling.BILINEAR)
    except (OSError, ValueError):
        return None
    out = BytesIO()
    fitted.save(out, "JPEG", quality=80)
    return out.getvalue()


def blank(data: bytes) -> bool:
    """Whether a picture is (all but) black: what a camera sends when it
    has no frame to give. Looked at small, so it costs little."""
    try:
        from PIL import Image
    except ImportError:
        return False
    try:
        with Image.open(BytesIO(data)) as image:
            image.draft("L", (64, 64))
            small = image.convert("L").resize((32, 32))
    except (OSError, ValueError):
        return False
    return small.getextrema()[1] <= 16
