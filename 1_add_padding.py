# %%
import numpy as np
from PIL import Image

# %%
image_path = "input.png"  # 入力画像のパス
output_path = "add_padding.png"  # 出力画像のパス

# %%
img = Image.open(image_path)
# is_rgba = img.mode == "RGBA"
# if is_rgba:
# 	img = img.convert("RGB")

# %%
# 全てが背景に一致する行と列のindexを抽出
img_np = np.array(img)
background_mask = (img_np[:, :, -1] == 0)
valid_rows = np.all(background_mask, axis=1)
valid_cols = np.all(background_mask, axis=0)

# %%
list_start_end_row = []
list_start_end_col = []

tmp_start = 0
tmp_continue = False
for i, row in enumerate(valid_rows):
	if row:
		if not tmp_continue:
			tmp_start = i
			tmp_continue = True
	else:
		if tmp_continue:
			list_start_end_row.append((tmp_start, i - 1))
			tmp_continue = False
else:
	if tmp_continue:
		list_start_end_row.append((tmp_start, len(valid_rows) - 1))
		tmp_continue = False

for i, col in enumerate(valid_cols):
	if col:
		if not tmp_continue:
			tmp_start = i
			tmp_continue = True
	else:
		if tmp_continue:
			list_start_end_col.append((tmp_start, i - 1))
			tmp_continue = False
else:
	if tmp_continue:
		list_start_end_col.append((tmp_start, len(valid_cols) - 1))
		tmp_continue = False

# %%
top_4_rows = sorted(list_start_end_row, key=lambda x: x[1] - x[0], reverse=True)[:4]
top_4_cols = sorted(list_start_end_col, key=lambda x: x[1] - x[0], reverse=True)[:4]

top_4_rows_sorted = sorted(top_4_rows, key=lambda x: x[0])
top_4_cols_sorted = sorted(top_4_cols, key=lambda x: x[0])

# %%
row_split1 = (top_4_rows_sorted[1][0] + top_4_rows_sorted[1][1]) // 2
row_split2 = (top_4_rows_sorted[2][0] + top_4_rows_sorted[2][1]) // 2
col_split1 = (top_4_cols_sorted[1][0] + top_4_cols_sorted[1][1]) // 2
col_split2 = (top_4_cols_sorted[2][0] + top_4_cols_sorted[2][1]) // 2

# %%

top_left = [0, 0, row_split1, col_split1]
top_center = [0, col_split1, row_split1, col_split2]
top_right = [0, col_split2, row_split1, img_np.shape[1]]
middle_left = [row_split1, 0, row_split2, col_split1]
middle_center = [row_split1, col_split1, row_split2, col_split2]
middle_right = [row_split1, col_split2, row_split2, img_np.shape[1]]
bottom_left = [row_split2, 0, img_np.shape[0], col_split1]
bottom_center = [row_split2, col_split1, img_np.shape[0], col_split2]
bottom_right = [row_split2, col_split2, img_np.shape[0], img_np.shape[1]]

images = [
	(top_left, 0, 0),
	(top_center, 0, 1),
	(top_right, 0, 2),
	(middle_left, 1, 0),
	(middle_center, 1, 1),
	(middle_right, 1, 2),
	(bottom_left, 2, 0),
	(bottom_center, 2, 1),
	(bottom_right, 2, 2)
]


# %%
width, height = img.size

width_per_stamp = width // 3
height_per_stamp = height // 3

new_width_per_stamp = width_per_stamp * 5 // 4
new_height_per_stamp = height_per_stamp * 5 //4

padding_right = (new_width_per_stamp - width_per_stamp) // 2

new_width = new_width_per_stamp * 3
new_height = new_height_per_stamp * 3

# %%
new_img = Image.new("RGBA", (new_width, new_height), (255, 255, 255, 0))
# 新しい画像の各スタンプの位置を計算
for region, i, j in images:
	# 元の画像から切り出し
	cropped_img = img.crop((region[1], region[0], region[3], region[2]))
	cropped_width, cropped_height = cropped_img.size

	left = (j + 1) * new_width_per_stamp - padding_right - cropped_width
	upper = (i + 1) * new_height_per_stamp - cropped_height

	# 切り出した画像を新しい画像に貼り付け
	new_img.paste(cropped_img, (left, upper))

# %%
# 境界に線を引く
for i in range(1, 3):
	# 横線
	new_img.paste((0, 0, 0, 100), (0, i * new_height_per_stamp - 1, new_width, i * new_height_per_stamp + 1))
	# 縦線
	new_img.paste((0, 0, 0, 100), (i * new_width_per_stamp - 1, 0, i * new_width_per_stamp + 1, new_height))

# %%
new_img.save(output_path)

# %%
