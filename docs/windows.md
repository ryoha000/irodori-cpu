# Windows x64 で使う

このフォークでは Windows から直接 `irodori-cpu.exe` を実行できます。実行には Microsoft Visual C++ 再頒布可能パッケージ (x64) が必要です。自己更新の `update` は Windows では使えません。更新時は再ビルドしてください。

## ビルドする

Visual Studio 2022 の C++ ビルドツールと Windows SDK、LLVM の clang++ (x64、MSVC ターゲット)、Ninja、CMake 3.20 以降を用意します。LLVM 21 で確認しました。`clang++` と `ninja` が PATH にある PowerShell で、リポジトリのルートから実行します。

```powershell
cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
ctest --test-dir build --output-on-failure
.\build\irodori-cpu.exe --version
```

## 声を登録して話す

`pull` は Windows の curl.exe を使います。モデルの保存先は環境変数 `SPEECH_MODEL_DIR` で指定した絶対パス、未設定なら `%LOCALAPPDATA%\speech.cpp\models` です。手元にモデルがあれば、最初の行でそのパスを`$model` に代入します。既存の speech.cpp の音声ファイルがあれば、2行目を省略できます。

```powershell
$model = .\build\irodori-cpu.exe pull irodori-tts-v5-pdd4
.\build\irodori-cpu.exe voice --model $model .\録音.wav .\sample.voice.gguf
.\build\irodori-cpu.exe say $model --voice .\sample.voice.gguf --text "おはよう。" -o .\出力.wav
.\build\irodori-cpu.exe serve $model --threads 6 --add-voice sample=.\sample.voice.gguf --host 127.0.0.1 --port 8811
```

[HTTP API](serve.md) では `voice` に `sample` を指定します。`--voices-dir` の既定値は`%LOCALAPPDATA%\irodori-cpu\voices` です。[worker](worker.md) の標準入出力には UTF-8 の JSON Lines を使います。PDD4 のモデルを使う結合テストは `python -X utf8 tests/native-check.py .\build\irodori-cpu.exe $model` で実行できます。

## Fast Decoder を試す

`irodori-cpu.exe pull fast-24k` で約 37 MB の重みを取得し、サーバーを起動し直します。上の例で `serve` の末尾に `--codec-decoder fast-24k` を付けると、[Fast Decoder](options.md#音声を作る-decoder-を選ぶ) を使います。通常の音声と聴き比べるには、起動時の指定を省き、HTTP リクエストの `codec_decoder` に `original` または `fast-24k` を指定してください。

Fast Decoder の出力は 24 kHz です。48 kHz の PCM を受け取るアプリでは `"response_format":"pcm","sample_rate":48000` を指定してください。変換後も 12 kHz より高い音は入りません。

## WSL2 で同じ波形を確かめる

Windows の UCRT と Linux の glibc は、単精度の指数関数などで丸めが異なることがあります。量子化でその差が広がるため、`IRODORI_PORTABLE_MATH=ON` では一部の関数だけを倍精度で計算してから単精度に戻します。Windows の既定値は ON です。Linux と macOS の既定値は従来の出力を保つため OFF です。上流の配布バイナリと同じ波形になる保証はありません。

WSL2 の Linux x64 でも同じコミットを ON でビルドし、Windows と同一のモデルと音声ファイルを指定してください。次の例ではカレントディレクトリに `model.gguf` と `sample.voice.gguf` があるものとします。

```sh
cmake -S . -B build-wsl -DCMAKE_BUILD_TYPE=Release -DIRODORI_PORTABLE_MATH=ON
cmake --build build-wsl --target irodori-cpu -j 4
./build-wsl/irodori-cpu serve ./model.gguf --threads 6 --add-voice sample=./sample.voice.gguf --host 127.0.0.1 --port 8812
```

両方のサーバーを起動したまま、Windows の別の PowerShell で次を実行します。ローカルで認証を設定していないサーバーを対象にしています。

```powershell
python -X utf8 bench/compare-servers.py 8811 8812 --voice sample --rounds 6 --seed 42
```

各文を1回ずつ試してから交互に計測し、リクエストから最初の PCM サンプルまでと受信完了までの中央値を表示します。48 kHz、16 bit、モノラルの PCM の SHA-256 が異なる場合は終了コード1を返します。同じ CPU、カーネル、スレッド数、精度、デコーダーで比較してください。別の環境や任意の入力での一致は保証していません。
