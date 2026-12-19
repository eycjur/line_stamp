import base64
import json
import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image

import app
from stamps import png


class GenerationTest(unittest.TestCase):
    @patch("gateway.urlopen")
    def test_multimodel(self, request):
        art = Image.new("RGB", (100, 100), "lime")
        art.paste("red", (10, 10, 90, 90))
        encoded = base64.b64encode(png(art)).decode()

        def response(req, timeout):
            self.assertEqual(req.get_header("Authorization"), "Bearer test")
            body = json.loads(req.data)
            if body["model"].startswith("google/"):
                self.assertTrue(req.full_url.endswith("/chat/completions"))
                image = {"image_url": {"url": "data:image/png;base64," + encoded}}
                result = {"choices": [{"message": {"images": [image]}}]}
            else:
                self.assertTrue(req.full_url.endswith("/images/generations"))
                result = {"data": [{"b64_json": encoded}]}
            return BytesIO(json.dumps(result).encode())

        request.side_effect = response
        for model in app.MODELS:
            result = app.render(["最高", model, 1, "ラッコ"], "test")
            for name, size in [("stamp", (320, 320)), ("tab", (96, 74))]:
                with Image.open(BytesIO(base64.b64decode(result[name]))) as im:
                    self.assertEqual(im.size, size)
                    self.assertEqual(im.getpixel((0, 0))[3], 0)
            body = json.loads(request.call_args.args[0].data)
            self.assertEqual(body.get("quality"), "low" if model == "gpt" else None)
            if model == "gemini":
                self.assertEqual(body["providerOptions"]["google"]["imageConfig"],
                                 {"aspectRatio": "1:1", "imageSize": "512"})
            else:
                self.assertEqual(body["size"], "512x512" if model == "flux" else "1024x1024")
            self.assertIn("ラッコが", json.dumps(body, ensure_ascii=False))
        with self.assertRaises(ValueError):
            app.render(["最高", "unknown", 1, "猫"], "test")
        self.assertEqual(request.call_count, 3)

    def test_cutout(self):
        from gateway import cutout, GenerationError
        for bg in ["#48d448", "#26bb30", "#00000000"]:
            image = Image.new("RGBA", (100, 100), bg)
            image.paste("red", (20, 20, 80, 80))
            self.assertEqual(cutout(image).getbbox(), (20, 20, 80, 80))
        with self.assertRaises(GenerationError):
            cutout(Image.new("RGB", (100, 100), "white"))

    @patch("gateway.urlopen")
    def test_empty_response(self, request):
        request.return_value = BytesIO(b'{"data":[]}')
        with self.assertLogs(level="WARNING") as logs:
            result = app.outcome(["非公開", "flux", 1, "猫"], "test")
        self.assertIn("画像が返りません", result["error"])
        self.assertNotIn("非公開", str(logs.output))
        self.assertEqual(json.loads(request.call_args.args[0].data)["response_format"], "b64_json")

    @patch("app.outcome")
    def test_batch(self, outcome):
        from threading import Barrier
        from unittest.mock import Mock
        barrier = Barrier(12)

        def finish(target, api_key):
            barrier.wait(timeout=5)
            return {"stamp": str(target)}

        outcome.side_effect = finish
        handler = Mock(wfile=BytesIO())
        app.Handler.stream_batch(handler, list(range(12)), "test")
        rows = [json.loads(line) for line in handler.wfile.getvalue().splitlines()]
        self.assertEqual({row["index"]: row["stamp"] for row in rows},
                         {i: str(i) for i in range(12)})
