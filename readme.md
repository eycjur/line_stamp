# 作成手順

1. プロンプトを元にChatGPTで画像を生成し、`input.png`として保存
2. 生成した画像を`1_add_padding.py`でパディングを追加
3. Canvaを用いてテキストを追加（袋文字とすること）し、`add_text.png`として保存
4. `3_split.py`で画像を分割

## 登録手順

1. main画像を作成
   1. 適当な画像をmainに改名する
2. タブ画像を作成
   1. 適当な画像をtabに改名する
   2. タブ画像から、文字を削除
   3. `python resize_tab.py`でリサイズ、保存
3. `python rename.py`で画像の名前を変更
4. `zip -r image renamed_images/*`で画像をzip化

# TODO

- 画像をクロップして、左右の余白も消す
- 画像サイズは最大にする
