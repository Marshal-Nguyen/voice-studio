<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><strong>🇨🇳 简体中文</strong> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-cn.svg?label=%E7%89%88%E6%9C%AC" alt="最新版本"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="最近一次合并的拉取请求的 CI"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-cn.svg?label=%E4%B8%8B%E8%BD%BD%E9%87%8F" alt="下载量"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-cn.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-cn.svg" alt="网站: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="在 Discord 上聊天"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-zh-cn.svg" alt="下载 Windows 版" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-zh-cn.svg" alt="下载 macOS 版" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-zh-cn.svg" alt="下载 Linux 版" height="48"></a>
  </p>
  <p><strong>在你自己的电脑上克隆你自己的声音，然后输入 70 种语言中任意一种的文字，听它用你的声音说出来。</strong></p>
</div>

Mimvox 是一款桌面应用。你可以拖入已有的录音，或对着麦克风朗读一段简短的引导文本；应用可以据此训练一个声音模型，此后你用 70 种语言中的任意一种输入文字，都能听到它用你自己的声音说出来。一切都在你的电脑上运行：你的录音、你的声音模型和生成的语音都不会上传到任何地方。

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox：安装、用你的录音或朗读生成声音、训练、朗读、有声书，以及用你自己的声音配音" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="YouTube 上的 Mimvox 教程" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="YouTube 上的 Mimvox 商用许可证视频" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">在这个视频里，我们会走一遍整个应用：安装、录制声音、训练、朗读、有声书、配音，以及设计新声音。</td>
    <td valign="top">这个视频讲的是如何用 Mimvox 赚钱：几个想法，以及商用许可证能为你做什么。</td>
  </tr>
</table>

## 支持 Mimvox

Mimvox 个人使用免费：没有广告，无需账户，没有遥测。我一个人全职开发它，已经找了六个月的工作。如果 Mimvox 对你有用，捐助能帮助我继续开发。

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

我也在找工作：Rust、Python 和语音 ML。如果你的团队在招人，请在 [X](https://x.com/hevlichtaras) 上联系我。

## 平台与硬件

Mimvox 能在哪些系统上运行，以及用什么硬件计算。只要有受支持的显卡，语音生成、训练和编辑都在显卡上运行；没有的话就在处理器上运行，能用，但要慢好几倍（训练一个声音需要很多个小时）。

| 系统 | NVIDIA 显卡 | AMD 显卡（RX 6000 及更新） | Intel 显卡（Arc、Core Ultra；Linux 上未测试） | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **支持**（CUDA） | **支持**（ROCm） | **支持**（XPU） | 支持，较慢 |
| **Linux** x64 | **支持**（CUDA） | **支持**（ROCm） | **支持**（XPU） | 支持，较慢 |

| 系统 | Apple Silicon（M1 及更新） | Intel |
| --- | --- | --- |
| **macOS** | **支持**（MPS） | 不支持 |

Windows 上的 AMD 显卡和 Intel 显卡是 0.11.0 的新增支持。Intel 显卡已在 Windows 上用 Arc 140V 测试过（语音和声音训练），在 Linux 上尚未测试：如果你在 Linux 上使用这样的显卡，请在 [#233](https://github.com/tarpetos/mimvox/issues/233) 告诉我们使用情况。较旧的 Intel 显卡（Iris Xe、UHD）使用处理器。

不支持 Intel 芯片的 Mac：PyTorch 官方为它们提供的版本停在了 2.2，而语音引擎需要 2.11 或更新版本。ARM64 的 Windows 和 Linux（Snapdragon 笔记本、ARM 开发板）没有构建版本：PyTorch 不支持它们的 GPU，所有计算都只能在处理器上进行，而且还没有人试过。

- **安装程序：** Windows `setup.exe`、Linux `.AppImage` 和 `.deb`（均为 x64），以及适用于 Apple Silicon 的 macOS `.dmg`；每个[版本](https://github.com/tarpetos/mimvox/releases/latest)都提供全部安装程序。
- **显存：** 建议 8 GB 或以上；12 GB 可以运行所有模型。
- **各模型的占用：** 单个模型工作时的峰值，在 RTX 4070（Linux）上用 145 个词的文本或 60 秒的录音测得；输入更长时占用会略多，而且 Windows 会为桌面保留一部分显存。这些数字仅供参考：Mimvox 不会拿它们做任何检查。每个模型先尝试显卡，再尝试处理器；装不进当时空闲内存的模型会被卸载，应用会说明是哪个模型无法运行、缺了什么。内存何时算不足由操作系统决定（Linux：看它的内存压力；Windows：看正在使用的内存是否被换出，以及它的提交限制），因此在任何硬件上都是如此。

  | 模型 | 显存 | 内存 |
  | --- | --- | --- |
  | OmniVoice | 4.5 GB（使用母语口音时 5.7 GB） | 3.1 GB；在处理器上 6.4-7.5 GB |
  | VoxCPM2 | 6.1 GB | 加载时 10.9 GB，有显卡时也一样 |
  | Chatterbox | 3.2 GB | 5.1 GB |
  | ZONOS3-Mini | 3.0 GB | 3.1 GB |
  | dots.tts | 7.2 GB | 6.4 GB |
  | Qwen3-TTS | 6.4 GB | 6.0 GB |
  | HolosTTS（乌克兰语） | 1.2 GB（在 GTX 1650 上 1.9 GB） | 2.1 GB |
  | Whisper（编辑、声音检查） | 2.4 GB | 2.2 GB；在处理器上 5.1 GB |
  | 翻译（编辑） | 5.6 GB；较小的模型 1.8 GB | 5.2 GB；在处理器上 2.0 GB |
  | 去除音乐 | 2.0 GB | 1.6 GB；在处理器上 2.5 GB |
  | 声音训练 | 5.8 GB（显存较少时使用较小的批次） | 2.6 GB |
  | 声音匹配（RVC） | 1.9 GB | 2.1 GB |
  | 角色声音（Gemma 4 12B） | 7.3 GB | 6.9 GB |

  因此，一台配备 4 GB 显卡和 8 GB 内存的笔记本可以用 Chatterbox 朗读（乌克兰语还可以用 HolosTTS）；OmniVoice 在这样的电脑上装不下（在这种显卡上，Windows 只给单个程序约 3.1 GB）。
- **测试过的环境：** 配备 NVIDIA RTX 4070 的 Windows 11（日常使用）、配备 AMD RX 9070 XT 的 Windows 11 和 Arch Linux、搭载 M5 Pro 的 MacBook Pro 上的 macOS。其他平台也有构建，但测试较少：欢迎反馈。

## 同意与法律：请先阅读

> **只克隆你自己的声音，或声音主人已明确许可你克隆的声音。** 声音克隆可能被用来欺骗他人。本项目的目的是让你拥有一份*你自己*声音的合成副本。绝不能用它在未经许可的情况下模仿他人。

- **你自己的声音，或明确的许可。** 只录制你自己，或已明确同意（最好是书面同意）被克隆、并同意你如何使用结果的人。绝不要使用从通话、视频、播客或任何其他来源获取的他人声音录音。
- **禁止冒充、欺诈或欺骗。** 不要用生成的语音假扮他人、欺骗他人（电话诈骗、伪造语音消息、伪造代言）、骚扰、诽谤或误导任何人、绕过声纹识别，也不要制作在你或听众所在地违法的内容。如果你发布生成的语音，在法律或基本礼节要求的场合，请注明它是合成的。
- **除非你有许可证，否则仅限非商业用途。** Mimvox 供个人非商业用途免费使用。有偿工作需要[商用许可证](https://hevlich.com/mimvox/commercial)。它涵盖你在商用模式下制作的内容；该模式不包含 OmniVoice 语音模型（[CC BY-NC 4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40)，原因在于其训练数据）、用它设计的声音以及准确的乌克兰语单词重音。因此，在该模式下你需要另一个语音模型，例如 ZONOS3-Mini（2.7 GB）。
- **遵守当地法律。** 关于生物特征数据、声音权利、深度伪造和合成媒体的规定因国家和州而异。如何使用本应用完全由你自己决定，遵守这些规定也是你自己的责任。
- **不构成法律建议。** 完整条款见 [DISCLAIMER.md](../../DISCLAIMER.md)。第三方许可证列在 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) 中。

---

## 试听

零样本示例（无需训练）：先是一个人的简短录音，然后用同一种语言生成此人从未说过的话。由 Mimvox 在一块 RTX 4070 上生成。经过训练（RVC）后，你自己的声音还会更像。

| | 音频 | 文本 |
| --- | --- | --- |
| 英语: 参考 | [reference.mp3](../../docs/samples/reference.mp3) | 五个简短的 CMU ARCTIC 句子拼接成的一段音频：约 13 秒语音，其余为停顿 |
| 英语 | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| 乌克兰语: 参考 | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| 乌克兰语 | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| 德语: 参考 | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| 德语 | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

英语参考音频来自 [CMU ARCTIC](http://festvox.org/cmu_arctic/)，乌克兰语和德语参考音频来自 [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0)，仅调整了响度。
CMU ARCTIC 录音的版权为 Copyright (c) 2003 Carnegie Mellon University；其许可证见 [docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt)。参考音频经过修改（五段录音以短暂停顿拼接而成）。

## 功能

| 功能 | 说明 |
| --- | --- |
| **用已有的录音生成声音** | 把同一个人的音频或视频拖到**声音** > **录音**上（语音备忘录、播客、视频）：无需朗读，也无需预设。应用会询问这是谁的声音（新建一个声音，或为选中的声音补充录音），清理并拼接文件，声音立刻就能说话；录音达到三分钟或以上时还可以训练。 |
| **引导式录音预设** | 也可以朗读屏幕上的文字：**快速**（约 1 分钟，无需训练即可直接使用）、**标准**（约 6-7 分钟，训练音色模型，经过验证的配置）或**专业**（约 15-20 分钟，相似度最高），朗读文本为语音模型支持的 70 种语言分别编写。每次只读一部分，文字大而清晰，一个按键开始和停止，自动保存并自动进入下一部分。 |
| **你自己的文本** | 想读别的内容？粘贴你的文本，应用会分析它：字数、预计朗读时间、**音素覆盖率**（你的文本覆盖了该语言的哪些发音、缺少哪些），并给出结论（太短、零样本、可训练、很好）。然后把文本分成每段约 60-90 秒的部分。 |
| **录音质量检查** | 每次录音都会立即检查：时长、峰值电平、削波、响度、底噪、信噪比和静音。你会得到简明的结论（正常、警告、差）以及建议，例如“太安静：离麦克风近一点”，这样你会在训练之前而不是之后重新录制。 |
| **去除背景噪音** | 风扇声、嗡嗡声、街道的声音或附近的说话声会在录音时被去除（DPDFNet2，在处理器上运行，不需要显卡）。每段录音都有**原始录音 \| 去除噪音**切换，由你选择用哪一个训练声音并作为参考音频。可选组件**更好的降噪**（Inworld Voice Isolator）能生成更干净的副本。 |
| **一键训练** | 在**声音** > **训练**中按下**开始训练**。应用会准备数据集、提取特征、训练音色模型、构建索引，显示进度和预计时间，并且可以随时取消。训练轮数根据录音时长自动选择。 |
| **快速流式生成** | 用英语、乌克兰语或其他受支持的语言输入文字，然后按**朗读**。长文本会被分成若干段，每段一准备好就开始播放，其余部分仍在继续生成。你工作期间模型保持加载，所以第二句话比第一句快得多。 |
| **标记** | 写 `[laugh]`、`[sigh]`、`[oh]`、`[ah]` 或 `[hmm]` 加入一个声音，写 `[whisper]`、`[shout]`、`[sad]`、`[happy]` 或 `[angry]` 指定句子余下部分的风格，写 `[slow]` 或 `[fast]` 控制语速。**朗读**中的**标记**按钮可以插入并高亮这些标记，还会说明所选模型使用哪些。同样的标记也适用于**有声书**、**编辑**、API 和 MCP。 |
| **应用使用你的语言** | 每个界面、语音引擎的消息和更新说明都提供英语、乌克兰语、俄语、德语、法语、西班牙语、意大利语、日语、简体中文、巴西葡萄牙语、韩语、印地语、土耳其语、波兰语、印度尼西亚语和捷克语版本。顶栏的旗帜可切换语言；首次启动时会选择系统的语言。 |
| **空闲时轻量，满载时安全** | 模型在需要时加载，空闲 10 分钟后释放内存：空闲的 Mimvox 只占约 0.3 GB 内存，不占用显存。每个模型进程都被限制在当前空闲的内存范围内，因此装不下的生成任务会停止并给出简明的提示；它不会把电脑的内存耗尽。 |
| **有声书** | 打开一本书（EPUB、DOCX、ODT、FB2、带文字的 PDF、任意编码的 TXT、Markdown、HTML、RTF、字幕），**有声书**模式会用你的声音朗读它，每章一个文件（WAV、MP3……；也可以生成一个带章节标记的 M4B）。章节根据书的结构识别，可以勾选、重命名、拆分或合并。句子完整，停顿跟随标点，每一章都调整到相同的响度。可以随时暂停和继续，即使关闭了应用也没关系；进度会显示当前章节、剩余时间和速度。短的文本文件会直接在朗读中打开。**一个、两个或三个声音**：本地语言模型（Gemma 4，可选）识别每句话是谁说的，旁白、男性角色和女性角色分别用各自的声音朗读，可以是你的声音，也可以是为这本书生成的声音。 |
| **地道的英语口音** | 用乌克兰语（或任何其他语言）录制的声音说英语时会带上你的口音。参考音频不是英语时，默认选项是**母语（美式）**：先由公开 CMU ARCTIC 语料库中的一位美国母语者说出文本，再赋予它你的音色：完全不训练时，用你的参考音频（Chatterbox 零样本声音转换，由安装程序安装）；声音训练好之后，则用你自己的声音模型按你的音高转换，效果更接近你。编辑的“翻译并配音”和“用英语重新朗读”中也可以使用。 |
| **为视频重新配音，保留音乐** | 把一个视频拖到**编辑**上，应用会用你的声音把它翻译并配音（或重新朗读，或转换声音），然后用新的声音生成一份视频副本：原有的音乐和音效会从旧的人声中分离出来，以原来的音量比例保留在你的声音之下，画面直接复制，不重新编码。也可以只保存音频。 |
| **历史记录与导出** | 每个结果都以你选择的格式保存为一个文件（默认 WAV，也可选 MP3、FLAC、OGG、Opus、M4A、AIFF）。可以再次播放，或导出为其他格式。 |
| **多个声音** | 可以保留多个声音（例如“录音棚”和“日常”），重命名或删除它们，并查看每个声音有多少数据。 |
| **导入 RVC 模型** | 已经有你自己声音（或已同意的人的声音）的 RVC 或 Applio 模型（`.pth`，可选 `.index`）？**导入声音模型…** 会把它和一段简短干净的音频变成一个已训练的声音，无需再训练。 |
| **两个滑块** | **表现力**和**声音匹配**。经过验证的默认值已经设好；其他都不需要动。 |
| **本地 API 与 MCP** | 打开**设置** > **API**，其他程序就能通过 HTTP 使用 Mimvox：兼容 OpenAI 的语音合成与转写端点、所有引擎方法、实时进度，以及位于 `/docs` 的交互式参考文档。`mimvox-mcp` 让 Claude 和其他 AI 助手用你的声音说话、朗读书籍。`mimvox-server` 可以在没有窗口的情况下运行这一切。参见[本地 API 与 MCP](#本地-api-与-mcp)。 |
| **从设计上保护隐私** | 不需要账号，不用云端，没有遥测。安装程序只下载一次模型；之后应用可以离线工作。它自己发出的唯一请求是启动时检查新版本（可以关闭）。有一个例外：使用商用许可证时，应用会在开启商用模式时、加载或转移许可证时，以及以该模式启动时询问许可证服务器。它会发送许可证文件（其中有你的姓名和许可证编号）、一个随机的电脑 ID、应用版本，以及你是否要转移许可证。 |
| **标明为 AI 生成** | Mimvox 生成的每段语音的声音中都带有标记，其文件带有“AI-generated with Mimvox”标签，因此用它生成的语音可以与真实录音区分开来。**设置** > **检查文件**可以在音频或视频文件中查找该标记。 |
| **准确的乌克兰语重音** | 一个可选组件（1.9 GB）根据标好重音的音素朗读乌克兰语：每个词的重音由词典和句子的语法决定，读出来的就是这样（HolosTTS）。不安装它时，乌克兰语仍像以前一样由 OmniVoice 朗读。 |
| **更多声音克隆模型** | 五个可选组件为朗读和书籍增加了可供选择的其他模型：VoxCPM2（6.6 GB，30 种语言，在其他语言中最接近你的声音）、Chatterbox（4 GB，23 种语言，英语中非常接近你的声音）、ZONOS3-Mini（2.7 GB，43 种语言，可以耳语、喊叫，也能读出悲伤、快乐或愤怒的语气）、dots.tts（5.9 GB，53 种语言）和 Qwen3-TTS（8.9 GB，10 种语言，还能根据描述创建新声音）。VoxCPM2 比 OmniVoice 慢约 7 倍，Chatterbox 和 Qwen3-TTS 慢约 3 倍，dots.tts 慢约 2 倍；ZONOS3-Mini 比 OmniVoice 更快。 |
| **在应用内更新** | 有新版本时会显示一条横幅：**更新**会下载新版本、校验签名，并在你关闭应用或按下**立即重启**时安装（Windows、macOS、AppImage；`.deb` 会得到下载页面的链接）。标题栏中的版本号会打开**软件更新**窗口：列出每个版本及其说明，提供**检查更新**，可以安装任意版本，旧版本也可以。 |

---

## 工作原理

```
 你的录音 ──► 参考音频 (15-30 秒) ─────────────┐
                                               ▼
 输入的文字 ──► OmniVoice (零样本 TTS, 70 种语言, 根据参考音频像你一样说话)
                                               │  24 kHz 语音
                                               ▼
                           用你的录音训练的 RVC 音色模型 (Applio)
                                               │  40 kHz, 重采样为 44.1 kHz
                                               ▼
                                     用你的声音说出的语音
```

1. **OmniVoice**（[k2-fsa](https://github.com/k2-fsa/OmniVoice)）是一个零样本文本转语音模型。只需一段你的简短参考音频，它就能用相似的声音、以 70 种语言说出任何文本。仅此一项就是*快速*预设：完全不需要训练。它取代了 IndexTTS-2.5（仅支持英语和另外四种语言）：在相同的英语文本和声音上，它同样清晰、更接近说话人，速度快约四倍，内存占用不到一半。
2. 随后用你较长的录音训练 **RVC**（Retrieval-based Voice Conversion，基于检索的声音转换，使用 [Applio](https://github.com/IAHispano/Applio) 训练）。它对零样本语音进行转换，使音色更接近你。用说话人相似度分数（ECAPA）衡量，RVC 把一段英语段落的分数从约 0.81 提高到约 0.94，而你自己的真实录音互相比较的分数是 0.93。对于与你录音语言不同的语言，RVC 索引会以较低的比例使用，以保持吐字清晰。详情：[docs/performance.md](../../docs/performance.md)。
3. **常驻引擎。** 应用只启动一次 Python 引擎（一个子进程）。引擎在首次需要时加载 OmniVoice（以及已训练声音的 RVC worker），并在你工作期间把它们保留在显存中，所以一句话约 1-3 秒后就能听到第一个声音；空闲 10 分钟后它们会释放内存，下一句话会重新加载（约 10 秒）。应用与引擎之间通过 stdin/stdout 以 JSON lines 通信：[docs/protocol](../../docs/protocol/README.md)。
4. **应用**用 Rust 编写，基于 [Rune](https://github.com/anomalyco/rune)，通过 `cpal` 和 `hound` 进行麦克风录音和播放。界面从不阻塞，也从不轮询：引擎消息和音频都以事件的形式到达。

更多内容：[docs/architecture.md](../../docs/architecture.md)。

---

## 系统要求

| | |
| --- | --- |
| **显卡** | **建议使用 8 GB 或以上显存的 NVIDIA 显卡**（Windows 和 Linux）。本项目在配备 12 GB 显存的 RTX 4070 上开发和测量。各模型的占用见[平台与硬件](#平台与硬件)。 |
| **AMD 显卡** | **测试少于 NVIDIA；在 Windows 上为新增功能。** 需要 PyTorch 的 ROCm 版本所支持的 Radeon 显卡（RX 6000 或更新），显存 8 GB 或以上。安装程序会识别它并安装 ROCm 版 PyTorch；无需另外安装 ROCm。在 Linux 上，你的用户需要有 `/dev/kfd` 的访问权限（`render` 和 `video` 用户组）；已在 RX 9070 XT 上测试。在 Windows 上请保持 AMD 驱动为最新版本。 |
| **Intel 显卡** | **已在 Windows 上测试，Linux 上尚未测试。** Intel Arc 显卡（A 或 B 系列）或带 Arc 显卡的 Core Ultra 处理器，Windows 或 Linux 均可。安装程序会识别它并安装 XPU 版 PyTorch。请保持 Intel 显卡驱动为最新版本；在 Linux 上，如果缺少 Level Zero 软件包，安装程序会给出需要安装的软件包名称。RVC（声音训练和训练好的声音）也在显卡上运行；任何无法使用 Intel 显卡的部分都会改在处理器上运行，应用会告诉你。 |
| **macOS** | Apple Silicon，通过 MPS 运行，已在搭载 M5 Pro 的 MacBook Pro 上验证。不支持 Intel 芯片的 Mac。 |
| **仅处理器** | 能用，但很慢：一个短句约需 1-4 分钟。OmniVoice 约需 12 GB 内存，VoxCPM2 约需 16 GB（仅供参考，见上表）；8 GB 内存时可以用 Chatterbox 朗读；ZONOS3-Mini 在这里最快，在台式机处理器上生成一秒语音约需 0.6 秒（见[平台与硬件](#平台与硬件)）。 |
| **磁盘空间** | **13 到 70 GB**（Linux 上的 AMD 显卡为 22 到 88 GB），取决于安装的内容：语音引擎加一个语音模型约 13 GB，全部安装约 70 GB，每个声音另需约 0.1 GB。安装界面会列出每个部分及其大小。安装程序会询问安装位置（默认：本地应用数据文件夹），并需要再多 4 GB 的可用空间（`--force` 跳过检查）；`setup --move-to <dir>` 可移动现有安装。旧安装中的 `runtime/index-tts`（IndexTTS，约 19 GB）已不再使用：安装程序会提示删除（`--remove-indextts`）。 |
| **麦克风** | 任何像样的麦克风都可以；耳机麦克风或距离嘴巴 15-20 cm 的桌面麦克风都行。参见[录音指南](../../docs/recording-guide.md)。 |
| **网络** | 只在安装时需要一次，用于下载工具链、运行环境和模型（从 Hugging Face 下载数 GB）。 |
| **语言** | 支持 70 种语言的语音（文本的语言可在设置中选择）。你可以用英语录音；若想在另一种语言中获得最自然的口音，提供一段该语言的简短参考音频会有帮助。 |

---

## 快速开始

1. 从[最新版本](https://github.com/tarpetos/mimvox/releases/latest)下载适合你系统的安装程序：Windows（`setup.exe`）、macOS（`.dmg`，Apple Silicon）、Linux（`.AppImage`，或适用于 Debian 和 Ubuntu 的 `.deb`）；Windows 和 Linux 均为 x64。
2. 启动 Mimvox，选择要安装的内容，然后按**开始安装**。应用会自行安装语音引擎和模型，并在窗口中显示进度列表：只装语音和一个声音克隆模型约 13 GB，再加上声音训练、翻译、母语口音和去除音乐约 33 GB。当时没装的组件，之后可以在需要它的界面上一键安装。
3. 把已有的录音拖到**声音** > **录音**上，或选择一个预设（或粘贴你自己的文本）并朗读。然后就可以开始输入文字；在**声音** > **训练**中可以得到更像的声音副本。

[使用指南](../../docs/usage.md#1-install-and-first-start)介绍了更多细节（未签名安装程序首次运行时的警告、安装位置、更新）。

### 从源代码运行

用于开发 Mimvox 本身：

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

安装脚本还会安装构建应用所需的工具链（Rust、C/C++ 编译器），创建两个 Python 环境（语音引擎和 Applio），下载模型并写入 `runtime.toml`。它可以随时重新运行；已完成的步骤会被跳过。

## 使用

[使用指南](../../docs/usage.md)一步步介绍了整个应用：安装和数据文件夹、录音（预设、自己的文本、麦克风、导入文件）、声音和参考音频、可暂停和继续的训练、用其他语言朗读、编辑（翻译并为视频配音、转换、重新朗读）、提升质量的技巧以及故障排除。

## 本地 API 与 MCP

其他程序和 AI 助手也可以使用 Mimvox，无论是在这台电脑上还是在你的局域网中。两者在你开启之前都是关闭的，而且所有处理仍在你的电脑上进行。

- **本地 HTTP API：** 兼容 OpenAI 的语音合成与转写端点（`POST /v1/audio/speech`、`POST /v1/audio/transcriptions`），通过 `POST /rpc` 调用所有引擎方法（声音、语音、有声书、编辑、训练），通过 `GET /events` 获取实时进度（Server-Sent Events），以及通过 `/files` 上传和下载文件。
- **MCP 服务器：** `mimvox-mcp` 让 Claude Desktop、Claude Code 和其他 Model Context Protocol 客户端能够列出你的声音、朗读文本并取回音频、把文档读成有声书并暂停和继续、跟踪耗时较长的任务、与 API 互传文件，以及调用任何引擎方法。

**开启方法。** 按右上角的状态按钮（*就绪*）打开**设置**，展开 **API** 并按**开启 API**：应用打开期间会在 `http://127.0.0.1:8765` 上提供服务。不需要窗口时，改为运行 `mimvox-server`（与应用安装在一起：Windows 上是安装文件夹中的 `mimvox-server.exe`，`.deb` 中是 `/usr/bin/mimvox-server`，macOS 上是 `Mimvox.app/Contents/MacOS/mimvox-server`，或者 `./Mimvox.AppImage serve`）。每个数据文件夹只能运行一个引擎，所以请先关闭应用。

**Docker。** `ghcr.io/tarpetos/mimvox` 无需窗口即可运行 API 和 MCP 服务器，请参阅[使用指南](../../docs/usage.md#in-docker)。

**令牌与网络。** 除非开启了**需要令牌**，这台电脑上的程序都不需要令牌；浏览器中的网页没有令牌则永远无法访问。**局域网**让其他电脑也能访问 API，此时始终需要令牌，以 `Authorization: Bearer <token>` 的形式发送。设置中可以显示和复制令牌；`mimvox-server token show` 会把它打印出来。

**文档。** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) 是所有端点和引擎方法的交互式参考，可以在里面直接试用；`/openapi.json` 是同样内容的 OpenAPI 3.1 文件。

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "你好！这是我自己的声音。"}' \
  -o hello.mp3
```

OpenAI 的客户端库可以直接使用：把基础 URL 设为 `http://127.0.0.1:8765/v1` 即可，令牌用作 API 密钥（不要求令牌时任何密钥都可以）。`voice` 是声音的名称或 id；`response_format` 可以是 `mp3`、`wav`、`flac`、`opus`、`aac` 或 `pcm`。

**MCP。** 开启 API 后，把 `mimvox-mcp` 添加到你的助手中。Claude Desktop（Settings、Developer、**Edit Config**）：

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

在 macOS 上，命令是 `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`；通过 `.deb` 安装时是 `/usr/bin/mimvox-mcp`；使用 AppImage 时则是它自身的路径，并加上 `"args": ["mcp"]`。Claude Code：`claude mcp add mimvox -- <that path>`。在这台电脑上，`mimvox-mcp` 会自己找到令牌；用于另一台电脑时，传入 `--url http://<address>:8765`，并把令牌放在 `MIMVOX_API_TOKEN` 中。然后就可以提出请求，例如“用我的声音朗读这一段，并保存为 MP3”。

[使用指南](../../docs/usage.md#settings-the-local-api)有详细说明：所有设置、各系统的配置、无界面服务器以及 MCP 工具。通过它们制作的一切内容，同样适用知情同意和许可证的规则。

## 构建

桌面应用的安装程序由 `scripts/build/` 中的脚本生成，每个操作系统一个（文件名为 `build-*.sh` 和 `build-*.ps1`）；输出位于 `dist/`。各脚本的选项见其文件开头的说明。打包配置是 `crates/desktop/Packager.toml`，图标位于 `tools/release/icons/`。

模型体积很大，并且有各自的许可证，因此不随应用打包，而是由安装程序在每位用户的电脑上下载；参见 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)。

---

## 项目结构

```
crates/desktop/        Rust 桌面应用, mimvox 可执行文件 (Rune 界面, 麦克风和播放)
  src/audio/           录音和播放 (cpal, hound)
  src/ui/              界面: 引导, 录制, 训练, 声音, 朗读 (含书籍模式, book.rs), 重新配音
crates/engine-client/  引擎进程客户端和协议类型 (应用和服务器共用)
crates/api/            基于引擎协议的本地 HTTP API (由应用在设置中提供, 或由 mimvox-server 提供)
crates/server/         mimvox-server: 不带窗口的 HTTP API
crates/mcp/            mimvox-mcp: 面向 AI 助手的 MCP 服务器, 是 HTTP API 的客户端
engine/                Python 引擎 (mimvox_engine), 运行在引擎的 virtualenv 中
  src/mimvox_engine/
    server.py          JSON-lines 服务器
    tts.py, rvc.py     生成流水线和 RVC 客户端 (rvc_worker.py 运行在 Applio 的 venv 中)
    textimport.py      把文档转换为干净的文本和章节 (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  有声书: 可续做的书籍任务; 朗读用的分段, 停顿和音量
    backends/          语音模型: OmniVoice worker, 文本规范化 (数字, 缩写)
    dataset/           录音检查, 文本分析, 数据集管理
    training/          RVC 训练驱动
presets/<lang>/        各语言的引导朗读文本 (快速, 标准, 专业): en uk de fr es pl ro
tools/setup/           setup.py (应用首次启动时运行, 开发者通过 setup.sh / setup.cmd 运行)
tools/release/         图标和发布辅助工具
scripts/build/         各操作系统的安装程序构建
docs/                  架构, 录音指南, 性能, 截图
```

你的数据（声音、数据集、已训练的模型、生成的音频）存放在哪里，见 [docs/architecture.md](../../docs/architecture.md#data-layout)。

---

## 截图

<!-- 截图由 UI 构建从真实应用中生成；参见 docs/screenshots/。 -->

| 声音 > 录音 | 声音 > 训练 |
| --- | --- |
| ![录制标准预设的一部分](../../docs/screenshots/record.png) | ![训练进度](../../docs/screenshots/train.png) |

| 朗读 | 声音 |
| --- | --- |
| ![输入文字并用你的声音播放](../../docs/screenshots/speak.png) | ![你的声音](../../docs/screenshots/voices.png) |

| 书籍 | 三个声音朗读的书籍 |
| --- | --- |
| ![把一本书逐章读成有声书](../../docs/screenshots/book.png) | ![旁白、男性和女性各用一个声音，说话人由本地模型识别](../../docs/screenshots/book-voices.png) |

| 编辑 | 字幕视频 |
| --- | --- |
| ![用你的声音配成英语的视频](../../docs/screenshots/redub.png) | ![叠加在你的照片上的字幕，每条在各自的时间出现](../../docs/screenshots/redub-subtitles.png) |

| 设计 | 设计候选 |
| --- | --- |
| ![根据性别、年龄、音高和口音创建新声音](../../docs/screenshots/design.png) | ![新声音的多个候选，其中一个被保留为声音](../../docs/screenshots/design-takes.png) |

| 导出为视频 | 设置 |
| --- | --- |
| ![导出为：照片上叠加字幕的视频](../../docs/screenshots/usage-export-video.png) | ![设置：语音引擎的可选组件](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![设置：供脚本和 AI 助手使用的本地 API](../../docs/screenshots/usage-settings-api.png) | |

---

## 故障排除

| 问题 | 解决方法 |
| --- | --- |
| **模型下载因超时或 Hugging Face 连接错误而中断。** 模型文件很大（数 GB）。 | 重新运行安装：下载会断点续传，已完成的文件会被跳过。如果你连接 huggingface.co 很慢或受到过滤，把 `HF_ENDPOINT` 设为镜像地址，或设置 `HF_HUB_DOWNLOAD_TIMEOUT=120` 以延长超时时间，然后重试。 |
| **“可用显存不足”或“可用内存（RAM）不足”。** Mimvox 只给每个模型分配当前空闲的内存，装不下的任务会停止，而不是让电脑耗尽内存。 | 关闭其他使用显卡或占用大量内存的程序（游戏、视频、开启了硬件加速的浏览器、其他模型），然后重试。8 GB 显存是实际可用的最低要求；12 GB 比较宽裕。不要在生成的同时进行训练。 |
| **“……现在无法运行：可用内存不足 / 显卡没有足够的可用显存”。** 某个模型装不进当时的空闲内存（被其他程序占用，或者模型对这台电脑来说太大）；它已被卸载，其他任务没有停止。提示中会写明是哪个模型，以及当时有多少空闲。 | 关闭使用显卡或占用大量内存的程序后重试，或者在“模型”菜单中选择另一个模型（Chatterbox 可以在 4 GB 显卡或 8 GB 内存上运行）。 |
| **第一句话要等很久。** | 第一句话会加载模型（仅 RVC 冷启动就需约 16 秒，热启动只需 1.7 秒）。之后的句子会快得多。闲置 10 分钟后模型会释放内存，所以休息后的第一句话会重新加载它们（约 10 秒）。 |
| **我的录音“太安静”。** | 把麦克风移到距离嘴巴 15-20 cm 处，在系统的声音设置中调高输入电平，然后重新录制。避免使用离你较远的笔记本内置麦克风。 |
| **我的录音“削波”或“太响”。** | 把麦克风移远一些，降低输入电平，不要正对着它说话（稍微偏向一侧，以避免喷麦）。重新录制那一部分。 |
| **用另一种语言说话时，声音带有外国口音。** | OmniVoice 会把参考音频的口音带到目标语言中：英语参考音频会让乌克兰语带一点英语腔。把一段 7-12 秒、你用该语言说话的音频命名为 `reference_<lang>.wav`（例如 `reference_uk.wav`），放进该声音的文件夹；它会用于那种语言。英语还可以选择**口音：母语（美式）**（无需训练；见使用指南）。 |
| **未训练的声音中“母语（美式）”是灰色的。** | 零样本声音转换器（Chatterbox）没有安装。关闭应用并重新运行安装（约增加 1.1 GB），或者训练这个声音。 |
| **声音听起来像胡言乱语，或者说成了别的语言。** | 检查语言设置是否与文本一致。在你没有录过音的语言中，把*声音匹配*保持在中等：RVC 索引过高会把发音拉向你录音时所用的语言（在这种情况下引擎已经把它限制在 0.3 以内）。 |
| **训练期间，一些很小的切片提示音高提取器（rmvpe）回退到了 CPU。** | 无害。少数非常短的切片无法在 GPU 上运行，改为在 CPU 上处理。 |
| **导出的 MP3 听起来不对，或者导出失败。** | RVC 生成的是 40 kHz 的音频，而 MP3 无法存储这种采样率。应用会先重采样到 44.1 kHz；如果你自己导出，也请这样做。 |
| **结果听起来不够像我。** | 使用**标准**或**专业**预设（快速预设只有零样本），所有部分都在同一个房间用同一个麦克风录制，并调高*声音匹配*。参见[录音指南](../../docs/recording-guide.md)。 |

还有其他问题？请在 [Discussions](https://github.com/tarpetos/mimvox/discussions) 或 [Discord](https://discord.gg/Vkcd8dRpQe) 提问，或为错误[提交 issue](https://github.com/tarpetos/mimvox/issues/new/choose)。

---

## 文档

| 页面 | 内容 |
| --- | --- |
| [使用指南](../../docs/usage.md) | 逐步介绍每个界面、设置、本地 API 与 MCP、故障排除 |
| [架构](../../docs/architecture.md) | 应用、引擎和 RVC worker，数据布局，协议概要 |
| [录音指南](../../docs/recording-guide.md) | 麦克风、房间、距离、电平、预设，需要多少数据 |
| [性能](../../docs/performance.md) | 实测速度、训练时间和相似度分数 |
| [引擎协议](../../docs/protocol/README.md) | 应用 <-> 引擎协议 |
| [DISCLAIMER.md](../../DISCLAIMER.md) | 知情同意与责任 |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | 有偿工作的许可证 |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | 所用软件和模型的许可证 |
| [CHANGELOG.md](../../CHANGELOG.md) | 更新记录 |

## 许可证

版权所有 2026 [tarpetos](https://github.com/tarpetos)。除许可证授予的权利外，保留所有权利。

源代码依据 [PolyForm Noncommercial License 1.0.0](../../LICENSE.md) 提供：你可以出于任何**非商业**目的使用、修改和分享它（个人使用、学习、研究、业余项目，以及慈善机构、学校和公共机构的使用）。**用本应用从事有偿工作需要[商用许可证](../../COMMERCIAL-LICENSE.md)**：一次性 29 美元（另加增值税），无有效期限制，[在此购买](https://hevlich.com/mimvox/commercial)。它不涵盖源代码的商业使用；这方面请询问作者。贡献按 [CONTRIBUTING.md](../../CONTRIBUTING.md) 中的条款接受。

第三方组件以及安装程序下载的模型保留各自的许可证：见 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)。负责任地使用：[DISCLAIMER.md](../../DISCLAIMER.md)。问题和错误报告：请在项目的 GitHub 页面上开 issue。
