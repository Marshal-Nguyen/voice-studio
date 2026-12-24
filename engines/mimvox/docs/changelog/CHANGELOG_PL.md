# Lista zmian

## Unreleased

* **Koniec z fałszywym „za mało wolnej pamięci RAM” na Linuksie:** model zatrzymywał się podczas wczytywania, gdy na
  pamięć czekał inny program, nawet przy dużej ilości wolnej pamięci. Teraz Mimvox zatrzymuje model tylko wtedy, gdy na
  pamięć czeka sam Mimvox.
* **Qwen3-TTS, kolejny model głosu:** klonuje twój głos w dziesięciu językach (niemiecki, angielski, hiszpański,
  francuski, włoski, japoński, koreański, portugalski, rosyjski i chiński), a w zakładce Tworzenie robi nowe głosy z
  opisu twoimi słowami. Gdy zainstalowany jest też dots.tts, te głosy mówią we wszystkich 70 językach. Działa w trybie
  komercyjnym. Zainstalujesz go w **Ustawienia** > **Moduły**.
* **Styl pokazuje tylko to, co działa:** Ekspresja i Jakość nie pojawiają się już przy modelu głosu, który ich nie
  używa.
* **Tworzenie czyta do 30 sekund:** w dłuższym tekście głos się zmieniał, a modele dodawały własne dźwięki. Tworzenie
  prosi teraz o krótszy tekst; długie teksty głosem, który zachowasz, czyta Mowa.
* **Tworzenie z dots.tts czyta do 12 sekund:** w dłuższym tekście dots.tts często zatrzymywał się przed końcem. Tam,
  gdzie język czyta dots.tts, Tworzenie prosi teraz o tekst do 12 sekund mowy.
* **RX 6700, 6600 i 6500 na Linuksie:** te karty uruchamiają teraz modele na karcie graficznej; kompilacja PyTorch dla
  Linuksa ma kod tylko dla układu RX 6800 i 6900, który obsłużą też pozostałe karty RX 6000. Jeszcze nie sprawdzone na
  takiej karcie.

## 0.13.3

* **Znaki akcentu w tekście rosyjskim docierają do modelu Chatterbox:** Chatterbox czyta wszystkie litery jako małe, a
  znak akcentu (+ przed akcentowaną samogłoską lub akut) docierał do niego jako wielka litera, więc ginął. Teraz dociera
  do niego jako akut po samogłosce.
* **Litera przy liczbie:** w ukraińskim, rosyjskim i białoruskim wielka litera zapisana razem z liczbą (klasa 5А, dom
  12А, Ту-154А) zlewała się z liczbą i była czytana jako akcentowana samogłoska. Teraz jest czytana osobno: п'ять А.
* **Znaki akcentu działają w większej liczbie miejsc:** akcent zapisany wielką literą (замОк) dociera teraz także do
  modeli HolosTTS i Chatterbox, znak w słowie pisanym wielkimi literami (ЗАМ+ОК) już nie ginie, a oznaczone słowo przy
  liczbie zachowuje gramatykę: 5 тр+авня.
* **Fonemy OmniVoice są czytane poprawnie:** cyfry akcentu w [B EY1 S] były czytane jako słowa.
* **Turecki z modelem Chatterbox:** ı nie zmienia się już w i.
* **Książki po persku i w językach indyjskich:** niewidoczne znaki łączące, które należą do pisowni, nie są już usuwane
  przy imporcie.
* **Mniej etykiet w trybie komercyjnym:** model lub moduł tylko do użytku osobistego jest szary i po najechaniu
  wskaźnikiem mówi dlaczego; etykiety „Tylko do użytku osobistego” obok niego już nie ma.
* **Instalacja modułu nie zatrzymuje aplikacji:** silnik mowy działa dalej, gdy moduł się instaluje, więc można usuwać
  nagrania i tworzyć mowę; uruchamia się ponownie, gdy instalacja i bieżąca praca się skończą.
* **Bez drugiej propozycji instalacji:** po instalacji modułu ekrany nie proponują już przez kilka sekund zainstalowania
  go ponownie.
* **Poprawny postęp pobierania:** pobieranie modelu liczy tylko własne pliki, więc zapisy innych programów na dysk już
  go nie zawyżają, a pasek nie zatrzymuje się na 97%.

## 0.13.2

* **Tekst licencji wersji z Mac App Store:** wskazuje teraz Vadyma Hevlicha, który publikuje Mimvox w App Store, jako
  tego, kto udziela tam licencji. Nic poza tym się nie zmienia, także w pozostałych wersjach.

## 0.13.1

* **Tworzenie głosów z VoxCPM2 w znacznie większej liczbie języków:** gdy zainstalowany jest też dots.tts, głos opisany
  modelowi VoxCPM2 mówi również na przykład po ukraińsku, czesku i rumuńsku, z wymową rodzimego użytkownika języka.
  Działa to też w trybie komercyjnym.
* **Lista języków na karcie Tworzenie mówi więcej:** pokazuje, jak wyraźnie brzmi każdy język i czy wymaga dots.tts. Gdy
  wybierzesz taki język albo model, który nie jest zainstalowany, karta zaproponuje instalację.
* **dots.tts tworzy znacznie mniej niemych nagrań:** co jakiś czas zamiast zdania zwracał kilka sekund ciszy.
* **Komunikat o API pasuje do trybu:** gdy włączasz API w trybie komercyjnym, nie ma już w nim informacji, że użytek
  komercyjny jest zabroniony.
* **Głos w jednym pliku:** **Zapisz do pliku…** przy głosie zapisuje go razem z nagraniami referencyjnymi i wytrenowanym
  modelem jako jeden plik `.mimvoice`. Na innym komputerze otworzysz go przez **Importuj model głosu…** > **Otwórz plik
  głosu…**.

## 0.13.0

* **Podpowiedź o akcencie dla rosyjskiego:** gdy w **Styl** > **Język** wybrany jest rosyjski, „Mowa” i „Książka”
  podpowiadają, jak zaznaczyć akcent w słowie: + przed akcentowaną samogłoską, np. м+ука.
* **Własny znak Mimvox w dźwięku:** wygenerowana mowa zawiera teraz bardzo małe zmiany głośności zamiast znaku wodnego
  Perth firmy Resemble AI, aby Mimvox mógł rozpoznać własną mowę. Mowa z Chatterbox nadal ma także Perth.
* **Sprawdzanie pliku:** **Ustawienia** > **Sprawdź plik** szuka tego znaku w dźwięku pliku audio lub wideo i mówi,
  gdzie go słychać. Działa bez internetu. Pliki utworzone w wersji 0.12.3 lub starszej nie mają znaku, który da się
  odczytać.
* **Licencja na użytek komercyjny:** nowy przełącznik **Osobisty** / **Komercyjny** u góry okna pozwala sprzedawać to,
  co tworzysz, z licencją kupowaną raz: [licencja komercyjna](https://hevlich.com/mimvox/commercial). Tryb komercyjny
  wyszarza OmniVoice, zaprojektowane nim głosy i dokładny akcent ukraiński oraz zapisuje numer licencji w mowie, którą
  tworzysz w tym trybie. Tryb osobisty pozostaje bezpłatny. Tryb komercyjny wymaga modelu głosu, którego wolno używać
  komercyjnie, na przykład ZONOS3-Mini (2,7 GB): zainstaluj go wcześniej, jeśli masz tylko OmniVoice.
* **Licencja komercyjna z `mimvox-server`:** `mimvox-server licence` wczytuje licencję, wybiera tryb i pokazuje stan.
  Gdy wybrany jest tryb komercyjny, serwer nie uruchamia się bez ważnej licencji.
* **Mała karta o licencji:** bez licencji aplikacja pokazuje ją w rogu najwyżej raz dziennie, 5–10 minut po uruchomieniu
  i nigdy podczas pracy. **Nie pokazuj więcej** usuwa ją na stałe.

### Ważne zmiany

* **Starsze wersje:** okno aktualizacji nie oferuje już wersji wcześniejszych niż ta. Nie znają one trybów Osobistego
  i Komercyjnego ani licencji. Pozostają na [stronie wydań](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini mówi wyraźnie na Macu:** na Apple Silicon mówił głównie bez sensu i zajmowało mu to minuty. Teraz działa
  tam na procesorze, który dla tego modelu jest kilka razy szybszy niż GPU Maca.
* **Liczby, daty i godziny są czytane poprawnie:** w większości języków liczba przed nowym zdaniem była przecinana na
  dwie części („2026. Potem” brzmiało jak „dwieście dwa, 6”), podobnie jak daty w rodzaju `28. října` i `28. Oktober`.
  Daty (`28.10.2026`), godziny (`17:45`), duże liczby (`1.250.000`) i zakresy (`10–20`) są teraz czytane tak, jak mówią
  ludzie, w 39 językach, w których Mimvox zamienia liczby na słowa.
* **Czeskie jednostki i skróty są czytane w całości:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` i `ul.` były
  literowane albo brzmiały jak szum. Teraz są czytane jako słowa we właściwej formie, podobnie jak `2 knihy` („dvě
  knihy”), `do 5 km` i `Karel IV.`.
* **Aplikacja po czesku:** każdy ekran, komunikaty silnika mowy, informacje o wydaniu i README. W czeskim systemie ten
  język jest wybierany przy pierwszym uruchomieniu; przełącza na niego flaga na górnym pasku.
* **Trenowanie głosu używa GPU Intel także bez gita:** instalacja mogła przygotować je dla GPU Intel tylko na komputerze
  z gitem, a na innych działało na procesorze. Zainstalowany już Mimvox na komputerze z GPU Intel poprosi o ponowne
  uruchomienie instalacji. Gdy GPU nie może wykonać kroku trenowania, kontynuuje go procesor. Trenowanie na GPU Intel
  jest też teraz szybsze i zajmuje mniej pamięci.

## 0.12.2

* **Bez fałszywych błędów podczas instalacji modułu:** każda karta podawała, że silnik nie działa, i kazała nacisnąć
  **Ponów**, choć tego przycisku nie było na ekranie. Teraz aplikacja informuje, że trwa instalacja, a silnik sam
  uruchomi się ponownie.
* **ZONOS3-Mini wypowiada krótkie kwestie tylko raz:** kwestia z 3–5 słów była często powtarzana lub kończyła się
  bełkotem, najczęściej z amerykańskim akcentem.
* **Znaczniki stylu ZONOS3-Mini działają po angielsku:** konwerter akcentu usuwał `[whisper]`, `[shout]`, `[sad]`,
  `[happy]` i `[angry]`. ZONOS3-Mini bierze z próbki tylko barwę głosu, więc teraz mówi bez tego konwertera, a wybór
  **Akcent** nie jest dla niego pokazywany.
* **Konwersja głosu działa z niewytrenowanym głosem:** plik jest konwertowany na podstawie krótkiej próbki głosu,
  konwerterem z modułu **Rodzimy akcent**. Wytrenowany głos nadal używa własnego modelu i jest bardziej podobny, dlatego
  tryb zaleca trening i ma do niego przycisk.
* **Ustawienia API są w pełni przetłumaczone:** przycisk obok portu (**Zastosuj**) i komunikaty o tym, dlaczego API nie
  może się uruchomić, pozostawały po angielsku w każdym języku.
* **ZONOS3-Mini niczego nie pomija i naprawdę krzyczy:** przy niektórych głosach zamiast zdania czasem była cisza, a
  kwestia z jednego lub dwóch słów często kończyła się bełkotem. Każdy znacznik stylu brzmi teraz inaczej: `[whisper]`
  to prawdziwy szept, `[sad]` jest niższy, wolniejszy i cichszy, `[happy]` i `[angry]` już nie krzyczą, a `[shout]`
  krzyczy.
* **Komunikaty o brakującym elemencie mówią, co zrobić w aplikacji:** przy tłumaczeniu, usuwaniu muzyki i rodzimym
  akcencie wskazywały instalację lub jej skrypty. Teraz kierują do **Ustawienia** > **Moduły**.
* **Rodzimy akcent zajmuje o połowę mniej miejsca:** moduł ma teraz 1,1 GB zamiast 2 GB. Używa konwertera głosu z
  Chatterbox zamiast Seed-VC i dzieli jego plik z modułem **Chatterbox**. Po aktualizacji aplikacja raz poprosi o
  uruchomienie instalacji, która potem usunie stary konwerter.
* **ffmpeg instaluje się niezawodnie:** instalacja w systemach Windows i Linux mogła zakończyć się błędem „HTTP Error
  404”, gdy na serwerze podmieniano najnowszą kompilację ffmpeg. Teraz pobiera jedną stałą kompilację, ffmpeg 9.1, i
  sprawdza plik przed użyciem.

## 0.12.1

* **Instalacja modelu nie wygląda już na zawieszoną:** w 0.12.0 postęp zatrzymywał się na 1,3 GB, choć pobieranie
  trwało. Teraz instalator przed pobraniem pyta serwery o rzeczywisty rozmiar, a aplikacja pokazuje, który model
  instaluje. Po **Anuluj** następna próba liczy tylko to, co zostało.
* **Rzeczywiste rozmiary modułów:** rozmiar obok każdego modułu to teraz to, co komputer musi jeszcze pobrać (według
  serwerów), albo miejsce, które zwolni usunięcie modułu. Wcześniej aplikacja pokazywała stałe liczby.

## 0.12.0

* **Dwa kolejne modele klonowania głosu:** ZONOS3-Mini (3,7 GB, 43 języki) jest szybszy niż OmniVoice i stosuje się
  do `[whisper]`, `[shout]`, `[sad]`, `[happy]` i `[angry]`. dots.tts (6,6 GB, 52 języki) jest około 2 razy wolniejszy.
  Oba działają na karcie graficznej i na procesorze. Zainstalujesz je w **Ustawienia** > **Moduły**.
* **Mimvox w Dockerze:** obraz `ghcr.io/tarpetos/mimvox` uruchamia lokalne API i serwer MCP bez okna, na karcie NVIDIA
  albo na procesorze, z modelami w wolumenie.
* **Konfiguracja serwera bez ekranu:** pakiet dla Linuksa można teraz skonfigurować z terminala, jak opisuje [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); wcześniej konfiguracja zatrzymywała
  się, bo nie znajdowała uv. Uruchomiony bez ekranu `mimvox` mówi o tym, zamiast ulegać awarii, a `mimvox --version`
  wypisuje wersję.
* **Aktualizacje pakietu .deb:** instalacja z `.deb` aktualizuje się teraz tak jak pozostałe. **Aktualizuj** w aplikacji
  instaluje nową wersję bez hasła, przynosi ją też `apt upgrade`. W tym celu pakiet dodaje własne podpisane źródło
  pakietów; obecną wersję trzeba ostatni raz zaktualizować ręcznie.
* **Karty przełączają się od razu:** przejście między Głos, Mowa, Montaż i Tworzenie nie używa już przenikania, które na
  ekranie 4K było powolne i szarpane.
* **Usuwanie bez przeskoku:** po usunięciu głosu albo ujęcia w karcie Tworzenie reszta listy przesuwa się na swoje
  miejsce, a aktywny staje się następny głos z listy. Przyciski odtwarzania ujęć mają obrys.
* **MP3, MP4 i inne formaty otwierają się na Macu:** Mimvox nie znajdował tam ffmpeg, nawet tego z Homebrew, i odrzucał
  wszystko oprócz WAV, FLAC, OGG i AIFF. Instalacja dodaje teraz własną kopię, a aplikacja, która jej nie ma, prosi o
  ponowne uruchomienie instalacji. Przy odrzuconym pliku widać formaty, które działają na Twoim komputerze
  ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Lepsze tłumaczenie w Montażu:** „Tłumaczenie i dubbing” używa teraz Hy-MT3 (Apache-2.0) zamiast NLLB-200. Prawie
  nigdy nie gubi zdań i w większości języków jest dokładniejsze. Następna aktualizacja pobierze nowy model (1,4 GB, z
  lepszym tłumaczeniem dodatkowo 5,1 GB) i usunie stare. Bośniacki jest tłumaczony jako chorwacki.
* **Trzy nowe języki:** Mimvox mówi w gudżarati, orija i po macedońsku, z OmniVoice lub dots.tts, i ma teksty do
  czytania przy nagrywaniu głosu w tych językach.
* **Wszystkie języki bez OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini i dots.tts mówią razem we wszystkich 70
  językach. [Jak wyraźnie każdy model mówi w każdym języku](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Poprawne transkrypcje w 19 kolejnych językach:** opcjonalny moduł Omnilingual ASR (3,9 GB) poprawnie zapisuje
  gruziński, birmański, khmerski, laotański, hebrajski, bengalski, malajalam i 12 innych języków, w których Whisper się
  myli: słowa w próbce głosu, z której głos jest kopiowany, i transkrypcje w **Montażu**. Aplikacja proponuje go tam,
  gdzie wybrano taki język, i jest w **Ustawienia** > **Moduły**.
* **API i asystenci AI mogą więcej:** narzędzia MCP przyjmują opcje mówienia z aplikacji (jakość, ekspresja, wierność
  głosu, rodzimy akcent amerykański, dokładny akcent ukraiński) oraz model i tłumacz w `dub_video`, które teraz
  dubbinguje też pliki audio. Nowe narzędzia dają głosowi próbkę dla każdego języka (`voice_sample`) oraz dodają
  rozdziały do książki, czytają je ponownie lub zmieniają jej ustawienia (`manage_book`); `voice_recordings` usuwa szum
  z nagrania. API zgodne z OpenAI pokazuje tylko zainstalowane modele, przyjmuje te same opcje i zapisuje mowę przez
  `/v1/audio/transcriptions`.
* **Chatterbox kończy zdania:** ucinał dłuższe zdania po chińsku, japońsku i koreańsku.
* **Rodzimy akcent nie jest już głośniejszy niż Twoje nagranie:** był głośniejszy nawet o 6 dB, a najgłośniejsze dźwięki
  były obcinane.
* **Czystsze usuwanie muzyki:** Montaż i próbki referencyjne oddzielają teraz głos od muzyki za pomocą Mel-Band RoFormer
  zamiast Hybrid Demucs. Czystsze są i głos, i tło. Trwa to dłużej: 10 minut dźwięku zajmuje około 20 sekund na RTX
  4070, a bez karty graficznej ponad 20 minut. Następna aktualizacja pobierze nowy model (0,9 GB) i usunie stary.
* **Auto wybiera najwyraźniejszy model:** w „Mowie”, „Książce” i „Montażu” **Auto** bierze zainstalowany model, który
  według naszych pomiarów mówi w danym języku najwyraźniej, a nie pierwszy z listy. Wybierz model po nazwie, aby zawsze
  używać właśnie jego.
* **Równe wiersze w „Książce”:** wiersz o dzieleniu długich rozdziałów i wiersz o liście oczekujących są teraz pośrodku
  między liniami.
* **Czytelniejsza lista książek:** książka zatrzymana, zanim cokolwiek przeczytano, pokazuje teraz „jeszcze
  nieprzeczytana” zamiast „0 s”, a wiersz nie łamie się już między liczbą a jednostką.
* **Jakość i szybkość każdego modelu:** menu „Model” pokazuje, jak wyraźnie każdy model mówi w wybranym języku
  (**Dobra**, **Średnia** lub **Słaba**) i jak jest szybki, a lista języków w „Mowie” i „Montażu” pokazuje wyraźność
  każdego języka. Zatrzymaj wskaźnik na oznaczeniu, aby zobaczyć, co znaczy. Wszystko pochodzi z naszych pomiarów.

## 0.11.1

* **Instalacja w openSUSE i innych systemach Linux, które trzymają certyfikaty gdzie indziej niż Ubuntu:** AppImage
  pobiera modele; wcześniej każde pobieranie kończyło się błędem `FileNotFoundError`.
* **Lokalne API i MCP znów nadążają za aplikacją:** błędy podają swój `reason` (na przykład `loading` lub
  `path.denied`), opis API pod `/docs` obejmuje karty graficzne AMD i Intel, wszystkie komponenty oraz ustawienia, z
  którymi książka jest czytana dalej, a asystenci AI znają każdą metodę silnika.

## 0.11.0

* **Lepsze usuwanie szumu działa tylko na karcie graficznej:** nagranie czyszczone podczas trenowania głosu albo gdy na
  karcie brakowało miejsca trafiało do Inworld Voice Isolator na procesorze, który działał dłużej, niż czeka silnik
  (dziesiątki minut na minutę mowy z kompilacją AMD), i kończył się błędem. Teraz taką kopię robi wbudowane usuwanie
  szumu w kilka sekund, a komputer bez karty graficznej nie instaluje już tego modułu.
* **Karty AMD w Windows:** karty Radeon RX 6000 i nowsze uruchamiają Mimvox na karcie graficznej w Windows, z kompilacją
  PyTorch dla ROCm od AMD. Instalacja skonfigurowana na procesor przechodzi na kartę przy następnej aktualizacji.
* **Karty Intel, nowość jeszcze nietestowana na prawdziwym sprzęcie:** karty Intel Arc i procesory Core Ultra z grafiką
  Arc uruchamiają Mimvox na karcie graficznej w Windows i Linux. Jeśli masz taką, napisz, jak poszło, w
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **Instalator przyjmuje `--backend cuda|rocm|xpu|cpu`** dla karty, której sam nie znajduje.
* **Moduł zatrzymany w połowie instaluje się przy następnej próbie:** gdy dodawanie Trenowania głosu lub Rodzimego
  akcentu zatrzymało się podczas rozpakowywania plików (Anuluj, zamknięta aplikacja, awaria), każda kolejna próba
  kończyła się błędem w sekundę, a aplikacja pokazywała tylko „podczas instalacji coś poszło nie tak”. Teraz instalator
  kończy moduł na tym, co zostało.
* **Moduły instalują się, gdy w PATH pierwszy jest inny git:** w Windows dodawanie Trenowania głosu lub Rodzimego
  akcentu od razu kończyło się błędem, gdy git innego programu (np. devkitPro) był w `PATH` przed Git for Windows i nie
  mógł sprawdzić certyfikatu GitHub. Teraz, gdy git nie może pobrać kodu źródłowego modułu, instalator pobiera go jako
  archiwum.
* **Instalacja zapisuje dziennik:** wszystko, co instalacja wypisuje podczas instalowania, aktualizowania lub
  przenoszenia folderu danych, trafia teraz do `logs/setup.log` w folderze danych (do folderu ustawień Mimvox, gdy
  folderu danych nie można użyć), a nieudana instalacja lub moduł pokazuje przycisk Otwórz dziennik, aby można było
  przeczytać przyczynę.
* **Odinstalowanie usuwa folder danych z nieangielską nazwą lub długą ścieżką:** w systemie Windows usunięcie silnika
  mowy z modelami albo wszystkiego nie ruszało folderu danych, gdy jego ścieżka zawierała litery takie jak cyrylica
  (`D:\Мої голоси\дані`) lub miała ponad 260 znaków, więc na dysku zostawały dziesiątki gigabajtów.
* **Aktualizacje w folderze danych z `:` w ścieżce:** w systemach Linux i macOS aplikacja nie mogła zaktualizować
  instalacji, której folder danych ma `:` w ścieżce (np. `~/old:install`): instalator od razu się zatrzymywał, a
  aplikacja pokazywała tylko ogólny błąd. Teraz aplikacja aktualizuje taką instalację tak samo jak `setup.sh`.
* **Ścieżki sprawdza system:** plik, folder lub nazwa pliku, których nie da się użyć (folder tam, gdzie potrzebny jest
  plik, nazwa, którą Windows by zmienił, na przykład z kropką na końcu, ścieżka za długa dla Windows, folder, którego
  nie ma), są teraz odrzucane zrozumiałym zdaniem zamiast błędu technicznego, awarii lub pliku zapisanego w innym
  folderze.
* **`MIMVOX_FFMPEG` i `MIMVOX_UV` są ścisłe:** gdy jedna z nich jest ustawiona i nie wskazuje żadnego ffmpeg lub uv,
  Mimvox mówi o tym i się nie uruchamia, zamiast po cichu użyć innej kopii; pozostałe ustawienia folderów i plików
  `MIMVOX_*` są sprawdzane tak samo.
* **Uszkodzony zapis miejsca instalacji otwiera ekran startowy:** gdy `location.toml`, który zapisuje, gdzie
  zainstalowano Mimvox, nie daje się odczytać lub wskazuje folder, którego nie da się użyć, aplikacja otwiera ekran
  startowy z ostrzeżeniem, by ponownie wybrać miejsce instalacji, a instalacja się zatrzymuje, zamiast żeby obie brały
  folder domyślny.
* **Ścieżki docierają do innych programów bez zmian:** ffmpeg, uv, silnik i menedżer plików dostają ścieżkę, którą
  czytają jako ten sam plik; Twoje własne wpisy `PATH` i `PYTHONPATH` pozostają bez zmian; przenoszenie danych, usuwanie
  środowiska i odinstalowanie działają w folderach głębszych niż 260 znaków. Folder, którego nazwa zawiera `;` (Windows)
  lub `:` (Linux, macOS), jest przy wyborze odrzucany jednym zdaniem, bo programy w nim nie zostałyby znalezione. Folder
  danych dostępny przez dowiązanie (symlink) da się teraz przenieść jak każdy inny, a nieudane przeniesienie zostawia
  Mimvox przy starym folderze.
* **Pełny dysk, zajęty plik lub zaginiony folder danych są jasno opisane:** gdy dysk się zapełni, inny program trzyma
  plik, folder jest tylko do odczytu albo dysk folderu danych zniknie w trakcie pracy Mimvox, aplikacja mówi o tym
  jasnym zdaniem zamiast „Coś poszło nie tak”, a przerwany wynik, eksport czy napisy nie zostają, jakby były gotowe.
  Eksport do WAV na pełny dysk zachowuje plik, który już tam był, a gdy ustawień nie da się zapisać (pełny dysk, dysk
  tylko do odczytu), aplikacja mówi o tym ostrzeżeniem, a poprzednie ustawienia zostają bez zmian.
* **Zatrzymane przenoszenie danych można uruchomić ponownie:** przenoszenie folderu danych, które stanie przez pełny
  dysk albo zostanie zatrzymane, kończy się po ponownym uruchomieniu i żaden plik środowiska nie zostaje ucięty;
  usuwanie części na dysku tylko do odczytu kończy się komunikatem zamiast błędu technicznego.
* **Głos, którego usuwanie się zatrzymało, zostaje na liście:** gdy inny program trzyma plik głosu, który usuwasz, głos
  zostaje na liście, a aplikacja mówi dlaczego, dopóki nie da się go usunąć.
* **Pliki wskazane przez silnik też są sprawdzane:** wynik lub inny plik z odpowiedzi silnika jest sprawdzany przez
  system, zanim aplikacja go użyje, a taki, którego nie da się użyć, jest odrzucany ze zdaniem wyjaśnienia.

## 0.10.5

* **uv 0.13.13:** instalatory oraz `setup.sh` / `setup.cmd` zawierają teraz uv 0.13.13 zamiast 0.12.18, ostatniej wersji
  starszej linii, która w niektórych argumentach wciąż ucinała ścieżki ze spacjami.
* **Miejsce instalacji w Windows:** folder danych, którego ścieżka jest za długa dla Windows (ponad 80 znaków przy
  wyłączonych długich ścieżkach), jest od razu odrzucany z jasnym wyjaśnieniem, zamiast przerywać instalację w połowie;
  cudzysłowy wokół wklejonej lokalizacji są usuwane, a aplikacja uruchamia silnik także z folderu, którego ścieżka
  zawiera `;`.
* **Długie książki nie zajmują już całej pamięci:** niesłyszalny znak wodny zatrzymywał około 20 MB pamięci na każdy
  oznaczony fragment mowy, więc długa książka mogła w kilka godzin zapełnić całą pamięć komputera; w Windows pulpit mógł
  przestać odpowiadać. Teraz znak wodny zajmuje mniej niż 1 GB, niezależnie od długości książki.
* **Ochrona pamięci w Windows liczy tylko plik stronicowania, który Windows naprawdę może powiększyć:** zakładała, że
  plik stronicowania zarządzany przez Windows może urosnąć do trzykrotności RAM, ale Windows zatrzymuje go na jednej
  ósmej dysku, więc ochrona mogła pozwolić Mimvox użyć więcej pamięci, niż miał komputer.

## 0.10.4

* **Instalacja znów działa w systemie Windows:** w wersjach 0.10.2 i 0.10.3 zainstalowana aplikacja nie mogła
  zainstalować silnika mowy ani modeli głosu w systemie Windows („invalid value ... for '--constraints'”). Aplikacja
  przekazywała instalacji swój folder w długiej postaci Windows `\\?\D:\...`, którą instalacja zamieniała na błędny
  adres pliku. Linux i macOS nie były objęte problemem.
* **Informacja o liście oczekujących pokazuje się od razu przy długiej książce:** Książka pokazywała informację o
  szybszym czytaniu w chmurze dopiero wtedy, gdy znany był czas tworzenia, więc na Macu i przy modelach bez szacunku
  szybkości pojawiała się dopiero po pierwszym rozdziale. Dopóki szybkość nie jest znana, pojawia się teraz, gdy książka
  jest długa dla każdej szybkości, jaką komputer może osiągnąć: ponad pół godziny audio na Macu lub procesorze, ponad
  pięć godzin na karcie graficznej. Czas tworzenia nadal pojawia się dopiero wtedy, gdy jest znany.

## 0.10.3

* **Czas tworzenia książki znów się zgadza:** wersja 0.10.2 zapamiętywała jedną zmierzoną szybkość dla wszystkich
  sposobów czytania, więc po ukraińskiej książce przeczytanej przez HolosTTS, około 50 razy szybciej niż w czasie
  rzeczywistym, angielska książka czytana przez OmniVoice pokazywała minuty zamiast godzin. Zmierzona szybkość
  obowiązuje teraz tylko dla tego samego modelu, jakości, głosu, języka i liczby głosów; przy innych ustawieniach
  „Książka” pokazuje szacunek na podstawie karty graficznej, dopóki nie zostanie przeczytany jeden rozdział. Gdy nie
  wybrano żadnego rozdziału, nie pokazuje czasu.
* **Ponowne uruchomienie po aktualizacji:** wpis AppImage w menu wskazuje nową wersję, gdy tylko zostanie zainstalowana,
  także gdy aktualizacja instaluje się przy zamykaniu, a ponownie uruchomiona aplikacja czeka, aż stara się zamknie,
  zamiast czasem się nie otwierać.

## 0.10.2

* **Instalacja działa w folderach ze spacjami:** instalowanie silnika mowy i modeli głosu kończyło się błędem
  „File not found”, gdy Mimvox lub jego folder danych leżał w ścieżce ze spacją, na przykład `D:\Program Files`.
  Naprawione w systemach Windows, macOS i Linux.
* **Inne ścieżki z nietypowymi znakami:** zdjęcia z `%` w nazwie pliku lub folderu są teraz wyświetlane i trafiają do
  filmów; **Pokaż w folderze** na Windowsie zaznacza plik także wtedy, gdy jego ścieżka zawiera spacje lub przecinki;
  deinstalator znajduje folder danych z literami spoza ASCII, na przykład `D:\Тарас\mimvox`; głosy postaci też
  uruchamiają się z takich folderów; wpis AppImage w menu Linuksa uruchamia aplikację, nawet gdy nazwa folderu
  domowego zawiera `%`.
* **ffmpeg na Linuksie pochodzi z GitHuba:** gdy ffmpeg nie jest zainstalowany, instalacja pobiera jego przenośną
  wersję. Strona, z której pochodziła, często nie odpowiadała na czas, więc ten krok kończył się błędem; teraz
  instalacja bierze te same wersje co na Windowsie.
* **Ile potrwa zadanie, jeszcze przed startem:** „Książka” pokazuje czas tworzenia wybranych rozdziałów, najpierw na
  podstawie karty graficznej lub procesora, a gdy jeden rozdział zostanie przeczytany, na podstawie rzeczywistej
  szybkości tego komputera. „Mowa” pokazuje go obok liczby słów, gdy mowy jest więcej niż na minutę, „Trening” mówi,
  ile trwał trening na tym komputerze, a „Montaż” podaje go przed dubbingiem na podstawie wcześniejszych wyników.
* **Lista oczekujących na planowaną jednorazową licencję:** „Książka” (przy pracy dłuższej niż 30 minut), „Trening” i
  komunikat „Nie znaleziono GPU” mają wiersz z przyciskiem **Dołącz do listy oczekujących**, który otwiera stronę
  internetową; sama aplikacja niczego nie wysyła. **Nie pokazuj więcej** ukrywa ten wiersz na stałe. Sam Mimvox
  pozostaje darmowy.
* **OmniVoice mówi w sześciu kolejnych językach:** hebrajskim, malajskim, tagalskim, khmerskim, laotańskim i
  birmańskim, więc działają one bez VoxCPM2 i Chatterboxa. Gdy VoxCPM2 jest zainstalowany, Auto i „Tworzenie” nadal
  wybierają go dla hebrajskiego, khmerskiego, laotańskiego i birmańskiego, bo w tych językach mówi wyraźniej.
* **Informacje o wydaniu też zmieniają język razem z aplikacją:** okno Aktualizacje aż do ponownego uruchomienia
  pokazywało informacje w języku, w którym aplikacja wystartowała. Tytuły w odtwarzaczu, uwagi do nagrań, komunikaty
  instalacji i treningu oraz błąd portu API też zmieniają się teraz od razu.

## 0.10.1

* **Usuwanie szumu tła z nagranego ujęcia:** zapisane ujęcie ma obok **Odtwórz** przełącznik **Oryginał | Bez szumu**.
  **Bez szumu** używa do treningu, klipu referencyjnego i „Mowy” kopii bez szumu tła; **Oryginał** przywraca nagranie
  bez zmian. Szum jest usuwany już w trakcie nagrywania (DPDFNet2 od Ceva, oparty na DeepFilterNet, model o rozmiarze
  10 MB działający na procesorze), więc kopia jest gotowa, gdy tylko zatrzymasz nagrywanie, nawet na komputerze bez
  karty graficznej. Po przełączeniu w trakcie odtwarzania ujęcia dźwięk gra dalej od tego samego miejsca, więc łatwo
  porównać obie wersje. Opcjonalna część **Lepsze usuwanie szumu** na ekranie „Ustawienia” > „Moduły” daje czystsze
  kopie (Inworld Voice Isolator), tworzone przy pierwszym naciśnięciu **Bez szumu**. Ta wersja wymaga aktualizacji
  komponentów.
  Na macOS 13 działa tylko **Lepsze usuwanie szumu**, bo DPDFNet2 wymaga macOS 14.
* **Wygenerowana mowa jest oznaczona jako stworzona przez AI:** cała mowa tworzona w „Mowie”, „Książce”, „Montażu” i
  „Tworzeniu” (także przez API i MCP) zawiera niesłyszalny znak wodny (Perth od Resemble AI), a jej pliki tag
  „AI-generated with Mimvox”, który zostaje w eksportach i filmach.
* **Trening nie jest już zatrzymywany z braku pamięci, gdy jest jej dużo:** na Linuksie krótki przestój, na przykład gdy
  trening zapisuje postęp, był uznawany za brak pamięci, nawet gdy większość RAM była wolna. Teraz Mimvox zatrzymuje
  model tylko wtedy, gdy komputer musi też wczytywać pamięć z powrotem z dysku.
* **OmniVoice może użyć nowego głosu na kartach takich jak GTX 1650:** sprawdzanie nowego klipu referencyjnego kończyło
  się tam błędem, bo wagi modelu Whisper w połowicznej precyzji dają na takich kartach nieprawidłowe wyniki. Teraz
  Whisper uruchamia się ponownie w pełnej precyzji i zostaje przy niej do końca sesji.
* **MCP wymienia modele:** nowe narzędzie `list_models` podaje każdy zainstalowany model klonowania głosu z jego
  językami i znacznikami mowy, których używa. Narzędzia do książek i „Ponownego odczytania” informują, że znaczniki
  działają też w nich, a Redub narzędzia nazywają teraz tak jak aplikacja: Edit („Montaż”).
* **Zmiana języka aplikacji od razu zmienia wszystkie teksty:** karty nagrywania wczytują się ponownie w nowym języku,
  stare wiersze błędów znikają, a kroki instalacji pokazują swoje nazwy w nowym języku.
* **Auto wróciło na listę modeli w „Mowie” dla ukraińskiego:** z zainstalowanym HolosTTS lista pokazywała HolosTTS, ale
  nie Auto.
* **Teksty trzymają się z dala od krawędzi:** część nagrania z dwuwierszowym tytułem ma odstęp u góry i u dołu, a
  przycisk eksportu na karcie „Wyniki” w „Mowie” zostaje wewnątrz karty w każdym języku.

## 0.10.0

* **Aplikacja w 15 językach:** przycisk z flagą na górnym pasku wybiera język: angielski, ukraiński, rosyjski,
  niemiecki, francuski, hiszpański, włoski, japoński, chiński uproszczony, portugalski brazylijski, koreański, hindi,
  turecki, polski i indonezyjski. Przy pierwszym uruchomieniu wybierany jest język systemu. Stosuje się do niego każdy
  ekran: instalacja, Głos, Mowa, Książka, Montaż, Tworzenie, Ustawienia, odtwarzacz, aktualizacje, okna wyboru plików,
  komunikaty o błędach i własne komunikaty silnika mowy (błędy, kroki instalacji, uwagi do nagrań, poziomy czytania i
  zestawy). Opisy dla VoxCPM2 na ekranie „Tworzenie” zostają po angielsku, bo czyta je model. Klienci API i MCP
  dostają angielski, chyba że poproszą o inny język przez `engine.language`.
* **Informacje o wydaniu w twoim języku:** okno Aktualizacje i propozycja aktualizacji pokazują informacje o każdej
  wersji w języku aplikacji.
* **Przetłumaczony wpis w menu i pytanie o mikrofon:** wpis aplikacji w menu Linuksa i pytanie macOS o dostęp do
  mikrofonu są w języku systemu, w tych samych 15 językach.
* **README w 15 językach,** każde z własnymi przyciskami pobierania; pasek języków pod tytułem przełącza między nimi.
* **Każdy tekst mieści się w najmniejszym oknie:** we wszystkich 15 językach przy 1040×620 tytuły trybów w „Montażu”
  zawijają się do dwóch wierszy zamiast wchodzić na następną kartę, „Książka” trzyma przyciski „Czytaj książkę”
  i „Wstrzymaj” w widoku (część z głosami się przewija), menu języków przewija się zamiast wychodzić poza okno, menu
  eksportu pokazuje wszystkie ustawienia zdjęć, a teksty, które były ucinane „…”, teraz się zawijają. Test sprawdza
  każdy ekran w każdym języku w tym rozmiarze.
* **Znaczniki mowy dla każdego modelu:** wpisz `[laugh]`, `[sigh]`, `[oh]`, `[ah]` lub `[hmm]`, aby dodać dźwięk,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` lub `[angry]`, aby przeczytać resztę zdania w tym stylu, oraz `[slow]`
  lub `[fast]`, aby ustawić jej tempo. Przycisk **Znaczniki** w „Mowie” wstawia je i mówi, których grup wybrany model
  nie używa i który model ich używa; są podświetlane w tekście, a wiersz pod nim wymienia znaczniki, które model
  pomija. Te same znaczniki działają w „Książce”, „Montażu”, API i MCP
  ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Przewodnik w „Mowie”:** **Jak działają znaczniki** na liście znaczników wyjaśnia znaczniki, akcent wyrazowy (`+`
  przed akcentowaną samogłoską) i fonemy OmniVoice, z przykładem każdego z nich; jego strzałka wraca do listy. Liczba
  słów i długość nagrania przeszły do wiersza pod polem tekstowym, a **Otwórz plik tekstowy** stało się ikoną, więc
  wiersz nad tekstem mieści się w każdym języku.
* **„Mowa” zauważa tekst w innym języku:** gdy tekst wygląda na napisany w innym języku niż wybrany, wiersz pod
  **Język** o tym mówi, a **Przełącz** wybiera język tekstu.
* **Cztery zakładki:** Głos (Nagrywanie i Trening za przełącznikiem „1 Nagrywanie | 2 Trening”, postęp treningu na
  zakładce), Mowa, Montaż (wcześniej Redub), Tworzenie; zakładki są tak szerokie jak ich nazwy w każdym języku.
* **Wideo odtwarza się na pasku odtwarzacza:** jego obraz jest miniaturą obok tytułu na każdym ekranie. Kliknięcie
  pokazuje go w powiększeniu, gdzie kliknięcie wstrzymuje lub wznawia odtwarzanie; Esc, kliknięcie obok lub inna
  zakładka odkłada go z powrotem. Dwuklik (lub przycisk pełnego ekranu) pokazuje sam obraz na całym ekranie; Esc
  zamyka pełny ekran.
* **Głośność na pasku odtwarzacza:** suwak i przycisk wyciszenia; poziom zostaje zapamiętany do następnego
  uruchomienia.
* **Komunikaty nie zasłaniają już przycisków:** komunikat pojawia się teraz pod górnym paskiem; wcześniej przez kilka
  sekund zasłaniał „Generuj” i inne przyciski na dole ekranu.
* **Montaż bez głosu:** wiersz z prośbą o dodanie głosu zawija się, zamiast wchodzić pod główny przycisk.
* **Tryb Książka działa szybko także przy długich książkach:** budowane są tylko rozdziały blisko widocznej części
  listy, a hasze rozdziałów przeczytanej książki nie są już liczone od nowa przy każdym odrysowaniu. Przy książce
  z 46 rozdziałami odrysowanie „Mowy” trwa 0,85 ms zamiast od 1,3 do 2,1 ms, a ruch wskaźnika nad nią 0,35 ms na
  klatkę zamiast 0,5. Wersje deweloperskie kompilują zależności z optymalizacją, dzięki czemu są około trzy razy
  szybsze.
* **Zajęty Mac uruchamia modele, zamiast je zatrzymywać:** przy wielu otwartych programach macOS podczas ładowania
  modelu przenosi ich nieużywaną pamięć do swapu, a Mimvox z tego powodu zatrzymywał OmniVoice przy 30% dostępnej
  pamięci RAM, więc nic nie mogło mówić. Teraz model jest zatrzymywany dopiero wtedy, gdy Mac wczytuje pamięć z
  powrotem ze swapu, czyli gdy zaczyna zwalniać. Na Macu z 24 GB z otwartymi programami Chrome, Telegram i Cursor
  OmniVoice znów mówi; obok programu, który trzyma zajęte 13 GB, nadal zostaje zatrzymany w ciągu sekundy.
