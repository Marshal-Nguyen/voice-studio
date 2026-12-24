<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <strong>🇵🇱 Polski</strong> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-pl.svg?label=wersja" alt="Najnowsze wydanie"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI ostatniego scalonego pull requesta"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-pl.svg?label=pobrania" alt="Pobrania"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-pl.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-pl.svg" alt="strona: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Czat na Discordzie"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-pl-pl.svg" alt="Pobierz na Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-pl-pl.svg" alt="Pobierz na macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-pl-pl.svg" alt="Pobierz na Linux" height="48"></a>
  </p>
  <p><strong>Sklonuj własny głos na własnym komputerze, a potem wpisz tekst w jednym z 70 języków i posłuchaj go swoim głosem.</strong></p>
</div>

Mimvox to aplikacja desktopowa. Przeciągasz do niej nagrania, które już masz, albo czytasz do mikrofonu krótki tekst z
podpowiedziami; aplikacja może na tej podstawie wytrenować model głosu, a od tej chwili wpisujesz dowolny tekst w jednym
z 70 języków i słyszysz go wypowiedziany własnym głosem. Wszystko działa na twoim komputerze: twoje nagrania, modele
głosu i wygenerowana mowa nigdy nie są nigdzie wysyłane.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: instalacja, głos z twoich nagrań lub z czytania, trening, mowa, audiobook i dubbing twoim własnym głosem" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Poradnik Mimvox na YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Film o licencji komercyjnej Mimvox na YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">W tym filmie przejdziemy przez całą aplikację: instalację, nagrywanie głosu, trening, mowę, audiobooki, dubbing i tworzenie nowych głosów.</td>
    <td valign="top">Ten film jest o tym, jak zarabiać z Mimvox: kilka pomysłów i to, co daje licencja komercyjna.</td>
  </tr>
</table>

## Wesprzyj Mimvox

Mimvox jest darmowy do użytku osobistego: bez reklam, bez konta, bez telemetrii. Rozwijam go sam, na pełen etat, i od
sześciu miesięcy szukam pracy. Jeśli Mimvox ci się przydaje, darowizna pomaga mi dalej nad nim pracować.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Jestem też otwarty na ofertę pracy: Rust, Python i ML mowy. Jeśli twój zespół zatrudnia, napisz do mnie na
[X](https://x.com/hevlichtaras).

## Platformy i sprzęt

Gdzie działa Mimvox i na czym liczy. Mowa, trening i Montaż działają na GPU, jeśli w komputerze jest obsługiwana
karta graficzna; bez niej korzystają z procesora, co działa, ale kilka razy wolniej (trening głosu trwa wiele godzin).

| System | GPU NVIDIA | GPU AMD (RX 6000 i nowsze) | GPU Intel (Arc, Core Ultra; nie testowane w Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Tak** (CUDA) | **Tak** (ROCm) | **Tak** (XPU) | Tak, wolno |
| **Linux** x64 | **Tak** (CUDA) | **Tak** (ROCm) | **Tak** (XPU) | Tak, wolno |

| System | Apple Silicon (M1 i nowsze) | Intel |
| --- | --- | --- |
| **macOS** | **Tak** (MPS) | Nie |

Karty AMD w Windows i karty Intel to nowość w 0.11.0. Grafikę Intel sprawdzono w Windows na karcie Arc 140V (mowa i trening głosu), ale jeszcze nie w Linux: jeśli masz taką w Linux, napisz, jak poszło, w [#233](https://github.com/tarpetos/mimvox/issues/233). Starsza grafika Intel (Iris Xe, UHD) używa procesora.

Komputery Mac z procesorem Intel nie są obsługiwane: oficjalne wersje PyTorch dla nich zatrzymały się na 2.2, a silnik
mowy wymaga wersji 2.11 lub nowszej. Wersji dla Windows i Linuksa na ARM64 (laptopy ze Snapdragonem, płytki ARM) nie
ma: ich układy graficzne nie są obsługiwane przez PyTorch, więc wszystko działałoby na procesorze, a nikt ich nie
wypróbował.

- **Instalatory:** Windows `setup.exe`, Linux `.AppImage` i `.deb` (wszystkie x64) oraz `.dmg` dla macOS na Apple
  Silicon; każde [wydanie](https://github.com/tarpetos/mimvox/releases/latest) zawiera je wszystkie.
- **Pamięć karty graficznej:** zalecane 8 GB lub więcej; przy 12 GB działa każdy model.
- **Ile zajmuje każdy model:** szczytowe zużycie jednego pracującego modelu, zmierzone na RTX 4070 (Linux) dla tekstu
  o długości 145 słów lub nagrania 60 s; dłuższe dane wejściowe zajmują nieco więcej, a Windows rezerwuje część karty
  dla pulpitu. Te liczby są tylko orientacyjne: Mimvox niczego z nimi nie porównuje. Każdy model próbuje najpierw
  karty graficznej, potem procesora; model, który nie mieści się w pamięci wolnej w danej chwili, zostaje wyładowany,
  a aplikacja podaje, który model nie mógł działać i czego zabrakło. O tym, kiedy brakuje RAM-u, decyduje system
  operacyjny (Linux: presja pamięci; Windows: wypychanie używanej pamięci i limit zatwierdzania), więc to samo
  obowiązuje na każdym sprzęcie.

  | Model | Pamięć karty graficznej | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB z rodzimym akcentem) | 3,1 GB; 6,4-7,5 GB na procesorze |
  | VoxCPM2 | 6,1 GB | 10,9 GB podczas ładowania, także z kartą graficzną |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (ukraiński) | 1,2 GB (1,9 GB na GTX 1650) | 2,1 GB |
  | Whisper (Montaż, sprawdzanie głosu) | 2,4 GB | 2,2 GB; 5,1 GB na procesorze |
  | Tłumaczenie (Montaż) | 5,6 GB; 1,8 GB z mniejszym modelem | 5,2 GB; 2,0 GB na procesorze |
  | Usuwanie muzyki | 2,0 GB | 1,6 GB; 2,5 GB na procesorze |
  | Trening głosu | 5,8 GB (mniejsze partie, gdy karta ma mniej pamięci) | 2,6 GB |
  | Dopasowanie głosu (RVC) | 1,9 GB | 2,1 GB |
  | Głosy postaci (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Laptop z kartą 4 GB i 8 GB RAM-u mówi więc przez Chatterbox (i HolosTTS po ukraińsku); OmniVoice się tam nie mieści
  (Windows daje jednemu programowi około 3,1 GB takiej karty).
- **Co przetestowano:** Windows 11 z NVIDIA RTX 4070 (na co dzień), Windows 11 i Arch Linux z AMD RX 9070 XT, macOS na
  MacBooku Pro z M5 Pro. Wszystko inne jest budowane, ale słabiej przetestowane: zgłoszenia są mile widziane.

## Zgoda i kwestie prawne: przeczytaj najpierw

> **Klonuj tylko własny głos albo głos, którego właściciel wyraźnie ci na to pozwolił.** Klonowanie głosu może służyć
> do oszukiwania ludzi. Ten projekt istnieje po to, żeby dać ci syntetyczną kopię *twojego własnego* głosu. Nigdy nie
> wolno go używać do naśladowania kogoś innego bez jego zgody.

- **Twój własny głos albo wyraźna zgoda.** Nagrywaj tylko siebie albo osobę, która jasno zgodziła się (najlepiej na
  piśmie) na sklonowanie głosu i na sposób, w jaki wykorzystasz wynik. Nigdy nie używaj nagrania z rozmowy
  telefonicznej, filmu, podcastu ani żadnego innego źródła z głosem innej osoby.
- **Żadnego podszywania się, oszustw ani wprowadzania w błąd.** Nie używaj wygenerowanej mowy, żeby udawać kogoś
  innego, oszukiwać ludzi (oszustwa telefoniczne, fałszywe wiadomości głosowe, fałszywe rekomendacje), nękać,
  zniesławiać lub wprowadzać kogokolwiek w błąd, obchodzić identyfikację głosową ani tworzyć treści nielegalnych tam,
  gdzie mieszkasz ty lub słuchacz. Jeśli publikujesz wygenerowaną mowę, zaznacz, że jest syntetyczna, tam gdzie
  oczekuje tego prawo lub zwykła przyzwoitość.
- **Użytek niekomercyjny, chyba że masz licencję.** Mimvox jest bezpłatny do osobistego, niekomercyjnego użytku. Do
  płatnej pracy jest [licencja komercyjna](https://hevlich.com/mimvox/commercial). Obejmuje to, co tworzysz w trybie
  komercyjnym, w którym nie ma modelu głosu OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), ze względu na jego dane
  treningowe), zaprojektowanych nim głosów ani dokładnego akcentu ukraińskiego. Potrzebujesz tam więc innego modelu
  głosu, na przykład ZONOS3-Mini (2,7 GB).
- **Przestrzegaj lokalnego prawa.** Przepisy dotyczące danych biometrycznych, praw do głosu, deepfake'ów i mediów
  syntetycznych różnią się w zależności od kraju i stanu. Tylko ty decydujesz, jak używasz aplikacji, i to ty
  odpowiadasz za przestrzeganie tych przepisów.
- **To nie jest porada prawna.** Pełny tekst znajduje się w [DISCLAIMER.md](../../DISCLAIMER.md). Licencje
  komponentów zewnętrznych są wymienione w [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Posłuchaj

Próbki bez treningu: krótkie nagranie osoby, a potem tekst, którego nigdy nie wypowiedziała, w tym samym języku.
Wygenerowane przez Mimvox na jednej karcie RTX 4070. Po treningu (RVC) twój własny głos jest odwzorowany jeszcze
wierniej.

| | Klip | Tekst |
| --- | --- | --- |
| Angielski: Referencja | [reference.mp3](../../docs/samples/reference.mp3) | Pięć krótkich zdań z CMU ARCTIC połączonych w jeden klip: około 13 sekund mowy, reszta to pauzy |
| Angielski | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukraiński: Referencja | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukraiński | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Niemiecki: Referencja | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Niemiecki | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

Angielska referencja pochodzi z [CMU ARCTIC](http://festvox.org/cmu_arctic/), ukraińska i niemiecka z
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0); zmieniono w nich tylko głośność.
Nagrania CMU ARCTIC są objęte prawami autorskimi: Copyright (c) 2003 Carnegie Mellon University; ich licencja
znajduje się w [docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). Klip referencyjny
został zmodyfikowany (pięć nagrań połączonych krótkimi pauzami).

## Funkcje

| Funkcja | Opis |
| --- | --- |
| **Głos z nagrań, które już masz** | Przeciągnij nagranie audio lub wideo jednej osoby na ekran **Głos** > **Nagrywanie** (notatkę głosową, podcast, film): bez czytania i bez zestawu. Aplikacja pyta, czyj to głos (nowy głos albo kolejne nagrania wybranego), czyści i łączy pliki, a głos od razu mówi; od trzech minut nagrań można go też wytrenować. |
| **Zestawy do nagrywania z podpowiedziami** | Albo przeczytaj tekst z ekranu: **Szybki** (około 1 minuty, działa od razu, bez treningu), **Standardowy** (około 6-7 minut, trenuje model barwy, sprawdzona konfiguracja) lub **Pro** (około 15-20 minut, największe podobieństwo), z tekstami do czytania napisanymi dla każdego z 70 języków, którymi mówią modele mowy. Jedna część naraz, duży tekst, jeden klawisz do startu i zatrzymania, automatyczny zapis i automatyczne przejście dalej. |
| **Twój własny tekst** | Wolisz przeczytać coś innego? Wklej swój tekst, a aplikacja go przeanalizuje: liczba słów, szacowany czas czytania, **pokrycie fonemów** (które dźwięki języka obejmuje twój tekst, a których brakuje) i ocena (za krótki, zero-shot, nadaje się do treningu, świetny). Potem dzieli tekst na części po około 60-90 sekund. |
| **Kontrola jakości nagrań** | Każde ujęcie jest sprawdzane od razu: długość, poziom szczytowy, przesterowanie, głośność, poziom szumu, stosunek sygnału do szumu i cisza. Dostajesz prostą ocenę (ok, uwaga, źle) z radą w rodzaju „Za cicho: mów bliżej mikrofonu”, więc nagrywasz ponownie przed treningiem, a nie po nim. |
| **Usuwanie szumu tła** | Wentylator, buczenie, ulica czy rozmowy ludzi obok są usuwane już w trakcie nagrywania (DPDFNet2, na procesorze, karta graficzna nie jest potrzebna). Każde ujęcie ma przełącznik **Oryginał \| Bez szumu**, więc wybierasz, która wersja trenuje głos i staje się klipem referencyjnym. Opcjonalna część **Lepsze usuwanie szumu** (Inworld Voice Isolator) daje czystsze kopie. |
| **Trening jednym kliknięciem** | Naciśnij **Rozpocznij trening** w **Głos** > **Trening**. Aplikacja przygotowuje zbiór danych, wyodrębnia cechy, trenuje model barwy, buduje jego indeks, pokazuje postęp i szacowany czas, a trening można anulować. Liczba epok jest dobierana do długości twojego nagrania. |
| **Szybkie generowanie strumieniowe** | Wpisz tekst po angielsku, ukraińsku lub w innym obsługiwanym języku i naciśnij **Mowa**. Długi tekst jest dzielony na fragmenty, a każdy fragment odtwarza się, gdy tylko jest gotowy, podczas gdy reszta wciąż się generuje. Modele pozostają załadowane, gdy pracujesz, więc druga fraza powstaje znacznie szybciej niż pierwsza. |
| **Znaczniki mowy** | Wpisz `[laugh]`, `[sigh]`, `[oh]`, `[ah]` lub `[hmm]`, aby dodać dźwięk, `[whisper]`, `[shout]`, `[sad]`, `[happy]` lub `[angry]`, aby nadać styl reszcie zdania, oraz `[slow]` lub `[fast]`, aby ustawić jej tempo. Przycisk **Znaczniki** na ekranie Mowa wstawia je, podświetla i mówi, których z nich używa wybrany model. Te same znaczniki działają w Książce, Montażu, API i MCP. |
| **Aplikacja w twoim języku** | Każdy ekran, komunikaty silnika mowy i informacje o wydaniu są dostępne w językach: angielskim, ukraińskim, rosyjskim, niemieckim, francuskim, hiszpańskim, włoskim, japońskim, chińskim uproszczonym, portugalskim brazylijskim, koreańskim, hindi, tureckim, polskim, indonezyjskim i czeskim. Flaga na górnym pasku przełącza język; przy pierwszym uruchomieniu wybierany jest język systemu. |
| **Lekki w spoczynku, bezpieczny przy pełnej pamięci** | Modele ładują się, gdy są potrzebne, i zwalniają pamięć po 10 minutach bezczynności: bezczynny Mimvox zajmuje około 0,3 GB RAM-u i nic na karcie graficznej. Każdy proces modelu jest ograniczony do wolnej pamięci, więc generowanie, które się nie mieści, zatrzymuje się z prostym komunikatem; nie może wyczerpać pamięci komputera. |
| **Audiobooki** | Otwórz książkę (EPUB, DOCX, ODT, FB2, PDF z tekstem, TXT w dowolnym kodowaniu, Markdown, HTML, RTF, napisy), a tryb **Książka** przeczyta ją twoim głosem, jeden plik na rozdział (WAV, MP3, ...; opcjonalnie jeden M4B ze znacznikami rozdziałów). Rozdziały są wykrywane na podstawie struktury książki i można je zaznaczać, zmieniać im nazwy, dzielić lub łączyć. Całe zdania, pauzy zgodne z interpunkcją, każdy rozdział wyrównany do tej samej głośności. Wstrzymywanie i wznawianie w dowolnym momencie, nawet po zamknięciu aplikacji; postęp pokazuje rozdział, pozostały czas i tempo. Krótkie pliki tekstowe otwierają się od razu w **Mowa**. **Jeden, dwa lub trzy głosy:** lokalny model językowy (Gemma 4, opcjonalny) ustala, kto wypowiada każdą kwestię, a narrator, mężczyźni i kobiety czytają własnymi głosami, twoim lub wygenerowanymi dla tej książki. |
| **Rodzimy akcent angielski** | Głos nagrany po ukraińsku (lub w innym języku) mówiłby po angielsku z twoim akcentem. **Rodzimy (amerykański)**, ustawienie domyślne, gdy klip referencyjny nie jest po angielsku, sprawia, że tekst wypowiada rodzimy mówca z USA z publicznego korpusu CMU ARCTIC, a następnie nadaje nagraniu twoją barwę: zupełnie bez treningu, na podstawie twojego klipu referencyjnego (konwersja głosu zero-shot Chatterbox, instalowana podczas instalacji) albo, gdy głos jest już wytrenowany, twoim własnym modelem głosu w twojej wysokości tonu, co brzmi bliżej ciebie. Dostępny też w trybach „Przetłumacz i zdubbinguj” oraz „Wypowiedz ponownie po angielsku” w **Montażu**. |
| **Dubbing filmu z zachowaniem muzyki** | Przeciągnij film na **Montaż**, a aplikacja przetłumaczy go i zdubbinguje twoim głosem (albo wypowie go ponownie lub przekonwertuje głos), a potem zapisze kopię filmu z nowym głosem: oryginalna muzyka i efekty dźwiękowe są oddzielane od starego głosu i zostają pod twoim, w pierwotnych proporcjach, a obraz jest kopiowany bez ponownego kodowania. Albo zapisz tylko dźwięk. |
| **Historia i eksport** | Każdy wynik jest zapisywany jako jeden plik w wybranym formacie (domyślnie WAV, albo MP3, FLAC, OGG, Opus, M4A, AIFF). Odtwórz go ponownie albo wyeksportuj do innego formatu. |
| **Kilka głosów** | Trzymaj więcej niż jeden głos (na przykład „Studio” i „Na luzie”), zmieniaj ich nazwy lub je usuwaj i sprawdzaj, ile danych ma każdy z nich. |
| **Import modelu RVC** | Masz już model RVC lub Applio (`.pth`, opcjonalnie `.index`) własnego głosu albo osoby, która się zgodziła? **Importuj model głosu…** zamienia go razem z krótkim, czystym klipem w wytrenowany głos, bez treningu. |
| **Dwa suwaki** | **Ekspresja** i **Podobieństwo głosu**. Sprawdzone wartości domyślne są już ustawione; nie musisz ruszać niczego innego. |
| **Lokalne API i MCP** | Włącz **Ustawienia** > **API**, a inne programy będą korzystać z Mimvox przez HTTP: punkty końcowe mowy i transkrypcji zgodne z OpenAI, każda metoda silnika, postęp na żywo i interaktywna dokumentacja pod `/docs`. Dzięki `mimvox-mcp` Claude i inni asystenci AI mówią twoim głosem i czytają książki. `mimvox-server` uruchamia to wszystko bez okna. Zobacz [Lokalne API i MCP](#lokalne-api-i-mcp). |
| **Prywatność od podstaw** | Bez konta, bez chmury, bez telemetrii. Podczas instalacji modele są pobierane jeden raz; potem aplikacja działa offline. Jedyne zapytanie, które wysyła z własnej inicjatywy, to sprawdzenie nowej wersji przy uruchomieniu (można je wyłączyć). Jeden wyjątek: z licencją komercyjną aplikacja pyta serwer licencji, gdy włączasz tryb komercyjny, gdy wczytujesz lub przenosisz licencję i gdy uruchamia się w tym trybie. Wysyła plik licencji (z twoim imieniem i nazwiskiem oraz numerem licencji), losowy identyfikator komputera, wersję aplikacji oraz informację, czy chcesz przenieść licencję. |
| **Oznaczone jako stworzone przez AI** | Cała mowa generowana przez Mimvox zawiera w dźwięku znak, a jej pliki tag „AI-generated with Mimvox”, dzięki czemu mowę z niego można odróżnić od prawdziwego nagrania. **Ustawienia** > **Sprawdź plik** szuka go w pliku audio lub wideo. |
| **Dokładny akcent wyrazowy w ukraińskim** | Opcjonalna część (1,9 GB) czyta ukraiński z fonemów z zapisanym akcentem: słownik i gramatyka zdania rozstrzygają o każdym słowie i dokładnie tak jest ono wymawiane (HolosTTS). Bez niej ukraiński wymawia OmniVoice, tak jak dotąd. |
| **Więcej modeli klonowania głosu** | Pięć opcjonalnych części dodaje inne modele do wyboru w **Mowa** i **Książka**: VoxCPM2 (6,6 GB, 30 języków, w innym języku pozostaje najbliżej twojego głosu), Chatterbox (4 GB, 23 języki, po angielsku bardzo bliski twojemu głosowi), ZONOS3-Mini (2,7 GB, 43 języki, potrafi szeptać, krzyczeć i brzmieć smutno, wesoło lub gniewnie), dots.tts (5,9 GB, 53 języki) i Qwen3-TTS (8,9 GB, 10 języków, tworzy też nowe głosy z opisu). VoxCPM2 jest około 7 razy wolniejszy od OmniVoice, Chatterbox i Qwen3-TTS około 3 razy, a dots.tts około 2 razy; ZONOS3-Mini jest szybszy niż OmniVoice. |
| **Aktualizacje z poziomu aplikacji** | Nowa wersja pokazuje baner: **Aktualizuj** pobiera ją, sprawdza jej podpis i instaluje, gdy zamkniesz aplikację lub naciśniesz **Uruchom ponownie teraz** (Windows, macOS, AppImage; dla `.deb` pojawia się link do strony pobierania). Numer wersji w nagłówku otwiera okno **Aktualizacje**: każda wersja z opisem zmian, **Sprawdź aktualizacje** i dowolna wersja do zainstalowania, także starsze. |

---

## Jak to działa

```
 twoje nagranie ──► klip referencyjny (15-30 s) ──┐
                                                  ▼
 wpisany tekst ──► OmniVoice (zero-shot TTS, 70 języków, mówi jak ty na podstawie klipu referencyjnego)
                                                  │  mowa 24 kHz
                                                  ▼
                       model barwy RVC wytrenowany na twoim nagraniu (Applio)
                                                  │  40 kHz, przepróbkowane do 44,1 kHz
                                                  ▼
                                          mowa twoim głosem
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) to model zamiany tekstu na mowę typu zero-shot. Na
   podstawie krótkiego klipu referencyjnego z twoim głosem wypowiada dowolny tekst w 70 językach podobnym
   głosem. Już samo to daje zestaw *Szybki*: zupełnie bez treningu. Zastąpił IndexTTS-2.5 (tylko angielski i cztery
   inne języki): przy tym samym angielskim tekście i głosie był równie wyraźny, bliższy mówcy i około czterech razy
   szybszy, zużywając mniej niż połowę pamięci.
2. **RVC** (Retrieval-based Voice Conversion, trenowany za pomocą [Applio](https://github.com/IAHispano/Applio)) jest
   następnie trenowany na twoim dłuższym nagraniu. Przekształca mowę zero-shot tak, żeby jej barwa była bliższa
   twojej. W mierze podobieństwa mówcy (ECAPA) RVC podnosi wynik angielskiego akapitu z około 0,81 do około 0,94,
   przy czym 0,93 to wynik twoich własnych prawdziwych nagrań porównanych ze sobą. W językach innych niż język
   nagrania indeks RVC jest stosowany z mniejszą siłą, żeby słowa pozostały wyraźne. Szczegóły:
   [docs/performance.md](../../docs/performance.md).
3. **Stale działający silnik.** Aplikacja uruchamia silnik w Pythonie jeden raz (jako proces potomny). Silnik ładuje
   OmniVoice, a dla wytrenowanego głosu także proces roboczy RVC, gdy są po raz pierwszy potrzebne, i trzyma je w
   pamięci GPU podczas twojej pracy, więc pierwszy dźwięk frazy pojawia się po około 1-3 s; po 10 minutach
   bezczynności zwalniają pamięć, a następna fraza ładuje je ponownie (około 10 s). Aplikacja i silnik komunikują się
   liniami JSON przez stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **Aplikacja** jest napisana w Rust na [Rune](https://github.com/anomalyco/rune); nagrywanie z mikrofonu i
   odtwarzanie działają przez `cpal` i `hound`. Interfejs nigdy się nie blokuje i niczego nie odpytuje: komunikaty
   silnika i dźwięk przychodzą jako zdarzenia.

Więcej: [docs/architecture.md](../../docs/architecture.md).

---

## Wymagania

| | |
| --- | --- |
| **GPU** | **Zalecana karta NVIDIA z 8 GB VRAM lub więcej** (Windows i Linux). Aplikację rozwijano i mierzono na RTX 4070 z 12 GB. Ile zajmuje każdy model, opisano w sekcji [Platformy i sprzęt](#platformy-i-sprzęt). |
| **GPU AMD** | **Słabiej przetestowane niż NVIDIA; nowość w Windows.** Karta Radeon obsługiwana przez wersje PyTorch dla ROCm (RX 6000 lub nowsza), z 8 GB VRAM lub więcej. Instalacja wykrywa ją i instaluje wersje PyTorch dla ROCm; osobna instalacja ROCm nie jest potrzebna. W Linux twój użytkownik musi mieć dostęp do `/dev/kfd` (grupy `render` i `video`); testowane na RX 9070 XT. W Windows aktualizuj sterownik AMD. |
| **GPU Intel** | **Przetestowane w Windows, w Linux jeszcze nie.** Karta Intel Arc (seria A lub B) albo procesor Core Ultra z grafiką Arc, w Windows lub Linux. Instalacja wykrywa ją i instaluje wersje PyTorch dla XPU. Aktualizuj sterownik grafiki Intel; w Linux, gdy brakuje pakietu Level Zero, instalacja podaje, który pakiet zainstalować. RVC (trenowanie głosu i wytrenowane głosy) też działa na GPU, a każda część, która nie może użyć karty Intel, przechodzi na procesor i aplikacja o tym informuje. |
| **macOS** | Apple Silicon przez MPS, sprawdzone na MacBooku Pro z M5 Pro. Komputery Mac z procesorem Intel nie są obsługiwane. |
| **Tylko procesor** | Działa, ale wolno: krótkie zdanie zajmuje około 1-4 minut. Około 12 GB RAM-u dla OmniVoice i 16 GB dla VoxCPM2 (orientacyjnie, zobacz tabelę); przy 8 GB mówi Chatterbox; najszybszy jest tu ZONOS3-Mini: około 0,6 s pracy na sekundę mowy na procesorze komputera stacjonarnego (zobacz [Platformy i sprzęt](#platformy-i-sprzęt)). |
| **Miejsce na dysku** | **Od 13 do 70 GB** (z kartą AMD na Linuksie od 22 do 88 GB), zależnie od tego, co instalujesz: około 13 GB na silnik mowy i jeden model głosu, 70 GB ze wszystkim, plus ~0,1 GB na każdy głos. Ekran konfiguracji pokazuje każdą część z jej rozmiarem. Konfiguracja pyta, gdzie instalować (domyślnie: lokalny folder danych aplikacji) i potrzebuje tyle miejsca plus 4 GB wolnego (`--force` pomija sprawdzenie); `setup --move-to <dir>` przenosi istniejącą instalację. `runtime/index-tts` ze starszej instalacji (IndexTTS, ~19 GB) nie jest już używany: konfiguracja proponuje jego usunięcie (`--remove-indextts`). |
| **Mikrofon** | Dowolny przyzwoity mikrofon; wystarczy zestaw słuchawkowy albo mikrofon biurkowy 15-20 cm od ust. Zobacz [poradnik nagrywania](../../docs/recording-guide.md). |
| **Sieć** | Potrzebna raz, podczas instalacji, do pobrania narzędzi programistycznych, środowiska uruchomieniowego i modeli (kilka GB z Hugging Face). |
| **Język** | Mowa w 70 językach (język tekstu to ustawienie). Możesz nagrywać po angielsku; aby uzyskać najbardziej naturalny akcent w innym języku, pomaga krótki klip referencyjny w tym języku. |

---

## Szybki start

1. Pobierz instalator dla swojego systemu z
   [najnowszego wydania](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage` lub `.deb` dla Debiana i Ubuntu); Windows i Linux na x64.
2. Uruchom Mimvox, wybierz, co zainstalować, i naciśnij **Uruchom instalację**. Aplikacja sama instaluje silnik mowy
   i modele, pokazując w oknie listę postępu: około 13 GB dla mowy z jednym modelem klonowania głosu, około 33 GB,
   jeśli dochodzą też trening głosu, tłumaczenie, rodzimy akcent i usuwanie muzyki. Pominiętą część można doinstalować
   później jednym kliknięciem, na ekranie, który jej potrzebuje.
3. Przeciągnij posiadane nagrania na **Głos** > **Nagrywanie** albo wybierz zestaw (lub wklej własny tekst) i przeczytaj
   go. Zacznij pisać; **Głos** > **Trening** daje wierniejszą kopię głosu.

[Instrukcja obsługi](../../docs/usage.md#1-install-and-first-start) opisuje szczegóły (ostrzeżenia przy pierwszym
uruchomieniu niepodpisanych instalatorów, miejsce instalacji, aktualizacje).

### Z kodu źródłowego

Do pracy nad samym Mimvox:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Skrypt instalacyjny instaluje też narzędzia, którymi budowana jest aplikacja (Rust, kompilator C/C++), tworzy dwa
środowiska Pythona (silnik mowy i Applio), pobiera modele i zapisuje `runtime.toml`. Można go uruchomić ponownie w
dowolnej chwili; pomija to, co już zostało zrobione.

## Użytkowanie

[Instrukcja obsługi](../../docs/usage.md) prowadzi krok po kroku przez całą aplikację: instalacja i folder danych,
nagrywanie (zestawy, własny tekst, mikrofon, import plików), głosy i klipy referencyjne, trening ze wstrzymywaniem i
wznawianiem, mowa w innych językach, Montaż (tłumaczenie i dubbing filmu, konwersja, ponowne wypowiedzenie),
wskazówki dotyczące jakości i rozwiązywanie problemów.

## Lokalne API i MCP

Z Mimvox mogą korzystać też inne programy i asystenci AI, na tym komputerze lub w twojej sieci lokalnej. Obie funkcje
są wyłączone, dopóki ich nie włączysz, a wszystko nadal działa na twoim komputerze.

- **Lokalne API HTTP:** punkty końcowe mowy i transkrypcji zgodne z OpenAI (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), każda metoda silnika przez `POST /rpc` (głosy, mowa, audiobooki, Montaż, trening),
  postęp na żywo przez `GET /events` (Server-Sent Events) oraz wysyłanie i pobieranie plików przez `/files`.
- **Serwer MCP:** `mimvox-mcp` pozwala Claude Desktop, Claude Code i innym klientom Model Context Protocol wyświetlać
  listę twoich głosów, wypowiadać tekst i odbierać dźwięk, czytać dokument jako audiobook, wstrzymywać go i wznawiać,
  śledzić długie zadania, przesyłać pliki do API i z niego oraz wywoływać dowolną metodę silnika.

**Włączanie.** Naciśnij przycisk stanu w prawym górnym rogu (*Gotowe*), żeby otworzyć **Ustawienia**, rozwiń **API**
i naciśnij **Włącz API**: aplikacja udostępnia je pod `http://127.0.0.1:8765` przez cały czas, gdy jest otwarta. Bez okna uruchom
zamiast tego `mimvox-server` (zainstalowany obok aplikacji: `mimvox-server.exe` w folderze instalacji w Windows,
`/usr/bin/mimvox-server` z pakietu `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` w macOS lub
`./Mimvox.AppImage serve`). Na jeden folder danych działa jeden silnik, więc najpierw zamknij aplikację.

**Docker.** `ghcr.io/tarpetos/mimvox` uruchamia API i serwer MCP bez okna; zobacz [instrukcję](../../docs/usage.md#in-docker).

**Token i sieć.** Programy na tym komputerze nie potrzebują tokenu, chyba że włączone jest **Wymagaj tokenu**; strony
internetowe w przeglądarce nigdy nie dostaną się bez niego. **Sieć lokalna** udostępnia API innym komputerom i zawsze
wymaga tokenu, wysyłanego jako `Authorization: Bearer <token>`. Ustawienia pokazują go i kopiują;
`mimvox-server token show` go wypisuje.

**Dokumentacja.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) to interaktywny opis wszystkich punktów
końcowych i metod silnika, w którym można je wypróbować; `/openapi.json` zawiera to samo jako plik OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Cześć! To mój własny głos."}' \
  -o hello.mp3
```

Biblioteki klienckie OpenAI działają z bazowym adresem URL `http://127.0.0.1:8765/v1` i tokenem jako kluczem API
(dowolnym kluczem, gdy token nie jest wymagany). `voice` to nazwa lub identyfikator głosu; `response_format` może mieć
wartość `mp3`, `wav`, `flac`, `opus`, `aac` lub `pcm`.

**MCP.** Przy włączonym API dodaj `mimvox-mcp` do swojego asystenta. Claude Desktop (Settings, Developer,
**Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

W macOS polecenie to `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, z pakietu `.deb` — `/usr/bin/mimvox-mcp`,
a z AppImage — jego własna ścieżka z `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`. Na tym
komputerze `mimvox-mcp` sam znajduje token; dla innego komputera podaj `--url http://<address>:8765` i token w
`MIMVOX_API_TOKEN`. Potem poproś na przykład: „Przeczytaj ten akapit moim głosem i zapisz go jako MP3”.

[Instrukcja obsługi](../../docs/usage.md#settings-the-local-api) zawiera szczegóły: wszystkie ustawienia, konfiguracje
dla każdego systemu, serwer bez interfejsu graficznego i narzędzia MCP. Do wszystkiego, co powstaje za ich pomocą,
stosują się te same zasady dotyczące zgody i licencji.

## Budowanie

Instalatory aplikacji desktopowej tworzą skrypty w `scripts/build/`, po jednym na system operacyjny (pliki nazywają
się `build-*.sh` i `build-*.ps1`); wynik trafia do `dist/`. Opcje każdego skryptu są opisane w jego nagłówku.
Konfiguracja pakowania to `crates/desktop/Packager.toml`, ikony są w `tools/release/icons/`.

Modele są duże i mają własne licencje, dlatego instalacja pobiera je na komputer każdego użytkownika, zamiast
dołączać je do pakietu; zobacz [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Struktura projektu

```
crates/desktop/        aplikacja desktopowa w Rust, plik binarny mimvox (interfejs Rune, mikrofon i odtwarzanie)
  src/audio/           nagrywanie i odtwarzanie (cpal, hound)
  src/ui/              ekrany: wprowadzenie, Nagraj, Trenuj, Głosy, Mów (z trybem Książka, book.rs), Dubbing
crates/engine-client/  klient procesu silnika i typy protokołu (wspólne dla aplikacji i serwera)
crates/api/            lokalne API HTTP nad protokołem silnika (aplikacja udostępnia je z Ustawień, albo mimvox-server)
crates/server/         mimvox-server: API HTTP bez okna
crates/mcp/            mimvox-mcp: serwer MCP dla asystentów AI, klient API HTTP
engine/                silnik w Pythonie (mimvox_engine), działa w środowisku wirtualnym silnika
  src/mimvox_engine/
    server.py          serwer linii JSON
    tts.py, rvc.py     potok generowania i klient RVC (rvc_worker.py działa w środowisku venv Applio)
    textimport.py      dokumenty na czysty tekst i rozdziały (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audiobooki: wznawialne zadanie książki; segmentacja, pauzy i poziomy dla narracji
    backends/          model mowy: proces roboczy OmniVoice, normalizacja tekstu (liczby, skróty)
    dataset/           kontrola nagrań, analiza tekstu, zarządzanie zbiorem danych
    training/          sterownik treningu RVC
presets/<lang>/        teksty do czytania z podpowiedziami (Szybki, Standardowy, Pro) dla każdego języka: en uk de fr es pl ro
tools/setup/           setup.py (uruchamiany przez aplikację przy pierwszym starcie oraz przez setup.sh / setup.cmd dla programistów)
tools/release/         ikony i narzędzia do wydań
scripts/build/         budowanie instalatorów dla każdego systemu operacyjnego
docs/                  architektura, poradnik nagrywania, wydajność, zrzuty ekranu
```

Gdzie przechowywane są twoje dane (głosy, zbiory danych, wytrenowane modele, wygenerowany dźwięk), opisano w
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Zrzuty ekranu

<!-- Zrzuty ekranu powstają z prawdziwej aplikacji podczas budowania interfejsu; zobacz docs/screenshots/. -->

| Głos > Nagrywanie | Głos > Trening |
| --- | --- |
| ![Nagrywanie części zestawu Standardowy](../../docs/screenshots/record.png) | ![Postęp treningu](../../docs/screenshots/train.png) |

| Mów | Głosy |
| --- | --- |
| ![Wpisywanie tekstu i odtwarzanie go twoim głosem](../../docs/screenshots/speak.png) | ![Twoje głosy](../../docs/screenshots/voices.png) |

| Książka | Książka w trzech głosach |
| --- | --- |
| ![Czytanie książki jako audiobooka, rozdział po rozdziale](../../docs/screenshots/book.png) | ![Głos dla narratora, mężczyzn i kobiet; mówiących rozpoznaje lokalny model](../../docs/screenshots/book-voices.png) |

| Montaż | Film z napisami |
| --- | --- |
| ![Film zdubbingowany na angielski twoim głosem](../../docs/screenshots/redub.png) | ![Napisy na twoich zdjęciach, każdy pojawia się we własnym czasie](../../docs/screenshots/redub-subtitles.png) |

| Projektowanie | Warianty projektu |
| --- | --- |
| ![Tworzenie nowego głosu na podstawie płci, wieku, wysokości tonu i akcentu](../../docs/screenshots/design.png) | ![Warianty nowych głosów, jeden z nich zostaje zachowany jako głos](../../docs/screenshots/design-takes.png) |

| Eksport jako wideo | Ustawienia |
| --- | --- |
| ![Eksportuj jako: wideo z napisami na zdjęciach](../../docs/screenshots/usage-export-video.png) | ![Ustawienia: opcjonalne części silnika mowy](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Ustawienia: lokalne API dla skryptów i asystentów AI](../../docs/screenshots/usage-settings-api.png) | |

---

## Rozwiązywanie problemów

| Problem | Co zrobić |
| --- | --- |
| **Pobieranie modelu przerywa się z powodu przekroczenia limitu czasu lub błędu połączenia z Hugging Face.** Pliki modeli są duże (kilka GB). | Uruchom instalację ponownie: pobieranie zostanie wznowione, a ukończone pliki pominięte. Jeśli połączenie z huggingface.co jest wolne lub filtrowane, ustaw `HF_ENDPOINT` na serwer lustrzany albo `HF_HUB_DOWNLOAD_TIMEOUT=120`, aby wydłużyć limit czasu, i spróbuj ponownie. |
| **„Za mało wolnej pamięci GPU” lub „za mało wolnej pamięci (RAM)”.** Mimvox daje każdemu modelowi tylko wolną pamięć i zatrzymuje zadanie, które się nie mieści, zamiast dopuścić do wyczerpania pamięci komputera. | Zamknij inne programy, które używają karty graficznej lub dużo pamięci (gry, wideo, przeglądarki z akceleracją sprzętową, inne modele), i spróbuj ponownie. 8 GB pamięci karty graficznej to praktyczne minimum; 12 GB jest wygodne. Nie trenuj podczas generowania. |
| **„... nie może teraz działać: za mało wolnego RAM-u / karta graficzna ma za mało wolnej pamięci”.** Model nie zmieścił się w pamięci wolnej w tamtej chwili (przez inne programy albo dlatego, że jest za duży dla tego komputera); został wyładowany, a nic innego się nie zatrzymało. Komunikat podaje model i ilość wolnej pamięci. | Zamknij programy, które używają karty graficznej lub dużo pamięci, i spróbuj ponownie albo wybierz inny model w menu Model (Chatterbox działa na karcie 4 GB lub z 8 GB RAM-u). |
| **Pierwsza fraza trwa długo.** | Pierwsza fraza ładuje modele (sam RVC potrzebuje około 16 s na zimno wobec 1,7 s na ciepło). Kolejne frazy są znacznie szybsze. Po 10 minutach bez użycia modele zwalniają pamięć, więc pierwsza fraza po przerwie znów je ładuje (około 10 s). |
| **Moje nagranie jest „za ciche”.** | Ustaw mikrofon 15-20 cm od ust, zwiększ poziom wejścia w ustawieniach dźwięku systemu i nagraj ponownie. Unikaj mikrofonów laptopa oddalonych od ciebie. |
| **Moje nagranie jest „przesterowane” lub „za głośne”.** | Odsuń mikrofon, zmniejsz poziom wejścia i nie mów prosto w niego (ustaw go lekko z boku, żeby uniknąć głosek wybuchowych). Nagraj tę część ponownie. |
| **Głos ma obcy akcent w innym języku.** | OmniVoice przenosi akcent klipu referencyjnego do języka docelowego: angielska referencja daje ukraiński z lekkim angielskim zabarwieniem. Umieść w folderze głosu klip 7-12 s, w którym mówisz w tym języku, jako `reference_<lang>.wav` (na przykład `reference_uk.wav`); będzie używany dla tego języka. Dla angielskiego jest też **Akcent: Rodzimy (amerykański)** (bez treningu; zobacz instrukcję obsługi). |
| **„Rodzimy (amerykański)” jest wyszarzony dla niewytrenowanego głosu.** | Konwerter głosu zero-shot (Chatterbox) nie jest zainstalowany. Zamknij aplikację i uruchom instalację ponownie (dodaje około 1,1 GB) albo wytrenuj głos. |
| **Głos brzmi jak bełkot albo jak niewłaściwy język.** | Sprawdź, czy ustawienie języka pasuje do tekstu. W języku innym niż język nagrania trzymaj *Podobieństwo głosu* na umiarkowanym poziomie: wysoki indeks RVC ciągnie głoski w stronę języka nagrania (silnik i tak ogranicza go tam do 0.3). |
| **Niektóre bardzo krótkie fragmenty ostrzegają, że ekstraktor wysokości tonu (rmvpe) przełączył się podczas treningu na CPU.** | Nieszkodliwe. Kilka bardzo krótkich fragmentów nie może działać na GPU i jest przetwarzanych na CPU. |
| **Eksport do MP3 brzmi źle lub się nie udaje.** | RVC generuje dźwięk 40 kHz, którego MP3 nie potrafi zapisać. Aplikacja najpierw przepróbkowuje go do 44,1 kHz; jeśli eksportujesz samodzielnie, zrób to samo. |
| **Wynik nie brzmi wystarczająco jak ja.** | Użyj zestawu **Standardowy** lub **Pro** (zestaw Szybki to tylko zero-shot), zachowaj to samo pomieszczenie i mikrofon dla wszystkich części i zwiększ *Podobieństwo głosu*. Zobacz [poradnik nagrywania](../../docs/recording-guide.md). |

Coś innego? Zapytaj w [Discussions](https://github.com/tarpetos/mimvox/discussions) lub na [Discordzie](https://discord.gg/Vkcd8dRpQe) albo [zgłoś issue](https://github.com/tarpetos/mimvox/issues/new/choose), jeśli to błąd.

---

## Dokumentacja

| Strona | Co zawiera |
| --- | --- |
| [Instrukcja obsługi](../../docs/usage.md) | Każdy ekran krok po kroku, Ustawienia, lokalne API i MCP, rozwiązywanie problemów |
| [Architektura](../../docs/architecture.md) | Aplikacja, silnik i proces roboczy RVC, układ danych, podsumowanie protokołu |
| [Poradnik nagrywania](../../docs/recording-guide.md) | Mikrofon, pomieszczenie, odległość, poziomy, zestawy, ile danych potrzebujesz |
| [Wydajność](../../docs/performance.md) | Zmierzona szybkość, czas treningu i wyniki podobieństwa |
| [Protokół silnika](../../docs/protocol/README.md) | Protokół aplikacja <-> silnik |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Zgoda i odpowiedzialność |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | Licencja do płatnej pracy |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licencje użytego oprogramowania i modeli |
| [CHANGELOG.md](../../CHANGELOG.md) | Co się zmieniło |

## Licencja

Copyright 2026 [tarpetos](https://github.com/tarpetos). Wszelkie prawa zastrzeżone, z wyjątkiem praw przyznanych w
licencji.

Kod źródłowy jest dostępny na licencji [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): możesz go używać,
zmieniać i udostępniać w dowolnym celu **niekomercyjnym** (użytek osobisty, nauka, badania, projekty hobbystyczne oraz
użytek przez organizacje charytatywne, szkoły i instytucje publiczne). **Płatna praca z aplikacją wymaga [licencji
komercyjnej](../../COMMERCIAL-LICENSE.md)**: 29 $ + VAT jednorazowo, bez daty wygaśnięcia, [do kupienia
tutaj](https://hevlich.com/mimvox/commercial). Nie obejmuje ona komercyjnego użycia kodu źródłowego; o to zapytaj
autora. Wkład w projekt jest przyjmowany na warunkach opisanych w [CONTRIBUTING.md](../../CONTRIBUTING.md).

Komponenty zewnętrzne i modele pobierane podczas instalacji zachowują własne licencje: zobacz
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Odpowiedzialne użytkowanie: [DISCLAIMER.md](../../DISCLAIMER.md).
Pytania i zgłoszenia błędów: otwórz zgłoszenie (issue) na stronie projektu w serwisie GitHub.
