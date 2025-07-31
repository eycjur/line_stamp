# imagesディレクトリ内の画像を読み込んで、main,tab以外を01から順番に改名する


import shutil
from pathlib import Path

input_dir = Path("images")
output_dir = Path("renamed_images")
output_dir.mkdir(exist_ok=True)

for i, img_path in enumerate(sorted(input_dir.glob("*.png"))):
	if "main" in img_path.name or "tab" in img_path.name:
		shutil.copy(img_path, output_dir / img_path.name)
		continue
	new_name = f"{i+1:02}.png"
	new_path = output_dir / new_name
	shutil.copy(img_path, new_path)
	print(f"Renamed {img_path} to {new_path}")
