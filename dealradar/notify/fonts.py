"""Find a TrueType font on Linux, macOS or Windows (Korean needs a CJK font)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

LATIN = {
    True: ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
           "/System/Library/Fonts/Supplemental/Arial Bold.ttf", r"C:\Windows\Fonts\arialbd.ttf"],
    False: ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf", r"C:\Windows\Fonts\arial.ttf"],
}
CJK = {
    True: ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
           "/System/Library/Fonts/AppleSDGothicNeo.ttc", r"C:\Windows\Fonts\malgunbd.ttf"],
    False: ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
            "/System/Library/Fonts/AppleSDGothicNeo.ttc", r"C:\Windows\Fonts\malgun.ttf"],
}


@lru_cache(maxsize=64)
def font(size: int, bold: bool = False, lang: str = "en") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = (CJK[bold] + LATIN[bold]) if lang == "ko" else (LATIN[bold] + CJK[bold])
    for p in paths:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)
