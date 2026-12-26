# Sakura 14B Qwen3 v2.0beta1 · NVFP4 / FP8 / Q8_0 GGUF

這是用於日文小說初譯的社群量化版，輸出簡體中文。若需要臺灣繁體，可在翻譯後另用 OpenCC s2tw 轉換。提示詞與術語表格式請參考 [SakuraLLM 原始模型卡](https://huggingface.co/SakuraLLM/Sakura-14B-Qwen3-v2.0beta1)。

## 下載及驗證

從 GitHub Release 下載全部五個分卷（.001 至 .005）、join.py 和 SHA256SUMS，放在同一資料夾。預留 20 GiB 空間供分卷和合併檔使用。這些是二進位分卷，無法直接載入。使用 Python 3.8 以上版本在該資料夾執行以下指令，僅需標準函式庫。

```sh
python join.py
```

程式逐卷核對 SHA-256，並檢查完整模型。若目標檔案已存在，程式會停止以免覆寫。

- 檔名為 `sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf`
- 完整大小為 10,193,558,464 bytes（9.49 GiB）
- SHA-256 為 `09a0acaf978df4d5558fd196076e20b5936a59284789394afe8343ef9e9287ab`

## 本機啟動

請使用同時支援 NVFP4 和 F8_E4M3 的 llama.cpp 版本。以下為本機初譯使用的設定，請依可用顯存調整 GPU 卸載層數。檔案大小不代表實際顯存需求。

```sh
llama-server -m sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf --alias sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf --host 127.0.0.1 --port 8080 -ngl 99 -c 4096 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on
```

## 量化與授權

KamiTing 使用 NVIDIA ModelOpt 對原模型進行訓練後量化，再轉換成 GGUF，並將詞嵌入和輸出權重重新量化為 Q8_0。

| 張量 | 格式 | 數量 |
| --- | --- | ---: |
| FFN | NVFP4 | 120 |
| Attention | F8_E4M3 | 160 |
| token_embd、output | Q8_0 | 2 |
| 其他 | F32 | 721 |

原始權重由 [SakuraLLM](https://huggingface.co/SakuraLLM/Sakura-14B-Qwen3-v2.0beta1) 發布。本量化衍生模型沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，限非商業使用。轉載時請保留署名、來源及授權連結，註明修改，並以相同授權分享衍生模型。本版本由社群製作，未獲原作者背書。
