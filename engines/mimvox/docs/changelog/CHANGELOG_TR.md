# Değişiklik günlüğü

## Unreleased

* **Linux'ta artık yanlış "yeterli boş RAM yok" yok:** başka bir program bellek beklediğinde, bol boş bellek olsa bile
  bir model yüklenirken durduruluyordu. Mimvox artık bir modeli yalnızca Mimvox'un kendisi bellek beklediğinde durdurur.
* **Qwen3-TTS, bir ses modeli daha:** sesinizi on dilde (Almanca, İngilizce, İspanyolca, Fransızca, İtalyanca, Japonca,
  Korece, Portekizce, Rusça ve Çince) klonlar, Tasarım'da da kendi sözcüklerinizle anlattığınız yeni sesler oluşturur.
  dots.tts de kuruluysa bu sesler 70 dilin tamamını konuşur. Ticari modda çalışır. **Ayarlar** > **Modüller**
  bölümünden kurabilirsiniz.
* **Stil yalnızca işe yarayanları gösterir:** İfade gücü ve Kalite, onları kullanmayan bir ses modelinde artık görünmez.
* **Tasarım en fazla 30 saniye okur:** daha uzun bir metinde ses değişiyor ve modeller kendi seslerini ekliyordu.
  Tasarım artık daha kısa bir metin istiyor; uzun metinleri sakladığınız sesle Konuşma okur.
* **dots.tts ile Tasarım en fazla 12 saniye okur:** daha uzun bir metinde dots.tts sık sık sona varmadan duruyordu. Dili
  dots.tts okuduğunda Tasarım artık en fazla 12 saniyelik konuşma metni istiyor.
* **Linux'ta RX 6700, 6600 ve 6500:** bu kartlar artık modelleri ekran kartında çalıştırır; PyTorch'un Linux derlemesi
  yalnızca RX 6800 ve 6900 çipi için kod içerir ve diğer RX 6000 kartları da bunu çalıştırır. Henüz böyle bir kartta
  denenmedi.

## 0.13.3

* **Rusça metinde vurgu işaretleri Chatterbox'a ulaşıyor:** Chatterbox tüm harfleri küçük harf olarak okur; bir vurgu
  işareti (vurgulu ünlüden önce + ya da akut) ona büyük harf olarak ulaşıyor ve bu yüzden kayboluyordu. Artık
  Chatterbox'a ünlüden sonra bir akut olarak ulaşıyor.
* **Sayıya bitişik harf:** Ukraynaca, Rusça ve Belarusçada bir sayıya bitişik yazılan büyük harf (5А sınıfı, 12А
  numaralı ev, Ту-154А) sayıyla birleşiyor ve vurgulu ünlü olarak okunuyordu. Artık ayrı okunuyor: п'ять А.
* **Vurgu işaretleri daha çok yerde çalışıyor:** büyük harfle yazılan vurgu (замОк) artık HolosTTS ve Chatterbox'a da
  ulaşıyor, tamamı büyük harfli bir sözcükteki işaret (ЗАМ+ОК) artık kaybolmuyor ve bir sayının yanındaki işaretli
  sözcük dilbilgisini koruyor: 5 тр+авня.
* **OmniVoice'un fonemleri doğru okunuyor:** [B EY1 S] içindeki vurgu rakamları sözcük olarak okunuyordu.
* **Chatterbox ile Türkçe:** ı artık i'ye dönüşmüyor.
* **Farsça ve Hint dillerindeki kitaplar:** yazımın parçası olan görünmez birleştirme karakterleri içe aktarırken artık
  silinmiyor.
* **Ticari modda daha az etiket:** yalnızca kişisel kullanım için olan bir model ya da modül gri görünür ve imleç
  üzerine gelince nedenini söyler; yanındaki “Yalnızca kişisel kullanım” etiketi kalktı.
* **Modül kurmak uygulamayı durdurmuyor:** bir modül kurulurken konuşma motoru çalışmaya devam ediyor, böylece kayıtlar
  silinebilir ve konuşma üretilebilir; kurulum ve süren iş bitince yeniden başlıyor.
* **İkinci kurulum önerisi yok:** bir modül kurulduktan sonra ekranlar birkaç saniye boyunca onu yeniden kurmayı
  önermiyor.
* **Doğru indirme ilerlemesi:** bir model indirmesi yalnızca kendi dosyalarını sayıyor; diğer programların diske
  yazdıkları onu artık şişirmiyor ve çubuk artık %97'de durmuyor.

## 0.13.2

* **Mac App Store sürümünün lisans metni:** artık Mimvox'u App Store'da yayımlayan Vadym Hevlich'i orada lisansı veren
  taraf olarak belirtiyor. Başka hiçbir şey değişmiyor; diğer sürümlerde de değişiklik yok.

## 0.13.1

* **VoxCPM2 ile çok daha fazla dilde ses tasarımı:** dots.tts de kuruluysa, VoxCPM2'ye anlattığınız ses Ukraynaca, Çekçe
  ve Rumence gibi dilleri de ana dili konuşurunun telaffuzuyla konuşur. Ticari modda da çalışır.
* **Tasarım'daki dil listesi daha çok bilgi veriyor:** her dilin ne kadar net konuşulduğunu ve dots.tts gerekip
  gerekmediğini gösterir. Bunu gerektiren bir dil ya da kurulu olmayan bir model seçerseniz Tasarım onu kurmayı önerir.
* **dots.tts artık çok daha az sessiz klip üretiyor:** ara sıra cümle yerine birkaç saniyelik sessizlik döndürüyordu.
* **API uyarısı moda uyuyor:** ticari modda API'yi açarken artık ticari kullanımın yasak olduğu yazmıyor.
* **Tek dosyada bir ses:** Bir sesteki **Dosyaya kaydet…**, onu referans klipleri ve eğitilmiş modeliyle birlikte tek
  bir `.mimvoice` dosyası olarak kaydeder. Başka bir bilgisayarda **Ses modeli içe aktar…** > **Ses dosyası aç…** ile
  açılır.

## 0.13.0

* **Rusça için vurgu ipucu:** **Stil** > **Dil** altında Rusça seçildiğinde Konuşma ve Kitap, bir kelimenin vurgusunun
  nasıl işaretleneceğini gösterir: vurgulu ünlüden önce +, örneğin м+ука.
* **Seste Mimvox'un kendi işareti:** üretilen konuşma artık Resemble AI'ın Perth filigranı yerine çok küçük ses düzeyi
  değişiklikleri taşır; böylece Mimvox kendi konuşmasını tanıyabilir. Chatterbox'ın konuşması Perth'i de taşımaya devam
  eder.
* **Dosya denetleme:** **Ayarlar** > **Dosya denetle**, bir ses ya da video dosyasının sesinde bu işareti arar ve nerede
  duyulduğunu söyler. İnternetsiz çalışır. 0.12.3 veya daha eski sürümlerle yapılan dosyalarda okunabilen bir işaret
  yoktur.
* **Ticari kullanım için lisans:** pencerenin üstündeki yeni **Kişisel** / **Ticari** anahtarı, bir kez satın alınan
  lisansla ürettiklerinizi satmanızı sağlıyor: [ticari lisans](https://hevlich.com/mimvox/commercial). Ticari mod
  OmniVoice'u, onunla tasarlanan sesleri ve tam doğru Ukraynaca kelime vurgusunu soluk gösterir ve lisans numaranızı bu
  modda ürettiğiniz konuşmaya yazar. Kişisel mod ücretsiz kalır. Ticari mod için ticari kullanıma izin veren bir ses
  modeli gerekir, örneğin ZONOS3-Mini (2,7 GB): yalnızca OmniVoice varsa önce birini kurun.
* **`mimvox-server` ile ticari lisans:** `mimvox-server licence` bir lisansı yükler, modu seçer ve durumu gösterir.
  Ticari mod seçiliyse sunucu geçerli bir lisans olmadan başlamaz.
* **Lisans hakkında küçük bir kart:** lisans yoksa uygulama bunu köşede günde en fazla bir kez, açılıştan 5–10 dakika
  sonra gösterir; çalışırken hiç göstermez. **Bir daha gösterme** kartı kalıcı olarak kaldırır.

### Önemli değişiklikler

* **Eski sürümler:** Güncellemeler penceresi artık bu sürümden önceki sürümleri sunmuyor. Onlarda ne Kişisel ve Ticari
  modlar ne de lisans var. Eski sürümler [sürüm sayfasında](https://github.com/tarpetos/mimvox/releases) duruyor.

## 0.12.3

* **ZONOS3-Mini Mac'te anlaşılır konuşuyor:** Apple Silicon'da çoğunlukla anlamsız şeyler söylüyor ve bunun için
  dakikalar harcıyordu. Artık orada işlemcide çalışıyor; bu model için işlemci, Mac'in GPU'sundan birkaç kat daha hızlı.
* **Sayılar, tarihler ve saatler doğru okunuyor:** dillerin çoğunda yeni bir cümleden önceki sayı ikiye bölünüyordu
  ("2026. Sonra", "iki yüz iki, 6" gibi duyuluyordu); `28. října` ve `28. Oktober` gibi tarihler de öyle. Tarihler
  (`28.10.2026`), saatler (`17:45`), büyük sayılar (`1.250.000`) ve aralıklar (`10–20`), Mimvox'un sayıları sözcüklere
  çevirdiği 39 dilde artık insanların söylediği gibi okunuyor.
* **Çekçe birimler ve kısaltmalar tam okunuyor:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` ve `ul.` harf harf
  okunuyor ya da gürültü gibi duyuluyordu. Artık doğru biçimdeki sözcükler olarak okunuyorlar; `2 knihy` ("dvě knihy"),
  `do 5 km` ve `Karel IV.` da öyle.
* **Uygulama Çekçe:** her ekran, konuşma motorunun mesajları, sürüm notları ve README. Çekçe bir sistemde ilk açılışta
  bu dil seçilir; üst çubuktaki bayrakla bu dile geçilir.
* **Ses eğitimi git olmadan da Intel GPU'yu kullanır:** kurulum, eğitimi Intel GPU'lar için yalnızca git olan bir
  bilgisayarda hazırlayabiliyordu; diğerlerinde eğitim işlemcide çalışıyordu. Intel GPU'lu bir bilgisayarda kurulu
  Mimvox, kurulumu yeniden çalıştırmanızı ister. GPU eğitimin bir adımını yapamadığında işlemci devam eder. Intel GPU'da
  eğitim artık daha hızlı ve daha az bellek kullanıyor.

## 0.12.2

* **Modül kurulurken artık yanlış hata yok:** her sekme motorun çalışmadığını söylüyor ve **Yeniden dene** düğmesine
  basılmasını istiyordu, oysa ekranda bu düğme yoktu. Uygulama artık kurulumun sürdüğünü ve motorun kendiliğinden
  yeniden başlayacağını söylüyor.
* **ZONOS3-Mini kısa cümleleri bir kez söylüyor:** 3-5 kelimelik bir cümle, özellikle Amerikan aksanıyla, çoğu zaman iki
  kez söyleniyor veya anlaşılmaz seslerle bitiyordu.
* **ZONOS3-Mini stil işaretleri İngilizcede çalışıyor:** aksan dönüştürücü `[whisper]`, `[shout]`, `[sad]`, `[happy]` ve
  `[angry]` işaretlerinin etkisini siliyordu. ZONOS3-Mini kayıttan yalnızca sesin tınısını alır; bu yüzden artık o
  dönüştürücü olmadan konuşuyor ve onun için **Aksan** seçeneği gösterilmiyor.
* **Sesi dönüştür eğitilmemiş bir sesle çalışıyor:** dosya, sesin kısa örneğinden **Anadil aksanı** modülünün
  dönüştürücüsüyle dönüştürülür. Eğitilmiş bir ses yine kendi modelini kullanır ve daha benzer olur; bu yüzden mod,
  eğitimi önerir ve bunun için bir düğme gösterir.
* **API ayarları tamamen çevrildi:** bağlantı noktasının yanındaki düğme (**Uygula**) ve API'nin neden başlatılamadığını
  anlatan iletiler her dilde İngilizce kalıyordu.
* **ZONOS3-Mini hiçbir şeyi atlamıyor ve gerçekten bağırıyor:** bazı seslerde ara sıra cümle yerine sessizlik çıkıyor,
  bir iki kelimelik bir satır da çoğu zaman anlamsız seslerle bitiyordu. Her stil işareti artık farklı duyuluyor:
  `[whisper]` gerçek bir fısıltı, `[sad]` daha kalın, yavaş ve sessiz, `[happy]` ve `[angry]` artık bağırmıyor,
  `[shout]` ise bağırıyor.
* **Eksik bir parçayla ilgili mesajlar, uygulamada ne yapılacağını söylüyor:** çeviri, müzik kaldırma ve anadil aksanı
  için kurulumu ya da betiklerini gösteriyorlardı. Artık **Ayarlar** > **Modüller** bölümünü gösteriyorlar.
* **Anadil aksanı artık yarı yarıya daha az yer kaplıyor:** modül 2 GB yerine 1,1 GB. Seed-VC yerine Chatterbox'ın ses
  dönüştürücüsünü kullanıyor ve dosyasını **Chatterbox** modülüyle paylaşıyor. Güncellemeden sonra uygulama kurulumu bir
  kez çalıştırmanızı ister; kurulum ardından eski dönüştürücüyü siler.
* **ffmpeg güvenilir biçimde kuruluyor:** Windows ve Linux'ta kurulum, en yeni ffmpeg derlemesi sunucusunda
  değiştirilirken "HTTP Error 404" ile başarısız olabiliyordu. Artık tek bir sabit derlemeyi, ffmpeg 9.1'i alıyor ve
  dosyayı kullanmadan önce denetliyor.

## 0.12.1

* **Model kurulumu artık donmuş gibi görünmüyor:** 0.12.0'da indirme sürerken ilerleme 1,3 GB'de duruyordu. Kurulum
  artık indirmeden önce gerçek boyutu sunuculara soruyor ve uygulama hangi modelin kurulduğunu gösteriyor. **İptal**
  sonrasında bir sonraki deneme yalnızca kalanı sayıyor.
* **Modüllerin gerçek boyutları:** her modülün yanındaki boyut artık bilgisayarınızın daha indirmesi gereken miktardır
  (sunuculara sorulur) ya da modül kaldırılınca boşalacak alandır. Uygulama önceden sabit sayılar gösteriyordu.

## 0.12.0

* **İki yeni ses klonlama modeli:** ZONOS3-Mini (3,7 GB, 43 dil) OmniVoice'tan daha hızlıdır ve `[whisper]`, `[shout]`,
  `[sad]`, `[happy]` ile `[angry]` işaretlerine uyar. dots.tts (6,6 GB, 52 dil) yaklaşık 2 kat daha yavaştır. İkisi de
  ekran kartında ve işlemcide çalışır. **Ayarlar** > **Modüller** bölümünden kurabilirsiniz.
* **Docker'da Mimvox:** `ghcr.io/tarpetos/mimvox` imajı yerel API'yi ve MCP sunucusunu penceresiz çalıştırır; NVIDIA
  kartta veya işlemcide çalışır, modeller bir birimde durur.
* **Ekransız bir sunucuda kurulum:** Linux paketi artık [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server) bölümünde anlatıldığı gibi
  terminalden kurulabilir; önceden kurulum uv'yi bulamadığı için duruyordu. Ekran olmadan başlatılan `mimvox` artık
  çökmek yerine bunu söyler, `mimvox --version` de sürümü yazdırır.
* **.deb için güncellemeler:** `.deb` kurulumu artık diğerleri gibi güncellenir. Uygulamadaki **Güncelle** yeni sürümü
  parola sormadan kurar, `apt upgrade` de onu getirir. Bunun için paket kendi imzalı paket kaynağını ekler; şu anki
  sürümün son bir kez elle güncellenmesi gerekir.
* **Sekmeler anında değişir:** Ses, Konuşma, Düzenleme ve Tasarım arasında geçişte artık 4K ekranda yavaş ve takılarak
  çalışan solma efekti yok.
* **Sıçramadan silme:** bir sesi veya Tasarım'daki bir denemeyi sildikten sonra listenin kalanı kayarak yerine oturur ve
  listedeki sonraki ses etkin olur. Denemelerin oynatma düğmelerinin artık bir çerçevesi var.
* **MP3, MP4 ve diğer biçimler Mac'te açılıyor:** Mimvox orada ffmpeg'i, Homebrew'unkini bile, bulamıyor ve WAV, FLAC,
  OGG ve AIFF dışındaki her şeyi reddediyordu. Kurulum artık kendi kopyasını yükler, kopyası olmayan uygulama da
  kurulumun yeniden çalıştırılmasını ister. Bir dosya reddedildiğinde bilgisayarınızda çalışan biçimler belirtilir
  ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Düzenleme'de daha iyi çeviri:** Çevir ve seslendir artık NLLB-200 yerine Hy-MT3 (Apache-2.0) kullanıyor. Neredeyse
  hiç cümle atlamıyor ve çoğu dilde daha doğru. Bir sonraki güncelleme onu indirir (1,4 GB, daha iyi çeviriyle 5,1 GB
  daha) ve eski modelleri siler. Boşnakça, Hırvatça olarak çevrilir.
* **Üç yeni dil:** Mimvox, OmniVoice veya dots.tts ile Guceratça, Oriya dili ve Makedonca konuşuyor; bu dillerde ses
  kaydetmek için okuma metinleri de var.
* **OmniVoice olmadan da tüm diller:** VoxCPM2, Chatterbox, ZONOS3-Mini ve dots.tts birlikte 70 dilin tamamını
  konuşuyor. [Her modelin her dili ne kadar net konuştuğu](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **19 dilde daha doğru dökümler:** İsteğe bağlı Omnilingual ASR (3,9 GB), Whisper'ın yanlış yazdığı Gürcüce, Birmanca,
  Khmerce, Laoca, İbranice, Bengalce, Malayalam dili ve 12 dili daha doğru yazıya döker: sesin kopyalandığı ses
  örneğindeki sözler ve **Düzenleme**'deki dökümler. Uygulama, böyle bir dil seçildiğinde bunu önerir; modül **Ayarlar**
  > **Modüller**'de de var.
* **API ve yapay zekâ asistanları daha fazlasını yapabiliyor:** MCP araçları uygulamanın konuşma seçeneklerini (kalite,
  ifade gücü, ses benzerliği, anadil Amerikan aksanı, kesin Ukraynaca vurgu) ve `dub_video` içinde model ile çevirmeni
  alıyor; `dub_video` artık ses dosyalarını da seslendiriyor. Yeni araçlar bir sese her dil için örnek veriyor
  (`voice_sample`) ve bir kitaba bölüm ekliyor, bölümleri yeniden okuyor ya da ayarlarını değiştiriyor (`manage_book`);
  `voice_recordings` bir kayıttan gürültüyü siliyor. OpenAI uyumlu API yalnızca kurulu modelleri listeliyor, aynı
  seçenekleri alıyor ve `/v1/audio/transcriptions` ile konuşmayı yazıya döküyor.
* **Chatterbox cümleleri tamamlıyor:** Çince, Japonca ve Korece uzun cümleler yarıda kesiliyordu.
* **Anadil aksanı artık kaydınızdan daha yüksek değil:** 6 dB'ye kadar daha yüksek çıkıyordu ve en yüksek sesler
  kırpılıyordu.
* **Daha temiz müzik kaldırma:** Düzenleme ve ses referansları artık sesi ve müziği Hybrid Demucs yerine Mel-Band
  RoFormer ile ayırıyor. Hem ses hem de arka plan daha temiz çıkıyor. Daha yavaş: 10 dakikalık ses, RTX 4070'te yaklaşık
  20 saniye, ekran kartı olmadan 20 dakikadan fazla sürüyor. Bir sonraki güncelleme yeni modeli indirir (0,9 GB) ve
  eskisini siler.
* **Otomatik en anlaşılır modeli seçer:** Konuşma, Kitap ve Düzenleme'de **Otomatik**, artık listedeki ilk modeli değil,
  ölçümlerimize göre o dili en anlaşılır konuşan yüklü modeli kullanır. Hep aynı modeli kullanmak için onu adıyla seçin.
* **Kitap'ta düzgün satırlar:** uzun bölümleri ayırma satırı ve bekleme listesi satırı artık ayırıcı çizgilerin tam
  ortasında duruyor.
* **Daha anlaşılır kitap listesi:** hiçbir şey okunmadan duran kitap artık “0 sn” yerine “henüz okunmadı” gösteriyor ve
  satır, sayı ile birimi arasında bölünmüyor.
* **Her modelin kalitesi ve hızı:** Model menüsü, her modelin seçilen dili ne kadar anlaşılır konuştuğunu (**İyi**,
  **Orta** veya **Zayıf**) ve ne kadar hızlı olduğunu gösterir. Konuşma ve Düzenleme'deki dil listesi de her dilin
  anlaşılırlığını gösterir. Anlamını görmek için işaretçiyi etiketin üzerinde tutun. Hepsi kendi ölçümlerimize dayanır.

## 0.11.1

* **openSUSE ve sertifikaları Ubuntu'dan farklı yerde tutan diğer Linux sistemlerinde kurulum:** AppImage modelleri
  indirir; önceden her indirme `FileNotFoundError` ile başarısız oluyordu.
* **Yerel API ve MCP yeniden uygulamayla aynı düzeyde:** hatalar `reason` değerini bildirir (örneğin `loading` veya
  `path.denied`), API'nin `/docs` adresindeki açıklaması AMD ve Intel ekran kartlarını, tüm bileşenleri ve bir kitabın
  okunmaya devam ettiği ayarları kapsar, yapay zekâ asistanları da motorun her yöntemini bilir.

## 0.11.0

* **Daha iyi gürültü giderme yalnızca ekran kartında çalışır:** bir ses eğitilirken ya da kartta yer yokken temizlenen
  bir kayıt işlemcide Inworld Voice Isolator'a gidiyor, motorun beklediğinden uzun sürüyor (AMD derlemesiyle bir
  dakikalık konuşma için onlarca dakika) ve başarısız oluyordu. Artık bu kopyayı yerleşik gürültü giderme birkaç
  saniyede yapıyor ve ekran kartı olmayan bir bilgisayar bu modülü artık kurmuyor.
* **Windows'ta AMD ekran kartları:** Radeon RX 6000 ve daha yeni kartlar, AMD'nin PyTorch ROCm sürümüyle Mimvox'u
  Windows'ta ekran kartında çalıştırır. İşlemciye kurulmuş bir kurulum bir sonraki güncellemede karta geçer.
* **Intel ekran kartları, yeni ve henüz gerçek donanımda test edilmedi:** Intel Arc kartları ve Arc grafikli Core Ultra
  işlemciler Mimvox'u Windows ve Linux'ta ekran kartında çalıştırır. Sizde varsa lütfen nasıl gittiğini
  [#233](https://github.com/tarpetos/mimvox/issues/233) üzerinden anlatın.
* **Kurulum `--backend cuda|rocm|xpu|cpu` alır:** kendi bulamadığı bir kart için.
* **Yarıda kalan bir modül bir sonraki denemede kurulur:** Ses eğitimi veya Anadil aksanı eklenirken dosyaları açılırken
  işlem durduğunda (İptal, uygulamanın kapanması, çökme), sonraki her deneme bir saniye içinde başarısız oluyor ve
  uygulama yalnızca "yüklenirken bir sorun oluştu" gösteriyordu. Kurulum artık modülü kalan dosyaların üzerine
  tamamlıyor.
* **Modüller, PATH'te önce başka bir git olsa da kurulur:** Windows'ta başka bir programın git'i (örneğin
  devkitPro'nunki) `PATH` içinde Git for Windows'tan önce geldiğinde ve GitHub'ın sertifikasını doğrulayamadığında Ses
  eğitimi veya Anadil aksanı eklemek hemen başarısız oluyordu. Git modülün kaynak kodunu indiremezse kurulum artık onu
  arşiv olarak indiriyor.
* **Kurulum bir günlük tutuyor:** kurulumun yüklerken, güncellerken veya veri klasörünü taşırken yazdığı her şey artık
  veri klasöründeki `logs/setup.log` dosyasına yazılıyor (veri klasörü kullanılamıyorsa Mimvox'un ayar klasörüne),
  başarısız bir kurulum ya da modül yüklemesi de nedenin okunabilmesi için Günlüğü aç düğmesini gösteriyor.
* **Kaldırma, adı İngilizce olmayan veya yolu uzun bir veri klasörünü siliyor:** Windows'ta konuşma motorunu ve
  modellerini ya da her şeyi kaldırmak, yolunda Kiril gibi harfler olan (`D:\Мої голоси\дані`) veya 260 karakterden uzun
  olan veri klasörüne dokunmuyordu; bu yüzden diskte onlarca gigabayt kalıyordu.
* **Yolunda `:` olan bir veri klasöründe güncellemeler:** Linux ve macOS'ta uygulama, veri klasörünün yolunda `:`
  olan bir kurulumu (örneğin `~/old:install`) güncelleyemiyordu: kurulum hemen duruyor ve uygulama yalnızca genel bir
  hata gösteriyordu. Uygulama artık böyle bir kurulumu `setup.sh` ile aynı şekilde güncelliyor.
* **Yolları sistem denetliyor:** kullanılamayan bir dosya, klasör ya da dosya adı (dosya beklenen yerde bir klasör,
  Windows'un değiştireceği bir ad, örneğin sonu noktayla biten, Windows için fazla uzun bir yol, var olmayan bir klasör)
  artık teknik bir hata, çökme ya da başka bir klasöre kaydedilen bir dosya yerine açık bir cümleyle reddediliyor.
* **`MIMVOX_FFMPEG` ve `MIMVOX_UV` katı:** biri ayarlıysa ve hiçbir ffmpeg ya da uv göstermiyorsa Mimvox bunu söyler ve
  başlamaz, sessizce başka bir kopyayı kullanmaz; diğer `MIMVOX_*` klasör ve dosya ayarları da aynı şekilde denetlenir.
* **Bozuk bir kurulum konumu kaydı başlangıç ekranını açar:** Mimvox'un nereye kurulduğunu kaydeden `location.toml`
  okunamıyorsa ya da kullanılamayan bir klasör gösteriyorsa, uygulama kurulum konumunu yeniden seçmek için bir uyarıyla
  başlangıç ekranını açar ve kurulum durur; ikisi de varsayılan klasörü kullanmaz.
* **Yollar diğer programlara olduğu gibi ulaşır:** ffmpeg, uv, motor ve dosya yöneticisi aynı dosya olarak okudukları
  bir yol alır; kendi `PATH` ve `PYTHONPATH` girdileriniz değişmeden kalır; verileri taşımak, çalışma ortamını kaldırmak
  ve programı kaldırmak 260 karakterden derin klasörlerde de çalışır. Adında `;` (Windows) veya `:` (Linux, macOS) olan
  bir klasör seçildiğinde bir cümleyle reddedilir, çünkü içindeki programlar bulunamaz. Bir bağlantı (symlink) üzerinden
  ulaşılan veri klasörü artık diğerleri gibi taşınır ve başarısız bir taşıma Mimvox'u eski klasörde bırakır.
* **Dolu disk, kullanımdaki dosya veya kaybolan veri klasörü açıkça söylenir:** Mimvox çalışırken disk dolduğunda, başka
  bir program bir dosyayı tuttuğunda, bir klasör salt okunur olduğunda veya veri klasörünün sürücüsü kaybolduğunda bunu
  "Bir şeyler ters gitti" yerine anlaşılır bir cümleyle söyler; yarıda kesilen bir sonuç, dışa aktarım veya altyazı
  bitmiş gibi geride kalmaz. Dolu bir diske WAV olarak dışa aktarmak, orada zaten olan dosyayı korur; ayarlar
  kaydedilemediğinde (dolu disk, salt okunur sürücü) bir uyarı bunu söyler ve eski ayarlar olduğu gibi kalır.
* **Duran bir veri taşıma yeniden çalıştırılabilir:** Disk dolduğu için ya da durdurulduğu için duran bir veri klasörü
  taşıması, yeniden çalıştırıldığında tamamlanır ve çalışma ortamının hiçbir dosyası yarım kalmaz; salt okunur bir
  sürücüde bir parçayı kaldırmak teknik bir hata yerine bir mesajla biter.
* **Silinmesi duran bir ses listede kalır:** Sildiğiniz bir sesin dosyasını başka bir program tuttuğunda ses,
  silinebilene kadar listede kalır ve uygulama nedenini söyler.
* **Motorun belirttiği dosyalar da denetlenir:** Motorun yanıtındaki bir sonuç veya başka bir dosya, uygulama
  kullanmadan önce sistemce denetlenir; kullanılamayan bir dosya bir cümleyle reddedilir.

## 0.10.5

* **uv 0.13.13:** Yükleyiciler ve `setup.sh` / `setup.cmd` artık 0.12.18 yerine uv 0.13.13 içeriyor; 0.12.18, bazı
  argümanlarda boşluk içeren yolları hâlâ kesen eski bir serinin son sürümüydü.
* **Windows'ta kurulum konumu:** Yolu Windows için fazla uzun olan bir veri klasörü (uzun yollar kapalıyken 80
  karakterden fazla), kurulumun yarıda başarısız olması yerine artık hemen açık bir cümleyle reddediliyor; yapıştırılan
  konumun etrafındaki tırnaklar atılıyor ve uygulama motorunu yolunda `;` olan bir klasörden de başlatıyor.
* **Uzun kitaplar artık belleği tüketmiyor:** Duyulmayan filigran, işaretlediği her konuşma parçası için yaklaşık 20 MB
  bellek tutuyordu; bu yüzden uzun bir kitap birkaç saat içinde bilgisayarın tüm belleğini doldurabiliyordu ve
  Windows'ta masaüstü yanıt vermez hâle gelebiliyordu. Filigran artık kitap ne kadar uzun olursa olsun 1 GB'ın altında
  kalıyor.
* **Windows'taki bellek koruması yalnızca Windows'un gerçekten büyütebileceği disk belleği dosyasını sayıyor:**
  Windows'un yönettiği bir disk belleği dosyasının RAM'in üç katına çıkabileceğini varsayıyordu, ancak Windows onu
  diskinin sekizde birinde durduruyor; bu yüzden koruma, Mimvox'un bilgisayarda olandan fazla bellek kullanmasına izin
  verebiliyordu.

## 0.10.4

* **Kurulum Windows'ta yeniden çalışıyor:** 0.10.2 ve 0.10.3'te yüklü uygulama Windows'ta konuşma motorunu ve ses
  modellerini kuramıyordu ("invalid value ... for '--constraints'"). Uygulama klasörünü kuruluma Windows'un uzun
  `\\?\D:\...` biçiminde veriyordu ve kurulum bunu hatalı bir dosya adresine çeviriyordu. Linux ve macOS etkilenmedi.
* **Uzun bir kitapta bekleme listesi notu en baştan görünüyor:** Kitap, buluttaki daha hızlı okuma notunu yalnızca
  oluşturma süresi bilindiğinde gösteriyordu; bu yüzden Mac'te ve hız tahmini olmayan modellerde not ancak ilk bölümden
  sonra görünüyordu. Hız henüz bilinmiyorsa not artık, kitap bilgisayarın ulaşabileceği her hız için uzunsa görünüyor:
  Mac'te ya da işlemcide yarım saatten uzun ses, ekran kartında beş saatten uzun ses. Oluşturma süresi yine yalnızca
  bilindiğinde görünüyor.

## 0.10.3

* **Kitap oluşturma süresi yeniden doğru:** 0.10.2 her okuma biçimi için tek bir ölçülmüş hız tutuyordu; bu yüzden
  HolosTTS'nin gerçek zamandan yaklaşık 50 kat hızlı okuduğu Ukraynaca bir kitaptan sonra, OmniVoice ile okunan
  İngilizce bir kitap saatler yerine dakikalar gösteriyordu. Ölçülmüş hız artık yalnızca aynı model, kalite, ses, dil ve
  ses sayısı için geçerli; başka ayarlarla Kitap, bir bölüm okunana kadar ekran kartına göre tahmini gösteriyor. Hiç
  bölüm seçilmemişse süre göstermiyor.
* **Güncellemeden sonra yeniden başlatma:** AppImage'ın menüdeki satırı, yeni sürüm kurulur kurulmaz onu gösteriyor;
  güncelleme kapanışta kurulduğunda da öyle. Yeniden başlatılan uygulama da bazen açılmamak yerine eskisinin kapanmasını
  bekliyor.

## 0.10.2

* **Kurulum boşluk içeren klasörlerde çalışıyor:** Mimvox ya da veri klasörü `D:\Program Files` gibi boşluk içeren bir
  yoldayken konuşma motorunun ve ses modellerinin kurulumu "File not found" hatasıyla başarısız oluyordu. Windows,
  macOS ve Linux'ta düzeltildi.
* **Alışılmadık karakterler içeren diğer yollar:** adında ya da klasöründe `%` bulunan fotoğraflar artık görünüyor ve
  videolara giriyor; Windows'ta **Klasörde göster**, yolunda boşluk ya da virgül olan dosyayı da seçiyor; kaldırma
  programı `D:\Тарас\mimvox` gibi ASCII dışı harfler içeren bir veri klasörünü de buluyor; karakter sesleri de böyle
  klasörlerden başlıyor; AppImage'ın Linux menüsündeki satırı, ev klasörünün adında `%` olsa da uygulamayı başlatıyor.
* **Linux'ta ffmpeg artık GitHub'dan geliyor:** ffmpeg kurulu değilse kurulum taşınabilir bir sürümünü indirir.
  İndirildiği site sık sık zaman aşımına uğruyordu, bu yüzden bu adım başarısız oluyordu; kurulum artık
  Windows'takiyle aynı sürümleri alıyor.
* **Bir işin ne kadar süreceği, başlamadan önce:** Kitap, seçilen bölümlerin hazırlanma süresini önce ekran kartına ya
  da işlemciye göre, bir bölüm okunduktan sonra da bu bilgisayarın gerçek hızına göre gösterir. Konuşma, bir dakikadan
  uzun konuşmalarda süreyi kelime sayısının yanında gösterir; Eğitim, bir eğitimin bu bilgisayarda ne kadar sürdüğünü
  söyler; Düzenleme ise bir seslendirmeden önce süreyi önceki sonuçlara göre verir.
* **Planlanan tek seferlik lisans için bekleme listesi:** Kitap (30 dakikadan uzun işlerde), Eğitim ve "GPU
  bulunamadı" bildiriminde, bir web sayfası açan **Bekleme listesine katıl** düğmesiyle bir satır var; uygulamanın
  kendisi hiçbir şey göndermez. **Bir daha gösterme** bu satırı kalıcı olarak gizler. Mimvox'un kendisi ücretsiz
  kalıyor.
* **OmniVoice altı dil daha konuşuyor:** İbranice, Malayca, Tagalogca, Kmerce, Laoca ve Birmanca artık VoxCPM2 ya da
  Chatterbox olmadan da çalışıyor. VoxCPM2 kuruluysa Otomatik ve Tasarım, İbranice, Kmerce, Laoca ve Birmanca için
  yine VoxCPM2'yi seçer, çünkü bu dillerde o daha anlaşılır konuşuyor.
* **Sürüm notları da dil değişikliğini izliyor:** Güncellemeler penceresi notları, yeniden başlatılana kadar
  uygulamanın açıldığı dilde gösteriyordu. Oynatıcı başlıkları, kayıt notları, kurulum ve eğitim mesajları ile API
  portu hatası da artık hemen değişiyor.

## 0.10.1

* **Kaydedilen çekimden arka plan gürültüsünü giderme:** kaydedilmiş bir çekimde **Kaydı dinle** düğmesinin yanında bir
  **Orijinal | Gürültüsüz** anahtarı vardır. **Gürültüsüz**, eğitimde, referans klipte ve Konuşma'da arka plan gürültüsü
  giderilmiş bir kopyayı kullanır; **Orijinal**, kaydı değiştirilmemiş hâliyle geri getirir. Gürültü siz kayıt yaparken
  giderilir (Ceva'nın DPDFNet2'si; DeepFilterNet tabanlı, işlemcide çalışan 10 MB'lık bir model), böylece ekran kartı
  olmayan bir bilgisayarda bile kaydı durdurduğunuzda kopya hazırdır. Çekim çalarken geçiş yapınca çalma aynı yerden
  sürer, bu yüzden ikisini karşılaştırmak kolaydır. Ayarlar > Modüller'deki isteğe bağlı **Daha iyi gürültü giderme**
  bileşeni daha temiz kopyalar verir (Inworld Voice Isolator); bunlar **Gürültüsüz**'e ilk bastığınızda oluşturulur. Bu
  sürüm bir kurulum güncellemesi gerektiriyor.
  macOS 13'te yalnızca **Daha iyi gürültü giderme** çalışır, çünkü DPDFNet2 macOS 14 gerektirir.
* **Üretilen konuşma yapay zekâ üretimi olarak işaretlenir:** Konuşma, Kitap, Düzenleme ve Tasarım'ın ürettiği her ses
  (API ve MCP üzerinden de) duyulmayan bir filigran (Resemble AI'ın Perth'ü), dosyaları da dışa aktarmalarda ve
  videolarda korunan bir "AI-generated with Mimvox" etiketi taşır.
* **Bol bellek varken eğitim artık bellek yetersizliğinden durdurulmuyor:** Linux'ta kısa bir takılma, örneğin bir
  eğitimin ilerlemesini kaydetmesi, RAM'in çoğu boşken bile belleğin azalması sayılıyordu. Mimvox artık bir modeli
  yalnızca bilgisayar belleği bir de diskten geri okumak zorunda kaldığında durduruyor.
* **OmniVoice, GTX 1650 gibi kartlarda yeni bir sesi kullanabiliyor:** yeni bir referans klibin kontrolü bu kartlarda
  başarısız oluyordu, çünkü Whisper'ın yarı hassasiyetli ağırlıkları bu tür kartlarda geçersiz sonuçlar veriyor. Whisper
  artık tam hassasiyetle yeniden çalışıyor ve oturumun geri kalanında böyle kalıyor.
* **MCP modelleri listeler:** yeni `list_models` aracı, kurulu her ses klonlama modelini dilleri ve kullandığı konuşma
  işaretleriyle birlikte verir. Kitap ve yeniden seslendirme araçları işaretlerin orada da çalıştığını söyler; araçlar
  artık Redub'a uygulamadaki gibi Düzenleme (Edit) diyor.
* **Uygulama dilini değiştirmek her metni bir anda değiştirir:** kayıt kartları yeni dilde yeniden yüklenir, eski hata
  satırları kaybolur ve kurulum adımları adlarını yeni dilde gösterir.
* **Ukraynacada Konuşma'nın model listesine Otomatik geri geldi:** HolosTTS kuruluyken liste HolosTTS'i gösteriyor ama
  Otomatik'i göstermiyordu.
* **Metinler kenarlardan uzak durur:** iki satırlık başlığı olan bir kayıt bölümünün üstünde ve altında boşluk kalır,
  Konuşma'nın Sonuçlar kartındaki dışa aktarma düğmesi de her dilde kartın içinde kalır.

## 0.10.0

* **Uygulama 15 dilde:** üst çubuktaki bayrak düğmesi dili seçer: İngilizce, Ukraynaca, Rusça, Almanca, Fransızca,
  İspanyolca, İtalyanca, Japonca, Basitleştirilmiş Çince, Brezilya Portekizcesi, Korece, Hintçe, Türkçe, Lehçe ve
  Endonezce. İlk açılışta sistemin dili seçilir. Her ekran bu dili izler: kurulum, Ses, Konuşma, Kitap, Düzenleme,
  Tasarım, Ayarlar, oynatıcı, güncellemeler, dosya pencereleri, hata mesajları ve konuşma motorunun kendi mesajları
  (hatalar, kurulum adımları, kayıt notları, okuma düzeyleri ve hazır ayarlar). Tasarım'daki VoxCPM2 açıklamaları
  İngilizce kalır, çünkü onları model okur. API ve MCP istemcileri, `engine.language` ile başka bir dil istemedikçe
  İngilizce alır.
* **Sürüm notları sizin dilinizde:** Güncellemeler penceresi ve güncelleme bildirimi, her sürümün notlarını uygulamanın
  dilinde gösterir.
* **Menü satırı ve mikrofon sorusu çevrildi:** uygulamanın Linux menüsündeki satırı ve macOS'un mikrofon erişimi için
  sorduğu soru, aynı 15 dilde sistemin dilini izler.
* **README 15 dilde,** her biri kendi indirme düğmeleriyle; başlığın altındaki dil çubuğu aralarında geçiş yapar.
* **Her metin en küçük pencereye sığar:** 15 dilin hepsinde 1040×620 boyutunda Düzenleme'nin mod başlıkları bir sonraki
  karta taşmak yerine iki satıra bölünür, Kitap ekranı okuma ve duraklatma düğmelerini görünür tutar (sesler bölümü
  kaydırılır), dil menüsü pencerenin dışına taşmak yerine kaydırılır, dışa aktarma menüsü tüm fotoğraf denetimlerini
  gösterir ve "…" ile kesilen metinler artık alt satıra geçer. Bir test, her ekranı her dilde bu boyutta denetler.
* **Her model için konuşma işaretleri:** bir ses için `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ya da `[hmm]`, cümlenin geri
  kalanını o tarzda okutmak için `[whisper]`, `[shout]`, `[sad]`, `[happy]` ya da `[angry]`, hızı için de `[slow]` ya da
  `[fast]` yazın. Konuşma'daki **İşaretler** düğmesi bunları ekler ve seçili modelin hangi grupları kullanmadığını,
  hangi modelin kullandığını söyler; işaretler metinde vurgulanır ve altındaki bir satır modelin atladığı işaretleri
  listeler. Aynı işaretler Kitap, Düzenleme, API ve MCP'de de çalışır
  ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Konuşma'da bir kılavuz:** İşaretler listesindeki **İşaretler nasıl çalışır**, konuşma işaretlerini, kelime vurgusunu
  (vurgulu ünlüden önce `+`) ve OmniVoice fonemlerini her biri için bir örnekle açıklar; kılavuzdaki ok listeye geri
  götürür. Kelime sayısı ve konuşma süresi metin kutusunun altındaki satıra taşındı, **Metin dosyası aç** da bir simgeye
  dönüştü; böylece metnin üstündeki satır her dile sığar.
* **Konuşma, başka dildeki metni fark eder:** metin seçilen dilden başka bir dilde görünüyorsa **Dil** alanının
  altındaki bir satır bunu söyler, **Değiştir** de metnin dilini seçer.
* **Dört sekme:** Ses (Kayıt ve Eğitim "1 Kayıt | 2 Eğitim" anahtarının arkasında, eğitim ilerlemesi sekmenin üzerinde),
  Konuşma, Düzenleme (eski adı Redub), Tasarım; sekmeler her dilde adları kadar geniştir.
* **Video oynatıcı çubuğunda oynar:** görüntüsü her ekranda başlığın yanında küçük bir resim olarak görünür. Bir tıklama
  onu büyük gösterir; orada bir tıklama duraklatır ya da devam ettirir; Esc, yanına bir tıklama ya da başka bir sekme
  onu yerine geri koyar. Çift tıklama (ya da tam ekran düğmesi) yalnızca görüntüyü tüm ekranda gösterir; Esc bundan
  çıkar.
* **Oynatıcı çubuğunda ses düzeyi:** bir kaydırıcı ve sesi kapatma düğmesi; düzey bir sonraki açılış için saklanır.
* **Mesajlar artık düğmeleri örtmüyor:** mesaj artık üst çubuğun altında görünür; önceden birkaç saniye boyunca ekranın
  altındaki Oluştur'u ve diğer düğmeleri örtüyordu.
* **Ses olmadan Düzenleme:** ses eklemenizi isteyen satır, ana düğmenin altına girmek yerine alt satıra geçer.
* **Kitap modu uzun kitaplarda da hızlı kalır:** yalnızca listenin görünen kısmına yakın bölümler oluşturulur ve okunmuş
  bir kitabın bölümleri artık her yeniden çizimde yeniden hash'lenmez. 46 bölümlük bir kitapla Konuşma'nın bir yeniden
  çizimi 1,3-2,1 ms yerine 0,85 ms sürer, işaretçinin üzerinde gezinmesi de kare başına 0,5 yerine 0,35 ms. Geliştirme
  derlemeleri bağımlılıklarını optimize edilmiş olarak derler; bu da onları yaklaşık üç kat hızlandırır.
* **Yoğun bir Mac modelleri durdurmak yerine çalıştırır:** çok sayıda program açıkken macOS, bir model yüklenirken
  onların boştaki belleğini takas alanına taşır ve Mimvox bu yüzden RAM'in %30'u boşken OmniVoice'u durduruyordu; hiçbir
  şey konuşamıyordu. Artık bir model yalnızca Mac takas edilen belleği geri okuduğunda durdurulur, çünkü Mac tam da o
  zaman yavaşlar. Chrome, Telegram ve Cursor açık olan 24 GB'lık bir Mac'te OmniVoice yeniden konuşuyor; 13 GB'ı sürekli
  meşgul tutan bir programın yanında ise hâlâ bir saniye içinde durduruluyor.
