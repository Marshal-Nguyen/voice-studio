# Catatan perubahan

## Unreleased

* **Tidak ada lagi "RAM kosong tidak cukup" palsu di Linux:** model dihentikan saat dimuat ketika program lain menunggu
  memori, meski memori kosong masih banyak. Kini Mimvox menghentikan model hanya ketika Mimvox sendiri menunggu memori.
* **Qwen3-TTS, satu model suara lagi:** model ini mengkloning suara Anda dalam sepuluh bahasa (Jerman, Inggris, Spanyol,
  Prancis, Italia, Jepang, Korea, Portugis, Rusia, dan Mandarin), dan di Desain membuat suara baru dari kata-kata Anda
  sendiri. Jika dots.tts juga terpasang, suara-suara itu berbicara dalam semua 70 bahasa. Model ini berfungsi dalam
  mode komersial. Pasang di **Pengaturan** > **Modul**.
* **Gaya hanya menampilkan yang berfungsi:** Ekspresi dan Kualitas tidak lagi muncul untuk model suara yang tidak
  memakainya.
* **Desain membaca hingga 30 detik:** pada teks yang lebih panjang suaranya berubah dan model menambahkan bunyi sendiri.
  Kini Desain meminta teks yang lebih pendek; Bicara membaca teks panjang dengan suara yang Anda simpan.
* **Desain dengan dots.tts membaca hingga 12 detik:** pada teks yang lebih panjang dots.tts sering berhenti sebelum
  akhir. Jika bahasanya dibaca dots.tts, Desain kini meminta teks hingga 12 detik ucapan.
* **RX 6700, 6600, dan 6500 di Linux:** kartu-kartu ini kini menjalankan model di kartu grafis; build PyTorch untuk
  Linux hanya berisi kode untuk chip RX 6800 dan 6900, yang juga bisa dijalankan kartu RX 6000 lainnya. Belum diuji pada
  kartu seperti itu.

## 0.13.3

* **Tanda tekanan dalam teks Rusia sampai ke Chatterbox:** Chatterbox membaca semua huruf sebagai huruf kecil, dan tanda
  tekanan (+ sebelum vokal yang ditekan atau tanda akut) sampai kepadanya sebagai huruf kapital, sehingga hilang. Kini
  tanda itu sampai ke Chatterbox sebagai tanda akut setelah vokal.
* **Huruf di samping angka:** dalam bahasa Ukraina, Rusia, dan Belarus, huruf kapital yang ditulis menyatu dengan angka
  (kelas 5А, rumah 12А, Ту-154А) melebur dengan angka itu dan dibaca sebagai vokal bertekanan. Kini huruf itu dibaca
  terpisah: п'ять А.
* **Tanda tekanan berfungsi di lebih banyak tempat:** tekanan yang ditulis dengan huruf kapital (замОк) kini juga sampai
  ke HolosTTS dan Chatterbox, tanda dalam kata berhuruf kapital semua (ЗАМ+ОК) tidak lagi hilang, dan kata bertanda di
  samping angka mempertahankan tata bahasanya: 5 тр+авня.
* **Fonem OmniVoice dibaca dengan benar:** angka tekanan dalam [B EY1 S] tadinya dibaca sebagai kata.
* **Bahasa Turki dengan Chatterbox:** ı tidak lagi berubah menjadi i.
* **Buku berbahasa Persia dan bahasa-bahasa India:** karakter penyambung tak terlihat, yang merupakan bagian dari ejaan,
  tidak lagi dihapus saat impor.
* **Lebih sedikit label di mode komersial:** model atau modul yang hanya untuk penggunaan pribadi tampil abu-abu dan
  menjelaskan alasannya saat penunjuk diarahkan; label "Hanya untuk penggunaan pribadi" di sampingnya sudah hilang.
* **Memasang modul tidak lagi menghentikan aplikasi:** mesin suara tetap berjalan saat modul dipasang, jadi rekaman bisa
  dihapus dan suara bisa dibuat; mesin dimulai ulang setelah pemasangan dan pekerjaan yang sedang berjalan selesai.
* **Tidak ada tawaran pasang kedua:** setelah modul terpasang, layar tidak lagi menawarkan selama beberapa detik untuk
  memasangnya lagi.
* **Kemajuan unduhan yang benar:** unduhan model hanya menghitung berkasnya sendiri, jadi tulisan program lain ke drive
  tidak lagi menggelembungkannya, dan bilah tidak lagi berhenti di 97%.

## 0.13.2

* **Teks lisensi versi Mac App Store:** kini menyebut Vadym Hevlich, yang menerbitkan Mimvox di App Store, sebagai
  pihak yang memberikan lisensi di sana. Tidak ada hal lain yang berubah, dan tidak ada yang berubah di versi lain.

## 0.13.1

* **Desain suara dengan VoxCPM2 dalam lebih banyak bahasa:** jika dots.tts juga terpasang, suara yang Anda gambarkan
  kepada VoxCPM2 juga berbicara dalam bahasa seperti Ukraina, Ceko, dan Rumania, dengan pelafalan penutur asli. Ini juga
  berfungsi dalam mode komersial.
* **Daftar bahasa di Desain lebih informatif:** daftar itu menunjukkan seberapa jelas setiap bahasa diucapkan dan apakah
  perlu dots.tts. Jika Anda memilih bahasa yang memerlukannya atau model yang belum terpasang, Desain menawarkan untuk
  memasangnya.
* **dots.tts kini jauh lebih jarang membuat klip senyap:** sesekali ia menghasilkan beberapa detik keheningan, bukan kalimat.
* **Pemberitahuan API sesuai dengan mode:** saat API diaktifkan dalam mode komersial, tidak lagi tertulis bahwa
  penggunaan komersial tidak diizinkan.
* **Satu suara dalam satu file:** **Simpan ke file…** pada sebuah suara menyimpannya, beserta klip referensi dan model
  terlatihnya, sebagai satu file `.mimvoice`. Di komputer lain, buka dengan **Impor model suara…** > **Buka file
  suara…**.

## 0.13.0

* **Petunjuk tekanan untuk bahasa Rusia:** jika bahasa Rusia dipilih di **Gaya** > **Bahasa**, Bicara dan Buku
  menunjukkan cara menandai tekanan kata: + sebelum vokal yang ditekan, seperti м+ука.
* **Tanda milik Mimvox sendiri di dalam suara:** ucapan yang dihasilkan kini membawa perubahan kenyaringan yang sangat
  kecil sebagai pengganti watermark Perth dari Resemble AI, supaya Mimvox dapat mengenali ucapannya sendiri. Ucapan dari
  Chatterbox tetap membawa Perth juga.
* **Periksa file:** **Pengaturan** > **Periksa file** mencari tanda itu di dalam suara file audio atau video dan memberi
  tahu di mana tanda itu terdengar. Ini bekerja tanpa internet. File yang dibuat dengan versi 0.12.3 atau sebelumnya
  tidak punya tanda yang dapat dibaca.
* **Lisensi untuk penggunaan komersial:** sakelar baru **Pribadi** / **Komersial** di bagian atas jendela memungkinkan
  Anda menjual hasil buatan Anda, dengan lisensi yang dibeli sekali: [lisensi
  komersial](https://hevlich.com/mimvox/commercial). Mode Komersial meredupkan OmniVoice, suara yang dirancang
  dengannya, dan tekanan kata bahasa Ukraina yang tepat, serta menulis nomor lisensi Anda ke ucapan yang Anda buat di
  sana. Mode Pribadi tetap gratis. Mode Komersial memerlukan model suara yang boleh dipakai secara komersial, misalnya
  ZONOS3-Mini (2,7 GB): pasang salah satunya lebih dulu jika Anda hanya punya OmniVoice.
* **Lisensi komersial dengan `mimvox-server`:** `mimvox-server licence` memuat lisensi, memilih mode, dan menampilkan
  statusnya. Jika mode Komersial dipilih, server tidak akan berjalan tanpa lisensi yang sah.
* **Kartu kecil tentang lisensi:** tanpa lisensi, aplikasi menampilkannya di sudut paling banyak sekali sehari, 5 sampai
  10 menit setelah dijalankan dan tidak pernah saat sedang bekerja. **Jangan tampilkan lagi** menyembunyikannya untuk
  seterusnya.

### Perubahan besar

* **Versi lama:** jendela Pembaruan tidak lagi menawarkan versi sebelum versi ini. Versi-versi itu tidak mengenal mode
  Pribadi dan Komersial maupun lisensi. Semuanya tetap ada di [halaman rilis](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini berbicara dengan jelas di Mac:** di Apple Silicon ucapannya kebanyakan tidak bermakna dan butuh beberapa
  menit. Kini di sana model ini berjalan di prosesor, yang untuk model ini beberapa kali lebih cepat daripada GPU Mac.
* **Angka, tanggal, dan waktu diucapkan dengan benar:** di sebagian besar bahasa, angka sebelum kalimat baru terpotong
  menjadi dua ("2026. Lalu" terdengar seperti "dua ratus dua, 6"), begitu pula tanggal seperti `28. října` dan `28.
  Oktober`. Tanggal (`28.10.2026`), waktu (`17:45`), angka besar (`1.250.000`), dan rentang (`10–20`) kini dibaca
  seperti orang mengucapkannya, dalam 39 bahasa yang angkanya diubah Mimvox menjadi kata.
* **Satuan dan singkatan bahasa Ceko diucapkan lengkap:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.`, dan `ul.` dulu
  dieja atau terdengar seperti derau. Kini semuanya dibaca sebagai kata dalam bentuk yang benar, begitu pula `2 knihy`
  ("dvě knihy"), `do 5 km`, dan `Karel IV.`.
* **Aplikasi dalam bahasa Ceko:** setiap layar, pesan mesin suara, catatan rilis, dan README. Di sistem berbahasa Ceko,
  bahasa ini dipilih saat pertama kali dijalankan; bendera di bilah atas beralih ke bahasa ini.
* **Pelatihan suara memakai GPU Intel juga tanpa git:** penyiapan hanya bisa menyiapkannya untuk GPU Intel di komputer
  yang memiliki git; di komputer lain pelatihan berjalan di prosesor. Di komputer dengan GPU Intel, Mimvox yang sudah
  terpasang meminta penyiapan dijalankan lagi. Jika GPU tidak dapat menjalankan suatu langkah pelatihan, prosesor
  melanjutkannya. Pelatihan di GPU Intel kini juga lebih cepat dan memakai lebih sedikit memori.

## 0.12.2

* **Tidak ada lagi galat palsu saat modul dipasang:** setiap tab menyatakan mesin tidak berjalan dan meminta menekan
  **Coba lagi**, padahal tombol itu tidak ada di layar. Kini aplikasi menyatakan bahwa penyiapan sedang berjalan dan
  mesin akan mulai lagi dengan sendirinya.
* **ZONOS3-Mini mengucapkan kalimat pendek satu kali saja:** kalimat berisi 3 sampai 5 kata sering diucapkan dua kali
  atau diakhiri ocehan tidak jelas, terutama dengan aksen Amerika.
* **Tanda gaya ZONOS3-Mini berfungsi dalam bahasa Inggris:** pengonversi aksen menghapus `[whisper]`, `[shout]`,
  `[sad]`, `[happy]`, dan `[angry]`. ZONOS3-Mini hanya mengambil warna suara dari klip, jadi kini berbicara tanpa
  pengonversi itu, dan pilihan **Aksen** tidak ditampilkan untuknya.
* **Konversi suara berfungsi dengan suara yang belum dilatih:** file dikonversi dari sampel pendeknya, dengan
  pengonversi dari modul **Aksen asli**. Suara terlatih tetap memakai modelnya sendiri dan lebih mirip, jadi mode ini
  menyarankan pelatihan dan punya tombol untuk itu.
* **Pengaturan API sudah diterjemahkan sepenuhnya:** tombol di samping port (**Terapkan**) dan pesan tentang mengapa API
  tidak dapat dimulai tetap berbahasa Inggris dalam semua bahasa.
* **ZONOS3-Mini tidak melewatkan apa pun dan benar-benar berteriak:** dengan beberapa suara, kadang yang keluar hanya
  keheningan, bukan kalimatnya, dan baris berisi satu atau dua kata sering berakhir dengan ocehan tak jelas. Setiap
  tanda gaya kini punya bunyinya sendiri: `[whisper]` benar-benar berbisik, `[sad]` lebih rendah, lambat, dan pelan,
  `[happy]` dan `[angry]` tidak lagi berteriak, sedangkan `[shout]` berteriak.
* **Pesan tentang bagian yang belum terpasang kini memberi tahu apa yang harus dilakukan di aplikasi:** untuk
  terjemahan, penghapus musik, dan aksen asli, pesan itu menyebut penyiapan atau skripnya. Kini pesan itu mengarah ke
  **Pengaturan** > **Modul**.
* **Aksen asli memakan separuh ruang:** modul ini sekarang 1,1 GB, bukan 2 GB. Modul ini memakai pengonversi suara
  Chatterbox, bukan Seed-VC, dan berbagi berkasnya dengan modul **Chatterbox**. Setelah pembaruan, aplikasi meminta
  penyiapan dijalankan sekali; penyiapan lalu menghapus pengonversi lama.
* **ffmpeg terpasang dengan andal:** penyiapan di Windows dan Linux bisa gagal dengan "HTTP Error 404" saat build ffmpeg
  terbaru sedang diganti di servernya. Penyiapan kini memakai satu build tetap, ffmpeg 9.1, dan memeriksa berkasnya
  sebelum dipakai.

## 0.12.1

* **Pemasangan model tidak lagi tampak macet:** di 0.12.0 progres berhenti di 1,3 GB padahal unduhan masih berjalan.
  Kini penyiapan menanyakan ukuran sebenarnya ke server sebelum mengunduh, dan aplikasi menampilkan model mana yang
  dipasang. Setelah **Batal**, percobaan berikutnya hanya menghitung yang tersisa.
* **Ukuran modul yang sebenarnya:** ukuran di samping setiap modul kini adalah yang masih harus diunduh komputer Anda,
  ditanyakan ke server, atau ruang yang dibebaskan saat modul dihapus. Sebelumnya aplikasi menampilkan angka tetap.

## 0.12.0

* **Dua model kloning suara lagi:** ZONOS3-Mini (3,7 GB, 43 bahasa) lebih cepat daripada OmniVoice dan mengikuti `[whisper]`,
  `[shout]`, `[sad]`, `[happy]`, dan `[angry]`. dots.tts (6,6 GB, 52 bahasa) sekitar 2 kali lebih lambat. Keduanya
  berjalan di kartu grafis dan di prosesor. Pasang di **Pengaturan** > **Modul**.
* **Mimvox di Docker:** image `ghcr.io/tarpetos/mimvox` menjalankan API lokal dan server MCP tanpa jendela, di kartu
  NVIDIA atau prosesor, dengan model di dalam volume.
* **Menyiapkan server tanpa layar:** paket Linux kini dapat disiapkan dari terminal, seperti dijelaskan di [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); sebelumnya penyiapan berhenti
  karena tidak menemukan uv. Saat dijalankan tanpa layar, `mimvox` memberitahukannya alih-alih mogok, dan `mimvox
  --version` menampilkan versinya.
* **Pembaruan untuk .deb:** pemasangan `.deb` kini diperbarui seperti yang lain. **Perbarui** di aplikasi memasang versi
  baru tanpa kata sandi, dan `apt upgrade` juga membawanya. Untuk itu paket menambahkan sumber paketnya sendiri yang
  ditandatangani; versi Anda saat ini perlu satu pemasangan manual terakhir.
* **Tab langsung berganti:** perpindahan antara Suara, Bicara, Sunting, dan Desain tidak lagi memakai efek pudar, yang
  lambat dan tersendat di layar 4K.
* **Menghapus tanpa lompatan:** setelah Anda menghapus suara atau versi di Desain, sisa daftar bergeser ke tempatnya,
  dan suara berikutnya dalam daftar menjadi aktif. Tombol putar pada versi kini memiliki garis tepi.
* **MP3, MP4, dan format lain bisa dibuka di Mac:** Mimvox tidak menemukan ffmpeg di sana, bahkan milik Homebrew, dan
  menolak semua file selain WAV, FLAC, OGG, dan AIFF. Penyiapan kini memasang salinannya sendiri, dan aplikasi yang
  belum memilikinya meminta penyiapan dijalankan lagi. Saat file ditolak, pesannya menyebutkan format yang berfungsi di
  komputer Anda ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Terjemahan lebih baik di Sunting:** Terjemahkan & sulih suara kini memakai Hy-MT3 (Apache-2.0), bukan NLLB-200.
  Model ini hampir tidak pernah melewatkan kalimat dan lebih akurat di sebagian besar bahasa. Pembaruan berikutnya
  mengunduhnya (1,4 GB, ditambah 5,1 GB dengan terjemahan lebih baik) dan menghapus model lama. Bahasa Bosnia
  diterjemahkan sebagai bahasa Kroasia.
* **Tiga bahasa baru:** Mimvox berbicara dalam bahasa Gujarati, Odia, dan Makedonia, dengan OmniVoice atau dots.tts, dan
  punya teks bacaan untuk merekam suara dalam ketiga bahasa itu.
* **Semua bahasa tanpa OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini, dan dots.tts bersama-sama berbicara dalam semua
  70 bahasa. [Seberapa jelas tiap model dalam tiap bahasa](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Transkrip yang benar dalam 19 bahasa lagi:** Omnilingual ASR opsional (3,9 GB) menuliskan dengan benar bahasa
  Georgia, Burma, Khmer, Laos, Ibrani, Bengali, Malayalam, dan 12 bahasa lain yang sering salah di Whisper: kata-kata
  dalam sampel suara, yang menjadi dasar salinan suara, dan transkrip di **Sunting**. Aplikasi menawarkannya saat bahasa
  seperti itu dipilih, dan modul ini ada di **Pengaturan** > **Modul**.
* **API dan asisten AI bisa lebih banyak:** alat MCP menerima opsi bicara aplikasi (kualitas, ekspresi, kemiripan suara,
  aksen Amerika asli, tekanan kata bahasa Ukraina yang tepat) serta model dan penerjemah di `dub_video`, yang kini juga
  mengisi suara file audio. Alat baru memberi suara sampel per bahasa (`voice_sample`) dan menambah bab ke buku,
  membacanya ulang, atau mengubah pengaturannya (`manage_book`); `voice_recordings` menghapus derau dari rekaman. API
  yang kompatibel dengan OpenAI hanya menampilkan model yang terpasang, menerima opsi yang sama, dan menuliskan ucapan
  di `/v1/audio/transcriptions`.
* **Chatterbox menyelesaikan kalimatnya:** sebelumnya kalimat panjang dalam bahasa Mandarin, Jepang, dan Korea
  terpotong.
* **Aksen asli tidak lagi lebih keras dari rekaman Anda:** sebelumnya bisa 6 dB lebih keras, dan bunyi paling
  keras terpotong.
* **Penghapus musik lebih bersih:** Sunting dan referensi suara kini memisahkan suara dan musik dengan Mel-Band
  RoFormer, bukan Hybrid Demucs. Suara maupun latarnya jadi lebih bersih. Prosesnya lebih lambat: 10 menit audio butuh
  sekitar 20 detik di RTX 4070, dan lebih dari 20 menit tanpa kartu grafis. Pembaruan berikutnya mengunduhnya (0,9 GB)
  dan menghapus model lama.
* **Otomatis memilih model yang paling jelas:** di Bicara, Buku, dan Sunting, **Otomatis** memakai model terpasang yang
  menurut pengukuran kami berbicara bahasa itu paling jelas, bukan lagi yang pertama di daftar. Pilih model berdasarkan
  namanya untuk selalu memakai model itu.
* **Baris yang rata di Buku:** baris tentang membagi bab panjang dan baris tentang daftar tunggu kini berada tepat di
  tengah di antara garis pemisahnya.
* **Daftar buku lebih jelas:** buku yang berhenti sebelum ada yang dibacakan kini menampilkan “belum dibacakan”, bukan
  “0 dtk”, dan baris tidak lagi terputus di antara angka dan satuannya.
* **Kualitas dan kecepatan setiap model:** menu Model menunjukkan seberapa jelas tiap model berbicara bahasa yang
  dipilih (**Baik**, **Cukup**, atau **Lemah**) dan seberapa cepat modelnya, dan daftar bahasa di Bicara dan Sunting
  menunjukkan kejelasan tiap bahasa. Arahkan penunjuk ke tanda untuk melihat artinya. Semuanya berasal dari pengukuran
  kami.

## 0.11.1

* **Penyiapan di openSUSE dan sistem Linux lain yang menyimpan sertifikat di tempat yang berbeda dari Ubuntu:** AppImage
  mengunduh model; sebelumnya setiap unduhan gagal dengan `FileNotFoundError`.
* **API lokal dan MCP kembali setara dengan aplikasi:** kesalahan menyertakan `reason` (misalnya `loading` atau
  `path.denied`), deskripsi API di `/docs` mencakup kartu grafis AMD dan Intel, semua komponen, serta pengaturan yang
  dipakai untuk melanjutkan pembacaan buku, dan asisten AI mengetahui setiap metode mesin.

## 0.11.0

* **Penghapus derau yang lebih baik hanya berjalan di kartu grafis:** rekaman yang dibersihkan saat suara sedang
  dilatih, atau saat kartu tidak punya ruang, dikirim ke Inworld Voice Isolator di prosesor, yang berjalan lebih lama
  daripada waktu tunggu mesin (puluhan menit untuk satu menit ucapan dengan build AMD) lalu gagal. Kini salinan itu
  dibuat oleh penghapus derau bawaan dalam hitungan detik, dan komputer tanpa kartu grafis tidak lagi memasang modul
  ini.
* **GPU AMD di Windows:** kartu Radeon RX 6000 dan yang lebih baru menjalankan Mimvox di GPU pada Windows, dengan build
  ROCm PyTorch dari AMD. Instalasi yang disiapkan di prosesor pindah ke kartu pada pembaruan berikutnya.
* **GPU Intel, baru dan belum diuji di perangkat keras sungguhan:** kartu Intel Arc dan prosesor Core Ultra dengan
  grafis Arc menjalankan Mimvox di GPU pada Windows dan Linux. Jika Anda punya, ceritakan hasilnya di
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **Penyiapan menerima `--backend cuda|rocm|xpu|cpu`** untuk kartu yang tidak ditemukannya sendiri.
* **Modul yang berhenti di tengah jalan terpasang pada percobaan berikutnya:** saat menambahkan Pelatihan suara atau
  Aksen asli berhenti ketika filenya sedang dibongkar (Batal, aplikasi ditutup, aplikasi tertutup mendadak), setiap
  percobaan berikutnya gagal dalam satu detik dan aplikasi hanya menampilkan "terjadi kesalahan saat memasangnya". Kini
  penyiapan menyelesaikan modul di atas apa yang tertinggal.
* **Modul terpasang meski git lain berada lebih dulu di PATH:** di Windows, menambahkan Pelatihan suara atau Aksen asli
  langsung gagal saat git milik program lain (seperti milik devkitPro) berada sebelum Git for Windows di `PATH` dan
  tidak dapat memeriksa sertifikat GitHub. Kini, jika git tidak dapat mengambil kode sumber modul, penyiapan
  mengunduhnya sebagai arsip.
* **Setup menyimpan log:** semua yang dicetak setup saat memasang, memperbarui, atau memindahkan folder data kini
  ditulis ke `logs/setup.log` di folder data (di folder pengaturan Mimvox jika folder data tidak bisa dipakai), dan
  setup atau pemasangan modul yang gagal menampilkan tombol Buka log, sehingga penyebabnya bisa dibaca.
* **Pencopotan menghapus folder data bernama non-Inggris atau berjalur panjang:** di Windows, menghapus mesin suara
  beserta modelnya, atau semuanya, tidak menyentuh folder data jika jalurnya berisi huruf seperti Kiril
  (`D:\Мої голоси\дані`) atau lebih dari 260 karakter, sehingga puluhan gigabita tetap ada di disk.
* **Pembaruan di folder data dengan `:` pada jalurnya:** di Linux dan macOS aplikasi tidak bisa memperbarui instalasi
  yang folder datanya memiliki `:` pada jalurnya (misalnya `~/old:install`): penyiapan langsung berhenti dan aplikasi
  hanya menampilkan kegagalan umum. Kini aplikasi memperbarui instalasi seperti itu dengan cara yang sama seperti
  `setup.sh`.
* **Jalur diperiksa oleh sistem:** file, folder, atau nama file yang tidak dapat dipakai (folder di tempat yang
  membutuhkan file, nama yang akan diubah Windows, misalnya yang berakhir dengan titik, jalur yang terlalu panjang untuk
  Windows, folder yang tidak ada) kini ditolak dengan kalimat yang jelas, bukan dengan galat teknis, aplikasi yang
  tertutup mendadak, atau file yang tersimpan di folder lain.
* **`MIMVOX_FFMPEG` dan `MIMVOX_UV` ketat:** jika salah satunya diatur dan tidak menunjuk ffmpeg atau uv, Mimvox memberi
  tahu dan tidak berjalan, alih-alih diam-diam memakai salinan lain; pengaturan folder dan file `MIMVOX_*` lainnya
  diperiksa dengan cara yang sama.
* **Catatan lokasi pemasangan yang rusak membuka layar awal:** jika `location.toml`, yang mencatat tempat Mimvox
  dipasang, tidak dapat dibaca atau menunjuk folder yang tidak dapat dipakai, aplikasi membuka layar awal dengan
  peringatan untuk memilih lagi lokasi pemasangan, dan penyiapan berhenti, alih-alih keduanya memakai folder bawaan.
* **Jalur sampai ke program lain apa adanya:** ffmpeg, uv, mesin, dan pengelola berkas menerima jalur yang mereka baca
  sebagai berkas yang sama; entri `PATH` dan `PYTHONPATH` milik Anda tetap tidak berubah; memindahkan data, menghapus
  lingkungan, dan mencopot pemasangan berfungsi di folder yang lebih dalam dari 260 karakter. Folder yang namanya memuat
  `;` (Windows) atau `:` (Linux, macOS) ditolak dengan satu kalimat saat dipilih, karena program di dalamnya tidak akan
  ditemukan. Folder data yang dicapai lewat tautan (symlink) kini dapat dipindahkan seperti folder lain, dan pemindahan
  yang gagal membuat Mimvox tetap memakai folder lama.
* **Disk penuh, file yang sedang dipakai, atau folder data yang hilang dijelaskan dengan jelas:** saat disk penuh,
  program lain memegang sebuah file, sebuah folder hanya-baca, atau drive folder data hilang ketika Mimvox bekerja,
  Mimvox menyampaikannya dengan kalimat yang jelas alih-alih “Terjadi kesalahan”, dan hasil, ekspor, atau subtitel yang
  terpotong tidak tertinggal seolah sudah selesai. Ekspor sebagai WAV ke disk penuh mempertahankan file yang sudah ada,
  dan pengaturan yang tidak bisa disimpan (disk penuh, drive hanya-baca) diberitahukan lewat peringatan, sementara
  pengaturan lama tetap seperti semula.
* **Pemindahan data yang terhenti bisa dijalankan lagi:** pemindahan folder data yang berhenti, karena disk penuh atau
  karena dihentikan, selesai saat Anda menjalankannya lagi, tanpa ada file runtime yang tertinggal terpotong; menghapus
  sebuah bagian di drive hanya-baca berakhir dengan pesan, bukan kesalahan teknis.
* **Suara yang penghapusannya terhenti tetap ada di daftar:** saat program lain memegang file dari suara yang Anda
  hapus, suara itu tetap ada di daftar dan aplikasi menjelaskan sebabnya, sampai suara itu bisa dihapus.
* **File yang disebut mesin juga diperiksa:** hasil atau file lain dari jawaban mesin diperiksa oleh sistem sebelum
  aplikasi memakainya, dan file yang tidak bisa dipakai ditolak dengan sebuah kalimat.

## 0.10.5

* **uv 0.13.13:** penginstal serta `setup.sh` / `setup.cmd` kini membawa uv 0.13.13, bukan 0.12.18, versi terakhir dari
  seri lama yang masih memotong jalur berspasi di beberapa argumen.
* **Lokasi instalasi di Windows:** folder data yang jalurnya terlalu panjang untuk Windows (lebih dari 80 karakter,
  dengan jalur panjang dimatikan) kini langsung ditolak dengan kalimat yang jelas, alih-alih penyiapan gagal di tengah
  jalan; tanda kutip di sekitar lokasi yang ditempel dibuang, dan aplikasi juga menjalankan mesinnya dari folder yang
  jalurnya memuat `;`.
* **Buku panjang tidak lagi menghabiskan memori:** tanda air yang tak terdengar menahan sekitar 20 MB memori untuk
  setiap potongan ucapan yang ditandainya, sehingga buku panjang bisa memenuhi seluruh memori komputer dalam beberapa
  jam; di Windows desktop bisa berhenti merespons. Kini tanda air tetap di bawah 1 GB, sepanjang apa pun bukunya.
* **Pelindung memori di Windows hanya menghitung file paging yang benar-benar bisa diperbesar Windows:** pelindung itu
  mengira file paging yang dikelola Windows bisa mencapai tiga kali RAM, padahal Windows menghentikannya pada
  seperdelapan disknya, sehingga pelindung bisa membiarkan Mimvox memakai lebih banyak memori daripada yang dimiliki
  komputer.

## 0.10.4

* **Penyiapan kembali berjalan di Windows:** di 0.10.2 dan 0.10.3 aplikasi yang terpasang tidak bisa memasang mesin
  suara dan model suara di Windows ("invalid value ... for '--constraints'"). Aplikasi memberikan foldernya ke penyiapan
  dalam bentuk panjang Windows `\\?\D:\...`, yang diubah penyiapan menjadi alamat file yang salah. Linux dan macOS tidak
  terdampak.
* **Catatan daftar tunggu muncul sejak awal untuk buku yang panjang:** Buku hanya menampilkan catatan tentang pembacaan
  lebih cepat di cloud setelah waktu pembuatan diketahui, jadi di Mac, dan untuk model tanpa perkiraan kecepatan,
  catatan itu baru muncul setelah bab pertama. Selama kecepatan belum diketahui, catatan kini muncul bila buku tergolong
  panjang untuk kecepatan apa pun yang bisa dicapai komputer: lebih dari setengah jam audio di Mac atau prosesor, lebih
  dari lima jam di kartu grafis. Waktu pembuatan tetap baru muncul setelah diketahui.

## 0.10.3

* **Waktu untuk membuat buku kembali tepat:** 0.10.2 menyimpan satu kecepatan terukur untuk semua cara membaca, sehingga
  setelah buku berbahasa Ukraina dibacakan oleh HolosTTS, sekitar 50 kali lebih cepat dari waktu nyata, buku berbahasa
  Inggris yang dibacakan oleh OmniVoice menampilkan menit, bukan jam. Kini kecepatan terukur hanya berlaku untuk model,
  kualitas, suara, bahasa, dan jumlah suara yang sama; dengan pengaturan lain, Buku menampilkan perkiraan berdasarkan
  kartu grafis sampai satu bab dibacakan. Jika tidak ada bab yang dipilih, Buku tidak menampilkan waktu.
* **Mulai ulang setelah pembaruan:** baris AppImage di menu mengarah ke versi baru begitu versi itu terpasang, juga jika
  pembaruan dipasang saat aplikasi ditutup, dan aplikasi yang dimulai ulang menunggu aplikasi lama tertutup, alih-alih
  kadang tidak terbuka.

## 0.10.2

* **Instalasi berjalan di folder yang namanya berisi spasi:** pemasangan mesin ucapan dan model suara gagal dengan
  “File not found” jika Mimvox atau folder datanya berada di jalur yang berisi spasi, seperti `D:\Program Files`.
  Sudah diperbaiki di Windows, macOS, dan Linux.
* **Jalur lain dengan karakter yang tidak biasa:** foto dengan `%` di nama atau foldernya kini tampil dan bisa masuk
  ke video; **Tampilkan di folder** di Windows memilih file meski jalurnya berisi spasi atau koma; program uninstal
  menemukan folder data dengan huruf non-ASCII, seperti `D:\Тарас\mimvox`; suara karakter juga bisa dimulai dari
  folder seperti itu; baris AppImage di menu Linux menjalankan aplikasi meski nama folder home berisi `%`.
* **ffmpeg di Linux kini diambil dari GitHub:** jika ffmpeg belum terpasang, instalasi mengunduh build portabel. Situs
  asalnya sering tidak merespons tepat waktu, sehingga langkah itu gagal; kini instalasi memakai build yang sama
  seperti di Windows.
* **Lama sebuah pekerjaan, sebelum dimulai:** Buku menampilkan waktu untuk membuat bab yang dipilih, mula-mula
  berdasarkan kartu grafis atau prosesor, lalu setelah satu bab dibacakan, berdasarkan kecepatan nyata komputer ini.
  Bicara menampilkannya di samping jumlah kata jika ucapannya lebih dari satu menit, Latih memberi tahu berapa lama
  pelatihan berlangsung di komputer ini, dan Sunting menyebutkannya sebelum sulih suara berdasarkan hasil sebelumnya.
* **Daftar tunggu untuk lisensi sekali bayar yang direncanakan:** Buku (untuk pekerjaan lebih dari 30 menit), Latih,
  dan pemberitahuan “GPU tidak ditemukan” punya baris dengan **Gabung daftar tunggu**, yang membuka halaman web;
  aplikasinya sendiri tidak mengirim apa pun. **Jangan tampilkan lagi** menyembunyikan baris itu untuk seterusnya.
  Mimvox sendiri tetap gratis.
* **OmniVoice kini berbicara dalam enam bahasa lagi:** Ibrani, Melayu, Tagalog, Khmer, Laos, dan Burma, sehingga
  bahasa-bahasa ini bisa dipakai tanpa VoxCPM2 atau Chatterbox. Jika VoxCPM2 terpasang, Otomatis dan Desain tetap
  memilihnya untuk bahasa Ibrani, Khmer, Laos, dan Burma, karena dalam bahasa-bahasa itu ucapannya lebih jelas.
* **Catatan rilis juga ikut berganti bahasa:** jendela Pembaruan menampilkan catatan dalam bahasa saat aplikasi
  dibuka, sampai aplikasi dimulai ulang. Judul di pemutar, catatan rekaman, pesan instalasi dan pelatihan, serta galat
  port API kini juga langsung berganti.

## 0.10.1

* **Menghapus derau latar dari rekaman:** rekaman yang tersimpan punya sakelar **Asli | Tanpa derau** di samping
  **Putar rekaman**. **Tanpa derau** memakai salinan tanpa derau latar untuk pelatihan, klip referensi, dan Bicara;
  **Asli** mengembalikan rekaman tanpa perubahan. Derau dihapus selagi Anda merekam (DPDFNet2 dari Ceva, berbasis
  DeepFilterNet, model 10 MB yang berjalan di prosesor), sehingga salinannya sudah siap saat Anda berhenti, bahkan di
  komputer tanpa kartu grafis. Beralih saat rekaman diputar akan melanjutkan dari posisi yang sama, sehingga keduanya
  mudah dibandingkan. Komponen opsional **Penghapus derau lebih baik** di Pengaturan > Modul menghasilkan salinan yang
  lebih bersih (Inworld Voice Isolator), yang dibuat saat Anda pertama kali menekan **Tanpa derau**. Versi ini
  memerlukan pembaruan penyiapan.
  Di macOS 13 hanya **Penghapus derau lebih baik** yang berfungsi, karena DPDFNet2 memerlukan macOS 14.
* **Ucapan yang dihasilkan ditandai sebagai buatan AI:** setiap suara yang dibuat Bicara, Buku, Sunting, dan Desain
  (juga lewat API dan MCP) membawa watermark yang tak terdengar (Perth dari Resemble AI), dan file-nya membawa tag
  “AI-generated with Mimvox” yang tetap ada di hasil ekspor dan video.
* **Pelatihan tidak lagi dihentikan karena kurang memori padahal memori masih banyak:** di Linux, jeda singkat, misalnya
  saat pelatihan menyimpan progresnya, dihitung sebagai memori yang menipis meskipun sebagian besar RAM masih bebas.
  Kini Mimvox menghentikan model hanya jika komputer juga harus membaca kembali memori dari disk.
* **OmniVoice bisa memakai suara baru di kartu seperti GTX 1650:** pemeriksaan klip referensi baru gagal di sana, karena
  bobot setengah presisi Whisper memberi hasil yang tidak valid di kartu seperti itu. Kini Whisper dijalankan ulang
  dengan presisi penuh dan tetap begitu selama sisa sesi.
* **MCP mencantumkan model:** alat baru `list_models` memberikan setiap model kloning suara yang terpasang beserta
  bahasanya dan tanda ucapan yang dipakainya. Alat buku dan Ucapkan ulang menyebutkan bahwa tanda juga berlaku di sana,
  dan kini alat-alat itu menyebut Redub sebagai Sunting (Edit), seperti aplikasinya.
* **Mengganti bahasa aplikasi mengubah semua teks sekaligus:** kartu rekaman dimuat ulang dalam bahasa baru, baris galat
  lama hilang, dan langkah instalasi menampilkan namanya dalam bahasa baru.
* **Otomatis kembali ada di daftar model Bicara dalam bahasa Ukraina:** dengan HolosTTS terpasang, daftar menampilkan
  HolosTTS tetapi tidak menampilkan Otomatis.
* **Teks menjauh dari tepi:** bagian rekaman dengan judul dua baris punya ruang di atas dan di bawahnya, dan tombol
  ekspor di kartu Hasil pada Bicara tetap berada di dalam kartu dalam setiap bahasa.

## 0.10.0

* **Aplikasi dalam 15 bahasa:** tombol bendera di bilah atas memilih bahasanya: Inggris, Ukraina, Rusia, Jerman,
  Prancis, Spanyol, Italia, Jepang, Tionghoa Sederhana, Portugis Brasil, Korea, Hindi, Turki, Polandia, dan Indonesia.
  Saat pertama kali dijalankan, aplikasi memilih bahasa sistem. Setiap layar mengikutinya: instalasi, Suara, Bicara,
  Buku, Sunting, Desain, Pengaturan, pemutar, pembaruan, dialog file, pesan galat, dan pesan mesin ucapan itu sendiri
  (galat, langkah instalasi, catatan rekaman, tingkat bacaan, dan preset). Deskripsi Desain untuk VoxCPM2 tetap dalam
  bahasa Inggris, karena modelnya yang membaca deskripsi itu. Klien API dan MCP tetap mendapat bahasa Inggris kecuali
  mereka meminta bahasa lain dengan `engine.language`.
* **Catatan rilis dalam bahasa Anda:** jendela Pembaruan dan tawaran pembaruan menampilkan catatan setiap versi dalam
  bahasa aplikasi.
* **Baris menu dan permintaan mikrofon diterjemahkan:** baris aplikasi di menu Linux dan pertanyaan macOS untuk akses
  mikrofon mengikuti bahasa sistem dalam 15 bahasa yang sama.
* **README dalam 15 bahasa,** masing-masing dengan tombol unduhnya sendiri; bilah bahasa di bawah judul berpindah di
  antara semuanya.
* **Setiap teks muat di jendela terkecil:** dalam ke-15 bahasa pada 1040×620, judul mode di Sunting turun menjadi dua
  baris alih-alih menabrak kartu berikutnya, Buku menjaga tombol baca dan jeda tetap terlihat (bagian suara bisa
  digulir), menu bahasa bisa digulir alih-alih keluar dari jendela, menu ekspor menampilkan semua kontrol fotonya, dan
  teks yang dulu terpotong dengan “…” kini turun ke baris berikutnya. Sebuah tes memeriksa setiap layar dalam setiap
  bahasa pada ukuran itu.
* **Tanda ucapan untuk setiap model:** tulis `[laugh]`, `[sigh]`, `[oh]`, `[ah]`, atau `[hmm]` untuk sebuah suara,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]`, atau `[angry]` untuk membacakan sisa kalimat dengan gaya itu, dan `[slow]`
  atau `[fast]` untuk kecepatannya. Tombol **Tanda** di Bicara menyisipkannya dan memberi tahu kelompok mana yang tidak
  dipakai model yang dipilih dan model mana yang memakainya; tanda disorot di dalam teks, dan sebuah baris di bawahnya
  mencantumkan tanda yang dilewati model. Tanda yang sama berlaku di Buku, Sunting, API, dan MCP
  ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Panduan di Bicara:** **Cara kerja tanda** di daftar Tanda menjelaskan tanda ucapan, tekanan kata (`+` sebelum vokal
  yang bertekanan), dan fonem OmniVoice, masing-masing dengan contoh; panahnya kembali ke daftar. Jumlah kata dan durasi
  ucapan pindah ke baris di bawah kotak teks, dan **Buka file teks** menjadi ikon, sehingga baris di atas teks muat
  dalam setiap bahasa.
* **Bicara mengenali teks dalam bahasa lain:** jika teks tampaknya berbahasa lain daripada bahasa yang dipilih, sebuah
  baris di bawah **Bahasa** memberitahukannya, dan **Ganti** memilih bahasa teks tersebut.
* **Empat tab:** Suara (Rekam dan Latih di balik sakelar “1 Rekam | 2 Latih”, progres pelatihan tampil di tab), Bicara,
  Sunting (dulu Redub), Desain; lebar setiap tab mengikuti panjang namanya dalam setiap bahasa.
* **Video diputar di bilah pemutar:** gambarnya tampil sebagai gambar mini di samping judul di setiap layar. Satu klik
  menampilkannya dalam ukuran besar, dan di sana satu klik menjeda atau melanjutkannya; Esc, klik di sampingnya, atau
  tab lain mengembalikannya. Klik dua kali (atau tombol layar penuh) hanya menampilkan gambar di seluruh layar; Esc
  keluar darinya.
* **Volume di bilah pemutar:** sebuah penggeser dan tombol bisukan; levelnya disimpan untuk saat aplikasi dijalankan
  berikutnya.
* **Pesan tidak lagi menutupi tombol:** pesan kini muncul di bawah bilah atas; dulu pesan menutupi tombol Buat dan
  tombol lain di bagian bawah layar selama beberapa detik.
* **Sunting tanpa suara:** baris yang meminta Anda menambahkan suara kini turun ke baris berikutnya alih-alih masuk ke
  bawah tombol utama.
* **Mode Buku tetap cepat dengan buku yang panjang:** hanya bab di dekat bagian daftar yang terlihat yang dibuat, dan
  bab dari buku yang sudah dibacakan tidak lagi di-hash ulang setiap kali digambar ulang. Dengan buku 46 bab, menggambar
  ulang Bicara memakan waktu 0,85 ms, bukan 1,3 sampai 2,1 ms, dan penunjuk yang bergerak di atasnya 0,35 ms per
  bingkai, bukan 0,5. Build pengembangan mengompilasi dependensinya dengan optimasi, sehingga sekitar tiga kali lebih
  cepat.
* **Mac yang sibuk menjalankan model alih-alih menghentikannya:** saat banyak program terbuka, macOS memindahkan memori
  mereka yang menganggur ke swap selagi model dimuat, dan karena itu Mimvox menghentikan OmniVoice padahal 30% RAM masih
  tersedia, sehingga tidak ada yang bisa berbicara. Kini model dihentikan hanya saat Mac membaca kembali memori yang
  di-swap, yaitu saat Mac melambat. Di Mac 24 GB dengan Chrome, Telegram, dan Cursor terbuka, OmniVoice kembali
  berbicara; di samping program yang terus memakai 13 GB, model tetap dihentikan dalam satu detik.
