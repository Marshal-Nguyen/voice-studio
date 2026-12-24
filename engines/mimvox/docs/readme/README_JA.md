<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <strong>🇯🇵 日本語</strong><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-ja.svg?label=%E3%83%AA%E3%83%AA%E3%83%BC%E3%82%B9" alt="最新リリース"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="最後にマージされたプルリクエストの CI"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-ja.svg?label=%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89%E6%95%B0" alt="ダウンロード数"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-ja.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-ja.svg" alt="ウェブサイト: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Discord でチャット"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-ja-jp.svg" alt="Windows 版をダウンロード" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-ja-jp.svg" alt="macOS 版をダウンロード" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-ja-jp.svg" alt="Linux 版をダウンロード" height="48"></a>
  </p>
  <p><strong>自分のコンピューターで自分の声をクローンし、70 の言語のどれかでテキストを入力すれば、それを自分の声で聞けます。</strong></p>
</div>

Mimvox はデスクトップアプリです。手持ちの録音をドロップするか、画面のガイドに沿って短い文章をマイクに向かって読み上げます。アプリはそこから音声モデルを学習でき、以降は 70 の言語のどれかで任意のテキストを入力すると、あなた自身の声で読み上げられます。すべてがあなたのコンピューター上で動作し、録音、音声モデル、生成された音声がどこかにアップロードされることは一切ありません。

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox：セットアップ、録音または朗読からの声の作成、学習、読み上げ、オーディオブック、あなた自身の声での吹き替え" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="YouTube の Mimvox チュートリアル" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="YouTube の Mimvox 商用ライセンス動画" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">この動画では、セットアップ、声の録音、学習、読み上げ、オーディオブック、吹き替え、新しい声のデザインまで、アプリ全体を順に紹介します。</td>
    <td valign="top">この動画は、Mimvox で収入を得る話です。いくつかのアイデアと、商用ライセンスでできることを紹介します。</td>
  </tr>
</table>

## Mimvox を支援する

Mimvox は個人利用なら無料です。広告もアカウントもテレメトリーもありません。私は一人でフルタイムで開発しており、半年間仕事を探しています。Mimvox が役に立ったら、寄付が開発を続ける助けになります。

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

仕事も探しています：Rust、Python、音声 ML。チームで採用中でしたら、[X](https://x.com/hevlichtaras) でご連絡ください。

## プラットフォームとハードウェア

Mimvox が動作する環境と、何で計算するかを示します。音声生成、学習、編集は、対応する GPU があればすべて GPU で実行されます。ない場合は CPU で実行されます。動作はしますが数倍遅くなります（声の学習には何時間もかかります）。

| システム | NVIDIA GPU | AMD GPU（RX 6000 以降） | Intel GPU（Arc、Core Ultra、Linuxでは未テスト） | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **対応**（CUDA） | **対応**（ROCm） | **対応**（XPU） | 対応（低速） |
| **Linux** x64 | **対応**（CUDA） | **対応**（ROCm） | **対応**（XPU） | 対応（低速） |

| システム | Apple Silicon（M1 以降） | Intel |
| --- | --- | --- |
| **macOS** | **対応**（MPS） | 非対応 |

Windows の AMD カードと Intel GPU は 0.11.0 で新しく対応しました。Intel グラフィックスは Windows の Arc 140V でテスト済みです（音声と声の学習）。Linux ではまだテストされていません。Linux でお使いの方は、動作の結果を [#233](https://github.com/tarpetos/mimvox/issues/233) でお知らせください。古い Intel グラフィックス（Iris Xe、UHD）では CPU を使います。

Intel Mac には対応していません。Intel Mac 向けの公式 PyTorch ビルドは 2.2 で終了しており、音声エンジンには 2.11 以降が必要です。ARM64 版の Windows と Linux（Snapdragon 搭載ノート PC、ARM ボード）向けにはビルドしていません。これらの GPU は PyTorch でサポートされていないため、すべてが CPU で実行されることになり、しかも誰も試していません。

- **インストーラー：** Windows は `setup.exe`、Linux は `.AppImage` と `.deb`（いずれも x64）、macOS は Apple Silicon 向けの `.dmg` です。どの[リリース](https://github.com/tarpetos/mimvox/releases/latest)にもすべて揃っています。
- **ビデオメモリ：** 8 GB 以上を推奨します。12 GB あればすべてのモデルが動作します。
- **各モデルの使用量：** 1 つのモデルが動作中のピーク値で、RTX 4070（Linux）で 145 語のテキストまたは 60 秒の録音を使って測定しました。入力が長いともう少し多く使い、Windows はグラフィックカードの一部をデスクトップ用に確保します。これらの数値はあくまで目安で、Mimvox はこれらの数値に照らした確認を一切行いません。どのモデルもまずグラフィックカードを試し、次に CPU を試します。その時点の空きに収まらないモデルはアンロードされ、どのモデルが実行できなかったか、何が足りなかったかがアプリに表示されます。RAM が足りなくなったかどうかはオペレーティングシステムが判断するため（Linux ではメモリプレッシャー、Windows では使用中のメモリの追い出しとコミット制限）、どのハードウェアでも同じです。

  | モデル | グラフィックメモリ | RAM |
  | --- | --- | --- |
  | OmniVoice | 4.5 GB（ネイティブアクセント使用時は 5.7 GB） | 3.1 GB、CPU では 6.4-7.5 GB |
  | VoxCPM2 | 6.1 GB | 読み込み中は 10.9 GB（グラフィックカード使用時も同様） |
  | Chatterbox | 3.2 GB | 5.1 GB |
  | ZONOS3-Mini | 3.0 GB | 3.1 GB |
  | dots.tts | 7.2 GB | 6.4 GB |
  | Qwen3-TTS | 6.4 GB | 6.0 GB |
  | HolosTTS（ウクライナ語） | 1.2 GB（GTX 1650 では 1.9 GB） | 2.1 GB |
  | Whisper（編集、音声チェック） | 2.4 GB | 2.2 GB、CPU では 5.1 GB |
  | 翻訳（編集） | 5.6 GB、小さいモデルでは 1.8 GB | 5.2 GB、CPU では 2.0 GB |
  | 音楽の除去 | 2.0 GB | 1.6 GB、CPU では 2.5 GB |
  | 声の学習 | 5.8 GB（カードのメモリが少ない場合はバッチを小さくします） | 2.6 GB |
  | 声のマッチング（RVC） | 1.9 GB | 2.1 GB |
  | キャラクターの声（Gemma 4 12B） | 7.3 GB | 6.9 GB |

  つまり、4 GB のグラフィックカードと 8 GB の RAM を備えたノート PC では Chatterbox で（ウクライナ語なら HolosTTS でも）読み上げができます。OmniVoice はそこには収まりません（Windows では、このようなカードで 1 つのプログラムが使えるのは約 3.1 GB です）。
- **試した環境：** Windows 11 と NVIDIA RTX 4070（日常的に使用）、Windows 11 または Arch Linux と AMD RX 9070 XT、M5 Pro 搭載の MacBook Pro 上の macOS。それ以外の環境もビルド対象ですが、テストは十分ではありません。報告を歓迎します。

## 同意と法的事項：最初にお読みください

> **クローンするのは自分の声、または持ち主から明示的な許可を得た声だけにしてください。** 音声クローンは人をだますために使われるおそれがあります。このプロジェクトは、*あなた自身の*声の合成コピーを持てるようにするためのものです。他人の許可なくその人の声をまねるために使ってはなりません。

- **自分の声、または明示的な許可。** 録音するのは自分自身か、クローンされることと結果の使い道にはっきり同意した人（できれば書面で）だけにしてください。通話、動画、ポッドキャストなど、他人の声が入ったソースから取った録音は決して使わないでください。
- **なりすまし、詐欺、欺瞞の禁止。** 生成した音声を使って、他人になりすましたり、人をだましたり（電話詐欺、偽の音声メッセージ、偽の推薦）、誰かに嫌がらせをしたり、名誉を傷つけたり、誤解させたり、声による本人確認を回避したり、あなたや聞き手が住む地域で違法なコンテンツを作ったりしないでください。生成した音声を公開する場合は、法律や一般的な良識が求める場面では、それが合成音声であることを明記してください。
- **ライセンスがない場合は非商用利用に限ります。** Mimvox は個人的な非商用利用であれば無料です。報酬を得る仕事には[商用ライセンス](https://hevlich.com/mimvox/commercial)があります。対象は商用モードで作ったものです。商用モードでは、音声モデル OmniVoice（学習データの関係で [CC BY-NC 4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40)）、それでデザインした声、ウクライナ語の正確な強勢は使えません。そのため、ZONOS3-Mini（2.7 GB）など別の音声モデルが必要です。
- **お住まいの地域の法律に従ってください。** 生体データ、声の権利、ディープフェイク、合成メディアに関するルールは国や州によって異なります。アプリの使い方を決めるのはあなただけであり、それらを遵守する責任はあなたにあります。
- **法的助言ではありません。** 全文は [DISCLAIMER.md](../../DISCLAIMER.md) にあります。サードパーティのライセンスは [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) に記載されています。

---

## サンプルを聴く

ゼロショットのサンプルです（学習なし）。ある人の短い録音と、その人が実際には話していないテキストを同じ言語で生成したものです。RTX 4070 1 台の Mimvox で生成しています。あなた自身の声は、学習（RVC）を行うとさらに近づきます。

| | クリップ | テキスト |
| --- | --- | --- |
| 英語: 参照 | [reference.mp3](../../docs/samples/reference.mp3) | CMU ARCTIC の短い 5 文を 1 つのクリップにつなげたもの（音声は約 13 秒、残りは間） |
| 英語 | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| ウクライナ語: 参照 | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| ウクライナ語 | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| ドイツ語: 参照 | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| ドイツ語 | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

英語の参照は [CMU ARCTIC](http://festvox.org/cmu_arctic/)、ウクライナ語とドイツ語の参照は [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0) のもので、音量だけを変更しています。
CMU ARCTIC の録音は Copyright (c) 2003 Carnegie Mellon University です。ライセンスは [docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt) にあります。参照クリップは改変されています（5 つの録音を短い間を挟んでつなげたもの）。

## 機能

| 機能 | 説明 |
| --- | --- |
| **手持ちの録音から声を作成** | 1 人の人物の音声や動画（ボイスメモ、ポッドキャスト、動画）を **音声** > **録音** にドロップするだけです。読み上げもプリセットも不要です。アプリは誰の声かを尋ね（新しい声か、選択中の声の追加録音か）、ファイルをクリーンアップして結合します。声はすぐに話せるようになり、3 分以上あれば学習もできます。 |
| **ガイド付き録音プリセット** | または画面のテキストを読み上げます。**クイック**（約 1 分、学習なしですぐに使えます）、**スタンダード**（約 6-7 分、音色モデルを学習します。検証済みの構成です）、**プロ**（約 15-20 分、最も高い類似度）から選べ、音声モデルが話す 70 の言語それぞれに向けて書かれた読み上げ用テキストが用意されています。1 パートずつ大きな文字で表示され、1 つのキーで開始と停止ができ、自動で保存され、自動で次に進みます。 |
| **自分のテキスト** | ほかの文章を読みたい場合は、テキストを貼り付けるとアプリが分析します。単語数、読み上げにかかる推定時間、**音素カバー率**（テキストがその言語のどの音をカバーし、どの音が欠けているか）、そして判定（短すぎる、ゼロショット向け、学習可能、最適）を表示します。その後、テキストを約 60-90 秒ずつのパートに分割します。 |
| **録音品質のチェック** | 各テイクはすぐにチェックされます：長さ、ピークレベル、クリッピング、ラウドネス、ノイズフロア、S/N 比、無音。わかりやすい判定（良好、注意、不良）と、「小さすぎます：マイクに近づいて話してください」のようなアドバイスが表示されるので、学習の後ではなく前に録り直せます。 |
| **背景ノイズの除去** | ファンの音、ハム音、街の音、近くの話し声を録音中に除去します（DPDFNet2、プロセッサーで動作、グラフィックカード不要）。各テイクに **元の録音 \| ノイズなし** の切り替えがあり、どちらで声を学習し、どちらを参照クリップにするかを選べます。オプションの **高精度なノイズ除去**（Inworld Voice Isolator）を使うと、よりきれいなコピーが得られます。 |
| **ワンクリックで学習** | **音声** > **学習** で **学習を開始** を押します。アプリがデータセットを準備し、特徴量を抽出し、音色モデルを学習してそのインデックスを構築します。進行状況と推定時間が表示され、キャンセルもできます。エポック数は録音の長さから決まります。 |
| **高速なストリーミング生成** | 英語、ウクライナ語、またはその他の対応言語でテキストを入力し、**読み上げ** を押します。長いテキストはセグメントに分割され、各セグメントは準備ができ次第、残りの生成中にも再生されます。作業中はモデルが読み込まれたままなので、2 つ目のフレーズは最初のフレーズよりずっと速くなります。 |
| **マーク** | 音を入れるには `[laugh]`、`[sigh]`、`[oh]`、`[ah]`、`[hmm]`、文の残りのスタイルには `[whisper]`、`[shout]`、`[sad]`、`[happy]`、`[angry]`、速度には `[slow]` または `[fast]` と書きます。**読み上げ** の **マーク** ボタンでこれらを挿入して強調表示し、選んだモデルがどれを使うかも表示します。同じマークは **ブック**、**編集**、API、MCP でも使えます。 |
| **アプリをあなたの言語で** | すべての画面、音声エンジンのメッセージ、リリースノートが、英語、ウクライナ語、ロシア語、ドイツ語、フランス語、スペイン語、イタリア語、日本語、簡体字中国語、ブラジルポルトガル語、韓国語、ヒンディー語、トルコ語、ポーランド語、インドネシア語、チェコ語で表示されます。上部バーの旗で言語を切り替えられ、初回起動時はシステムの言語が選ばれます。 |
| **待機中は軽く、メモリが足りなくても安全** | モデルは必要になったときに読み込まれ、10 分間使われないとメモリから解放されます。待機中の Mimvox が使う RAM は約 0.3 GB で、グラフィックカードには何も残りません。各モデルのプロセスは空いているメモリの範囲内に制限されるため、収まらない生成はわかりやすいメッセージとともに停止し、コンピューターのメモリを使い果たすことはありません。 |
| **オーディオブック** | 本（EPUB、DOCX、ODT、FB2、テキストを含む PDF、任意のエンコーディングの TXT、Markdown、HTML、RTF、字幕）を開くと、**ブック** モードがあなたの声で読み上げ、章ごとに 1 ファイル（WAV、MP3 など。オプションでチャプターマーク付きの M4B 1 ファイル）を作成します。章は本の構成から検出され、チェックを付けたり、名前を変えたり、分割や結合をしたりできます。文は途中で切れず、句読点に合わせて間が入り、すべての章が同じラウドネスにそろえられます。アプリを閉じた後でも、いつでも一時停止と再開ができ、進行状況には章、残り時間、速度が表示されます。短いテキストファイルは「読み上げ」で直接開きます。**1 人、2 人、または 3 人の声：** ローカルの言語モデル（Gemma 4、オプション）が各セリフの話者を判別し、ナレーター、男性、女性がそれぞれの声で読みます。声はあなたのものか、その本のために生成したものです。 |
| **ネイティブの英語アクセント** | ウクライナ語（またはほかの言語）で録音した声は、英語をあなたのなまりで話します。参照クリップが英語でない場合のデフォルトである **ネイティブ（アメリカ英語）** では、公開コーパス CMU ARCTIC のアメリカ英語のネイティブ話者がテキストを話し、それにあなたの音色を与えます。学習なしで参照クリップから行う方法（Chatterbox のゼロショット声質変換、セットアップでインストール）と、声が学習済みなら、あなたの声の高さで自分の音声モデルを使う方法があり、後者のほうがよりあなたに近くなります。編集の「翻訳して吹き替え」と「英語で言い直し」でも使えます。 |
| **動画を吹き替え、音楽はそのまま** | 動画を **編集** にドロップすると、アプリがそれを翻訳してあなたの声で吹き替え（または言い直し、または声を変換し）、新しい声の入った動画のコピーを書き出します。元の音楽と効果音は古い声から分離され、元のバランスのままあなたの声の下に残ります。映像は再エンコードせずにコピーされます。音声だけを保存することもできます。 |
| **履歴と書き出し** | すべての結果は、選んだ形式（デフォルトは WAV、または MP3、FLAC、OGG、Opus、M4A、AIFF）の 1 ファイルとして保存されます。もう一度再生したり、別の形式に書き出したりできます。 |
| **複数の声** | 複数の声（例えば「スタジオ」と「カジュアル」）を持ち、名前を変えたり削除したりでき、それぞれのデータ量も確認できます。 |
| **RVC モデルのインポート** | 自分の声、または同意を得た人の声の RVC または Applio モデル（`.pth`、オプションで `.index`）をすでにお持ちですか？ **音声モデルをインポート…** で、そのモデルと短いクリーンなクリップから学習済みの声を作れます。学習は不要です。 |
| **2 つのスライダー** | **表現力** と **声の一致度**。検証済みのデフォルト値が設定済みなので、ほかは何も触る必要はありません。 |
| **ローカル API と MCP** | **設定** > **API** でオンにすると、ほかのプログラムが HTTP 経由で Mimvox を使えます：OpenAI 互換の音声合成・書き起こしエンドポイント、エンジンのすべてのメソッド、リアルタイムの進行状況、`/docs` のインタラクティブなリファレンス。`mimvox-mcp` を使うと、Claude などの AI アシスタントがあなたの声で話したり本を読んだりできます。`mimvox-server` はウィンドウなしですべてを実行します。[ローカル API と MCP](#ローカル-api-と-mcp) を参照してください。 |
| **プライバシー重視の設計** | アカウントもクラウドもテレメトリもありません。セットアップでモデルを一度ダウンロードすれば、その後はオフラインで動作します。アプリ自身が行う通信は、起動時の新バージョンの確認だけです（オフにできます）。例外が一つあります。商用ライセンスがある場合、アプリは商用モードをオンにしたとき、ライセンスを読み込むか移すとき、商用モードで起動したときにライセンスサーバーに問い合わせます。送信するのは、ライセンスファイル（あなたの名前とライセンス番号を含む）、ランダムなコンピューター ID、アプリのバージョン、ライセンスを移すかどうかです。 |
| **AI 製であることを明示** | Mimvox が生成するすべての音声には音の中に目印が入り、そのファイルには「AI-generated with Mimvox」というタグが付くため、Mimvox で作った音声を本物の録音と区別できます。**設定** > **ファイルを調べる**で、音声ファイルや動画ファイルの中からこの目印を探せます。 |
| **ウクライナ語の正確な強勢** | オプションのコンポーネント（1.9 GB）は、強勢を書き込んだ音素からウクライナ語を読み上げます。辞書と文の文法がすべての単語の強勢を決め、そのとおりに発音されます（HolosTTS）。このコンポーネントがない場合、ウクライナ語はこれまでどおり OmniVoice が読み上げます。 |
| **その他の音声クローンモデル** | 5 つのオプションコンポーネントで、「読み上げ」と「ブック」で選べるモデルが増えます：VoxCPM2（6.6 GB、30 言語、別の言語でもあなたの声に最も近い）、Chatterbox（4 GB、23 言語、英語ではあなたの声に非常に近い）、ZONOS3-Mini（2.7 GB、43 言語、ささやき、叫び、悲しい・うれしい・怒った口調が可能）、dots.tts（5.9 GB、53 言語）、Qwen3-TTS（8.9 GB、10 言語、説明から新しい声も作成）。VoxCPM2 は OmniVoice より約 7 倍、Chatterbox と Qwen3-TTS は約 3 倍、dots.tts は約 2 倍遅くなります。ZONOS3-Mini は OmniVoice より高速です。 |
| **アプリ内からのアップデート** | 新しいバージョンがあるとバナーが表示されます。**更新** でダウンロードし、署名を確認したうえで、アプリを閉じたときか **今すぐ再起動** を押したときにインストールします（Windows、macOS、AppImage。`.deb` にはダウンロードページへのリンクが表示されます）。ヘッダーのバージョン表示を押すと **アップデート** ウィンドウが開き、各バージョンとそのリリースノートの確認、**アップデートを確認**、古いものも含めた任意のバージョンのインストールができます。 |

---

## しくみ

```
 あなたの録音 ──► 参照クリップ (15-30 秒) ─────┐
                                               ▼
 入力したテキスト ──► OmniVoice (ゼロショット TTS、70 言語、参照クリップからあなたのように話す)
                                               │  24 kHz の音声
                                               ▼
                        あなたの録音で学習した RVC 音色モデル (Applio)
                                               │  40 kHz、44.1 kHz にリサンプリング
                                               ▼
                                       あなたの声の音声
```

1. **OmniVoice**（[k2-fsa](https://github.com/k2-fsa/OmniVoice)）はゼロショットの音声合成（TTS）モデルです。あなたの短い参照クリップから、70 の言語で任意のテキストを似た声で話します。これだけで *クイック* プリセットになり、学習はまったく不要です。OmniVoice は IndexTTS-2.5（英語とほか 4 言語のみ）に代わって採用されました。同じ英語のテキストと声で比べると、同じくらい明瞭で、話者により近く、約 4 倍速く、メモリ使用量は半分以下でした。
2. 次に **RVC**（Retrieval-based Voice Conversion、[Applio](https://github.com/IAHispano/Applio) で学習）を、あなたの長めの録音で学習します。RVC はゼロショットの音声を変換し、音色をあなたの声に近づけます。話者類似度スコア（ECAPA）で測定すると、RVC により英語の段落のスコアが約 0.81 から約 0.94 に上がります。0.93 はあなた自身の実際の録音同士を比べたスコアです。録音した言語以外の言語では、言葉が明瞭なままになるよう RVC インデックスの適用率を下げます。詳細：[docs/performance.md](../../docs/performance.md)。
3. **常駐するエンジン。** アプリは Python エンジン（子プロセス）を一度だけ起動します。エンジンは OmniVoice と、学習済みの声の場合は RVC ワーカーを、最初に必要になったときに読み込み、作業中は GPU メモリに保持します。そのため、フレーズの最初の音は約 1-3 秒で出ます。10 分間使われないとメモリから解放され、次のフレーズで再び読み込まれます（約 10 秒）。アプリとエンジンは stdin/stdout 上の JSON lines でやり取りします：[docs/protocol](../../docs/protocol/README.md)。
4. **アプリ** は [Rune](https://github.com/anomalyco/rune) を使って Rust で書かれており、マイクの録音と再生には `cpal` と `hound` を使っています。UI はブロックせず、ポーリングもしません。エンジンからのメッセージと音声はイベントとして届きます。

詳しくは [docs/architecture.md](../../docs/architecture.md) を参照してください。

---

## 動作要件

| | |
| --- | --- |
| **GPU** | **VRAM 8 GB 以上の NVIDIA GPU を推奨**（Windows と Linux）。12 GB の RTX 4070 で開発・測定しました。各モデルの使用量は[プラットフォームとハードウェア](#プラットフォームとハードウェア)にあります。 |
| **AMD GPU** | **NVIDIA よりテストは少なめです。Windows では新しく対応しました。** PyTorch の ROCm ビルドが対応する Radeon カード（RX 6000 以降）で、VRAM 8 GB 以上。セットアップがカードを検出し、PyTorch の ROCm ビルドをインストールします。ROCm を別途インストールする必要はありません。Linux では、ユーザーに `/dev/kfd` へのアクセス権（`render` と `video` グループ）が必要です。RX 9070 XT でテスト済み。Windows では AMD ドライバーを最新に保ってください。 |
| **Intel GPU** | **Windows ではテスト済み、Linux ではまだテストされていません。** Windows または Linux で、Intel Arc カード（A シリーズまたは B シリーズ）、または Arc グラフィックス搭載の Core Ultra プロセッサー。セットアップが GPU を検出し、PyTorch の XPU ビルドをインストールします。Intel グラフィックスドライバーを最新に保ってください。Linux では、Level Zero パッケージがない場合、インストールすべきパッケージ名をセットアップが表示します。RVC（声の学習と学習済みの声）も GPU で動きます。Intel カードを使えない部分はプロセッサーに切り替わり、アプリがそのことを知らせます。 |
| **macOS** | MPS 経由の Apple Silicon。M5 Pro 搭載の MacBook Pro で検証済み。Intel Mac には対応していません。 |
| **CPU のみ** | 動作しますが低速です。短い文で約 1-4 分かかります。RAM は OmniVoice で約 12 GB、VoxCPM2 で 16 GB（目安です。表を参照）。8 GB なら Chatterbox で読み上げられます。ここで最も速いのは ZONOS3-Mini で、デスクトップの CPU では 1 秒の音声に約 0.6 秒かかります（[プラットフォームとハードウェア](#プラットフォームとハードウェア)を参照）。 |
| **ディスク容量** | **13〜70 GB**（インストールする内容によります。Linux の AMD カードでは 22〜88 GB）：音声エンジンと音声モデル 1 つで約 13 GB、すべてで 70 GB、さらに声ごとに約 0.1 GB。セットアップ画面に各部分とそのサイズが表示されます。セットアップはインストール先を尋ね（既定：ローカルのアプリデータフォルダー）、その容量に加えて 4 GB の空きが必要です（`--force` で確認を省略）。`setup --move-to <dir>` で既存のインストールを移動できます。古いインストールの `runtime/index-tts`（IndexTTS、約 19 GB）は使われなくなりました。セットアップが削除を提案します（`--remove-indextts`）。 |
| **マイク** | ある程度の品質のマイクなら何でも構いません。ヘッドセットや、口から 15-20 cm 離した卓上マイクで十分です。[録音ガイド](../../docs/recording-guide.md)を参照してください。 |
| **ネットワーク** | セットアップ時に一度だけ、ツールチェーン、ランタイム、モデル（Hugging Face から数 GB）をダウンロードするために必要です。 |
| **言語** | 70 の言語で読み上げられます（テキストの言語は設定で選びます）。録音は英語でも構いませんが、別の言語で最も自然なアクセントにするには、その言語での短い参照クリップがあると効果的です。 |

---

## クイックスタート

1. お使いのシステム向けのインストーラーを[最新リリース](https://github.com/tarpetos/mimvox/releases/latest)からダウンロードします：Windows（`setup.exe`）、macOS（`.dmg`、Apple Silicon）、Linux（`.AppImage`、または Debian と Ubuntu 向けの `.deb`）。Windows と Linux は x64 版です。
2. Mimvox を起動し、インストールする内容を選んで **セットアップを実行** を押します。アプリが音声エンジンとモデルを自動でインストールし、ウィンドウに進行状況の一覧を表示します。音声クローンモデル 1 つでの読み上げだけなら約 13 GB、声の学習、翻訳、ネイティブアクセント、音楽除去も含めると約 33 GB です。除外したコンポーネントは、それが必要な画面から後でワンクリックでインストールできます。
3. 手持ちの録音を **音声** > **録音** にドロップするか、プリセットを選んで（または自分のテキストを貼り付けて）読み上げます。あとはテキストを入力するだけです。声をより忠実に再現するには **音声** > **学習** を開きます。

詳細（署名されていないインストーラーの初回起動時の警告、インストール先、アップデート）は[使い方ガイド](../../docs/usage.md#1-install-and-first-start)で説明しています。

### ソースコードから

Mimvox 自体を開発する場合：

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

セットアップスクリプトは、アプリのビルドに使うツールチェーン（Rust、C/C++ コンパイラー）もインストールし、2 つの Python 環境（音声エンジンと Applio）を構築し、モデルをダウンロードして `runtime.toml` を書き出します。いつでも再実行でき、完了済みの処理はスキップされます。

## 使い方

[使い方ガイド](../../docs/usage.md)では、アプリ全体を順を追って説明しています：セットアップとデータフォルダー、録音（プリセット、自分のテキスト、マイク、ファイルのインポート）、声と参照クリップ、一時停止と再開ができる学習、ほかの言語での読み上げ、編集（動画の翻訳と吹き替え、変換、言い直し）、品質を上げるコツ、トラブルシューティング。

## ローカル API と MCP

ほかのプログラムや AI アシスタントも、このコンピューター上やローカルネットワーク経由で Mimvox を使えます。どちらもオンにするまではオフのままで、すべての処理は引き続きあなたのコンピューター上で実行されます。

- **ローカル HTTP API：** OpenAI 互換の音声合成・書き起こしエンドポイント（`POST /v1/audio/speech`、`POST /v1/audio/transcriptions`）、`POST /rpc` 経由でのエンジンの全メソッド（声、読み上げ、オーディオブック、編集、学習）、`GET /events`（Server-Sent Events）によるリアルタイムの進行状況、`/files` によるファイルのアップロードとダウンロード。
- **MCP サーバー：** `mimvox-mcp` を使うと、Claude Desktop、Claude Code などの Model Context Protocol クライアントから、声の一覧の取得、テキストの読み上げと音声の受け取り、ドキュメントのオーディオブック化とその一時停止・再開、時間のかかるジョブの追跡、API とのファイルのやり取り、任意のエンジンメソッドの呼び出しができます。

**オンにする。** 右上のステータスボタン（*準備完了*）を押して **設定** を開き、**API** を展開して **API をオンにする** を押します。アプリが開いている間、`http://127.0.0.1:8765` で API が提供されます。ウィンドウなしで使う場合は、代わりに `mimvox-server` を実行します（アプリと一緒にインストールされています：Windows ではインストールフォルダーの `mimvox-server.exe`、`.deb` では `/usr/bin/mimvox-server`、macOS では `Mimvox.app/Contents/MacOS/mimvox-server`、または `./Mimvox.AppImage serve`）。データフォルダーごとに動くエンジンは 1 つだけなので、先にアプリを閉じてください。

**Docker。** `ghcr.io/tarpetos/mimvox` は API と MCP サーバーをウィンドウなしで動かします。[使い方ガイド](../../docs/usage.md#in-docker)をご覧ください。

**トークンとネットワーク。** このコンピューター上のプログラムは、**トークンを必須にする** がオンでない限りトークンは不要です。ブラウザー内の Web ページはトークンなしでは決してアクセスできません。**ローカルネットワーク** を使うとほかのコンピューターから API にアクセスできるようになり、その場合は常にトークンが必要です。トークンは `Authorization: Bearer <token>` として送信します。設定画面でトークンを表示・コピーでき、`mimvox-server token show` でも表示できます。

**ドキュメント。** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) は、すべてのエンドポイントとエンジンメソッドのインタラクティブなリファレンスで、実際に試すこともできます。`/openapi.json` は同じ内容の OpenAPI 3.1 ファイルです。

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "こんにちは！これは私自身の声です。"}' \
  -o hello.mp3
```

OpenAI のクライアントライブラリは、ベース URL に `http://127.0.0.1:8765/v1` を、API キーにトークンを指定すれば動作します（トークンが必須でない間は任意のキーで構いません）。`voice` は声の名前または ID で、`response_format` には `mp3`、`wav`、`flac`、`opus`、`aac`、`pcm` を指定できます。

**MCP。** API をオンにした状態で、アシスタントに `mimvox-mcp` を追加します。Claude Desktop の場合（Settings、Developer、**Edit Config**）：

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

コマンドは、macOS では `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`、`.deb` では `/usr/bin/mimvox-mcp`、AppImage ではそのファイル自体のパスに `"args": ["mcp"]` を付けたものです。Claude Code の場合：`claude mcp add mimvox -- <that path>`。このコンピューター上では `mimvox-mcp` がトークンを自動で見つけます。別のコンピューターから使う場合は `--url http://<address>:8765` を渡し、トークンを `MIMVOX_API_TOKEN` に設定します。あとは、例えば「この段落を私の声で読んで MP3 で保存して」と頼むだけです。

[使い方ガイド](../../docs/usage.md#settings-the-local-api)に詳細があります：すべての設定、各システム向けの設定例、ヘッドレスサーバー、MCP ツール。これらを通じて作ったものすべてに、同じ同意とライセンスのルールが適用されます。

## ビルド

デスクトップアプリのインストーラーは `scripts/build/` にあるスクリプトで作成します。スクリプトはオペレーティングシステムごとに 1 つあり（ファイル名は `build-*.sh` と `build-*.ps1`）、出力先は `dist/` です。オプションは各スクリプトの冒頭を参照してください。パッケージング設定は `crates/desktop/Packager.toml`、アイコンは `tools/release/icons/` にあります。

モデルは大きく、それぞれ独自のライセンスがあるため、同梱はせず、各ユーザーのコンピューターでセットアップがダウンロードします。[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) を参照してください。

---

## プロジェクト構成

```
crates/desktop/        Rust デスクトップアプリ、mimvox バイナリ（Rune UI、マイクと再生）
  src/audio/           録音と再生（cpal、hound）
  src/ui/              画面：オンボーディング、録音、学習、声、読み上げ（ブックモード book.rs を含む）、吹き替え
crates/engine-client/  エンジンプロセスのクライアントとプロトコルの型（アプリとサーバーで共有）
crates/api/            エンジンプロトコル上のローカル HTTP API（アプリが設定から提供、または mimvox-server）
crates/server/         mimvox-server：ウィンドウなしの HTTP API
crates/mcp/            mimvox-mcp：AI アシスタント向けの MCP サーバー、HTTP API のクライアント
engine/                Python エンジン（mimvox_engine）、エンジンの仮想環境で動作
  src/mimvox_engine/
    server.py          JSON lines サーバー
    tts.py, rvc.py     生成パイプラインと RVC クライアント（rvc_worker.py は Applio の venv で動作）
    textimport.py      ドキュメントをクリーンなテキストと章に変換（EPUB、DOCX、ODT、FB2、PDF、TXT など）
    book.py, narration.py  オーディオブック：再開可能なブックジョブ、ナレーション用の分割・間・レベル
    backends/          音声モデル：OmniVoice ワーカー、テキスト正規化（数字、略語）
    dataset/           録音チェック、テキスト分析、データセット管理
    training/          RVC 学習ドライバー
presets/<lang>/        言語ごとのガイド付き読み上げテキスト（クイック、スタンダード、プロ）：en uk de fr es pl ro
tools/setup/           setup.py（初回起動時にアプリが実行、開発者は setup.sh / setup.cmd から実行）
tools/release/         アイコンとリリース用ヘルパー
scripts/build/         OS ごとのインストーラーのビルド
docs/                  アーキテクチャ、録音ガイド、パフォーマンス、スクリーンショット
```

あなたのデータ（声、データセット、学習済みモデル、生成された音声）の保存場所は [docs/architecture.md](../../docs/architecture.md#data-layout) で説明しています。

---

## スクリーンショット

<!-- スクリーンショットは UI ビルドによって実際のアプリから作成されます。docs/screenshots/ を参照してください。 -->

| 音声 > 録音 | 音声 > 学習 |
| --- | --- |
| ![スタンダードプリセットのパートを録音中](../../docs/screenshots/record.png) | ![学習の進行状況](../../docs/screenshots/train.png) |

| 読み上げ | 声 |
| --- | --- |
| ![テキストを入力してあなたの声で再生](../../docs/screenshots/speak.png) | ![あなたの声の一覧](../../docs/screenshots/voices.png) |

| ブック | 3 つの声で読むブック |
| --- | --- |
| ![本を章ごとにオーディオブックにする](../../docs/screenshots/book.png) | ![ナレーター、男性、女性それぞれの声。話者はローカルモデルが判別](../../docs/screenshots/book-voices.png) |

| 編集 | 字幕動画 |
| --- | --- |
| ![あなたの声で英語に吹き替えた動画](../../docs/screenshots/redub.png) | ![写真の上に、それぞれのタイミングで表示される字幕](../../docs/screenshots/redub-subtitles.png) |

| デザイン | デザインのテイク |
| --- | --- |
| ![性別、年齢、声の高さ、アクセントから新しい声を作成](../../docs/screenshots/design.png) | ![新しい声のテイク。そのうち 1 つを声として保存中](../../docs/screenshots/design-takes.png) |

| 動画として書き出し | 設定 |
| --- | --- |
| ![書き出し形式：写真の上に字幕を重ねた動画](../../docs/screenshots/usage-export-video.png) | ![設定：音声エンジンのオプションコンポーネント](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![設定：スクリプトや AI アシスタント向けのローカル API](../../docs/screenshots/usage-settings-api.png) | |

---

## トラブルシューティング

| 問題 | 対処法 |
| --- | --- |
| **モデルのダウンロードがタイムアウトや Hugging Face の接続エラーで止まる。** モデルファイルは大きい（数 GB）ためです。 | セットアップを再実行してください。ダウンロードは途中から再開され、完了済みのファイルはスキップされます。huggingface.co への接続が遅いかフィルタリングされている場合は、`HF_ENDPOINT` にミラーを設定するか、タイムアウトを延ばすために `HF_HUB_DOWNLOAD_TIMEOUT=120` を設定して再試行してください。 |
| **「GPU の空きメモリが足りません」または「空きメモリ（RAM）が足りません」と表示される。** Mimvox は各モデルに空いているメモリだけを割り当て、コンピューターのメモリが尽きる前に、収まらないジョブを停止します。 | グラフィックカードや大量のメモリを使うほかのプログラム（ゲーム、動画、ハードウェアアクセラレーションが有効なブラウザー、ほかのモデル）を閉じて再試行してください。ビデオメモリは 8 GB が実用上の最低ラインで、12 GB あれば余裕があります。生成中に学習しないでください。 |
| **「…は現在実行できません：空き RAM が足りません / グラフィックカードの空きメモリが足りません」と表示される。** その時点の空きにモデルが収まりませんでした（ほかのプログラムのため、またはこのコンピューターには大きすぎるモデルのため）。そのモデルはアンロードされ、ほかには何も停止していません。メッセージにはモデル名と空き容量が示されます。 | グラフィックカードや大量のメモリを使うプログラムを閉じて再試行するか、「モデル」メニューで別のモデルを選んでください（Chatterbox は 4 GB のグラフィックカードまたは 8 GB の RAM で動作します）。 |
| **最初のフレーズに時間がかかる。** | 最初のフレーズでモデルが読み込まれます（RVC だけでも、コールド時は約 16 秒、ウォーム時は 1.7 秒）。以降のフレーズはずっと速くなります。10 分間使わないとモデルはメモリから解放されるため、間を空けた後の最初のフレーズでは再び読み込まれます（約 10 秒）。 |
| **録音が「小さすぎる」と判定される。** | マイクを口から 15-20 cm の位置に置き、システムのサウンド設定で入力レベルを上げて録り直してください。離れた位置にあるノート PC のマイクは避けてください。 |
| **録音が「クリッピング」または「大きすぎる」と判定される。** | マイクを離し、入力レベルを下げ、マイクに向かってまっすぐ話さないようにしてください（破裂音を避けるため、少し横にずらして使います）。そのパートを録り直してください。 |
| **別の言語で声に外国語なまりがある。** | OmniVoice は参照クリップのアクセントを目的の言語に持ち込みます：英語の参照クリップだと、ウクライナ語にわずかに英語なまりが付きます。その言語を話す 7-12 秒のクリップを `reference_<lang>.wav`（例：`reference_uk.wav`）として声のフォルダーに置くと、その言語ではそれが使われます。英語には **アクセント：ネイティブ（アメリカ英語）** もあります（学習不要。使い方ガイドを参照）。 |
| **未学習の声で「ネイティブ（アメリカ英語）」がグレーアウトしている。** | ゼロショット声質変換器（Chatterbox）がインストールされていません。アプリを閉じてセットアップを再実行する（約 1.1 GB 追加されます）か、声を学習してください。 |
| **声が意味不明だったり、別の言語に聞こえたりする。** | 言語設定がテキストと一致しているか確認してください。録音していない言語では、*声の一致度* を控えめにしてください：RVC インデックスが高いと、音が録音した言語に引き寄せられます（その場合、エンジンはすでに上限を 0.3 にしています）。 |
| **学習中、ごく短いスライスのいくつかで、ピッチ抽出器（rmvpe）が CPU にフォールバックしたという警告が出る。** | 問題ありません。ごく短いスライスの一部は GPU で実行できないため、代わりに CPU で処理されます。 |
| **MP3 の書き出しの音がおかしい、または失敗する。** | RVC は 40 kHz の音声を出力しますが、MP3 は 40 kHz を保存できません。アプリは先に 44.1 kHz にリサンプリングします。自分で書き出す場合も同様にしてください。 |
| **結果が自分の声に十分似ていない。** | **スタンダード** または **プロ** プリセットを使い（クイックプリセットはゼロショットのみです）、すべてのパートで部屋とマイクを同じにし、*声の一致度* を上げてください。[録音ガイド](../../docs/recording-guide.md)を参照してください。 |

その他の質問は [Discussions](https://github.com/tarpetos/mimvox/discussions) または [Discord](https://discord.gg/Vkcd8dRpQe) へ。バグは [issue を作成](https://github.com/tarpetos/mimvox/issues/new/choose) してください。

---

## ドキュメント

| ページ | 内容 |
| --- | --- |
| [使い方ガイド](../../docs/usage.md) | すべての画面の手順、設定、ローカル API と MCP、トラブルシューティング |
| [アーキテクチャ](../../docs/architecture.md) | アプリ、エンジン、RVC ワーカー、データ配置、プロトコルの概要 |
| [録音ガイド](../../docs/recording-guide.md) | マイク、部屋、距離、レベル、プリセット、必要なデータ量 |
| [パフォーマンス](../../docs/performance.md) | 測定した速度、学習時間、類似度スコア |
| [エンジンプロトコル](../../docs/protocol/README.md) | アプリ <-> エンジン間のプロトコル |
| [DISCLAIMER.md](../../DISCLAIMER.md) | 同意と責任 |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | 報酬を得る仕事のためのライセンス |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | 使用しているソフトウェアとモデルのライセンス |
| [CHANGELOG.md](../../CHANGELOG.md) | 変更履歴 |

## ライセンス

Copyright 2026 [tarpetos](https://github.com/tarpetos)。ライセンスで許諾された範囲を除き、すべての権利を留保します。

ソースコードは [PolyForm Noncommercial License 1.0.0](../../LICENSE.md) の下で公開されています：**非商用** の目的（個人利用、学習、研究、趣味のプロジェクト、慈善団体・学校・公的機関による利用）であれば、使用、変更、共有ができます。**このアプリで報酬を得る仕事をするには[商用ライセンス](../../COMMERCIAL-LICENSE.md)が必要です**：29 ドル（付加価値税別）の一回払い、有効期限なし、[こちらで購入できます](https://hevlich.com/mimvox/commercial)。ソースコードの商用利用は対象外です。その場合は作者にお問い合わせください。コントリビューションは [CONTRIBUTING.md](../../CONTRIBUTING.md) の条件の下で受け付けます。

サードパーティのコンポーネントと、セットアップがダウンロードするモデルには、それぞれ独自のライセンスが適用されます：[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) を参照してください。責任ある利用について：[DISCLAIMER.md](../../DISCLAIMER.md)。質問やバグ報告は、プロジェクトの GitHub ページで issue を作成してください。
