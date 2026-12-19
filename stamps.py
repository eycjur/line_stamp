from io import BytesIO
import base64
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = "/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc"


def caption(text):
    label = text.replace(r"\n", "\n")
    for size in range(56, 5, -1):
        font = ImageFont.truetype(FONT, size)
        stroke = max(1, size // 10)
        layer = Image.new("RGBA", (320, 140))
        draw = ImageDraw.Draw(layer)
        style = dict(font=font, align="center", stroke_width=stroke, spacing=stroke*2)
        left, top, right, bottom = draw.multiline_textbbox((0, 0), label, **style)
        if right-left <= 300 and bottom-top <= 130:
            draw.multiline_text((-left, -top), label, fill="#252338",
                                stroke_fill="white", **style)
            return layer.crop(layer.getbbox())
    raise ValueError("文字が収まりません。フレーズを短くしてください。")


def compose(animal, text):
    if not animal.getbbox() or animal.getchannel("A").getextrema()[0] != 0:
        raise ValueError("背景透過のイラストが必要です。")
    animal = animal.crop(animal.getbbox())
    label = caption(text)
    height = 296 - label.height
    art = ImageOps.contain(animal, (300, height), Image.Resampling.LANCZOS)
    stamp = Image.new("RGBA", (320, 320))
    y = 10 + (height - art.height)//2
    stamp.alpha_composite(label, ((320-label.width)//2, y))
    stamp.alpha_composite(art, ((320-art.width)//2, y + label.height + 4))
    return stamp, ImageOps.pad(animal, (96, 74))


def png(image):
    output = BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def archive(selected):
    if not isinstance(selected, list) or not selected:
        raise ValueError("画像を選択してください")
    output = BytesIO()
    with ZipFile(output, "w") as bundle:
        for i, item in enumerate(selected, 1):
            raw = base64.b64decode(item["stamp"], validate=True)
            with Image.open(BytesIO(raw), formats=["PNG"]) as stamp:
                if stamp.size != (320, 320):
                    raise ValueError("画像サイズが不正です")
                bundle.writestr(f"{i:02}.png", raw)
                if i == 1:
                    bundle.writestr("main.png", png(stamp.resize((240, 240), Image.Resampling.LANCZOS)))
                    bundle.writestr("tab.png", base64.b64decode(item["tab"], validate=True))
    return output.getvalue()
