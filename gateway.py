import base64
import json
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageChops, ImageStat

MODELS = {
    "gemini": "google/gemini-3.1-flash-image",
    "gpt": "openai/gpt-image-2",
    "flux": "bfl/flux-2-pro",
}
ANIMALS = ["猫", "柴犬", "うさぎ", "パンダ", "レッサーパンダ", "カワウソ", "アザラシ", "ペンギン",
           "ハリネズミ", "リス", "ハムスター", "キツネ", "タヌキ", "コアラ", "カピバラ", "ラッコ",
           "ナマケモノ", "アルパカ", "シマエナガ", "フクロウ", "ひよこ", "クマ", "ゾウ", "ブタ"]
POSES = ["正面から素直に反応", "全身で大げさに表現",
         "控えめな目線で表現", "小道具を一つ使いユーモラスに表現"]


class GenerationError(Exception):
    pass


def cutout(image):
    # 背景専用の緑をアルファに変換し、輪郭の緑かぶりを抑える。
    red, green, blue, alpha = image.convert("RGBA").split()
    other = ImageChops.lighter(red, blue)
    excess = ImageChops.subtract(green, other)
    if alpha.histogram()[0] >= image.width * image.height * 0.05:
        return image.convert("RGBA")
    # 背景の彩度は生成ごとに異なる。外周の緑の強さから透過のしきい値を決める。
    border = Image.new("L", image.size, 255)
    w, h = image.size
    border.paste(0, (1, 1, w-1, h-1))
    strength = ImageStat.Stat(excess, border).median[0]
    if strength < 65:
        raise GenerationError("緑の背景を検出できませんでした")
    cutoff = min(165, strength * 0.8)
    mask = excess.point(lambda x: max(0, min(255, 330 - 330*x/cutoff)))
    if mask.getbbox() is None:
        raise GenerationError("背景以外の部分を検出できませんでした")
    return Image.merge("RGBA", (red, ImageChops.darker(green, other), blue,
                                ImageChops.darker(alpha, mask)))


def generate(text, model, variant, animal, api_key):
    template = Path(__file__).parent / "prompts" / "stamp_prompt.md"
    prompt = template.read_text().format(text=json.dumps(text, ensure_ascii=False),
                                         pose=animal + "が" + POSES[variant-1])
    payload = {"model": MODELS[model]}
    if model == "gemini":
        endpoint = "chat/completions"
        payload["providerOptions"] = {
            "google": {"imageConfig": {"aspectRatio": "1:1", "imageSize": "512"}}
        }
        payload["messages"] = [{"role": "user", "content": prompt}]
    else:
        endpoint = "images/generations"
        payload.update(prompt=prompt, n=1)
        if model == "gpt":
            payload.update(size="1024x1024", quality="low")
        elif model == "flux":
            payload.update(size="512x512", response_format="b64_json")
    request = Request("https://ai-gateway.vercel.sh/v1/" + endpoint,
                      data=json.dumps(payload).encode(),
                      headers={"Authorization": "Bearer " + api_key,
                               "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=240) as response:
            result = json.load(response)
        if model == "gemini":
            images = result["choices"][0]["message"]["images"]
            encoded = images[0]["image_url"]["url"].split(",", 1)[1]
        else:
            encoded = result["data"][0]["b64_json"]
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as error:
        raise GenerationError("生成先から画像が返りませんでした") from error
    try:
        with Image.open(BytesIO(base64.b64decode(encoded))) as image:
            return cutout(image)
    except (OSError, ValueError, TypeError) as error:
        raise GenerationError("返された画像を読み込めませんでした") from error
