# Sakura 14B Qwen3 v2.0beta1 · NVFP4 TW

[下載 v1.1.0](https://github.com/KamiTing/Sakura-14B-Qwen3-NVFP4-GGUF/releases/tag/v1.1.0) · [原始量化版 v1.0.0](https://github.com/KamiTing/Sakura-14B-Qwen3-NVFP4-GGUF/releases/tag/v1.0.0)

用於日文小說初譯，提供兩種本機繁中輸出方式。**請使用隨附的啟動程式。** 一般 llama.cpp 只會執行 Sakura，直接載入 TW GGUF 仍會輸出簡體中文。TW 版保留原模型的全部張量，未微調。

| 下載檔 | Windows 啟動方式 | 轉換方式 |
| --- | --- | --- |
| Sakura-TW-OpenCC.zip | `start-tw.cmd`，連接埠 18088 | 讀取內嵌 OpenCC s2tw，無需第二個模型 |
| Sakura-TW-Breeze2.zip | `start-breeze.cmd`，連接埠 18089 | Sakura 初譯後，另用 Breeze2 8B Q4 逐行轉繁，需額外下載該模型 |

## 第一次使用

1. 選一份程式 ZIP 解壓縮。準備 64 位元 Python 3.10 以上及支援 NVFP4 與 F8_E4M3 的 llama-server。程式已附 Python 版 OpenCC，無需 pip 安裝。Windows NVIDIA 實測使用 [llama.cpp b13056](https://github.com/ggml-org/llama.cpp/releases/tag/b13056)。將對應的 Windows CUDA 主程式與 cudart 套件解壓至同一個 `llama-cpp` 子目錄，確保其中有 `llama-server.exe` 及相關 DLL，或將它們加入 PATH。
2. 從 v1.1.0 下載 TW 的 `.001` 至 `.005` 五卷，放在解壓後的啟動檔旁。ZIP 內已含 `join_tw.py` 和 `SHA256SUMS-TW`。保留至少 20 GiB 給分卷和合併檔。首次啟動會合併並核對 SHA-256。已有完整 v1.0.0 模型可直接放在同一目錄，啟動檔會在找不到 TW 檔和分卷時讀取外部標準表。
3. 僅 Breeze2 模式需另下載 [Llama-Breeze2-8B-Instruct-Text.i1-Q4_K_M.gguf](https://huggingface.co/mradermacher/Llama-Breeze2-8B-Instruct-Text-i1-GGUF/blob/main/Llama-Breeze2-8B-Instruct-Text.i1-Q4_K_M.gguf) 到啟動檔旁。它佔 4,920,738,656 bytes，SHA-256 為 `65d143b88f834367f5e0a9355eebb31973edc4b157209046816c86d4bf331894`。請遵循 [MediaTek Research 的授權說明](https://huggingface.co/MediaTek-Research/Llama-Breeze2-8B-Instruct)。此處不重新散布 Breeze2 權重。
4. 執行對應啟動檔，看到 Ready 後即可使用。兩種模式擇一啟動，按 Ctrl+C 停止。若有指定譯名，可複製 `terms.example.json` 為 `terms.json` 後自行編輯，再重新啟動。預設沒有任何自訂詞條。詞表只用於轉換時比對 Sakura 輸出的字串，最長者優先。

## 送出一段日文

在另一個終端機執行下列 Python 程式。使用 Breeze2 時將 18088 改成 18089。

```python
import json
from urllib.request import Request, urlopen

data = json.dumps({"text": "彼女は窓を開けた。"}).encode()
req = Request("http://127.0.0.1:18088/translate", data, {"Content-Type": "application/json"})
with urlopen(req, timeout=900) as response:
    print(json.load(response)["text"])  # 她打開了窗戶。
```

- `POST /translate` 自動套用日譯中提示詞。回傳 `draft` 簡中初稿、`text` 繁中結果及 `review` 字形提示。已有簡中可用 `POST /convert`，只需提供同樣的 text 欄位。提示可能包含正確的字，請人工判讀。
- 支援本機 JSON 客戶端的 `GET /health`、`GET /v1/models`、`POST /tokenize`、`POST /completion`、`POST /v1/completions`、`POST /v1/chat/completions`。使用模型名 `sakura-tw`，自行提供 [Sakura 提示詞](https://huggingface.co/SakuraLLM/Sakura-14B-Qwen3-v2.0beta1)。僅支援純文字非串流，請設 `stream: false`。用量為 Sakura 原始推理用量。
- 服務僅監聽本機，請勿對外轉發。建議分段送出，Sakura 上下文為 4096 tokens。OpenCC 可能誤判人名或多義字。Breeze2 可能改寫句意、漏字，速度也較慢。程式會檢查數字、標記和部分標點，結構不符時抽出正文重試，失敗便回報錯誤。這些檢查不能保證語意正確。
- Breeze2 模式預設將 Sakura 24 層、Breeze2 14 層卸載到 GPU，其餘由 CPU 執行。可依顯存調整 `--layers` 和 `--breeze-layers`。完成轉換後僅對 OpenCC 單一對應字作補轉。

## 手動操作與重建

在程式目錄執行。非 Windows 系統請自行準備相容的 llama-server。

```sh
python join_tw.py
python -m sakura_tw verify
python -m sakura_tw serve --server llama-server
# 獨立的 Breeze2 模式
python -m sakura_tw serve --server llama-server --breeze Llama-Breeze2-8B-Instruct-Text.i1-Q4_K_M.gguf --port 18089
```

已有完整 v1.0.0 權重可執行 `python -m sakura_tw embed` 直接建立 TW 版，目標檔必須不存在。只做離線轉繁可執行 `python -m sakura_tw convert < input.txt > output.txt`（UTF-8，在 cmd 或 bash 執行）。使用外部標準表時附加 `--external`，不需要 GPU。

TW 檔名為 `sakura-14b-v2-nvfp4-fp8attn-q8embd-tw.gguf`，共 10,194,714,528 bytes，SHA-256 為 `6523e3c928e857df4d10875207dc334d8289858aec347c5b7ffd26d942e614d6`。

`sakura_tw.bundle.v1` 是 GGUF 內的 UINT8 陣列，內容為 UTF-8 JSON。包含 STPhrases、STCharacters、TWVariants 三份標準表、s2tw 設定識別及授權資訊。轉換程式在 GGUF 外執行。使用 [opencc-python-reimplemented 0.1.7](https://pypi.org/project/opencc-python-reimplemented/0.1.7/) 與 [OpenCC](https://github.com/BYVoid/OpenCC) 字典，保留 [Apache 2.0 授權](sakura_tw/vendor/LICENSE.txt) 及 [聲明](sakura_tw/vendor/NOTICE.txt)。

## 驗證範圍

在 1,505 行去重的 Sakura 簡中輸出上，內嵌表、外部表和原有 OpenCC s2tw 的轉換結果逐行一致。這項測試檢查實作一致性，不評判翻譯品質。另以 7 組共 66 行的本機測例，檢查 30 項指定字串，OpenCC 命中 21 項，Breeze2 逐行模式命中 27 項。這些項目大多是刻意挑選的歧義字和用詞，不能換算成整書準確率。測試原文及譯稿均未隨附。

## v1.0.0 原始量化版

以下說明只適用於 v1.0.0 的簡中模型。請勿混用兩版分卷及校驗碼。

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
