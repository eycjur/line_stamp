# 3*3に画像を分割する
# %%
from PIL import Image

num = input("出力ファイルの番号を入力してください: ")

input_path = "add_text.png"  # 入力画像のパス
output_prefix = f"{num}split_image"  # 出力画像のプレフィックス

# 画像を開く
img = Image.open(input_path)
width, height = img.size


# 分割サイズを計算
split_width = width // 3
split_height = height // 3

# 画像を分割して保存
for i in range(3):
	for j in range(3):
		left = j * split_width
		upper = i * split_height
		right = left + split_width
		lower = upper + split_height
		
		# 画像を切り出す
		img_cropped = img.crop((left, upper, right, lower))
		img_cropped = img_cropped.resize((240 + 12, 240 + 12), Image.LANCZOS)
		img_cropped.crop((6, 6, 240 + 6, 240 + 6)).save(f"{output_prefix}_{i}_{j}.png")

# %%
