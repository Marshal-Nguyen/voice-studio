<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <strong>🇹🇷 Türkçe</strong> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-tr.svg?label=s%C3%BCr%C3%BCm" alt="Son sürüm"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="Son birleştirilen pull request'in CI durumu"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-tr.svg?label=indirme" alt="İndirmeler"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-tr.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-tr.svg" alt="web sitesi: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Discord'da sohbet edin"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-tr-tr.svg" alt="Windows için indir" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-tr-tr.svg" alt="macOS için indir" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-tr-tr.svg" alt="Linux için indir" height="48"></a>
  </p>
  <p><strong>Kendi sesinizi kendi bilgisayarınızda klonlayın, ardından 70 dilden birinde metin yazıp kendi sesinizle dinleyin.</strong></p>
</div>

Mimvox bir masaüstü uygulamasıdır. Elinizdeki kayıtları sürükleyip bırakırsınız ya da kısa, yönlendirmeli bir metni
mikrofona okursunuz; uygulama bundan bir ses modeli eğitebilir ve bundan sonra 70 dilden birinde herhangi bir metni
yazıp kendi sesinizle dinlersiniz. Her şey bilgisayarınızda çalışır: kayıtlarınız, ses modelleriniz ve üretilen konuşma
hiçbir yere yüklenmez.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: kurulum, kayıtlarınızdan ya da okumanızdan bir ses, eğitim, konuşma, bir sesli kitap ve kendi sesinizle dublaj" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="YouTube'da Mimvox eğitimi" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="YouTube'da Mimvox ticari lisans videosu" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">Bu videoda uygulamanın tamamını gezeceğiz: kurulum, ses kaydı, eğitim, konuşma, sesli kitaplar, seslendirme ve yeni ses tasarımı.</td>
    <td valign="top">Bu video Mimvox ile para kazanmak hakkında: birkaç fikir ve ticari lisansın size sağladıkları.</td>
  </tr>
</table>

## Mimvox'u destekleyin

Mimvox kişisel kullanım için ücretsizdir: reklam yok, hesap yok, telemetri yok. Onu tek başıma, tam zamanlı
geliştiriyorum ve altı aydır iş arıyorum. Mimvox işinize yarıyorsa, bir bağış onun üzerinde çalışmaya devam etmeme
yardım eder.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

İş tekliflerine de açığım: Rust, Python ve konuşma ML'i. Ekibiniz eleman arıyorsa bana [X](https://x.com/hevlichtaras)
üzerinden yazın.

## Platformlar ve donanım

Mimvox nerede çalışır ve hesaplamayı neyle yapar. Konuşma, eğitim ve Düzenleme, desteklenen bir GPU varsa GPU'da çalışır;
yoksa işlemcide çalışır; bu da işe yarar ama birkaç kat daha yavaştır (bir sesi eğitmek saatlerce sürer).

| Sistem | NVIDIA GPU | AMD GPU (RX 6000 ve sonrası) | Intel GPU (Arc, Core Ultra; Linux'ta test edilmedi) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Evet** (CUDA) | **Evet** (ROCm) | **Evet** (XPU) | Evet, yavaş |
| **Linux** x64 | **Evet** (CUDA) | **Evet** (ROCm) | **Evet** (XPU) | Evet, yavaş |

| Sistem | Apple Silicon (M1 ve sonrası) | Intel |
| --- | --- | --- |
| **macOS** | **Evet** (MPS) | Hayır |

Windows'ta AMD kartları ve Intel GPU'ları 0.11.0 ile yeni geldi. Intel grafikleri Windows'ta Arc 140V ile test edildi (konuşma ve ses eğitimi), Linux'ta henüz edilmedi: Linux'ta böyle bir GPU'nuz varsa, lütfen nasıl gittiğini [#233](https://github.com/tarpetos/mimvox/issues/233) sayfasında anlatın. Eski Intel grafikleri (Iris Xe, UHD) işlemciyi kullanır.

Intel Mac'ler desteklenmiyor: onlar için resmi PyTorch derlemeleri 2.2'de kaldı, konuşma motoru ise 2.11 veya daha
yenisini gerektiriyor. ARM64 Windows ve Linux (Snapdragon dizüstü bilgisayarlar, ARM kartlar) için derleme yapılmıyor:
bunların GPU'ları PyTorch tarafından desteklenmiyor, dolayısıyla her şey işlemcide çalışırdı ve henüz deneyen olmadı.

- **Yükleyiciler:** Windows `setup.exe`, Linux `.AppImage` ve `.deb` (hepsi x64) ve Apple Silicon için bir macOS `.dmg`;
  her [sürümde](https://github.com/tarpetos/mimvox/releases/latest) hepsi bulunur.
- **Video belleği:** 8 GB veya daha fazlası önerilir; 12 GB ile her model çalışır.
- **Her modelin ihtiyacı:** bir modelin çalışırken ulaştığı en yüksek kullanım; bir RTX 4070 (Linux) üzerinde 145
  kelimelik bir metin ya da 60 sn'lik bir kayıtla ölçüldü. Daha uzun girdiler biraz daha fazlasını ister ve Windows
  kartın bir kısmını masaüstü için ayırır. Bu rakamlar yalnızca yol göstericidir: Mimvox hiçbir şeyi bunlara göre
  denetlemez. Her model önce ekran kartını, sonra işlemciyi dener; o anda boş olan belleğe sığmayan model kaldırılır ve
  uygulama hangi modelin çalışamadığını ve neyin yetmediğini söyler. RAM'in ne zaman yetmediğine işletim sistemi karar
  verir (Linux: bellek baskısı; Windows: kullanımdaki belleğin dışarı atılması ve taahhüt sınırı), bu yüzden aynı durum
  her donanımda geçerlidir.

  | Model | Grafik belleği | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (anadil aksanıyla 5,7 GB) | 3,1 GB; işlemcide 6,4-7,5 GB |
  | VoxCPM2 | 6,1 GB | yüklenirken 10,9 GB, kart olsa da |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (Ukraynaca) | 1,2 GB (GTX 1650'de 1,9 GB) | 2,1 GB |
  | Whisper (Düzenleme, ses kontrolleri) | 2,4 GB | 2,2 GB; işlemcide 5,1 GB |
  | Çeviri (Düzenleme) | 5,6 GB; küçük modelle 1,8 GB | 5,2 GB; işlemcide 2,0 GB |
  | Müzik kaldırma | 2,0 GB | 1,6 GB; işlemcide 2,5 GB |
  | Ses eğitimi | 5,8 GB (kartın belleği daha azsa daha küçük batch'ler) | 2,6 GB |
  | Ses eşleştirme (RVC) | 1,9 GB | 2,1 GB |
  | Karakter sesleri (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Yani 4 GB'lık ekran kartı ve 8 GB RAM'i olan bir dizüstü bilgisayar Chatterbox ile (Ukraynaca için HolosTTS ile)
  konuşur; OmniVoice oraya sığmaz (Windows böyle bir kartta tek bir programa yaklaşık 3,1 GB verir).
- **Denenenler:** NVIDIA RTX 4070'li Windows 11 (her gün), AMD RX 9070 XT'li Windows 11 ve Arch Linux, M5 Pro'lu bir
  MacBook Pro'da macOS. Geri kalan her şey için de derleme yapılıyor ama daha az test edildi: geri bildirimlere açığız.

## Rıza ve yasal konular: önce bunu okuyun

> **Yalnızca kendi sesinizi ya da sahibinin size açıkça izin verdiği bir sesi klonlayın.** Ses klonlama insanları
> aldatmak için kullanılabilir. Bu proje, *kendi* sesinizin sentetik bir kopyasına sahip olabilmeniz için var. Asla başka
> birini izni olmadan taklit etmek için kullanılmamalıdır.

- **Kendi sesiniz ya da açık izin.** Yalnızca kendinizi ya da klonlanmayı ve sonucu nasıl kullanacağınızı açıkça
  (tercihen yazılı olarak) kabul etmiş birini kaydedin. Bir telefon görüşmesinden, videodan, podcast'ten ya da başka
  birinin sesini içeren herhangi bir kaynaktan alınmış bir kaydı asla kullanmayın.
- **Kimliğe bürünme, dolandırıcılık ya da aldatma yok.** Üretilen konuşmayı başka biri gibi davranmak, insanları
  kandırmak (telefon dolandırıcılığı, sahte sesli mesajlar, sahte tavsiyeler), birini taciz etmek, karalamak ya da
  yanıltmak, sesle kimlik doğrulamayı atlatmak veya sizin ya da dinleyenin yaşadığı yerde yasa dışı olan içerik üretmek
  için kullanmayın. Üretilen konuşmayı yayımlarsanız, yasanın ya da genel ahlakın beklediği yerlerde bunun sentetik
  olduğunu belirtin.
- **Lisansınız yoksa yalnızca ticari olmayan kullanım.** Mimvox kişisel, ticari olmayan kullanım için ücretsizdir.
  Ücretli işler için bir [ticari lisans](https://hevlich.com/mimvox/commercial) vardır. Bu lisans, Ticari modda
  yaptıklarınızı kapsar. Bu modda OmniVoice ses modeli (eğitim verileri nedeniyle [CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40)), onunla tasarlanan sesler ve
  tam doğru Ukraynaca kelime vurgusu yoktur. Bu yüzden orada başka bir ses modeline ihtiyacınız olur, örneğin
  ZONOS3-Mini (2,7 GB).
- **Yerel yasalarınıza uyun.** Biyometrik veriler, ses hakları, deepfake'ler ve sentetik medyayla ilgili kurallar
  ülkeden ülkeye ve eyaletten eyalete değişir. Uygulamayı nasıl kullanacağınıza yalnızca siz karar verirsiniz ve bu
  kurallara uymaktan siz sorumlusunuz.
- **Hukuki tavsiye değildir.** Tam metin [DISCLAIMER.md](../../DISCLAIMER.md) dosyasındadır. Üçüncü taraf lisansları
  [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) dosyasında listelenmiştir.

---

## Dinleyin

Eğitimsiz örnekler: bir kişinin kısa kaydı, ardından aynı dilde hiç söylemediği bir metin. Mimvox tarafından tek bir
RTX 4070 üzerinde üretildi. Eğitimden (RVC) sonra kendi sesiniz aslına daha da yaklaşır.

| | Klip | Metin |
| --- | --- | --- |
| İngilizce: Referans | [reference.mp3](../../docs/samples/reference.mp3) | Tek klipte birleştirilmiş beş kısa CMU ARCTIC cümlesi: yaklaşık 13 saniye konuşma, geri kalanı duraklama |
| İngilizce | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukraynaca: Referans | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukraynaca | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Almanca: Referans | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Almanca | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

İngilizce referans [CMU ARCTIC](http://festvox.org/cmu_arctic/), Ukraynaca ve Almanca referanslar
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0) kaynaklıdır; bunların yalnızca ses düzeyi
değiştirildi.
CMU ARCTIC kayıtları Copyright (c) 2003 Carnegie Mellon University; lisansları
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt) dosyasındadır. Referans klip
değiştirilmiştir (beş kayıt kısa duraklamalarla birleştirildi).

## Özellikler

| Özellik | Açıklama |
| --- | --- |
| **Elinizdeki kayıtlardan bir ses** | Tek bir kişinin ses ya da video kaydını **Ses** > **Kayıt** ekranına bırakın (sesli not, podcast, video): okuma da hazır ayar da gerekmez. Uygulama sesin kime ait olduğunu sorar (yeni bir ses mi, yoksa seçili sese ek kayıtlar mı), dosyaları temizleyip birleştirir ve ses hemen konuşmaya başlar; üç dakika ya da daha uzun kayıtla ses eğitilebilir de. |
| **Yönlendirmeli kayıt hazır ayarları** | Ya da ekrandaki metni okuyun: **Hızlı** (yaklaşık 1 dakika, eğitimsiz hemen kullanılabilir), **Standart** (yaklaşık 6-7 dakika, bir tını modeli eğitir, doğrulanmış yapılandırma) veya **Pro** (yaklaşık 15-20 dakika, en iyi benzerlik); okuma metinleri, konuşma modellerinin konuştuğu 70 dilin her biri için ayrı yazılmıştır. Her seferinde bir bölüm, büyük yazı, başlatıp durdurmak için tek tuş, otomatik kaydetme ve sonraki bölüme otomatik geçiş. |
| **Kendi metniniz** | Başka bir şey mi okumak istiyorsunuz? Metninizi yapıştırın, uygulama onu analiz eder: kelime sayısı, tahmini okuma süresi, **fonem kapsamı** (metninizin dildeki hangi sesleri kapsadığı ve hangilerinin eksik olduğu) ve bir değerlendirme (çok kısa, zero-shot, eğitilebilir, harika). Ardından metni yaklaşık 60-90 saniyelik bölümlere ayırır. |
| **Kayıt kalitesi kontrolleri** | Her çekim anında kontrol edilir: süre, tepe seviyesi, kırpılma (clipping), ses yüksekliği, gürültü tabanı, sinyal-gürültü oranı ve sessizlik. Sade bir değerlendirme (iyi, uyarı, kötü) ve "Çok sessiz: mikrofona daha yakın konuşun" gibi bir öneri alırsınız; böylece eğitimden sonra değil, önce yeniden kaydedersiniz. |
| **Arka plan gürültüsü giderme** | Fan, uğultu, sokak sesi ya da yakında konuşan insanların sesi siz kayıt yaparken giderilir (DPDFNet2, işlemcide, ekran kartı gerekmez). Her çekimde bir **Orijinal \| Gürültüsüz** anahtarı vardır; böylece sesi hangisinin eğiteceğini ve hangisinin referans klip olacağını siz seçersiniz. İsteğe bağlı **Daha iyi gürültü giderme** bileşeni (Inworld Voice Isolator) daha temiz kopyalar verir. |
| **Tek tıkla eğitim** | **Ses** > **Eğitim** ekranında **Eğitimi başlat** düğmesine basın. Uygulama veri kümesini hazırlar, öznitelikleri çıkarır, tını modelini eğitir, indeksini oluşturur, ilerlemeyi ve tahmini süreyi gösterir; eğitim iptal edilebilir. Epoch sayısı kaydınızın uzunluğuna göre seçilir. |
| **Hızlı, akışlı üretim** | İngilizce, Ukraynaca ya da desteklenen başka bir dilde metin yazın ve **Konuşma** düğmesine basın. Uzun metin parçalara bölünür ve her parça hazır olur olmaz çalınır, geri kalanı ise hâlâ üretilir. Siz çalışırken modeller yüklü kalır, bu yüzden ikinci cümle ilkinden çok daha hızlı gelir. |
| **Konuşma işaretleri** | Bir ses için `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ya da `[hmm]`, cümlenin geri kalanının tarzı için `[whisper]`, `[shout]`, `[sad]`, `[happy]` ya da `[angry]`, hızı için de `[slow]` ya da `[fast]` yazın. Konuşma'daki **İşaretler** düğmesi bunları ekler, vurgular ve seçili modelin hangilerini kullandığını söyler. Aynı işaretler Kitap, Düzenleme, API ve MCP'de de çalışır. |
| **Uygulama sizin dilinizde** | Her ekran, konuşma motorunun mesajları ve sürüm notları İngilizce, Ukraynaca, Rusça, Almanca, Fransızca, İspanyolca, İtalyanca, Japonca, Basitleştirilmiş Çince, Brezilya Portekizcesi, Korece, Hintçe, Türkçe, Lehçe, Endonezce ve Çekçe olarak sunulur. Üst çubuktaki bayrak dili değiştirir; ilk açılışta sistemin dili seçilir. |
| **Boştayken hafif, bellek dolduğunda güvenli** | Modeller gerektiğinde yüklenir ve 10 dakika boşta kaldıktan sonra bellekten çıkar: boşta bekleyen Mimvox yaklaşık 0,3 GB RAM kullanır, ekran kartında ise hiçbir şey tutmaz. Her model süreci boş olan bellekle sınırlandırılır; böylece sığmayan bir üretim sade bir mesajla durur, bilgisayarın belleğini tüketemez. |
| **Sesli kitaplar** | Bir kitap açın (EPUB, DOCX, ODT, FB2, metin içeren PDF, herhangi bir kodlamada TXT, Markdown, HTML, RTF, altyazılar); **Kitap** modu onu sizin sesinizle, her bölüm için bir dosya olarak okur (WAV, MP3, ...; isteğe bağlı olarak bölüm işaretli tek bir M4B). Bölümler kitabın yapısından bulunur; seçilebilir, yeniden adlandırılabilir, bölünebilir veya birleştirilebilir. Tam cümleler, noktalamaya uyan duraklamalar, her bölüm aynı ses yüksekliğine getirilir. İstediğiniz zaman duraklatıp devam edin, uygulamayı kapattıktan sonra bile; ilerleme göstergesi bölümü, kalan süreyi ve hızı gösterir. Kısa metin dosyaları doğrudan Konuş ekranında açılır. **Bir, iki ya da üç ses:** yerel bir dil modeli (Gemma 4, isteğe bağlı) her satırı kimin söylediğini bulur; anlatıcı, erkekler ve kadınlar kendi sesleriyle okur: sizin sesinizle ya da kitap için üretilmiş seslerle. |
| **Anadil İngilizce aksanı** | Ukraynaca (ya da başka bir dilde) kaydedilmiş bir ses, İngilizceyi sizin aksanınızla konuşurdu. Referans klip İngilizce olmadığında varsayılan olan **Anadil (Amerikan)**, metni herkese açık CMU ARCTIC derleminden anadili İngilizce olan ABD'li bir konuşmacıya söyletir, ardından ona sizin tınınızı verir: hiç eğitim olmadan referans klibinizden (Chatterbox zero-shot ses dönüştürme, kurulum tarafından yüklenir) ya da ses eğitildikten sonra kendi ses modelinizle ve kendi ses perdenizde; bu ikincisi size daha yakındır. Düzenleme'nin "Çevir ve seslendir" ve "İngilizce yeniden seslendir" seçeneklerinde de kullanılır. |
| **Videoyu yeniden seslendirme, müzik korunur** | **Düzenleme** ekranına bir video bırakın; uygulama onu çevirip sizin sesinizle seslendirir (ya da yeniden seslendirir veya sesi dönüştürür), ardından videonun yeni sesli bir kopyasını yazar: orijinal müzik ve ses efektleri eski sesten ayrılıp orijinal dengesiyle sizin sesinizin altında korunur; görüntü yeniden kodlanmadan kopyalanır. Ya da yalnızca sesi kaydedin. |
| **Geçmiş ve dışa aktarma** | Her sonuç, seçtiğiniz biçimde tek bir dosya olarak kaydedilir (varsayılan olarak WAV; ya da MP3, FLAC, OGG, Opus, M4A, AIFF). Yeniden çalın ya da başka bir biçime dışa aktarın. |
| **Birden çok ses** | Birden fazla ses tutun (örneğin "Stüdyo" ve "Günlük"), yeniden adlandırın ya da silin ve her birinin ne kadar verisi olduğunu görün. |
| **RVC modeli içe aktarma** | Kendi sesinizin ya da izin vermiş birinin sesinin RVC veya Applio modeli (`.pth`, isteğe bağlı `.index`) elinizde mi? **Ses modeli içe aktar…** onu ve kısa, temiz bir klibi eğitim yapmadan eğitilmiş bir sese dönüştürür. |
| **İki kaydırıcı** | **İfade gücü** ve **Ses eşleşmesi**. Doğrulanmış varsayılanlar zaten ayarlıdır; başka hiçbir şeye dokunmanız gerekmez. |
| **Yerel API ve MCP** | **Ayarlar** > **API** bölümünden açın; diğer programlar Mimvox'u HTTP üzerinden kullanır: OpenAI uyumlu konuşma ve yazıya dökme uç noktaları, her motor metodu, canlı ilerleme ve `/docs` adresinde etkileşimli bir başvuru belgesi. `mimvox-mcp`, Claude ve diğer yapay zekâ asistanlarının sizin sesinizle konuşmasını ve kitap okumasını sağlar. `mimvox-server` hepsini pencere olmadan çalıştırır. Bkz. [Yerel API ve MCP](#yerel-api-ve-mcp). |
| **Tasarımı gereği gizli** | Hesap yok, bulut yok, telemetri yok. Kurulum modelleri bir kez indirir; sonrasında uygulama çevrimdışı çalışır. Uygulamanın kendi yaptığı tek istek, açılışta yeni sürüm denetimidir (kapatılabilir). Tek istisna: ticari lisansla uygulama, Ticari mod açıldığında, bir lisans yüklendiğinde veya taşındığında ve bu modda başladığında lisans sunucusuna sorar. Lisans dosyasını (adınız ve lisans numaranızla), rastgele bir bilgisayar kimliğini, uygulamanın sürümünü ve lisansı taşımak isteyip istemediğinizi gönderir. |
| **Yapay zekâ üretimi olarak işaretli** | Mimvox'un ürettiği her ses, sesin içinde bir işaret, dosyaları da bir "AI-generated with Mimvox" etiketi taşır; böylece onunla yapılan konuşma gerçek bir kayıttan ayırt edilebilir. **Ayarlar** > **Dosya denetle**, bu işareti bir ses ya da video dosyasında arar. |
| **Kesin Ukraynaca vurgu** | İsteğe bağlı bir bileşen (1,9 GB), Ukraynacayı vurgusu işaretlenmiş fonemlerden okur: bir sözlük ve cümlenin dil bilgisi her kelimeye karar verir ve seslendirilen de odur (HolosTTS). Bu bileşen olmadan Ukraynaca eskisi gibi OmniVoice ile seslendirilir. |
| **Daha fazla ses klonlama modeli** | İsteğe bağlı beş bileşen, Konuş ve Kitap ekranlarında seçilebilecek başka modeller ekler: VoxCPM2 (6,6 GB, 30 dil, başka bir dilde sesinize en yakın kalan model), Chatterbox (4 GB, 23 dil, İngilizcede sesinize çok yakın), ZONOS3-Mini (2,7 GB, 43 dil, fısıldayabilir, bağırabilir ve üzgün, mutlu ya da kızgın konuşabilir), dots.tts (5,9 GB, 53 dil) ve Qwen3-TTS (8,9 GB, 10 dil, açıklamadan yeni sesler de oluşturur). VoxCPM2, OmniVoice'tan yaklaşık 7 kat, Chatterbox ve Qwen3-TTS yaklaşık 3 kat, dots.tts ise yaklaşık 2 kat daha yavaştır; ZONOS3-Mini, OmniVoice'tan daha hızlıdır. |
| **Uygulama içinden güncelleme** | Yeni bir sürüm çıktığında bir bildirim şeridi görünür: **Güncelle** sürümü indirir, imzasını doğrular ve uygulamayı kapattığınızda ya da **Şimdi yeniden başlat** düğmesine bastığınızda yükler (Windows, macOS, AppImage; `.deb` için indirme sayfasının bağlantısı verilir). Üst kısımdaki sürüm numarası **Güncellemeler** penceresini açar: notlarıyla birlikte her sürüm, **Güncellemeleri denetle** ve eskiler de dahil yüklenebilecek herhangi bir sürüm. |

---

## Nasıl çalışır

```
 kaydınız ──► referans klip (15-30 sn) ────────┐
                                               ▼
 yazılan metin ──► OmniVoice (zero-shot TTS, 70 dil, referans klipten sizin gibi konuşur)
                                               │  24 kHz konuşma
                                               ▼
                    kaydınız üzerinde eğitilmiş RVC tını modeli (Applio)
                                               │  40 kHz, 44,1 kHz'e yeniden örneklenir
                                               ▼
                                    sizin sesinizle konuşma
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)), zero-shot bir metinden konuşmaya (TTS) modelidir.
   Sizden alınmış kısa bir referans klipten yola çıkarak herhangi bir metni, 70 dilde, benzer bir sesle
   konuşur. Tek başına bu, *Hızlı* hazır ayardır: hiç eğitim yok. IndexTTS-2.5'in (yalnızca İngilizce ve dört dil daha)
   yerini aldı: aynı İngilizce metin ve seste onun kadar anlaşılırdı, konuşmacıya daha yakındı ve yarısından az bellekle
   yaklaşık dört kat daha hızlıydı.
2. **RVC** (Retrieval-based Voice Conversion, [Applio](https://github.com/IAHispano/Applio) ile eğitilir) ardından daha
   uzun kaydınız üzerinde eğitilir. Zero-shot konuşmayı, tınısı sizinkine daha yakın olacak şekilde dönüştürür. Bir
   konuşmacı benzerliği puanıyla (ECAPA) ölçüldüğünde RVC, İngilizce bir paragrafı yaklaşık 0,81'den yaklaşık 0,94'e
   çıkarır; kendi gerçek kayıtlarınızın birbirine karşı puanı ise 0,93'tür. Kayıt yaptığınız dil dışındaki dillerde,
   kelimeler anlaşılır kalsın diye RVC indeksi daha düşük bir oranda kullanılır. Ayrıntılar: [docs/performance.md](../../docs/performance.md).
3. **Sürekli çalışan bir motor.** Uygulama bir Python motorunu bir kez başlatır (bir alt süreç olarak). Motor,
   OmniVoice'u ve eğitilmiş bir ses için RVC işçi sürecini ilk gerektiklerinde yükler ve siz çalışırken GPU belleğinde
   tutar; böylece bir cümlenin ilk sesi yaklaşık 1-3 sn içinde gelir. 10 dakika boşta kaldıktan sonra bellekten çıkarlar
   ve sonraki cümle onları yeniden yükler (yaklaşık 10 sn). Uygulama ve motor stdin/stdout üzerinden JSON satırlarıyla
   haberleşir: [docs/protocol](../../docs/protocol/README.md).
4. **Uygulama** Rust ile [Rune](https://github.com/anomalyco/rune) üzerinde yazılmıştır; mikrofon kaydı ve çalma `cpal`
   ve `hound` ile yapılır. Arayüz hiçbir zaman donmaz ve hiçbir zaman yoklama yapmaz: motor mesajları ve ses, olay olarak gelir.

Daha fazlası: [docs/architecture.md](../../docs/architecture.md).

---

## Gereksinimler

| | |
| --- | --- |
| **GPU** | **8 GB veya daha fazla VRAM'li bir NVIDIA GPU önerilir** (Windows ve Linux). 12 GB'lık bir RTX 4070 üzerinde geliştirildi ve ölçüldü. Her modelin ihtiyacı [Platformlar ve donanım](#platformlar-ve-donanım) bölümündedir. |
| **AMD GPU** | **NVIDIA'dan daha az test edildi; Windows'ta yeni.** PyTorch'un ROCm derlemelerinin desteklediği bir Radeon kartı (RX 6000 veya daha yenisi), 8 GB veya daha fazla VRAM ile. Kurulum kartı bulur ve PyTorch'un ROCm derlemelerini yükler; ayrıca ROCm kurmaya gerek yoktur. Linux'ta kullanıcınızın `/dev/kfd` erişimi olmalıdır (`render` ve `video` grupları); bir RX 9070 XT üzerinde test edildi. Windows'ta AMD sürücüsünü güncel tutun. |
| **Intel GPU** | **Windows'ta test edildi, Linux'ta henüz edilmedi.** Windows veya Linux'ta bir Intel Arc kartı (A veya B serisi) ya da Arc grafikli bir Core Ultra işlemci. Kurulum GPU'yu bulur ve PyTorch'un XPU derlemelerini yükler. Intel grafik sürücüsünü güncel tutun; Linux'ta Level Zero paketi eksikse kurulum yüklenecek paketin adını söyler. RVC (ses eğitimi ve eğitilmiş sesler) de GPU'da çalışır; Intel kartını kullanamayan her bölüm işlemciye geçer ve uygulama bunu söyler. |
| **macOS** | MPS üzerinden Apple Silicon, M5 Pro'lu bir MacBook Pro üzerinde doğrulandı. Intel Mac'ler desteklenmiyor. |
| **Yalnızca işlemci** | Çalışır, ama yavaş: kısa bir cümle yaklaşık 1-4 dakika sürer. OmniVoice için yaklaşık 12 GB RAM, VoxCPM2 için 16 GB (yol gösterici; tabloya bakın); 8 GB ile Chatterbox konuşur; burada en hızlısı ZONOS3-Mini'dir: masaüstü işlemcide bir saniyelik konuşma yaklaşık 0,6 saniye sürer (bkz. [Platformlar ve donanım](#platformlar-ve-donanım)). |
| **Disk alanı** | Kurduklarınıza göre **13 ile 70 GB** arası (Linux'ta AMD kartla 22 ile 88 GB): konuşma motoru ve bir ses modeli için yaklaşık 13 GB, her şeyle 70 GB, ayrıca ses başına ~0,1 GB. Kurulum ekranı her parçayı boyutuyla gösterir. Kurulum nereye kurulacağını sorar (varsayılan: yerel uygulama verileri klasörü) ve bu kadar alanın yanında 4 GB boş alan ister (`--force` denetimi atlar); `setup --move-to <dir>` mevcut kurulumu taşır. Eski bir kurulumun `runtime/index-tts` klasörü (IndexTTS, ~19 GB) artık kullanılmaz: kurulum silmeyi önerir (`--remove-indextts`). |
| **Mikrofon** | Makul herhangi bir mikrofon; bir mikrofonlu kulaklık ya da ağzınızdan 15-20 cm uzaktaki bir masa mikrofonu iş görür. Bkz. [kayıt kılavuzu](../../docs/recording-guide.md). |
| **Ağ** | Yalnızca bir kez, kurulum sırasında araç zincirlerini, çalışma ortamını ve modelleri indirmek için gerekir (Hugging Face'ten birkaç GB). |
| **Dil** | 70 dilde konuşma (metnin dili bir ayardır). İngilizce kayıt yapabilirsiniz; başka bir dilde en doğal aksan için o dilde kısa bir referans klip yardımcı olur. |

---

## Hızlı başlangıç

1. Sisteminize uygun yükleyiciyi [en son sürümden](https://github.com/tarpetos/mimvox/releases/latest) indirin:
   Windows (`setup.exe`), macOS (`.dmg`, Apple Silicon), Linux (`.AppImage` ya da Debian ve Ubuntu için `.deb`);
   Windows ve Linux x64 üzerinde.
2. Mimvox'u başlatın, neyin yükleneceğini seçin ve **Kurulumu başlat** düğmesine basın. Uygulama konuşma motorunu ve
   modelleri kendisi yükler ve penceresinde bir ilerleme listesi gösterir: tek bir ses klonlama modeliyle konuşma için
   yaklaşık 13 GB; ses eğitimi, çeviri, anadil aksanı ve müzik kaldırma da dahil yaklaşık 33 GB. Atlanan bir bileşen
   daha sonra, ona ihtiyaç duyan ekranda tek tıkla yüklenir.
3. Elinizdeki kayıtları **Ses** > **Kayıt** ekranına bırakın ya da bir hazır ayar seçin (veya kendi metninizi
   yapıştırın) ve okuyun. Yazmaya başlayın; sesin aslına daha yakın bir kopyası için **Ses** > **Eğitim** ekranını açın.

[Kullanım kılavuzu](../../docs/usage.md#1-install-and-first-start) ayrıntıları anlatır (imzasız yükleyicilerin ilk
çalıştırmadaki uyarıları, kurulum konumu, güncellemeler).

### Kaynak koddan

Mimvox'un kendisi üzerinde çalışmak için:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Kurulum betiği, uygulamanın derlendiği araç zincirlerini de (Rust, bir C/C++ derleyicisi) yükler, iki Python ortamını
(konuşma motoru ve Applio) kurar, modelleri indirir ve `runtime.toml` dosyasını yazar. İstediğiniz zaman yeniden
çalıştırılabilir; zaten yapılmış olanı atlar.

## Kullanım

[Kullanım kılavuzu](../../docs/usage.md) tüm uygulamayı adım adım anlatır: kurulum ve veri klasörü, kayıt (hazır
ayarlar, kendi metniniz, mikrofon, dosya içe aktarma), sesler ve referans klipler, duraklatılıp devam ettirilebilen
eğitim, başka dillerde konuşma, Düzenleme (bir videoyu çevirip seslendirme, dönüştürme, yeniden seslendirme), kalite
ipuçları ve sorun giderme.

## Yerel API ve MCP

Diğer programlar ve yapay zekâ asistanları da Mimvox'u bu bilgisayarda ya da yerel ağınızda kullanabilir. İkisi de siz
açana kadar kapalıdır ve her şey yine bilgisayarınızda çalışır.

- **Yerel HTTP API:** OpenAI uyumlu konuşma ve yazıya dökme uç noktaları (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), `POST /rpc` üzerinden her motor metodu (sesler, konuşma, sesli kitaplar, Düzenleme,
  eğitim), `GET /events` üzerinden canlı ilerleme (Server-Sent Events) ve `/files` üzerinden dosya yükleme ve indirme.
- **MCP sunucusu:** `mimvox-mcp`; Claude Desktop, Claude Code ve diğer Model Context Protocol istemcilerinin
  seslerinizi listelemesini, metni seslendirip sesi geri almasını, bir belgeyi sesli kitap olarak okutmasını, bunu
  duraklatıp devam ettirmesini, uzun işleri takip etmesini, API'ye dosya gönderip almasını ve herhangi bir motor
  metodunu çağırmasını sağlar.

**Açın.** **Ayarlar**'ı açmak için sağ üstteki durum düğmesine (*Hazır*) basın, **API** bölümünü genişletin ve **API'yi
aç** düğmesine basın: uygulama açık olduğu sürece API'yi `http://127.0.0.1:8765` adresinde sunar. Pencere olmadan
bunun yerine `mimvox-server` çalıştırın (uygulamanın yanına yüklenir: Windows'ta kurulum klasöründe
`mimvox-server.exe`, `.deb` ile `/usr/bin/mimvox-server`, macOS'ta `Mimvox.app/Contents/MacOS/mimvox-server` ya da
`./Mimvox.AppImage serve`). Her veri klasörü için tek bir motor çalışır, bu yüzden önce uygulamayı kapatın.

**Docker.** `ghcr.io/tarpetos/mimvox`, API'yi ve MCP sunucusunu penceresiz çalıştırır; [kullanım
kılavuzuna](../../docs/usage.md#in-docker) bakın.

**Token ve ağ.** Bu bilgisayardaki programlar, **Token zorunlu** açık olmadıkça token gerektirmez; tarayıcıdaki web
sayfaları ise token olmadan asla erişemez. **Yerel ağ**, API'yi diğer bilgisayarlardan erişilebilir kılar ve her zaman
`Authorization: Bearer <token>` olarak gönderilen token'ı gerektirir. Ayarlar ekranı token'ı gösterir ve kopyalar;
`mimvox-server token show` onu yazdırır.

**Belgeler.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs), her uç noktanın ve motor metodunun
etkileşimli bir başvuru belgesidir ve onları orada deneyebilirsiniz; `/openapi.json` aynı içeriği bir OpenAPI 3.1
dosyası olarak verir.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Merhaba! Bu benim kendi sesim."}' \
  -o hello.mp3
```

OpenAI'ın istemci kütüphaneleri, temel URL olarak `http://127.0.0.1:8765/v1` ve API anahtarı olarak token ile çalışır
(token zorunlu değilken herhangi bir anahtar olur). `voice` bir sesin adı ya da id'sidir; `response_format` `mp3`,
`wav`, `flac`, `opus`, `aac` veya `pcm` olabilir.

**MCP.** API açıkken `mimvox-mcp`'yi asistanınıza ekleyin. Claude Desktop (Settings, Developer, **Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

macOS'ta komut `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, `.deb` ile `/usr/bin/mimvox-mcp`, AppImage ile
ise `"args": ["mcp"]` eklenmiş olarak AppImage'ın kendi yoludur. Claude Code: `claude mcp add mimvox -- <that path>`.
Bu bilgisayarda `mimvox-mcp` token'ı kendisi bulur; başka bir bilgisayar için `--url http://<address>:8765` verin ve
token'ı `MIMVOX_API_TOKEN` içinde iletin. Sonra örneğin şunu isteyin: "Bu paragrafı benim sesimle oku ve MP3 olarak kaydet".

Ayrıntılar [kullanım kılavuzunda](../../docs/usage.md#settings-the-local-api): her ayar, her sistem için
yapılandırmalar, penceresiz sunucu ve MCP araçları. Bunlar aracılığıyla üretilen her şey için aynı rıza ve lisans
kuralları geçerlidir.

## Derleme

Masaüstü uygulamasının yükleyicileri, `scripts/build/` içindeki betiklerle, her işletim sistemi için bir tane olmak üzere
üretilir (dosyaların adları `build-*.sh` ve `build-*.ps1`); çıktı `dist/` klasörüne gider. Seçenekler için her betiğin
başlığını okuyun. Paketleme yapılandırması `crates/desktop/Packager.toml`, simgeler ise `tools/release/icons/` içindedir.

Modeller büyüktür ve kendi lisanslarına sahiptir; bu yüzden uygulamayla birlikte paketlenmez, kurulum tarafından her
kullanıcının bilgisayarına indirilir; bkz. [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Proje yapısı

```
crates/desktop/        Rust masaüstü uygulaması, mimvox ikili dosyası (Rune arayüzü, mikrofon ve çalma)
  src/audio/           kayıt ve çalma (cpal, hound)
  src/ui/              ekranlar: karşılama, kayıt, eğitim, sesler, konuşma (Kitap moduyla, book.rs), dublaj
crates/engine-client/  motor süreci istemcisi ve protokol türleri (uygulama ve sunucu ortak kullanır)
crates/api/            motor protokolü üzerinde yerel HTTP API (uygulama Ayarlar'dan sunar ya da mimvox-server)
crates/server/         mimvox-server: penceresiz HTTP API
crates/mcp/            mimvox-mcp: yapay zekâ asistanları için bir MCP sunucusu, HTTP API'nin istemcisi
engine/                Python motoru (mimvox_engine), motorun virtualenv'inde çalışır
  src/mimvox_engine/
    server.py          JSON-lines sunucusu
    tts.py, rvc.py     üretim hattı ve RVC istemcisi (rvc_worker.py, Applio venv'inde çalışır)
    textimport.py      belgelerden temiz metin ve bölümler (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  sesli kitaplar: devam ettirilebilir kitap işi; anlatım için bölütleme, duraklamalar ve seviyeler
    backends/          konuşma modeli: OmniVoice işçisi, metin normalleştirme (sayılar, kısaltmalar)
    dataset/           kayıt kontrolleri, metin analizi, veri kümesi yönetimi
    training/          RVC eğitim sürücüsü
presets/<lang>/        dil başına yönlendirmeli okuma metinleri (Hızlı, Standart, Pro): en uk de fr es pl ro
tools/setup/           setup.py (ilk açılışta uygulama, geliştiriciler için setup.sh / setup.cmd çalıştırır)
tools/release/         simgeler ve sürüm yardımcıları
scripts/build/         işletim sistemine göre yükleyici derlemeleri
docs/                  mimari, kayıt kılavuzu, performans, ekran görüntüleri
```

Verilerinizin (sesler, veri kümeleri, eğitilmiş modeller, üretilen sesler) nerede tutulduğu
[docs/architecture.md](../../docs/architecture.md#data-layout) dosyasında anlatılmaktadır.

---

## Ekran görüntüleri

<!-- Ekran görüntüleri, arayüz derlemesi tarafından gerçek uygulamadan üretilir; bkz. docs/screenshots/. -->

| Ses > Kayıt | Ses > Eğitim |
| --- | --- |
| ![Standart hazır ayarın bir bölümünü kaydetme](../../docs/screenshots/record.png) | ![Eğitim ilerlemesi](../../docs/screenshots/train.png) |

| Konuş | Sesler |
| --- | --- |
| ![Metin yazıp sizin sesinizle dinleme](../../docs/screenshots/speak.png) | ![Sesleriniz](../../docs/screenshots/voices.png) |

| Kitap | Üç sesle kitap |
| --- | --- |
| ![Bir kitabı bölüm bölüm sesli kitaba dönüştürme](../../docs/screenshots/book.png) | ![Anlatıcı, erkekler ve kadınlar için birer ses; konuşanları yerel bir model buldu](../../docs/screenshots/book-voices.png) |

| Düzenleme | Altyazılı video |
| --- | --- |
| ![Sizin sesinizle İngilizceye seslendirilmiş bir video](../../docs/screenshots/redub.png) | ![Fotoğraflarınızın üzerinde, her biri kendi zamanında başlayan altyazılar](../../docs/screenshots/redub-subtitles.png) |

| Tasarım | Tasarım çekimleri |
| --- | --- |
| ![Cinsiyet, yaş, ses perdesi ve aksandan yeni bir ses oluşturma](../../docs/screenshots/design.png) | ![Yeni seslerin çekimleri; biri ses olarak saklanıyor](../../docs/screenshots/design-takes.png) |

| Video olarak dışa aktar | Ayarlar |
| --- | --- |
| ![Dışa aktar: fotoğrafların üzerinde altyazılı bir video](../../docs/screenshots/usage-export-video.png) | ![Ayarlar: konuşma motorunun isteğe bağlı bileşenleri](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Ayarlar: betikler ve yapay zekâ asistanları için yerel API](../../docs/screenshots/usage-settings-api.png) | |

---

## Sorun giderme

| Sorun | Ne yapmalı |
| --- | --- |
| **Bir model indirmesi zaman aşımı ya da Hugging Face bağlantı hatasıyla duruyor.** Model dosyaları büyüktür (birkaç GB). | Kurulumu yeniden çalıştırın: indirmeler kaldığı yerden devam eder, tamamlanmış dosyalar atlanır. huggingface.co bağlantınız yavaşsa ya da filtreleniyorsa `HF_ENDPOINT` değişkenini bir yansı sunucuya ayarlayın veya daha uzun bir zaman aşımı için `HF_HUB_DOWNLOAD_TIMEOUT=120` ayarlayıp yeniden deneyin. |
| **"Yeterli boş GPU belleği yok" ya da "yeterli boş bellek (RAM) yok".** Mimvox her modele yalnızca boş olan belleği verir ve bilgisayarın belleğinin tükenmesine izin vermek yerine sığmayan işi durdurur. | Ekran kartını ya da çok bellek kullanan diğer programları kapatın (oyunlar, video, donanım hızlandırmalı tarayıcılar, diğer modeller) ve yeniden deneyin. 8 GB video belleği pratikteki alt sınırdır; 12 GB rahattır. Üretim yaparken eğitim yapmayın. |
| **"... şu anda çalışamıyor: yeterli boş RAM yok / ekran kartında yeterli boş bellek yok".** Bir model o anda boş olan belleğe sığmadı (diğer programlar yüzünden ya da model bu bilgisayar için fazla büyük); kaldırıldı ve başka hiçbir şey durmadı. Mesaj, modelin adını ve ne kadar boş bellek olduğunu söyler. | Ekran kartını ya da çok bellek kullanan programları kapatıp yeniden deneyin veya Model menüsünden başka bir model seçin (Chatterbox 4 GB'lık bir kartta ya da 8 GB RAM ile çalışır). |
| **İlk cümle uzun sürüyor.** | İlk cümle modelleri yükler (yalnızca RVC bile soğuk başlangıçta yaklaşık 16 sn sürer, hazır yüklüyken 1,7 sn). Sonraki cümleler çok daha hızlıdır. 10 dakika kullanılmadığında modeller bellekten çıkar, bu yüzden aradan sonraki ilk cümle onları yeniden yükler (yaklaşık 10 sn). |
| **Kaydım "çok sessiz".** | Mikrofonu ağzınızdan 15-20 cm uzağa getirin, sisteminizin ses ayarlarında giriş seviyesini yükseltin ve yeniden kaydedin. Sizden uzakta duran dizüstü bilgisayar mikrofonlarından kaçının. |
| **Kaydım "kırpılıyor" ya da "çok yüksek".** | Mikrofonu uzaklaştırın, giriş seviyesini düşürün ve doğrudan mikrofonun içine konuşmayın (patlamalı sesleri önlemek için onu hafifçe yana alın). O bölümü yeniden kaydedin. |
| **Ses başka bir dilde yabancı aksanla konuşuyor.** | OmniVoice, referans klibin aksanını hedef dile taşır: İngilizce bir referans, Ukraynacaya hafif bir İngilizce tını katar. O dili konuştuğunuz 7-12 sn'lik bir klibi `reference_<lang>.wav` adıyla (örneğin `reference_uk.wav`) sesin klasörüne koyun; o dil için bu klip kullanılır. İngilizce için ayrıca **Aksan: Anadil (Amerikan)** seçeneği vardır (eğitim gerekmez; kullanım kılavuzuna bakın). |
| **Eğitilmemiş bir ses için "Anadil (Amerikan)" gri görünüyor.** | Zero-shot ses dönüştürücü (Chatterbox) yüklü değil. Uygulamayı kapatıp kurulumu yeniden çalıştırın (yaklaşık 1,1 GB ekler) ya da sesi eğitin. |
| **Ses anlamsız konuşuyor ya da yanlış dilde konuşuyor gibi.** | Dil ayarının metinle eşleştiğini kontrol edin. Kayıt yapmadığınız bir dilde *Ses eşleşmesi* ayarını orta düzeyde tutun: yüksek bir RVC indeksi sesleri kaydettiğiniz dile doğru çeker (motor bunu orada zaten 0.3 ile sınırlar). |
| **Eğitim sırasında bazı çok küçük dilimler, perde çıkarıcının (rmvpe) CPU'ya geçtiği uyarısını veriyor.** | Zararsızdır. Birkaç çok kısa dilim GPU'da çalışamaz ve bunun yerine CPU'da işlenir. |
| **MP3 dışa aktarımı yanlış çalıyor ya da başarısız oluyor.** | RVC 40 kHz ses üretir, MP3 ise bunu saklayamaz. Uygulama önce 44,1 kHz'e yeniden örnekler; kendiniz dışa aktarıyorsanız siz de aynısını yapın. |
| **Sonuç bana yeterince benzemiyor.** | **Standart** veya **Pro** hazır ayarını kullanın (Hızlı hazır ayar yalnızca zero-shot'tır), tüm bölümler için odayı ve mikrofonu aynı tutun ve *Ses eşleşmesi* ayarını yükseltin. Bkz. [kayıt kılavuzu](../../docs/recording-guide.md). |

Başka bir şey mi? [Discussions](https://github.com/tarpetos/mimvox/discussions) bölümünde veya [Discord](https://discord.gg/Vkcd8dRpQe)'da sorun ya da bir hata için [issue açın](https://github.com/tarpetos/mimvox/issues/new/choose).

---

## Belgeler

| Sayfa | İçeriği |
| --- | --- |
| [Kullanım kılavuzu](../../docs/usage.md) | Her ekran adım adım, Ayarlar, yerel API ve MCP, sorun giderme |
| [Mimari](../../docs/architecture.md) | Uygulama, motor ve RVC işçisi, veri düzeni, protokol özeti |
| [Kayıt kılavuzu](../../docs/recording-guide.md) | Mikrofon, oda, mesafe, seviyeler, hazır ayarlar, ne kadar veriye ihtiyacınız olduğu |
| [Performans](../../docs/performance.md) | Ölçülen hız, eğitim süresi ve benzerlik puanları |
| [Motor protokolü](../../docs/protocol/README.md) | Uygulama <-> motor protokolü |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Rıza ve sorumluluk |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | Ücretli işler için lisans |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Kullanılan yazılım ve modellerin lisansları |
| [CHANGELOG.md](../../CHANGELOG.md) | Neler değişti |

## Lisans

Copyright 2026 [tarpetos](https://github.com/tarpetos). Lisansın tanıdığı haklar dışında tüm hakları saklıdır.

Kaynak kod [PolyForm Noncommercial License 1.0.0](../../LICENSE.md) kapsamında sunulmaktadır: onu **ticari olmayan** her
amaçla kullanabilir, değiştirebilir ve paylaşabilirsiniz (kişisel kullanım, öğrenim, araştırma, hobi projeleri ve hayır
kurumları, okullar ve kamu kurumları tarafından kullanım). **Uygulamayla ücretli iş yapmak için [ticari
lisans](../../COMMERCIAL-LICENSE.md) gerekir**: bir kez 29 $ + KDV, süre sınırı yok, [buradan satın
alınır](https://hevlich.com/mimvox/commercial). Kaynak kodun ticari kullanımını kapsamaz; bunun için yazara sorun.
Katkılar [CONTRIBUTING.md](../../CONTRIBUTING.md) dosyasındaki koşullarla kabul edilir.

Üçüncü taraf bileşenler ve kurulumun indirdiği modeller kendi lisanslarını korur: bkz.
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Sorumlu kullanım: [DISCLAIMER.md](../../DISCLAIMER.md). Sorular
ve hata bildirimleri: projenin GitHub sayfasında bir issue açın.
