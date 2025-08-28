# tab画像用にサイズを変更する

from PIL import Image

img = Image.open("tab.png")
img.thumbnail((96, 74))
width, height = img.size

img_output = Image.new("RGBA", (96, 74), (255, 255, 255, 0))

padding_left = (96 - width) // 2
padding_top = (74 - height) // 2
img_output.paste(img, (padding_left, padding_top))

img_output.save("images/tab.png")
