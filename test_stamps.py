import unittest
from io import BytesIO
import base64
from zipfile import ZipFile

from PIL import Image

from stamps import archive, caption, compose, png


class StampTest(unittest.TestCase):
    def test_manual_line_breaks(self):
        single = caption("とりあえず寝てから考える")
        double = caption(r"とりあえず\n寝てから考える")
        self.assertLessEqual(single.width, 300)
        self.assertLess(single.height, 35)
        self.assertGreater(double.height, 2 * single.height)
        self.assertEqual(double.tobytes(), caption("とりあえず\n寝てから考える").tobytes())

    def test_export(self):
        art = Image.new("RGBA", (400, 500))
        art.paste("red", (100, 50, 300, 450))
        text = "とりあえず寝てから考える"
        label = caption(text)
        self.assertIn((255, 255, 255, 255), label.get_flattened_data())
        selected = []
        for phrase in [text, "了解"]:
            stamp, tab = compose(art, phrase)
            selected.append({"stamp": base64.b64encode(png(stamp)).decode(),
                             "tab": base64.b64encode(png(tab)).decode()})
        with ZipFile(BytesIO(archive(selected))) as z:
            sizes = {"01.png": (320, 320), "02.png": (320, 320),
                     "main.png": (240, 240), "tab.png": (96, 74)}
            self.assertEqual(set(z.namelist()), set(sizes))
            for name, size in sizes.items():
                im = Image.open(BytesIO(z.read(name)))
                self.assertEqual(im.size, size)
                self.assertEqual(im.mode, "RGBA")
                if name[0].isdigit():
                    x, y, r, b = im.getbbox()
                    self.assertGreaterEqual(min(x, y, 320-r, 320-b), 10)
        with self.assertRaises(ValueError):
            compose(Image.new("RGBA", (100, 100), "red"), text)
