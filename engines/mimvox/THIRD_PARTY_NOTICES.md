# Third-party notices

Mimvox builds on the software and models below. This repository does **not** contain any of them: the
Rust crates are fetched by Cargo when the app is built, and setup (`setup.sh` / `setup.cmd`) downloads the Python
packages and the models onto your computer from their own sources, under their own licences.

The licences are taken from the actual sources (the LICENSE files in the upstream repositories and the licence field of
the upstream Hugging Face and crates.io pages, checked 2026-11-11). Where something could not be confirmed it is marked
**verify**. Nothing here is legal advice; the licence of each component controls.

**Summary of what limits you:** the OmniVoice model weights (CC BY-NC 4.0, because of their training data) are the
reason Personal mode is for **non-commercial use only**; Commercial mode leaves them out, and the Ukrainian speech
component as well (below). OmniVoice's audio tokenizer adds the Boson Higgs Audio 2 Community License (attribution
below). The Mel-Band RoFormer and RMVPE weights are MIT but were trained partly on non-commercial data (below). Most of
the rest is permissive (MIT, Apache-2.0, BSD); some tools and packages are GPL or LGPL, and the fastText language model
is CC BY-SA.

## Speech models and engine

### OmniVoice (code Apache-2.0, model weights CC BY-NC 4.0)

- Project: <https://github.com/k2-fsa/OmniVoice> (Next-gen Kaldi / k2-fsa), model `k2-fsa/OmniVoice` on Hugging Face,
  Python package `omnivoice` on PyPI. Paper: "OmniVoice: Towards Omnilingual Zero-Shot Text-to-Speech with Diffusion
  Language Models", arXiv:2604.00688.
- Licence: the **code is Apache-2.0**; the **pre-trained model is CC BY-NC 4.0** "due to constraints from its training
  data (e.g., Emilia)" (model card). Non-commercial use only, with attribution. This project uses the model unmodified
  and does not redistribute it: setup downloads it into `<data>/runtime/models/omnivoice`.
- The model's LLM backbone is initialised from **Qwen3-0.6B** (Apache-2.0).
- **Audio tokenizer** (`audio_tokenizer/` inside the OmniVoice model, the Higgs Audio 2 tokenizer by Boson AI): under
  the **Boson Higgs Audio 2 Community License Agreement** (its `LICENSE` file next to the weights; based on the Meta
  Llama 3 Community License). It asks products that use it to display the following notice, reproduced here:
  "Built with Higgs Materials licensed from Boson AI USA, Inc., Copyright Boson AI USA, Inc., All Rights Reserved and
  Meta Llama 3 licensed under the Meta Llama 3 Community License, Copyright Meta Platforms, Inc., All Right Reserved",
  and: "Meta Llama 3 is licensed under the Meta Llama 3 Community License, Copyright © Meta Platforms, Inc. All Rights
  Reserved." / "Boson Higgs Audio 2 is licensed under the Boson Community License, Copyright © Boson AI USA, Inc. All
  Rights Reserved." Its acceptable-use policy applies, and its outputs may not be used to improve another large
  language model.
- Python dependencies installed into the engine environment with it: PyTorch (BSD-3-Clause), torchaudio (BSD-2-Clause),
  transformers and accelerate (Apache-2.0), librosa (ISC), soundfile, NumPy and SciPy (BSD-3-Clause), num2words (LGPL-2.1,
  used unmodified as a library for number spelling), gradio (Apache-2.0, a dependency of the package, not used), and
  others (**verify** with `pip-licenses` in the installed environment).

### Whisper and Hy-MT3 (Redub, reference transcripts)

- **OpenAI Whisper** (`openai-whisper` package and the `large-v3-turbo` checkpoint): MIT. Used for Redub transcription
  and once per reference clip to cut it at sentence boundaries for OmniVoice.
- **Omnilingual ASR** (Meta; `hf-audio/omniasr-ctc-1b-v2`, the CTC 1B v2 model): **Apache-2.0** (the licence field
  of the repository). The optional "Omnilingual ASR" component: setup downloads it into
  `<data>/runtime/models/omniasr` at a pinned revision (checked by SHA-256), and it transcribes the 19 languages Whisper
  writes down badly. Code: `github.com/facebookresearch/omnilingual-asr`.
- **Hy-MT3 1.8B and 7B** (Tencent; `tencent/Hy-MT3-1.8B-GGUF` and `tencent/Hy-MT3-7B-GGUF`, the Q4_K_M files):
  **Apache-2.0** (the `LICENSE.txt` of the repositories, checked 2026-12-13). Used for Redub translation, run by
  llama.cpp (below). Setup downloads them into `<data>/runtime/models/hy-mt3` at pinned revisions (checked by SHA-256);
  the 7B is the optional "better translation" component.
- **fastText language identification** (`lid.176.ftz`, Meta, <https://fasttext.cc/docs/en/language-identification.html>):
  **CC BY-SA 3.0**. Downloaded by setup into `<runtime>/models/lid`, unmodified; Design uses it to warn when the text
  is in another language than the one picked. Paper: A. Joulin, E. Grave, P. Bojanowski, T. Mikolov, *Bag of Tricks for
  Efficient Text Classification* (2016).
- **g2p_en** (Apache-2.0) with NLTK data (CMUdict, BSD-style), for the English recording-text analysis.
- **ukrainian-word-stress** (lang-uk, MIT) with the stress dictionary in its package, and **marisa-trie** (MIT; the
  bundled libmarisa is BSD-2-Clause or LGPL-2.1-or-later), for the optional automatic Ukrainian word stress in the
  OmniVoice text front-end. Installed without its optional Stanza dependency.
- **pypdf** 6.21.4 (BSD-3-Clause, the `LICENSE` file of the package; <https://github.com/py-pdf/pypdf>), for reading
  the text layer of PDF books in the audiobook import. Installed without its optional extras. The other book formats
  (EPUB, FB2, DOCX, ODT, RTF, HTML, Markdown, subtitles) are read with the Python standard library.

### HolosTTS and the Ukrainian stress front-end (the optional "Ukrainian speech" component)

Installed by setup into `<data>/runtime/holos` and `<data>/runtime/models/holos` only when the component is chosen;
none of it is part of this repository or of the app's installers.

- **HolosTTS** (`holos-tts` 0.4 on PyPI and the `patriotyk/HolosTTS` weights `holos.pt`, `voice_encoder.pt`,
  `voices.pt` on Hugging Face): MIT (the repository's `LICENSE` and the licence field of the model card). Ukrainian
  speech from IPA phonemes, with voice cloning from the voice's reference clip.
- **ukrainian-word-stress**, patriotyk's fork (<https://github.com/patriotyk/ukrainian-word-stress>, commit
  `d5b37ea`): MIT, with lang-uk's stress dictionary in the package. It chooses between the readings of a word with
  **Stanza** (Stanford NLP, Apache-2.0).
- **Stanza's Ukrainian models** (tokenizer, part-of-speech tagger, multi-word tokens; `stanfordnlp/stanza-uk`), trained
  on the **UD Ukrainian-IU** treebank, whose data is licensed **CC BY-NC-SA 4.0** (Institute for Ukrainian, mova.institute;
  the treebank's `LICENSE.txt`). Non-commercial only, so Commercial mode leaves this component out; downloaded by setup
  to your computer and not redistributed by the project.
- **ukrainian-accentor** (egorsmkv, MIT, commit `3dff5ec`; the model `accentor-lite.pt` ships in the package): stress for
  words the dictionary lacks.
- **ipa-uk** (patriotyk, MIT, commit `3faf05e`): Ukrainian text with stress marks to IPA phonemes.
- **num2words** (LGPL-2.1, as in the engine environment), for numbers in the Ukrainian text front-end.

### VoxCPM2 (the optional "VoxCPM2" component)

Installed by setup into `<data>/runtime/voxcpm` and `<data>/runtime/models/voxcpm` only when the component is chosen;
none of it is part of this repository or of the app's installers.

- **VoxCPM2** (OpenBMB; `voxcpm` 2.0.3 on PyPI and the `openbmb/VoxCPM2` weights on Hugging Face, revision
  `7936080`): Apache-2.0 for the code and the weights.
- Its dependencies include **FunASR** (MIT), **ModelScope** (Apache-2.0) and **WeTextProcessing** (`wetext`, Apache-2.0).
- **num2words** (LGPL-2.1), for numbers in the text front-end.

### Chatterbox Multilingual (the optional "Chatterbox" component)

Installed by setup into `<data>/runtime/chatterbox` and `<data>/runtime/models/chatterbox` only when the component is
chosen; none of it is part of this repository or of the app's installers.

- **Chatterbox** (Resemble AI; `chatterbox-tts` 0.1.7 on PyPI and the `ResembleAI/chatterbox` multilingual weights
  on Hugging Face, revision `5bb1f6e`): MIT for the code and the weights.
- **Perth** (`resemble-perth` 1.0.1, MIT; <https://github.com/resemble-ai/Perth>): Resemble AI's inaudible watermark,
  which Chatterbox puts into every result, with the model weights in its package. Installed with setuptools 81 (MIT),
  whose `pkg_resources` it imports. The engine adds its own mark to every model's output.
- Its dependencies include **S3Tokenizer** (Apache-2.0), **diffusers** (Apache-2.0), **conformer** (MIT),
  **spacy-pkuseg** (MIT) and **pykakasi** (GPL-3.0-or-later, for Japanese), each installed from PyPI into that
  environment and not redistributed by the project.
- **num2words** (LGPL-2.1), for numbers in the text front-end.

### ZONOS3-Mini (the optional "ZONOS3-Mini" component)

Installed by setup into `<data>/runtime/zonos` and `<data>/runtime/models/zonos` only when the component is chosen; but
for the style directions below, none of it is part of this repository or of the app's installers.

- **ZONOS3-Mini** (Zyphra; `Zyphra/ZONOS3-Mini-hf` on Hugging Face, revision `e39d30d`): Apache-2.0 for the weights,
  which include its codec and speaker encoder; MIT for the model code in the same repository. Per its `NOTICE` that code
  includes parts of **AntSpeaker** (Ant Group, Apache-2.0), **Transformers** (Hugging Face, Apache-2.0) and
  **torchaudio** (BSD-2-Clause).
- **Style directions** for whisper, shout, sad, happy and angry: `engine/src/mimvox_engine/backends/zonos_styles.npy`,
  made from the files in `assets/steering` of <https://github.com/Zyphra/ZONOS3-Mini> and shipped with the app:

  > MIT License
  >
  > Copyright (c) 2026 Zyphra, Inc.
  >
  > Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
  > documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
  > rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
  > permit persons to whom the Software is furnished to do so, subject to the following conditions:
  >
  > The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
  > Software.
  >
  > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
  > WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
  > COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
  > OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

- **num2words** (LGPL-2.1), for numbers in the text front-end.

### dots.tts (the optional "dots.tts" component)

Installed by setup into `<data>/runtime/dots` and `<data>/runtime/models/dots` only when the component is chosen; none
of it is part of this repository or of the app's installers.

- **dots.tts** (Dots Studio; `dots.tts` 0.3.1 on PyPI and the `dots-studio/dots.tts-mf-1step` weights on Hugging Face,
  revision `4e872aa`): Apache-2.0 for the code and the weights, which include its vocoder and speaker encoder. The code
  includes parts of **BigVGAN** (NVIDIA, MIT), **alias-free-torch** (Apache-2.0), **julius** (MIT) and **3D-Speaker**
  (Alibaba, Apache-2.0: the CAM++ speaker encoder).
- **num2words** (LGPL-2.1), for numbers in the text front-end.

### Qwen3-TTS (the optional "Qwen3-TTS" component)

Installed by setup into `<data>/runtime/qwen` and `<data>/runtime/models/qwen` only when the component is chosen; none
of it is part of this repository or of the app's installers.

- **Qwen3-TTS** (Qwen team, Alibaba Cloud; `qwen-tts` 0.1.1 on PyPI and the `Qwen/Qwen3-TTS-12Hz-1.7B-Base` and
  `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` weights on Hugging Face, revisions `fd4b254` and `5ecdb67`): Apache-2.0 for the
  code and the weights, which include its codec.
- **num2words** (LGPL-2.1), for numbers in the text front-end.

### Noise removal (Record's "No noise")

- **DPDFNet2** (Ceva Inc., Apache-2.0): the ONNX file `onnx/dpdfnet2_48khz_hr.onnx` from the Hugging Face repository
  `Ceva-IP/DPDFNet` (10 MB), which setup downloads into `<data>/runtime/models/dpdfnet` at a pinned revision (checked by
  SHA-256; this project does not redistribute it). The engine runs it with its own code, not Ceva's `dpdfnet` package.
  Code: `github.com/ceva-ip/DPDFNet`. Paper: Rika, Sapir, Gus, "DPDFNet: Boosting DeepFilterNet2 via Dual-Path RNN",
  arXiv:2512.16420.
- DPDFNet extends **DeepFilterNet2** by Hendrik Schröter et al. (`github.com/Rikorose/DeepFilterNet`, MIT or Apache-2.0).
  Papers: Schröter et al., "DeepFilterNet2: Towards Real-Time Speech Enhancement on Embedded Devices for Full-Band
  Audio", IWAENC 2022, and "DeepFilterNet: Perceptually Motivated Real-Time Speech Enhancement", Interspeech 2023.
- **Inworld Voice Isolator v1** (Inworld AI, Apache-2.0), only with the optional "Better noise removal" component: the
  `inworld-voice-isolation` package from PyPI and the checkpoint `denoiser.safetensors` or `denoiser_realtime.safetensors`
  from the Hugging Face repository `inworld/voice-isolator`, downloaded by setup at a pinned revision (checked by
  SHA-256). Code: `github.com/inworld-ai/voice-isolator`.

### Mel-Band RoFormer (Remove background music)

- **Weights:** `MelBandRoformer.ckpt` by **Kimberley Jensen** (MIT, the licence field of `KimberleyJSN/melbandroformer` on
  Hugging Face since 2026-04-22; the author confirmed it in
  <https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model/issues/18>), 913 MB, which setup downloads into
  `<data>/runtime/models/mel-band-roformer` at a pinned revision (checked by SHA-256; this project does not redistribute
  it). The author says that the training songs include **MUSDB18** and **MoisesDB**, which are provided for
  non-commercial use; whether that limits the weights is not settled (**verify** before commercial use).
- **Model code:** `engine/src/mimvox_engine/mel_roformer.py` is written after `lucidrains/BS-RoFormer`:

  > MIT License
  >
  > Copyright (c) 2023 Phil Wang
  >
  > Permission is hereby granted, free of charge, to any person obtaining a copy
  > of this software and associated documentation files (the "Software"), to deal
  > in the Software without restriction, including without limitation the rights
  > to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  > copies of the Software, and to permit persons to whom the Software is
  > furnished to do so, subject to the following conditions:
  >
  > The above copyright notice and this permission notice shall be included in all
  > copies or substantial portions of the Software.
  >
  > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  > IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  > FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  > AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  > LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  > OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  > SOFTWARE.

  Paper: Wang, Lu, Won, "Mel-Band RoFormer for Music Source Separation", arXiv:2310.01809.

### llama.cpp (translation and Character voices) and Gemma 4 (the optional "Character voices" component)

- **llama.cpp** release b12818 (MIT, Copyright (c) 2023-2026 The ggml authors; the `LICENSE` in the archive and in
  <https://github.com/ggml-org/llama.cpp>): the prebuilt `llama-server` from its GitHub release (the CUDA 12 build for
  an NVIDIA GPU, Metal on a Mac, Vulkan otherwise), which setup downloads into `<data>/runtime/llama` (checked by
  SHA-256). The CUDA build loads the CUDA runtime and cuBLAS that come with the engine's PyTorch (NVIDIA's licence for
  the CUDA redistributables).
- **Gemma 4 12B instruct** (Google, **Apache-2.0**, the licence field of `google/gemma-4-12B-it` on Hugging Face):
  its Q4_K_M GGUF quantization from `unsloth/gemma-4-12b-it-GGUF` (Apache-2.0, weights unchanged apart from the
  quantization), 7.1 GB, which setup downloads into `<data>/runtime/models/llm` (checked by SHA-256).

### IndexTTS and IndexTTS-2.5 (legacy: used by earlier versions, no longer installed)

Earlier versions of this app spoke through IndexTTS-2.5; it was replaced by OmniVoice. Setup no longer downloads it and
offers to delete an existing `<data>/runtime/index-tts`. The notice below applies only to such an older install that is
still on disk.

- Project: <https://github.com/index-tts/index-tts> (code and model weights), model: `IndexTeam/IndexTTS-2.5` on
  Hugging Face and ModelScope. Developed by the Bilibili IndexTTS Team.
- Licence: **bilibili Model Use License Agreement** (the `LICENSE` file of the repository and of the model; the Hugging
  Face page lists it as `other`, `bilibili-model-license`). It is not an OSI licence. Points that matter here (read
  the full text; the Chinese version prevails over the English one, section 9):
  - it grants a worldwide, non-exclusive, non-transferable, royalty-free limited licence to use the model and
    derivative works (section 2.1), including derivatives made by fine-tuning, and a **derivative work** includes the
    model's outputs and works based on them (section 1.5);
  - a company whose products had more than 100 million monthly active users, or whose annual revenue exceeded RMB 1
    billion, needs a separate licence (section 2.2);
  - the model or any derivative work may not be used to improve any AI model except IndexTTS itself, its derivative
    works or **non-commercial** AI models (section 3.4 c);
  - uses that break the law of the place where the output or the model is generated or used are forbidden, and so are
    high-risk uses such as medical diagnosis, autonomous driving, military applications, critical-infrastructure
    control, large-scale biometric surveillance and automated decision-making about people (sections 4.1 c, 4.2);
  - whoever distributes a derivative work must keep the notices and a copy of the licence, and state that modifications
    are not endorsed or warranted by the original right-holder (sections 3.4 b, 4.1 a);
  - the right-holder may revoke the licence on breach, and the agreement is governed by the law of the People's
    Republic of China with arbitration in Shanghai (sections 5.1, 6).
- Separate **DISCLAIMER** in the repository (Chinese, by the Bilibili Index Team, dated 2025-03-17): it restricts
  the use of the project to research, study and lawful creative work, and lists as prohibited, among other things,
  synthesising political or public figures' voices or any unauthorised person's voice, fraud and identity theft,
  spreading false information, infringing rights, deepfake-law violations, and using synthesized voices for commercial
  purposes without authorisation.
- **Commercial use of IndexTTS: this project does not offer it.** The IndexTTS README directs commercial use and cooperation to
  indexspeech@bilibili.com.
- Setup applies small local patches to the IndexTTS code (a configurable reference length and diffusion settings) and
  keeps the upstream licence files in the downloaded copy. Modifications made by this project are not endorsed,
  warranted or guaranteed by the original right-holder, and the original right-holder disclaims all liability related
  to them.
- Third-party code inside IndexTTS: its README acknowledges tortoise-tts, XTTSv2 (Coqui), BigVGAN, wenet, icefall,
  MaskGCT (Amphion) and **Seed-VC** (`Plachtaa/seed-vc`, GPL-3.0 on GitHub). The IndexTTS repository ships a single
  licence file and the s2mel part is derived from those works; **verify** how their licences combine before you ever
  redistribute IndexTTS. This project redistributes none of it.
- Citation: IndexTTS 2.5 technical report, arXiv:2601.03888; IndexTTS2, arXiv:2506.21619; IndexTTS, arXiv:2502.05512.

### Auxiliary models downloaded for IndexTTS (legacy)

| Model | Source | Licence | Notes |
| --- | --- | --- | --- |
| **w2v-bert-2.0** (semantic features) | `facebook/w2v-bert-2.0` (Meta) | MIT (model card) | |
| **MaskGCT semantic codec** | `amphion/MaskGCT` (Amphion, OpenMMLab) | **CC BY-NC 4.0** (model card); the Amphion code is MIT | Non-commercial only. Used by IndexTTS as the semantic codec (`semantic_codec`). |
| **CAM++ speaker encoder** (`campplus_cn_common.bin`) | `funasr/campplus` on Hugging Face, from `iic/speech_campplus_sv_zh-cn_16k-common` on ModelScope (3D-Speaker / Alibaba DAMO) | Apache-2.0 (Hugging Face card) | Upstream 3D-Speaker repository licence: **verify**. |
| **BigVGAN v2** (vocoder, `nvidia/bigvgan_v2_22khz_80band_256x`) | NVIDIA | MIT (model card and `NVIDIA/BigVGAN` repository) | |
| **Qwen emotion model** (`qwen0.6bemo4-merge`, shipped with IndexTTS-2.5) | IndexTeam, based on Qwen | **verify** (Qwen3-0.6B is Apache-2.0; the fine-tune falls under the IndexTTS-2.5 licence) | Downloaded with the checkpoints, **not loaded** by this app (the emotion follows the reference clip). |

The IndexTTS-2.5 checkpoint files themselves (`gpt.pth`, `s2mel.pth`, `codec.pth`, `feat1.pt`, `feat2.pt`,
`wav2vec2bert_stats.pt`, the tokenizer files) are under the bilibili Model Use License Agreement above.

## Voice conversion

### Applio (MIT)

- <https://github.com/IAHispano/Applio>. Copyright (c) 2026 AI Hispano. MIT License: `engine/vendor/applio/LICENSE`.
- Part of its source, with our changes, is in `engine/vendor/applio` and in the installers (see
  `engine/vendor/README.md`). Used for RVC dataset preprocessing, feature extraction, training and inference (as a separate worker process
  in its own Python environment). The Applio repository also has a `TERMS_OF_USE.md`: use only audio that you own or
  have permission to use, do not use it to harm, defame or deceive, and obey local law. This project's
  [DISCLAIMER.md](DISCLAIMER.md) is at least as strict.
- Applio's downloadable prerequisites (from `IAHispano/Applio` on Hugging Face, which lists MIT) are fetched by
  setup: the **HiFi-GAN pretrained generator and discriminator** weights (`f0G40k.pth`, `f0D40k.pth` and the other
  sample rates) and `rmvpe.pt`, both made by the RVC project (credited below), the RefineGAN pretrained weights, the
  predictors `fcpe.pt` and `swift.onnx`, and `ffmpeg` / `ffprobe` executables on Windows. **Verify** the licence of the
  RefineGAN weights, `fcpe.pt`, `swift.onnx` and the FFmpeg builds (LGPL or GPL depending on the build; this project
  does not redistribute them).
- Python dependencies installed into the Applio environment include PyTorch (BSD-3-Clause), torchaudio, torchcrepe,
  torchfcpe, faiss-cpu (MIT), librosa (ISC), SciPy (BSD-3-Clause), NumPy (BSD-3-Clause), soundfile (BSD-3-Clause),
  transformers (Apache-2.0), onnxruntime (MIT) and others listed in Applio's `requirements-engine.txt`; each under its
  own licence (**verify** the exact versions with `pip-licenses` in the installed environment).

### FFmpeg (GPL-3.0 builds)

- <https://ffmpeg.org>. Where the system has no `ffmpeg` / `ffprobe`, setup downloads them into `<data>/runtime/ffmpeg`:
  <https://github.com/BtbN/FFmpeg-Builds> on Windows and Linux, <https://ffmpeg.martin-riedl.de> on macOS. They run as
  separate programs. **Not part of this repository and not shipped with it.**

### Chatterbox's voice converter (MIT; zero-shot native accent)

- The converter of **Chatterbox** (Resemble AI), MIT for the code and the weights: `chatterbox-tts` 0.1.7 from PyPI and
  one file, `s3gen.pt`, of `ResembleAI/chatterbox` on Hugging Face (revision `5bb1f6e`). Used for the native accent of
  untrained voices and for Edit's Convert voice with them (engine `zsvc.py`, worker `zsvc_worker.py`). **Not part of
  this repository and not shipped with it**: setup installs it with the optional "Native accent" component
  (`setup --no-zero-shot-vc` leaves it out).
- Python packages setup adds to the engine environment for it: `chatterbox-tts` 0.1.7 (MIT), `s3tokenizer` 0.3.0
  (Apache-2.0), `conformer` 0.3.2 (MIT), `diffusers` 0.29.0 (Apache-2.0), `omegaconf` 2.4.0 (BSD-3-Clause), `onnx`
  1.23.2 (Apache-2.0), `ml-dtypes` 0.7.0 (Apache-2.0) and `einops` 0.8.0 (MIT). The other dependencies of
  `chatterbox-tts`, such as `pykakasi` (GPL-3.0-or-later), are not installed for it.

### RVC (Retrieval-based Voice Conversion) project (MIT)

- <https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI>, MIT License. Copyright (c) 2023 liujing04,
  源文雨 and Ftps. The method, the model code that Applio builds on, and the files below come from it.
- **Base models for training a voice** (`f0G32k.pth`, `f0D32k.pth`, `f0G40k.pth`, `f0D40k.pth`, `f0G48k.pth`,
  `f0D48k.pth`) and the **RMVPE** pitch extractor (`rmvpe.pt`): by the RVC project, published by `lj1995` in
  <https://huggingface.co/lj1995/VoiceConversionWebUI>. Applio's copies are the same files (SHA-256 compared). `lj1995`
  confirmed on 2026-10-21 that they are under the MIT License, which permits commercial use, and asked to credit the
  original authors: <https://huggingface.co/lj1995/VoiceConversionWebUI/discussions/139>.
- **ContentVec** embedder (`pytorch_model.bin`, the `contentvec` model; the Hugging Face copy `lengyue233/content-vec-best`
  is MIT). Original work: ContentVec by Qian et al. (ICML 2022), <https://github.com/auspicious3000/contentvec>
  (MIT, **verify**).

## What the Mac App Store version contains

That version comes with its programs inside and downloads only model weights. Its Settings, "Third-party notices", opens
one file with the full licence of everything below and of every Python package and Rust library in it
(`scripts/build/notices_mas.py`).

- **FFmpeg** 9.1, built without its GPL parts: LGPL-2.1-or-later, with **LAME** (LGPL-2.0-or-later), **FriBidi**
  (LGPL-2.1-or-later), **Opus**, **libogg**, **libvorbis** and **libvpx** (BSD-3-Clause), **libass** (ISC), **HarfBuzz**
  (MIT) and **FreeType** (FreeType License). `ffmpeg` and `ffprobe` are separate programs in
  `Contents/Resources/runtime/ffmpeg`. `SOURCES.ffmpeg.txt` beside them names the address and the SHA-256 of every
  source, and `scripts/build/build-ffmpeg-lgpl.sh` of <https://github.com/tarpetos/mimvox> builds them. To use your own
  build, replace the two files in a copy of the app and sign that copy again:
  `codesign --force --sign - --entitlements helper.entitlements` for each of them, then the app with `app.entitlements`,
  both from `crates/desktop/appstore`.
- **llama.cpp** (MIT), as `llama-server`.
- **Python** (PSF License) with the packages of the engine and of every voice model, among them **SudachiPy** and its
  dictionary **sudachidict-core** (Apache-2.0) for Japanese, and **num2words** and **soxr** (LGPL-2.1-or-later), which
  can be replaced in the same way.
- **Applio** (MIT) without its web interface, and the model code of **ZONOS3-Mini** (MIT).

## Desktop app

### Rune (MIT)

- <https://github.com/anomalyco/rune>, pinned to revision `2c23e0a197e7024dfa247111e3a484e9d9e5d1bb`. Copyright (c)
  2026 Anomaly. MIT License. The UI framework the app is built on; its own dependencies (graphics, windowing, text
  layout and others, see its `Cargo.lock`) come with it under their own licences, mostly MIT and Apache-2.0,
  with Symphonia and spellbook under MPL-2.0 (**verify** with `cargo about` or `cargo deny` before a release).

### Direct Rust dependencies (from `crates/desktop/Cargo.toml`)

| Crate | Licence (crates.io) |
| --- | --- |
| `cpal` (microphone capture and playback) | Apache-2.0 |
| `hound` (WAV reading and writing) | Apache-2.0 |
| `serde`, `serde_json` | MIT OR Apache-2.0 |
| `anyhow` | MIT OR Apache-2.0 |
| `toml` | MIT OR Apache-2.0 |
| `dirs` | MIT OR Apache-2.0 |
| `fasttext` (pure Rust fastText inference, Design's language check) | MIT |

### Direct Rust dependencies of the HTTP API and `mimvox-server` (`crates/api`, `crates/server`)

| Crate | Licence (crates.io) |
| --- | --- |
| `axum`, `tokio`, `tokio-util` | MIT |
| `futures-util`, `clap`, `base64`, `getrandom`, `uuid`, `toml` | MIT OR Apache-2.0 |
| `rubato` (resampling to 24 kHz for OpenAI's `pcm`) | MIT OR Apache-2.0 |
| `subtle` (constant-time token comparison) | BSD-3-Clause |
| `flate2` (the docs page's bundle for clients without gzip) | MIT OR Apache-2.0 |

### Direct Rust dependencies of `mimvox-mcp` (`crates/mcp`)

| Crate | Licence (crates.io) |
| --- | --- |
| `rmcp` (the official Model Context Protocol Rust SDK, with `rmcp-macros`) | Apache-2.0 (older contributions MIT, see its LICENSE) |
| `schemars` (JSON schemas of the tools) | MIT |
| `reqwest` (HTTP client of the API) | MIT OR Apache-2.0 |
| `axum`, `tokio`, `tokio-util` | MIT |
| `clap`, `futures-util`, `base64`, `dirs`, `serde`, `serde_json`, `anyhow` | MIT OR Apache-2.0 |

### Direct Rust dependencies of `mimvox-licence` (`crates/licence`)

| Crate | Licence (crates.io) |
| --- | --- |
| `ed25519-dalek` (signature check of licence files and receipts) | BSD-3-Clause |
| `reqwest` 0.12 (asks the licence server; rustls on ring, system certificates and proxy) | MIT OR Apache-2.0 |
| `base64`, `getrandom`, `serde`, `serde_json` | MIT OR Apache-2.0 |

All transitive Rust dependencies are listed in `Cargo.lock`. Generate the complete licence list of a release build
with `cargo about` (or `cargo license`) and check it before distributing binaries.

### Scalar API Reference (MIT; the API's `/docs` page)

- `@scalar/api-reference` **1.77.0** (released 2026-11-05), the standalone browser bundle `dist/browser/standalone.js`
  from <https://registry.npmjs.org/@scalar/api-reference/-/api-reference-1.77.0.tgz> (npm integrity
  `sha512-41DOlbgId6h8XX008AtzmX8EpILmLMk14rHs9RcrdwCTP1HCFgE+m/HnJy4pXi9ffMWgEAnnv4Sh13QmAA+muQ==`), project
  <https://github.com/scalar/scalar>. Copyright (c) 2023-present Scalar. MIT License, the text in
  `crates/api/vendor/scalar/LICENSE`.
- Kept unmodified, gzip-compressed (`gzip -9 -n`) as `crates/api/vendor/scalar/standalone.js.gz` and built into the API.
  SHA-256 of `standalone.js`: `4f387c930903fe6b63b3497ebf02ca65005d52016c72dcc8bfc44ac662986cb3`; of the `.gz`:
  `0016325b42471abb5a92760548896c268971cdc86a642a4704433a9557904485`. Its own dependencies (Vue, Tailwind CSS,
  highlight.js and others) are bundled in that file under their own licences, mostly MIT (highlight.js BSD-3-Clause),
  with the licence comments they carry.

## Fonts and icons

The app icon is made for this project (`tools/release/`), and so are the API icons made from it
(`tools/release/icons/api_*.png`, also on the API docs page).

### Country flag icons (MIT)

- Files: the language flags in `crates/desktop/assets/flags/*.png`, with the licence text in
  `crates/desktop/assets/flags/LICENSE-country-flag-icons.txt`. Drawn from the 3x2 flags of the npm package
  `country-flag-icons` (<https://gitlab.com/catamphetamine/country-flag-icons>) at 96x64; English is the flag of the
  USA and of the United Kingdom cut along the diagonal.
- Copyright 2020 @catamphetamine. Licence: **MIT**.

### Noto Sans (SIL Open Font License 1.1)

- Files: `NotoSans-Regular.ttf` and `NotoSans-Bold.ttf` in `crates/desktop/assets/fonts/`, with the licence text in
  `crates/desktop/assets/fonts/OFL.txt`. From the Noto project.
- Copyright 2022 The Noto Project Authors (<https://github.com/notofonts/latin-greek-cyrillic>).
- Licence: **SIL Open Font License, Version 1.1** (<https://scripts.sil.org/OFL>). The fonts are bundled unmodified
  with the app; the licence allows that, including in commercial products, as long as the fonts are not sold on their
  own and the copyright notice and licence text travel with them (hence `OFL.txt` next to the files). The Reserved Font
  Name rules apply if the fonts are ever modified.

## Where the full licence texts are

After setup, each downloaded component keeps its own licence files in its folder under `runtime/` (for example
`runtime/applio/LICENSE`, `runtime/models/omnivoice/audio_tokenizer/LICENSE`, and the package metadata in
`runtime/engine/.venv`) and next to its model files. For the Rust crates, see the
sources fetched by Cargo. If a notice here is wrong or missing, open an issue on the project's GitHub page.

### FLEURS (demo samples)

- Files: `docs/samples/reference_uk.mp3` (`uk_ua/train/10558150937024749919.wav`) and `reference_de.mp3`
  (`de_de/train/10620202198257184264.wav`), levelled and encoded as MP3, so **modified**; `sample_uk.mp3` is generated
  from the first with dots.tts, `sample_de.mp3` from the second with VoxCPM2.
- FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech, by Alexis Conneau, Min Ma, Simran
  Khanuja, Yu Zhang, Vera Axelrod, Siddharth Dalmia, Jason Riesa, Clara Rivera and Ankur Bapna (Google), 2022:
  **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>). <https://huggingface.co/datasets/google/fleurs>

### CMU ARCTIC speech database (demo samples, native-accent reference clips)

- Files: `docs/samples/reference.mp3` (five recordings of speaker `slt` joined into one clip, so modified) and
  `sample_en.mp3` there, generated from it with VoxCPM2.
- Files: `engine/src/mimvox_engine/assets/native/en-us-male.wav` (speaker `bdl`, US English male) and
  `en-us-female.wav` (speaker `slt`, US English female), each four recordings (`arctic_a0029`, `arctic_a0039`,
  `arctic_a0187`, `arctic_b0063`) trimmed, filtered, levelled, joined with short pauses and resampled to 24 kHz, so
  **modified**; the transcripts next to them are the corpus prompts. Shipped with the app as the native-accent
  references (made by `tools/release/make_native_refs.py`); the licence travels with them as
  `assets/native/CMU_ARCTIC_COPYING.txt`.
- Copyright (c) 2003 Carnegie Mellon University. Free for any use under the licence in
  `docs/samples/CMU_ARCTIC_COPYING.txt` (keep the notice, mark modifications, keep the authors' names).
  <http://festvox.org/cmu_arctic/>

### FLEURS (native speakers' recordings for Design)

- Files: `engine/src/mimvox_engine/assets/native/fleurs/*.ogg`, one man and one woman per language, and their words in
  `clips.json`, which also names the source of each recording. Levelled to -23 LUFS and encoded as Opus, so
  **modified**. Shipped with the app: dots.tts takes the pronunciation from them when it speaks in a voice that VoxCPM2
  or Qwen3-TTS designed.
- FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech, by Alexis Conneau, Min Ma, Simran
  Khanuja, Yu Zhang, Vera Axelrod, Siddharth Dalmia, Jason Riesa, Clara Rivera and Ankur Bapna (Google), 2022:
  **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>). <https://huggingface.co/datasets/google/fleurs>

### Common Voice (native speakers' recordings for Design in Basque and Bashkir)

- Files: `engine/src/mimvox_engine/assets/native/common_voice/*.ogg`, and their words in `clips.json`, which also names
  the source of each recording. Cut, joined, levelled to -23 LUFS and encoded as Opus, so **modified**. Used like the
  FLEURS recordings above.
- Common Voice Corpus 17.0, by Mozilla and its volunteers: **CC0 1.0**
  (<https://creativecommons.org/publicdomain/zero/1.0/>). <https://commonvoice.mozilla.org/datasets>
