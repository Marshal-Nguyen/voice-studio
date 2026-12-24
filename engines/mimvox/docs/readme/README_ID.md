<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <strong>🇮🇩 Bahasa Indonesia</strong> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-id.svg?label=rilis" alt="Rilis terbaru"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI dari pull request terakhir yang digabungkan"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-id.svg?label=unduhan" alt="Unduhan"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-id.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-id.svg" alt="situs web: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Ngobrol di Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-id-id.svg" alt="Unduh untuk Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-id-id.svg" alt="Unduh untuk macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-id-id.svg" alt="Unduh untuk Linux" height="48"></a>
  </p>
  <p><strong>Klon suara Anda sendiri di komputer Anda sendiri, lalu ketik teks dalam salah satu dari 70 bahasa dan dengarkan dengan suara Anda.</strong></p>
</div>

Mimvox adalah aplikasi desktop. Anda cukup menyeret masuk rekaman yang sudah Anda miliki, atau membacakan teks panduan
singkat ke mikrofon; dari situ aplikasi dapat melatih model suara, dan sejak saat itu Anda bisa mengetik teks apa pun
dalam salah satu dari 70 bahasa lalu mendengarnya diucapkan dengan suara Anda sendiri. Semuanya berjalan di komputer
Anda: rekaman, model suara, dan ucapan yang dihasilkan tidak pernah diunggah ke mana pun.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: instalasi, suara dari rekaman Anda atau dari bacaan, pelatihan, berbicara, buku audio, dan sulih suara dengan suara Anda sendiri" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Tutorial Mimvox di YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Video lisensi komersial Mimvox di YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">Di video ini, kita akan menjelajahi seluruh aplikasi: penyiapan, merekam suara, pelatihan, berbicara, buku audio, sulih suara, dan mendesain suara baru.</td>
    <td valign="top">Video ini tentang menghasilkan uang dengan Mimvox: beberapa ide, dan apa yang diberikan lisensi komersial untuk Anda.</td>
  </tr>
</table>

## Dukung Mimvox

Mimvox gratis untuk penggunaan pribadi: tanpa iklan, tanpa akun, tanpa telemetri. Saya mengembangkannya sendirian, penuh
waktu, dan sudah enam bulan mencari pekerjaan. Jika Mimvox berguna bagi Anda, donasi membantu saya terus mengerjakannya.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Saya juga terbuka untuk pekerjaan: Rust, Python, dan ML ucapan. Jika tim Anda sedang merekrut, kirim pesan ke saya di
[X](https://x.com/hevlichtaras).

## Platform dan perangkat keras

Di mana Mimvox berjalan, dan dengan perangkat apa ia menghitung. Ucapan, pelatihan, dan Sunting semuanya berjalan
di GPU bila ada GPU yang didukung; tanpa itu, semuanya berjalan di prosesor, yang tetap bisa dipakai tetapi beberapa
kali lebih lambat (melatih satu suara memakan waktu berjam-jam).

| Sistem | GPU NVIDIA | GPU AMD (RX 6000 dan yang lebih baru) | GPU Intel (Arc, Core Ultra; belum diuji di Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Ya** (CUDA) | **Ya** (ROCm) | **Ya** (XPU) | Ya, lambat |
| **Linux** x64 | **Ya** (CUDA) | **Ya** (ROCm) | **Ya** (XPU) | Ya, lambat |

| Sistem | Apple Silicon (M1 dan yang lebih baru) | Intel |
| --- | --- | --- |
| **macOS** | **Ya** (MPS) | Tidak |

Kartu AMD di Windows dan GPU Intel baru hadir di 0.11.0. Grafis Intel sudah diuji di Windows dengan Arc 140V (ucapan dan pelatihan suara), tetapi belum di Linux: jika Anda memakainya di Linux, mohon ceritakan hasilnya di [#233](https://github.com/tarpetos/mimvox/issues/233). Grafis Intel yang lebih lama (Iris Xe, UHD) menggunakan prosesor.

Mac Intel tidak didukung: build PyTorch resmi untuk Mac Intel berhenti di versi 2.2, sedangkan mesin ucapan
membutuhkan 2.11 atau yang lebih baru. Windows dan Linux ARM64 (laptop Snapdragon, papan ARM) tidak dibuatkan build:
GPU-nya tidak didukung oleh PyTorch, sehingga semuanya akan berjalan di prosesor, dan belum ada yang mencobanya.

- **Penginstal:** Windows `setup.exe`, Linux `.AppImage` dan `.deb` (semuanya x64), serta `.dmg` macOS untuk Apple
  Silicon; setiap [rilis](https://github.com/tarpetos/mimvox/releases/latest) menyediakan semuanya.
- **Memori video:** disarankan 8 GB atau lebih; dengan 12 GB semua model bisa berjalan.
- **Kebutuhan tiap model:** puncak pemakaian satu model saat bekerja, diukur di RTX 4070 (Linux) dengan teks 145 kata
  atau rekaman 60 detik; input yang lebih panjang memakan sedikit lebih banyak, dan Windows menyisihkan sebagian memori
  kartu untuk desktop. Angka-angka ini hanya panduan: Mimvox tidak memeriksa apa pun berdasarkan angka ini. Setiap
  model mencoba kartu grafis lebih dulu, lalu prosesor; model yang tidak muat di memori yang bebas saat itu akan
  dikeluarkan dari memori, dan aplikasi memberi tahu model mana yang tidak dapat berjalan dan apa yang kurang. Kapan
  RAM dianggap kurang ditentukan oleh sistem operasi (Linux: tekanan memorinya; Windows: memori yang sedang dipakai
  mulai dikeluarkan, dan batas commit-nya), sehingga hal yang sama berlaku di perangkat keras apa pun.

  | Model | Memori grafis | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB dengan aksen penutur asli) | 3,1 GB; 6,4-7,5 GB di prosesor |
  | VoxCPM2 | 6,1 GB | 10,9 GB saat dimuat, juga dengan kartu grafis |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (bahasa Ukraina) | 1,2 GB (1,9 GB di GTX 1650) | 2,1 GB |
  | Whisper (Sunting, pemeriksaan suara) | 2,4 GB | 2,2 GB; 5,1 GB di prosesor |
  | Terjemahan (Sunting) | 5,6 GB; 1,8 GB dengan model yang lebih kecil | 5,2 GB; 2,0 GB di prosesor |
  | Penghapusan musik | 2,0 GB | 1,6 GB; 2,5 GB di prosesor |
  | Pelatihan suara | 5,8 GB (batch lebih kecil jika memori kartu lebih sedikit) | 2,6 GB |
  | Pencocokan suara (RVC) | 1,9 GB | 2,1 GB |
  | Suara tokoh (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Jadi, laptop dengan kartu grafis 4 GB dan RAM 8 GB bisa berbicara dengan Chatterbox (dan HolosTTS untuk bahasa
  Ukraina); OmniVoice tidak muat di sana (Windows memberi satu program sekitar 3,1 GB dari kartu seperti itu).
- **Yang sudah dicoba:** Windows 11 dengan NVIDIA RTX 4070 (dipakai sehari-hari), Windows 11 dan Arch Linux dengan AMD
  RX 9070 XT, macOS di MacBook Pro dengan M5 Pro. Semua yang lain tetap dibuatkan build, tetapi kurang teruji: laporan
  sangat diterima.

## Persetujuan dan hukum: baca ini dulu

> **Klon hanya suara Anda sendiri, atau suara yang pemiliknya telah memberi Anda izin secara eksplisit.** Kloning
> suara dapat digunakan untuk menipu orang. Proyek ini ada agar Anda bisa memiliki salinan sintetis dari suara *Anda
> sendiri*. Proyek ini tidak boleh digunakan untuk meniru orang lain tanpa izin mereka.

- **Suara Anda sendiri, atau izin eksplisit.** Rekam hanya diri Anda sendiri, atau orang yang dengan jelas menyetujui
  (idealnya secara tertulis) untuk diklon dan cara Anda akan menggunakan hasilnya. Jangan pernah menggunakan rekaman
  yang diambil dari panggilan telepon, video, podcast, atau sumber lain berisi suara orang lain.
- **Dilarang menyamar, menipu, atau mengelabui.** Jangan gunakan ucapan yang dihasilkan untuk berpura-pura menjadi
  orang lain, menipu orang (penipuan lewat telepon, pesan suara palsu, dukungan palsu), melecehkan, mencemarkan nama
  baik, atau menyesatkan siapa pun, menembus identifikasi suara, atau membuat konten yang ilegal di tempat Anda atau
  pendengar tinggal. Jika Anda memublikasikan ucapan yang dihasilkan, nyatakan bahwa ucapan itu sintetis bila hukum
  atau kepatutan umum mengharapkannya.
- **Penggunaan nonkomersial, kecuali Anda memiliki lisensi.** Mimvox gratis untuk penggunaan pribadi dan nonkomersial.
  Untuk pekerjaan berbayar tersedia [lisensi komersial](https://hevlich.com/mimvox/commercial). Lisensi ini mencakup apa
  yang Anda buat dalam mode Komersial, yang tidak menyertakan model suara OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), karena data pelatihannya),
  suara yang dirancang dengannya, dan tekanan kata bahasa Ukraina yang tepat. Jadi, di sana Anda memerlukan model suara
  lain, misalnya ZONOS3-Mini (2,7 GB).
- **Patuhi hukum setempat.** Aturan tentang data biometrik, hak atas suara, deepfake, dan media sintetis berbeda di
  tiap negara dan negara bagian. Hanya Anda yang memutuskan cara menggunakan aplikasi ini, dan Anda bertanggung jawab
  untuk mematuhi aturan tersebut.
- **Bukan nasihat hukum.** Teks lengkapnya ada di [DISCLAIMER.md](../../DISCLAIMER.md). Lisensi pihak ketiga tercantum
  di [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Dengarkan

Contoh tanpa pelatihan: rekaman singkat seseorang, lalu teks yang tidak pernah ia ucapkan, dalam bahasa yang sama.
Dihasilkan oleh Mimvox di satu RTX 4070. Suara Anda sendiri akan lebih mirip lagi setelah pelatihan (RVC).

| | Klip | Teks |
| --- | --- | --- |
| Bahasa Inggris: Referensi | [reference.mp3](../../docs/samples/reference.mp3) | Lima kalimat pendek CMU ARCTIC yang digabung menjadi satu klip: sekitar 13 detik ucapan, sisanya jeda |
| Bahasa Inggris | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Bahasa Ukraina: Referensi | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Bahasa Ukraina | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Bahasa Jerman: Referensi | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Bahasa Jerman | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

Referensi bahasa Inggris berasal dari [CMU ARCTIC](http://festvox.org/cmu_arctic/), yang bahasa Ukraina dan Jerman
dari [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0); hanya kenyaringannya yang diubah.
Rekaman CMU ARCTIC adalah Copyright (c) 2003 Carnegie Mellon University; lisensinya ada di
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). Klip referensi telah dimodifikasi
(lima rekaman digabung dengan jeda pendek).

## Fitur

| Fitur | Deskripsi |
| --- | --- |
| **Suara dari rekaman yang sudah Anda miliki** | Seret audio atau video satu orang ke **Suara** > **Rekam** (memo suara, podcast, video): tanpa membaca dan tanpa preset. Aplikasi menanyakan suara siapa itu (suara baru, atau rekaman tambahan untuk suara yang dipilih), membersihkan dan menggabungkan berkasnya, dan suara itu langsung bisa berbicara; dengan rekaman tiga menit atau lebih, suara itu juga bisa dilatih. |
| **Preset rekaman terpandu** | Atau bacakan teks di layar: **Cepat** (sekitar 1 menit, langsung bisa dipakai tanpa pelatihan), **Standar** (sekitar 6-7 menit, melatih model timbre, pengaturan yang sudah divalidasi) atau **Pro** (sekitar 15-20 menit, kemiripan terbaik), dengan teks bacaan yang ditulis untuk masing-masing dari 70 bahasa yang dikuasai model ucapan. Satu bagian dalam satu waktu, teks besar, satu tombol untuk mulai dan berhenti, penyimpanan otomatis, dan lanjut otomatis ke bagian berikutnya. |
| **Teks Anda sendiri** | Ingin membaca yang lain? Tempelkan teks Anda dan aplikasi akan menganalisisnya: jumlah kata, perkiraan waktu baca, **cakupan fonem** (bunyi bahasa mana yang tercakup oleh teks Anda dan mana yang belum), dan kesimpulan (terlalu pendek, zero-shot, bisa dilatih, sangat baik). Lalu teks dibagi menjadi bagian-bagian sekitar 60-90 detik. |
| **Pemeriksaan kualitas rekaman** | Setiap rekaman langsung diperiksa: durasi, level puncak, clipping, kenyaringan, tingkat derau dasar, rasio sinyal terhadap derau, dan keheningan. Anda mendapat kesimpulan yang jelas (ok, peringatan, buruk) beserta saran seperti “Terlalu pelan: bicaralah lebih dekat ke mikrofon”, sehingga Anda merekam ulang sebelum pelatihan, bukan sesudahnya. |
| **Penghapusan derau latar** | Suara kipas, dengung, jalanan, atau orang yang berbicara di dekat Anda dihapus selagi Anda merekam (DPDFNet2, di prosesor, tanpa perlu kartu grafis). Setiap rekaman punya sakelar **Asli \| Tanpa derau**, sehingga Anda memilih mana yang melatih suara dan menjadi klip referensi. Komponen opsional **Penghapus derau lebih baik** (Inworld Voice Isolator) menghasilkan salinan yang lebih bersih. |
| **Pelatihan sekali klik** | Tekan **Mulai pelatihan** di **Suara** > **Latih**. Aplikasi menyiapkan dataset, mengekstrak fitur, melatih model timbre, membangun indeksnya, menampilkan progres dan perkiraan waktu, dan dapat dibatalkan. Jumlah epoch dipilih berdasarkan panjang rekaman Anda. |
| **Pembuatan streaming yang cepat** | Ketik teks dalam bahasa Inggris, Ukraina, atau bahasa lain yang didukung lalu tekan **Bicara**. Teks panjang dipecah menjadi segmen, dan setiap segmen diputar begitu siap, sementara sisanya masih dibuat. Model tetap dimuat selama Anda bekerja, sehingga frasa kedua jauh lebih cepat daripada yang pertama. |
| **Tanda ucapan** | Tulis `[laugh]`, `[sigh]`, `[oh]`, `[ah]`, atau `[hmm]` untuk sebuah suara, `[whisper]`, `[shout]`, `[sad]`, `[happy]`, atau `[angry]` untuk gaya sisa kalimat, dan `[slow]` atau `[fast]` untuk kecepatannya. Tombol **Tanda** di Bicara menyisipkannya, menyorotnya, dan memberi tahu mana yang dipakai model yang dipilih. Tanda yang sama berlaku di Buku, Sunting, API, dan MCP. |
| **Aplikasi dalam bahasa Anda** | Setiap layar, pesan mesin ucapan, dan catatan rilis tersedia dalam bahasa Inggris, Ukraina, Rusia, Jerman, Prancis, Spanyol, Italia, Jepang, Tionghoa Sederhana, Portugis Brasil, Korea, Hindi, Turki, Polandia, Indonesia, dan Ceko. Bendera di bilah atas mengganti bahasa; saat pertama kali dijalankan, aplikasi memilih bahasa sistem. |
| **Ringan saat menganggur, aman saat penuh** | Model dimuat saat dibutuhkan dan keluar dari memori setelah 10 menit tidak dipakai: Mimvox yang menganggur hanya memakai sekitar 0,3 GB RAM dan tidak memakai memori kartu grafis sama sekali. Setiap proses model dibatasi pada memori yang bebas, sehingga pembuatan yang tidak muat akan berhenti dengan pesan yang jelas; proses itu tidak bisa membuat komputer kehabisan memori. |
| **Buku audio** | Buka sebuah buku (EPUB, DOCX, ODT, FB2, PDF berisi teks, TXT dalam pengodean apa pun, Markdown, HTML, RTF, subtitle) dan mode **Buku** membacakannya dengan suara Anda, satu berkas per bab (WAV, MP3, ...; opsional satu M4B dengan penanda bab). Bab ditemukan dari struktur buku dan dapat dicentang, diganti namanya, dipecah, atau digabung. Kalimat utuh, jeda yang mengikuti tanda baca, setiap bab diseimbangkan ke kenyaringan yang sama. Jeda dan lanjutkan kapan saja, bahkan setelah aplikasi ditutup; progres menampilkan bab, sisa waktu, dan kecepatan. Berkas teks pendek langsung terbuka di Bicara. **Satu, dua, atau tiga suara:** model bahasa lokal (Gemma 4, opsional) menemukan siapa yang mengucapkan setiap baris, lalu narator, tokoh pria, dan tokoh wanita membaca dengan suara masing-masing, entah suara Anda atau suara yang dibuat untuk buku itu. |
| **Aksen bahasa Inggris penutur asli** | Suara yang direkam dalam bahasa Ukraina (atau bahasa lain) akan berbicara bahasa Inggris dengan aksen Anda. **Penutur asli (Amerika)**, pilihan bawaan saat klip referensi bukan bahasa Inggris, meminta seorang penutur asli AS dari korpus publik CMU ARCTIC mengucapkan teksnya, lalu memberinya timbre Anda: tanpa pelatihan sama sekali, dari klip referensi Anda (konversi suara zero-shot Chatterbox, dipasang oleh instalasi), atau, setelah suara dilatih, dengan model suara Anda sendiri pada tinggi nada Anda, yang lebih mirip dengan Anda. Tersedia juga di Terjemahkan & sulih suara dan Ucapkan ulang ke bahasa Inggris pada Sunting. |
| **Sulih suara video, musik tetap ada** | Seret sebuah video ke **Sunting** dan aplikasi akan menerjemahkan dan menyulihsuarakannya (atau mengucapkannya ulang, atau mengonversi suaranya) dengan suara Anda, lalu menulis salinan video dengan suara baru: musik dan efek suara asli dipisahkan dari suara lama dan dipertahankan di bawah suara Anda, dengan keseimbangan aslinya, dan gambarnya disalin tanpa encoding ulang. Atau simpan audionya saja. |
| **Riwayat dan ekspor** | Setiap hasil disimpan sebagai satu berkas dalam format pilihan Anda (WAV secara bawaan, atau MP3, FLAC, OGG, Opus, M4A, AIFF). Putar lagi, atau ekspor ke format lain. |
| **Beberapa suara** | Simpan lebih dari satu suara (misalnya “Studio” dan “Santai”), ganti nama atau hapus, dan lihat berapa banyak data yang dimiliki masing-masing. |
| **Impor model RVC** | Sudah punya model RVC atau Applio (`.pth`, opsional `.index`) dari suara Anda sendiri, atau dari seseorang yang telah setuju? **Impor model suara…** mengubahnya, bersama klip pendek yang bersih, menjadi suara terlatih, tanpa pelatihan. |
| **Dua penggeser** | **Ekspresivitas** dan **Kemiripan suara**. Nilai bawaan yang sudah divalidasi telah diatur; Anda tidak perlu mengubah apa pun lagi. |
| **API lokal dan MCP** | Aktifkan **Pengaturan** > **API** dan program lain dapat menggunakan Mimvox melalui HTTP: endpoint ucapan dan transkripsi yang kompatibel dengan OpenAI, setiap metode mesin, progres langsung, dan referensi interaktif di `/docs`. `mimvox-mcp` memungkinkan Claude dan asisten AI lain berbicara dengan suara Anda dan membacakan buku. `mimvox-server` menjalankan semuanya tanpa jendela. Lihat [API lokal dan MCP](#api-lokal-dan-mcp). |
| **Privat sejak dirancang** | Tanpa akun, tanpa cloud, tanpa telemetri. Instalasi mengunduh model satu kali; setelah itu aplikasi bekerja secara offline. Satu-satunya permintaan yang dikirimnya sendiri adalah pemeriksaan versi baru saat dijalankan (bisa dimatikan). Satu pengecualian: dengan lisensi komersial, aplikasi menghubungi server lisensi saat mode Komersial diaktifkan, saat lisensi dimuat atau dipindahkan, dan saat aplikasi dimulai dalam mode itu. Aplikasi mengirim file lisensi (dengan nama dan nomor lisensi Anda), ID komputer acak, versi aplikasi, dan apakah Anda ingin memindahkan lisensi. |
| **Ditandai sebagai buatan AI** | Setiap suara yang dihasilkan Mimvox membawa tanda di dalam suaranya, dan berkasnya membawa tag “AI-generated with Mimvox”, sehingga ucapan yang dibuat dengannya bisa dibedakan dari rekaman asli. **Pengaturan** > **Periksa file** mencarinya dalam file audio atau video. |
| **Tekanan kata bahasa Ukraina yang tepat** | Komponen opsional (1,9 GB) membaca bahasa Ukraina dari fonem dengan tekanan yang sudah ditandai: kamus dan tata bahasa kalimat menentukan setiap kata, dan itulah yang diucapkan (HolosTTS). Tanpa komponen ini, bahasa Ukraina diucapkan oleh OmniVoice seperti sebelumnya. |
| **Lebih banyak model kloning suara** | Lima komponen opsional menambahkan model lain yang bisa dipilih di Bicara dan Buku: VoxCPM2 (6,6 GB, 30 bahasa, paling mendekati suara Anda dalam bahasa lain), Chatterbox (4 GB, 23 bahasa, sangat mirip suara Anda dalam bahasa Inggris), ZONOS3-Mini (2,7 GB, 43 bahasa, bisa berbisik, berteriak, dan terdengar sedih, gembira, atau marah), dots.tts (5,9 GB, 53 bahasa), dan Qwen3-TTS (8,9 GB, 10 bahasa, juga membuat suara baru dari deskripsi). VoxCPM2 sekitar 7 kali lebih lambat daripada OmniVoice, Chatterbox dan Qwen3-TTS sekitar 3 kali, dan dots.tts sekitar 2 kali; ZONOS3-Mini lebih cepat daripada OmniVoice. |
| **Pembaruan dari dalam aplikasi** | Versi baru menampilkan banner: **Perbarui** mengunduhnya, memeriksa tanda tangannya, dan memasangnya saat Anda menutup aplikasi atau menekan **Mulai ulang sekarang** (Windows, macOS, AppImage; `.deb` mendapat tautan ke halaman unduhan). Nomor versi di header membuka jendela **Pembaruan**: setiap versi beserta catatannya, **Periksa pembaruan**, dan versi mana pun untuk dipasang, termasuk versi lama. |

---

## Cara kerja

```
 rekaman Anda ──► klip referensi (15-30 s) ────┐
                                               ▼
 teks yang diketik ──► OmniVoice (TTS zero-shot, 70 bahasa, berbicara seperti Anda dari klip referensi)
                                               │  ucapan 24 kHz
                                               ▼
                   model timbre RVC yang dilatih dari rekaman Anda (Applio)
                                               │  40 kHz, disampel ulang ke 44.1 kHz
                                               ▼
                                   ucapan dengan suara Anda
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) adalah model text-to-speech zero-shot. Dari klip
   referensi singkat suara Anda, model ini mengucapkan teks apa pun, dalam 70 bahasa, dengan suara yang mirip.
   Itu saja sudah merupakan preset *Cepat*: tanpa pelatihan sama sekali. Model ini menggantikan IndexTTS-2.5 (hanya
   bahasa Inggris dan empat bahasa lain): pada teks dan suara bahasa Inggris yang sama, hasilnya sama jelasnya, lebih
   mirip penuturnya, dan sekitar empat kali lebih cepat dengan memori kurang dari setengahnya.
2. **RVC** (Retrieval-based Voice Conversion, dilatih dengan [Applio](https://github.com/IAHispano/Applio)) kemudian
   dilatih pada rekaman Anda yang lebih panjang. RVC mengonversi ucapan zero-shot sehingga timbrenya lebih mirip dengan
   Anda. Diukur dengan skor kemiripan penutur (ECAPA), RVC menaikkan sebuah paragraf bahasa Inggris dari sekitar 0,81
   menjadi sekitar 0,94, sedangkan 0,93 adalah skor rekaman asli Anda sendiri bila dibandingkan satu sama lain. Untuk
   bahasa selain bahasa rekaman Anda, indeks RVC dipakai dengan porsi lebih rendah agar kata-katanya tetap jelas.
   Detail: [docs/performance.md](../../docs/performance.md).
3. **Mesin yang tetap berjalan.** Aplikasi memulai mesin Python satu kali (sebagai proses anak). Mesin memuat
   OmniVoice, dan worker RVC untuk suara yang sudah dilatih, saat pertama kali dibutuhkan dan menyimpannya di memori
   GPU selama Anda bekerja, sehingga bunyi pertama sebuah frasa muncul setelah sekitar 1-3 detik; setelah 10 menit
   tidak dipakai, keduanya keluar dari memori dan frasa berikutnya memuatnya lagi (sekitar 10 detik). Aplikasi dan
   mesin berkomunikasi dengan baris JSON melalui stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **Aplikasinya** ditulis dalam Rust di atas [Rune](https://github.com/anomalyco/rune), dengan perekaman mikrofon dan
   pemutaran melalui `cpal` dan `hound`. UI tidak pernah memblokir dan tidak pernah melakukan polling: pesan mesin dan
   audio datang sebagai event.

Selengkapnya: [docs/architecture.md](../../docs/architecture.md).

---

## Persyaratan

| | |
| --- | --- |
| **GPU** | **Disarankan GPU NVIDIA dengan VRAM 8 GB atau lebih** (Windows dan Linux). Aplikasi ini dikembangkan dan diukur di RTX 4070 dengan 12 GB. Kebutuhan tiap model ada di [Platform dan perangkat keras](#platform-dan-perangkat-keras). |
| **GPU AMD** | **Kurang teruji dibanding NVIDIA; baru di Windows.** Kartu Radeon yang didukung oleh build ROCm PyTorch (RX 6000 atau yang lebih baru), dengan VRAM 8 GB atau lebih. Instalasi mendeteksinya dan memasang build ROCm PyTorch; ROCm tidak perlu dipasang terpisah. Di Linux, pengguna Anda memerlukan akses ke `/dev/kfd` (grup `render` dan `video`); diuji di RX 9070 XT. Di Windows, selalu perbarui driver AMD. |
| **GPU Intel** | **Sudah diuji di Windows, belum di Linux.** Kartu Intel Arc (seri A atau B) atau prosesor Core Ultra dengan grafis Arc, di Windows atau Linux. Instalasi mendeteksinya dan memasang build XPU PyTorch. Selalu perbarui driver grafis Intel; di Linux, instalasi menyebutkan paket Level Zero yang perlu dipasang jika belum ada. RVC (pelatihan suara dan suara hasil pelatihan) juga berjalan di GPU, dan bagian mana pun yang tidak bisa memakai kartu Intel beralih ke prosesor dan aplikasi memberi tahu Anda. |
| **macOS** | Apple Silicon melalui MPS, divalidasi di MacBook Pro dengan M5 Pro. Mac Intel tidak didukung. |
| **Hanya prosesor** | Bisa, tetapi lambat: satu kalimat pendek memakan waktu sekitar 1-4 menit. Sekitar 12 GB RAM untuk OmniVoice dan 16 GB untuk VoxCPM2 (sebagai panduan, lihat tabel); dengan 8 GB, Chatterbox bisa berbicara; ZONOS3-Mini paling cepat di sini, sekitar 0,6 detik kerja untuk satu detik ucapan di prosesor desktop (lihat [Platform dan perangkat keras](#platform-dan-perangkat-keras)). |
| **Ruang disk** | **13 sampai 70 GB** (dengan kartu AMD di Linux 22 sampai 88 GB), tergantung apa yang dipasang: sekitar 13 GB untuk mesin ucapan dan satu model suara, 70 GB dengan semuanya, ditambah ~0,1 GB per suara. Layar penyiapan menampilkan setiap bagian beserta ukurannya. Penyiapan menanyakan lokasi pemasangan (bawaan: folder data aplikasi lokal) dan membutuhkan ruang sebesar itu ditambah 4 GB kosong (`--force` melewati pemeriksaan); `setup --move-to <dir>` memindahkan instalasi yang ada. `runtime/index-tts` dari instalasi lama (IndexTTS, ~19 GB) tidak lagi dipakai: penyiapan menawarkan untuk menghapusnya (`--remove-indextts`). |
| **Mikrofon** | Mikrofon apa pun yang layak; headset atau mikrofon meja berjarak 15-20 cm dari mulut sudah cukup. Lihat [panduan merekam](../../docs/recording-guide.md). |
| **Jaringan** | Dibutuhkan satu kali, saat instalasi, untuk mengunduh toolchain, runtime, dan model (beberapa GB dari Hugging Face). |
| **Bahasa** | Ucapan dalam 70 bahasa (bahasa teks diatur di pengaturan). Anda bisa merekam dalam bahasa Inggris; untuk aksen paling alami dalam bahasa lain, klip referensi singkat dalam bahasa itu akan membantu. |

---

## Mulai cepat

1. Unduh penginstal untuk sistem Anda dari
   [rilis terbaru](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, atau `.deb` untuk Debian dan Ubuntu); Windows dan Linux untuk x64.
2. Jalankan Mimvox, pilih apa yang akan dipasang, lalu tekan **Mulai instalasi**. Aplikasi memasang mesin ucapan dan
   model dengan sendirinya, dengan daftar progres di jendelanya: sekitar 13 GB untuk ucapan dengan satu model kloning
   suara, sekitar 33 GB jika ditambah pelatihan suara, terjemahan, aksen penutur asli, dan penghapusan musik. Komponen
   yang tidak dipasang bisa dipasang nanti dengan satu klik, di layar yang membutuhkannya.
3. Seret rekaman yang sudah Anda miliki ke **Suara** > **Rekam**, atau pilih preset (atau tempelkan teks Anda sendiri)
   dan bacakan. Mulailah mengetik; **Suara** > **Latih** memberi salinan suara yang lebih mirip.

[Panduan penggunaan](../../docs/usage.md#1-install-and-first-start) membahas detailnya (peringatan saat pertama kali
menjalankan penginstal yang tidak ditandatangani, lokasi instalasi, pembaruan).

### Dari kode sumber

Untuk mengerjakan Mimvox itu sendiri:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Skrip instalasi juga memasang toolchain yang digunakan untuk membangun aplikasi (Rust, kompiler C/C++), membuat dua
lingkungan Python (mesin ucapan, dan Applio), mengunduh model, dan menulis `runtime.toml`. Skrip ini dapat dijalankan
lagi kapan saja; langkah yang sudah selesai akan dilewati.

## Penggunaan

[Panduan penggunaan](../../docs/usage.md) membahas seluruh aplikasi langkah demi langkah: instalasi dan folder data,
merekam (preset, teks Anda sendiri, mikrofon, mengimpor berkas), suara dan klip referensi, pelatihan dengan jeda dan
lanjut, berbicara dalam bahasa lain, Sunting (menerjemahkan dan menyulihsuarakan video, mengonversi, mengucapkan
ulang), kiat untuk kualitas, dan pemecahan masalah.

## API lokal dan MCP

Program lain dan asisten AI juga dapat menggunakan Mimvox, di komputer ini atau di jaringan lokal Anda. Keduanya
nonaktif sampai Anda mengaktifkannya, dan semuanya tetap berjalan di komputer Anda.

- **API HTTP lokal:** endpoint ucapan dan transkripsi yang kompatibel dengan OpenAI (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), setiap metode mesin melalui `POST /rpc` (suara, ucapan, buku audio, Sunting,
  pelatihan), progres langsung melalui `GET /events` (Server-Sent Events), serta unggah dan unduh berkas melalui
  `/files`.
- **Server MCP:** `mimvox-mcp` memungkinkan Claude Desktop, Claude Code, dan klien Model Context Protocol lainnya
  menampilkan daftar suara Anda, mengucapkan teks dan mendapatkan audionya kembali, membacakan dokumen sebagai buku
  audio, menjeda dan melanjutkannya, memantau pekerjaan yang panjang, memindahkan berkas ke dan dari API, serta
  memanggil metode mesin apa pun.

**Mengaktifkannya.** Tekan tombol status di kanan atas (*Siap*) untuk membuka **Pengaturan**, buka bagian **API**, lalu
tekan **Aktifkan API**: aplikasi menyediakannya di `http://127.0.0.1:8765` selama aplikasi terbuka. Tanpa jendela,
jalankan `mimvox-server` sebagai gantinya (terpasang di samping aplikasi: `mimvox-server.exe` di folder instalasi pada
Windows, `/usr/bin/mimvox-server` dari `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` di macOS, atau
`./Mimvox.AppImage serve`). Hanya satu mesin yang berjalan per folder data, jadi tutup aplikasi terlebih dahulu.

**Docker.** `ghcr.io/tarpetos/mimvox` menjalankan API dan server MCP tanpa jendela; lihat [panduan
penggunaan](../../docs/usage.md#in-docker).

**Token dan jaringan.** Program di komputer ini tidak memerlukan token kecuali **Wajibkan token** aktif; halaman web di
browser tidak pernah bisa masuk tanpa token. **Jaringan lokal** membuat API dapat dijangkau dari komputer lain dan
selalu memerlukan token, yang dikirim sebagai `Authorization: Bearer <token>`. Pengaturan menampilkan dan menyalinnya;
`mimvox-server token show` mencetaknya.

**Dokumentasi.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) adalah referensi interaktif untuk setiap
endpoint dan metode mesin, tempat Anda bisa langsung mencobanya; `/openapi.json` berisi hal yang sama sebagai berkas
OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Halo! Ini suara saya sendiri."}' \
  -o hello.mp3
```

Library klien OpenAI bekerja dengan base URL `http://127.0.0.1:8765/v1` dan token sebagai kunci API (kunci apa pun
selama token tidak diwajibkan). `voice` adalah nama atau id suara; `response_format` dapat berupa `mp3`, `wav`, `flac`,
`opus`, `aac`, atau `pcm`.

**MCP.** Dengan API aktif, tambahkan `mimvox-mcp` ke asisten Anda. Claude Desktop (Settings, Developer, **Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

Di macOS perintahnya adalah `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, dari `.deb` `/usr/bin/mimvox-mcp`,
dan untuk AppImage, path AppImage itu sendiri dengan `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`.
Di komputer ini `mimvox-mcp` menemukan token dengan sendirinya; untuk komputer lain, berikan
`--url http://<address>:8765` dan token di `MIMVOX_API_TOKEN`. Lalu mintalah, misalnya, “Bacakan paragraf ini dengan
suara saya dan simpan sebagai MP3”.

[Panduan penggunaan](../../docs/usage.md#settings-the-local-api) berisi detailnya: setiap pengaturan, konfigurasi untuk
tiap sistem, server tanpa jendela, dan alat MCP. Aturan persetujuan dan lisensi yang sama berlaku untuk semua yang
dibuat melaluinya.

## Membangun

Penginstal untuk aplikasi desktop dibuat oleh skrip di `scripts/build/`, satu per sistem operasi (berkasnya bernama
`build-*.sh` dan `build-*.ps1`); hasilnya masuk ke `dist/`. Baca bagian kepala setiap skrip untuk opsinya.
Konfigurasi pengemasan ada di `crates/desktop/Packager.toml`, ikonnya ada di `tools/release/icons/`.

Model-modelnya berukuran besar dan memiliki lisensi masing-masing, sehingga diunduh oleh instalasi di komputer setiap
pengguna, bukan disertakan dalam paket; lihat [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Struktur proyek

```
crates/desktop/        aplikasi desktop Rust, binary mimvox (UI Rune, mikrofon dan pemutaran)
  src/audio/           perekaman dan pemutaran (cpal, hound)
  src/ui/              layar: orientasi awal, rekam, latih, suara, bicara (dengan mode Buku, book.rs), sulih suara
crates/engine-client/  klien proses mesin dan tipe protokol (dipakai bersama oleh aplikasi dan server)
crates/api/            API HTTP lokal di atas protokol mesin (disajikan aplikasi dari Pengaturan, atau mimvox-server)
crates/server/         mimvox-server: API HTTP tanpa jendela
crates/mcp/            mimvox-mcp: server MCP untuk asisten AI, klien dari API HTTP
engine/                mesin Python (mimvox_engine), berjalan di virtualenv mesin
  src/mimvox_engine/
    server.py          server JSON-lines
    tts.py, rvc.py     pipeline pembuatan dan klien RVC (rvc_worker.py berjalan di venv Applio)
    textimport.py      dokumen menjadi teks bersih dan bab (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  buku audio: pekerjaan buku yang bisa dilanjutkan; segmentasi, jeda, dan level untuk narasi
    backends/          model ucapan: worker OmniVoice, normalisasi teks (angka, singkatan)
    dataset/           pemeriksaan rekaman, analisis teks, pengelolaan dataset
    training/          driver pelatihan RVC
presets/<lang>/        teks bacaan terpandu (Cepat, Standar, Pro) per bahasa: en uk de fr es pl ro
tools/setup/           setup.py (dijalankan aplikasi saat pertama kali dimulai, dan oleh setup.sh / setup.cmd untuk pengembang)
tools/release/         ikon dan alat bantu rilis
scripts/build/         build penginstal per sistem operasi
docs/                  arsitektur, panduan merekam, performa, tangkapan layar
```

Tempat data Anda disimpan (suara, dataset, model terlatih, audio yang dihasilkan) dijelaskan di
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Tangkapan layar

<!-- Tangkapan layar dihasilkan dari aplikasi sungguhan oleh build UI; lihat docs/screenshots/. -->

| Suara > Rekam | Suara > Latih |
| --- | --- |
| ![Merekam satu bagian dari preset Standar](../../docs/screenshots/record.png) | ![Progres pelatihan](../../docs/screenshots/train.png) |

| Bicara | Suara |
| --- | --- |
| ![Mengetik teks dan memutarnya dengan suara Anda](../../docs/screenshots/speak.png) | ![Suara-suara Anda](../../docs/screenshots/voices.png) |

| Buku | Buku dengan tiga suara |
| --- | --- |
| ![Membacakan buku menjadi buku audio, bab demi bab](../../docs/screenshots/book.png) | ![Satu suara untuk narator, satu untuk tokoh pria, dan satu untuk tokoh wanita, dengan penutur yang ditemukan oleh model lokal](../../docs/screenshots/book-voices.png) |

| Sunting | Video subtitle |
| --- | --- |
| ![Video yang disulihsuarakan ke bahasa Inggris dengan suara Anda](../../docs/screenshots/redub.png) | ![Subtitle di atas foto-foto Anda, masing-masing mulai pada waktunya sendiri](../../docs/screenshots/redub-subtitles.png) |

| Desain | Hasil desain |
| --- | --- |
| ![Membuat suara baru dari gender, usia, tinggi nada, dan aksen](../../docs/screenshots/design.png) | ![Beberapa hasil suara baru, salah satunya disimpan sebagai suara](../../docs/screenshots/design-takes.png) |

| Ekspor sebagai video | Pengaturan |
| --- | --- |
| ![Ekspor sebagai: video dengan subtitle di atas foto](../../docs/screenshots/usage-export-video.png) | ![Pengaturan: komponen opsional mesin ucapan](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Pengaturan: API lokal untuk skrip dan asisten AI](../../docs/screenshots/usage-settings-api.png) | |

---

## Pemecahan masalah

| Masalah | Yang perlu dilakukan |
| --- | --- |
| **Unduhan model berhenti karena timeout atau galat koneksi Hugging Face.** Berkas model berukuran besar (beberapa GB). | Jalankan instalasi lagi: unduhan dilanjutkan dan berkas yang sudah selesai dilewati. Jika koneksi Anda ke huggingface.co lambat atau difilter, atur `HF_ENDPOINT` ke sebuah mirror, atau `HF_HUB_DOWNLOAD_TIMEOUT=120` untuk batas waktu yang lebih lama, lalu coba lagi. |
| **“Memori GPU yang bebas tidak cukup” atau “memori bebas (RAM) tidak cukup”.** Mimvox hanya memberi setiap model memori yang sedang bebas, dan menghentikan pekerjaan yang tidak muat alih-alih membiarkan komputer kehabisan memori. | Tutup program lain yang menggunakan kartu grafis atau banyak memori (game, video, browser dengan akselerasi perangkat keras, model lain) lalu coba lagi. Memori video 8 GB adalah batas minimum praktis; 12 GB sudah lega. Jangan melatih sambil membuat ucapan. |
| **“... tidak dapat berjalan sekarang: RAM bebas tidak cukup / kartu grafis tidak memiliki cukup memori bebas”.** Sebuah model tidak muat di memori yang bebas saat itu (karena program lain, atau model terlalu besar untuk komputer ini); model itu dikeluarkan dari memori dan tidak ada hal lain yang berhenti. Kalimat tersebut menyebutkan nama model dan berapa banyak memori yang bebas. | Tutup program yang menggunakan kartu grafis atau banyak memori lalu coba lagi, atau pilih model lain di menu Model (Chatterbox berjalan di kartu grafis 4 GB atau RAM 8 GB). |
| **Frasa pertama memakan waktu lama.** | Frasa pertama memuat model (RVC saja butuh sekitar 16 detik saat dingin, dibandingkan 1,7 detik saat sudah hangat). Frasa berikutnya jauh lebih cepat. Setelah 10 menit tidak dipakai, model keluar dari memori, sehingga frasa pertama setelah jeda memuatnya lagi (sekitar 10 detik). |
| **Rekaman saya “terlalu pelan”.** | Pindahkan mikrofon ke jarak 15-20 cm dari mulut, naikkan level input di pengaturan suara sistem Anda, lalu rekam lagi. Hindari mikrofon laptop yang jauh dari Anda. |
| **Rekaman saya “clipping” atau “terlalu keras”.** | Jauhkan mikrofon, turunkan level input, dan jangan berbicara langsung ke arahnya (posisikan sedikit ke samping untuk menghindari letupan plosif). Rekam ulang bagian itu. |
| **Suara terdengar beraksen asing dalam bahasa lain.** | OmniVoice membawa aksen klip referensi ke bahasa tujuan: referensi bahasa Inggris membuat bahasa Ukraina sedikit bernuansa Inggris. Letakkan klip 7-12 detik berisi Anda berbicara dalam bahasa itu sebagai `reference_<lang>.wav` (misalnya `reference_uk.wav`) di folder suara tersebut; klip itu dipakai untuk bahasa tersebut. Untuk bahasa Inggris juga ada **Aksen: Penutur asli (Amerika)** (tanpa perlu pelatihan; lihat panduan penggunaan). |
| **“Penutur asli (Amerika)” berwarna abu-abu untuk suara yang belum dilatih.** | Pengonversi suara zero-shot (Chatterbox) belum terpasang. Tutup aplikasi dan jalankan instalasi lagi (menambah sekitar 1,1 GB), atau latih suara tersebut. |
| **Suara terdengar seperti racauan atau seperti bahasa yang salah.** | Pastikan pengaturan bahasa cocok dengan teks. Dalam bahasa yang tidak Anda rekam, jaga *Kemiripan suara* tetap sedang: indeks RVC yang tinggi menarik bunyi ke arah bahasa rekaman Anda (mesin sudah membatasinya pada 0.3 untuk kasus ini). |
| **Beberapa potongan yang sangat kecil memberi peringatan bahwa pengekstrak nada (rmvpe) beralih ke CPU selama pelatihan.** | Tidak berbahaya. Beberapa potongan yang sangat pendek tidak dapat berjalan di GPU dan diproses di CPU sebagai gantinya. |
| **Ekspor MP3 terdengar salah atau gagal.** | RVC menghasilkan audio 40 kHz, yang tidak dapat disimpan oleh MP3. Aplikasi melakukan resampling ke 44,1 kHz terlebih dahulu; jika Anda mengekspor sendiri, lakukan hal yang sama. |
| **Hasilnya kurang mirip dengan suara saya.** | Gunakan preset **Standar** atau **Pro** (preset Cepat hanya zero-shot), gunakan ruangan dan mikrofon yang sama untuk semua bagian, dan naikkan *Kemiripan suara*. Lihat [panduan merekam](../../docs/recording-guide.md). |

Ada hal lain? Tanyakan di [Discussions](https://github.com/tarpetos/mimvox/discussions) atau di [Discord](https://discord.gg/Vkcd8dRpQe), atau [buka issue](https://github.com/tarpetos/mimvox/issues/new/choose) untuk bug.

---

## Dokumentasi

| Halaman | Isinya |
| --- | --- |
| [Panduan penggunaan](../../docs/usage.md) | Setiap layar langkah demi langkah, Pengaturan, API lokal dan MCP, pemecahan masalah |
| [Arsitektur](../../docs/architecture.md) | Aplikasi, mesin, dan worker RVC, tata letak data, ringkasan protokol |
| [Panduan merekam](../../docs/recording-guide.md) | Mikrofon, ruangan, jarak, level, preset, berapa banyak data yang Anda perlukan |
| [Performa](../../docs/performance.md) | Kecepatan terukur, waktu pelatihan, dan skor kemiripan |
| [Protokol mesin](../../docs/protocol/README.md) | Protokol aplikasi <-> mesin |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Persetujuan dan tanggung jawab |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | Lisensi untuk pekerjaan berbayar |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Lisensi perangkat lunak dan model yang digunakan |
| [CHANGELOG.md](../../CHANGELOG.md) | Apa saja yang berubah |

## Lisensi

Hak cipta 2026 [tarpetos](https://github.com/tarpetos). Semua hak dilindungi kecuali yang diberikan oleh lisensi.

Kode sumber tersedia di bawah [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): Anda boleh menggunakan,
mengubah, dan membagikannya untuk tujuan **nonkomersial** apa pun (penggunaan pribadi, belajar, riset, proyek hobi, dan
penggunaan oleh lembaga amal, sekolah, dan institusi publik). **Pekerjaan berbayar dengan aplikasi ini memerlukan
[lisensi komersial](../../COMMERCIAL-LICENSE.md)**: $29 + PPN sekali bayar, tanpa masa berlaku, [dijual di
sini](https://hevlich.com/mimvox/commercial). Lisensi ini tidak mencakup penggunaan komersial kode sumber; untuk itu,
tanyakan kepada penulis. Kontribusi diterima berdasarkan ketentuan di [CONTRIBUTING.md](../../CONTRIBUTING.md).

Komponen pihak ketiga dan model yang diunduh oleh instalasi tetap memakai lisensinya masing-masing: lihat
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Penggunaan yang bertanggung jawab: [DISCLAIMER.md](../../DISCLAIMER.md).
Pertanyaan dan laporan bug: buka issue di halaman GitHub proyek.
