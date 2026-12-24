<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <strong>🇨🇿 Čeština</strong></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-cs.svg?label=verze" alt="Nejnovější vydání"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI posledního sloučeného pull requestu"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-cs.svg?label=sta%C5%BEen%C3%AD" alt="Stažení"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-cs.svg?label=sponzor" alt="Sponzor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-cs.svg" alt="web: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Chat na Discordu"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-cs-cz.svg" alt="Stáhnout pro Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-cs-cz.svg" alt="Stáhnout pro macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-cs-cz.svg" alt="Stáhnout pro Linux" height="48"></a>
  </p>
  <p><strong>Naklonujte si na vlastním počítači vlastní hlas, pak napište text v kterémkoli ze 70 jazyků a poslechněte si ho svým hlasem.</strong></p>
</div>

Mimvox je aplikace pro počítač. Přetáhnete do ní nahrávky, které už máte, nebo přečtete do mikrofonu krátký připravený
text; aplikace z toho může natrénovat hlasový model a od té chvíle píšete jakýkoli text v kterémkoli ze 70 jazyků a
slyšíte ho vlastním hlasem. Všechno běží na vašem počítači: vaše nahrávky, hlasové modely ani vygenerovaná řeč se nikdy
nikam neodesílají.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: instalace, hlas z vašich nahrávek nebo ze čtení, trénink, řeč, audiokniha a dabing vaším vlastním hlasem" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Návod k Mimvoxu na YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Video o komerční licenci Mimvoxu na YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">V tomto videu projdeme celou aplikaci: instalaci, nahrání hlasu, trénink, řeč, audioknihy, dabing a vytváření nových hlasů.</td>
    <td valign="top">Toto video je o tom, jak si s Mimvoxem vydělat: pár nápadů a co vám dá komerční licence.</td>
  </tr>
</table>

## Podpořte Mimvox

Mimvox je pro osobní použití zdarma: bez reklam, bez účtu, bez telemetrie. Vyvíjím ho samostatně, na plný úvazek, a už
šest měsíců hledám práci. Pokud je vám Mimvox užitečný, pomůže mi příspěvek v práci pokračovat.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Uvítám také nabídku práce: Rust, Python a strojové učení pro řeč. Pokud váš tým nabírá, napište mi na
[X](https://x.com/hevlichtaras).

## Platformy a hardware

Kde Mimvox běží a na čem počítá. Řeč, trénink i Úpravy běží na GPU, pokud je v počítači podporovaná grafická karta; bez
ní běží na procesoru, což funguje, ale je to několikrát pomalejší (trénink hlasu trvá mnoho hodin).

| Systém | GPU NVIDIA | GPU AMD (RX 6000 a novější) | GPU Intel (Arc, Core Ultra; v Linuxu netestováno) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Ano** (CUDA) | **Ano** (ROCm) | **Ano** (XPU) | Ano, pomalu |
| **Linux** x64 | **Ano** (CUDA) | **Ano** (ROCm) | **Ano** (XPU) | Ano, pomalu |

| Systém | Apple Silicon (M1 a novější) | Intel |
| --- | --- | --- |
| **macOS** | **Ano** (MPS) | Ne |

Karty AMD ve Windows a GPU Intel jsou novinkou ve verzi 0.11.0. Grafika Intel byla
vyzkoušena ve Windows na Arc 140V (řeč a trénování hlasu), v Linuxu ještě ne: pokud ji máte v Linuxu, napište prosím,
jak to dopadlo, do [#233](https://github.com/tarpetos/mimvox/issues/233). Starší grafika Intel (Iris Xe, UHD) používá procesor.

Počítače Mac s procesorem Intel podporované nejsou: oficiální sestavení PyTorch pro ně skončila u verze 2.2 a hlasové
jádro potřebuje 2.11 nebo novější. Verze pro Windows a Linux na ARM64 (notebooky se Snapdragonem, desky ARM) nevznikají:
jejich GPU PyTorch nepodporuje, takže by všechno běželo na procesoru, a nikdo je nevyzkoušel.

- **Instalační soubory:** pro Windows `setup.exe`, pro Linux `.AppImage` a `.deb` (vše x64) a pro macOS na Apple Silicon
  `.dmg`; všechny jsou u každého [vydání](https://github.com/tarpetos/mimvox/releases/latest).
- **Paměť grafické karty:** doporučuje se 8 GB a víc; s 12 GB běží každý model.
- **Kolik který model zabere:** špička jednoho pracujícího modelu, změřená na RTX 4070 (Linux) s textem o 145 slovech
  nebo s nahrávkou dlouhou 60 s; delší vstupy zaberou o něco víc a Windows si část karty nechává pro plochu. Čísla jsou
  jen orientační: Mimvox podle nich nic nekontroluje. Každý model zkusí nejdřív grafickou kartu, pak procesor; model,
  který se nevejde do právě volné paměti, se uvolní a aplikace řekne, který model nemohl běžet a co chybělo. O tom, kdy
  dochází RAM, rozhoduje operační systém (Linux: tlak na paměť; Windows: odsouvání používané paměti a limit potvrzené
  paměti), takže totéž platí na každém hardwaru.

  | Model | Paměť grafické karty | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB s nativním akcentem) | 3,1 GB; 6,4–7,5 GB na procesoru |
  | VoxCPM2 | 6,1 GB | 10,9 GB při načítání, i s grafickou kartou |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (ukrajinština) | 1,2 GB (1,9 GB na GTX 1650) | 2,1 GB |
  | Whisper (Úpravy, kontrola hlasu) | 2,4 GB | 2,2 GB; 5,1 GB na procesoru |
  | Překlad (Úpravy) | 5,6 GB; 1,8 GB s menším modelem | 5,2 GB; 2,0 GB na procesoru |
  | Odstranění hudby | 2,0 GB | 1,6 GB; 2,5 GB na procesoru |
  | Trénink hlasu | 5,8 GB (menší dávky, když má karta méně) | 2,6 GB |
  | Přizpůsobení hlasu (RVC) | 1,9 GB | 2,1 GB |
  | Hlasy postav (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Notebook se 4GB kartou a 8 GB RAM tedy mluví pomocí modelu Chatterbox (a ukrajinsky pomocí HolosTTS); OmniVoice se tam
  nevejde (Windows dá jednomu programu z takové karty asi 3,1 GB).
- **Co je vyzkoušené:** Windows 11 s NVIDIA RTX 4070 (denně), Windows 11 a Arch Linux s AMD RX 9070 XT, macOS na
  MacBooku Pro s M5 Pro. Všechno ostatní se sestavuje, ale je méně otestované: vaše zkušenosti jsou vítané.

## Souhlas a právo: přečtěte si nejdřív

> **Klonujte jen vlastní hlas, nebo hlas, k jehož použití vám jeho majitel dal výslovné svolení.** Klonování hlasu lze
> zneužít ke klamání lidí. Tento projekt existuje proto, abyste mohli mít syntetickou kopii *svého vlastního* hlasu.
> Nikdy se nesmí používat k napodobování někoho jiného bez jeho svolení.

- **Vlastní hlas, nebo výslovné svolení.** Nahrávejte jen sebe, nebo člověka, který jasně (nejlépe písemně) souhlasil
  s klonováním hlasu i s tím, jak výsledek použijete. Nikdy nepoužívejte nahrávku z hovoru, videa, podcastu ani jiného
  zdroje s hlasem někoho jiného.
- **Žádné vydávání se za jiné, podvody ani klamání.** Nepoužívejte vygenerovanou řeč k tomu, abyste se vydávali za
  někoho jiného, podváděli lidi (telefonické podvody, falešné hlasové zprávy, falešná doporučení), kohokoli obtěžovali,
  pomlouvali nebo uváděli v omyl, obcházeli ověření hlasem nebo vytvářeli obsah, který je nezákonný tam, kde žijete vy
  nebo posluchač. Když vygenerovanou řeč zveřejníte, uveďte, že je syntetická, pokud to očekává zákon nebo běžná
  slušnost.
- **Nekomerční použití, pokud nemáte licenci.** Mimvox je zdarma pro osobní, nekomerční použití. Pro placenou práci je
  [komerční licence](https://hevlich.com/mimvox/commercial). Vztahuje se na to, co vytvoříte v komerčním režimu. Ten
  vynechává hlasový model OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), kvůli trénovacím datům), hlasy
  navržené s ním a přesný přízvuk v ukrajinštině. Potřebujete v něm proto jiný hlasový model, například ZONOS3-Mini
  (2,7 GB).
- **Dodržujte místní zákony.** Pravidla pro biometrické údaje, práva k hlasu, deepfaky a syntetická média se v různých
  zemích a státech liší. Jen vy rozhodujete, jak aplikaci používáte, a odpovídáte za to, že je dodržíte.
- **Toto není právní rada.** Celý text je v [DISCLAIMER.md](../../DISCLAIMER.md). Licence třetích stran jsou uvedené
  v [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Poslechněte si

Ukázky bez trénování: krátká nahrávka člověka a pak text, který nikdy neřekl, ve stejném jazyce. Vygeneroval je Mimvox
na jedné RTX 4070. Po tréninku (RVC) bude váš vlastní hlas ještě věrnější.

| | Nahrávka | Text |
| --- | --- | --- |
| Angličtina: Reference | [reference.mp3](../../docs/samples/reference.mp3) | Pět krátkých vět z CMU ARCTIC spojených do jedné nahrávky: asi 13 sekund řeči, zbytek jsou pauzy |
| Angličtina | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukrajinština: Reference | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukrajinština | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Němčina: Reference | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Němčina | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

Anglická reference je z [CMU ARCTIC](http://festvox.org/cmu_arctic/), ukrajinská a německá z
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0); změněna je u nich jen hlasitost.
Nahrávky CMU ARCTIC: Copyright (c) 2003 Carnegie Mellon University; jejich licence je
v [docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). Referenční nahrávka je upravená (pět
nahrávek spojených krátkými pauzami).

## Funkce

| Funkce | Popis |
| --- | --- |
| **Hlas z nahrávek, které už máte** | Na **Hlas** > **Nahrávání** přetáhněte zvuk nebo video s jedním člověkem (hlasovou zprávu, podcast, video): nic se nečte a nevybírá se žádná předloha. Aplikace se zeptá, čí je to hlas (nový, nebo další nahrávky vybraného), soubory vyčistí a spojí a hlas hned mluví; od tří minut ho lze i natrénovat. |
| **Předlohy pro nahrávání** | Nebo čtěte text na obrazovce: **Rychlá** (asi 1 minuta, hned k použití, bez tréninku), **Standardní** (asi 6–7 minut, natrénuje model barvy hlasu, ověřené nastavení) nebo **Pro** (asi 15–20 minut, nejlepší podobnost), s texty napsanými pro každý ze 70 jazyků, kterými hlasové modely mluví. Vždy jedna část, velké písmo, jedna klávesa pro začátek i konec, automatické ukládání i přechod dál. |
| **Vlastní text** | Chcete číst raději něco jiného? Vložte svůj text a aplikace ho rozebere: počet slov, odhad délky čtení, **pokrytí hlásek** (které hlásky jazyka text obsahuje a které chybí) a hodnocení (příliš krátké, zero-shot, stačí na trénink, skvělé). Pak text rozdělí na části po 60–90 sekundách. |
| **Kontrola kvality nahrávky** | Každá nahrávka se hned zkontroluje: délka, špičková úroveň, přebuzení, hlasitost, šumové pozadí, odstup signálu od šumu a ticho. Dostanete jasné hodnocení (v pořádku, s výhradami, špatné) a radu, například „Příliš tiché: přibližte se k mikrofonu“, takže znovu nahráváte před tréninkem, ne po něm. |
| **Odstranění šumu v pozadí** | Větrák, brum, ulice i lidé mluvící poblíž se odstraňují už při nahrávání (DPDFNet2, na procesoru, bez grafické karty). Každá nahrávka má přepínač **Původní \| Bez šumu**, takže sami volíte, která se použije k tréninku a jako referenční nahrávka. Volitelný modul **Lepší odstranění šumu** (Inworld Voice Isolator) dává čistší kopie. |
| **Trénink jedním kliknutím** | Klikněte na **Spustit trénink** na **Hlas** > **Trénink**. Aplikace připraví data, vyhodnotí je, natrénuje model barvy hlasu, vytvoří jeho index, ukazuje průběh a odhad času a trénink lze zrušit. Počet epoch se volí podle délky nahrávky. |
| **Rychlé průběžné generování** | Napište text anglicky, ukrajinsky nebo jiným podporovaným jazykem a klikněte na **Generovat**. Dlouhý text se rozdělí na úseky a každý se přehraje, jakmile je hotový, zatímco zbytek se ještě generuje. Modely zůstávají během práce načtené, takže druhá věta je mnohem rychlejší než první. |
| **Značky řeči** | Napište `[laugh]`, `[sigh]`, `[oh]`, `[ah]` nebo `[hmm]` pro zvuk, `[whisper]`, `[shout]`, `[sad]`, `[happy]` nebo `[angry]` pro styl zbytku věty a `[slow]` nebo `[fast]` pro jeho rychlost. Tlačítko **Značky** na kartě Řeč je vkládá, zvýrazňuje a říká, které z nich zvolený model používá. Stejné značky fungují v Knize, v Úpravách, v API i v MCP. |
| **Aplikace ve vašem jazyce** | Všechny obrazovky, zprávy hlasového jádra i poznámky k vydáním jsou v angličtině, ukrajinštině, ruštině, němčině, francouzštině, španělštině, italštině, japonštině, zjednodušené čínštině, brazilské portugalštině, korejštině, hindštině, turečtině, polštině, indonéštině a češtině. Jazyk přepíná vlajka v horní liště; při prvním spuštění se vybere jazyk systému. |
| **V klidu nenáročný, při zátěži bezpečný** | Modely se načítají, až když jsou potřeba, a po 10 minutách nečinnosti paměť opustí: nečinný Mimvox zabírá asi 0,3 GB RAM a na grafické kartě nic. Každý proces s modelem je omezený na paměť, která je volná, takže generování, které se nevejde, skončí srozumitelnou zprávou; počítači kvůli němu paměť nedojde. |
| **Audioknihy** | Otevřete knihu (EPUB, DOCX, ODT, FB2, PDF s textem, TXT v jakémkoli kódování, Markdown, HTML, RTF, titulky) a režim **Kniha** ji přečte vaším hlasem, jeden soubor na kapitolu (WAV, MP3, ...; volitelně jeden M4B se značkami kapitol). Kapitoly se najdou podle struktury knihy a lze je zaškrtávat, přejmenovávat, dělit i spojovat. Celé věty, pauzy podle interpunkce, všechny kapitoly stejně hlasité. Pozastavit a pokračovat můžete kdykoli, i po zavření aplikace; průběh ukazuje kapitolu, zbývající čas a rychlost. Krátké textové soubory se otevřou rovnou na kartě Řeč. **Jeden, dva nebo tři hlasy:** místní jazykový model (Gemma 4, volitelný) zjistí, kdo říká kterou repliku, a vypravěč, muži a ženy čtou vlastními hlasy, vašimi nebo vygenerovanými pro danou knihu. |
| **Nativní anglický akcent** | Hlas nahraný v ukrajinštině (nebo v jiném jazyce) by anglicky mluvil s vaším akcentem. Volba **Nativní (americký)**, výchozí, když referenční nahrávka není v angličtině, nechá text říct rodilého amerického mluvčího z veřejného korpusu CMU ARCTIC a pak mu dá barvu vašeho hlasu: bez tréninku podle referenční nahrávky (převod hlasu zero-shot z modelu Chatterbox, nainstaluje se s aplikací), nebo po natrénování vaším vlastním hlasovým modelem a ve vaší výšce, což je věrnější. Funguje i v Úpravách v režimech Překlad a dabing a Nové namluvení do angličtiny. |
| **Dabing videa, hudba zůstane** | Přetáhněte video na kartu **Úpravy** a Mimvox ho přeloží a nadabuje (nebo nově namluví, nebo převede hlas) vaším hlasem a zapíše kopii videa s novým hlasem: původní hudba a zvukové efekty se oddělí od starého hlasu a zůstanou pod vaším v původním poměru, obraz se zkopíruje bez nového kódování. Nebo uložte jen zvuk. |
| **Historie a export** | Každý výsledek se uloží jako jeden soubor ve zvoleném formátu (výchozí je WAV, dále MP3, FLAC, OGG, Opus, M4A, AIFF). Můžete ho znovu přehrát nebo exportovat do jiného formátu. |
| **Více hlasů** | Mějte víc než jeden hlas (například „Studio“ a „Doma“), přejmenovávejte je, mažte a sledujte, kolik má který dat. |
| **Import modelu RVC** | Už máte model RVC nebo Applio (`.pth`, volitelně `.index`) svého hlasu, nebo někoho, kdo souhlasil? **Importovat hlasový model…** z něj a z krátké čisté nahrávky udělá natrénovaný hlas bez tréninku. |
| **Dva posuvníky** | **Výraznost** a **Podobnost hlasu**. Ověřené výchozí hodnoty jsou už nastavené; na nic jiného nemusíte sahat. |
| **Místní API a MCP** | Zapněte **Nastavení** > **API** a Mimvox mohou přes HTTP používat i jiné programy: endpointy pro řeč a přepis kompatibilní s OpenAI, všechny metody jádra, živý průběh a interaktivní dokumentace na `/docs`. Díky `mimvox-mcp` může Claude a další asistenti AI mluvit vaším hlasem a číst knihy. `mimvox-server` to vše spustí bez okna. Viz [Místní API a MCP](#místní-api-a-mcp). |
| **Soukromí od základu** | Žádný účet, žádný cloud, žádná telemetrie. Instalace jednou stáhne modely; potom aplikace funguje offline. Sama od sebe posílá jediný požadavek: po spuštění zjistí, zda je nová verze (lze vypnout). Jedna výjimka: s komerční licencí se aplikace ptá licenčního serveru, když zapnete komerční režim, když licenci načtete nebo přenesete a když se spustí v komerčním režimu. Posílá soubor s licencí (s vaším jménem a číslem licence), náhodný identifikátor počítače, verzi aplikace a to, zda chcete licenci přenést. |
| **Označeno jako dílo AI** | Každý hlas, který Mimvox vygeneruje, nese ve zvuku značku a jeho soubory tag „AI-generated with Mimvox“, takže takovou řeč lze odlišit od skutečné nahrávky. **Nastavení** > **Zkontrolovat soubor** ji hledá ve zvukovém souboru nebo videu. |
| **Přesný ukrajinský přízvuk** | Volitelný modul (1,9 GB) čte ukrajinštinu z fonémů s vyznačeným přízvukem: o každém slově rozhoduje slovník a gramatika věty a přesně to také zazní (HolosTTS). Bez něj ukrajinsky mluví OmniVoice jako dřív. |
| **Další modely pro klonování hlasu** | Pět volitelných modulů přidává další modely pro Řeč a Knihu: VoxCPM2 (6,6 GB, 30 jazyků, v cizím jazyce se nejvíc drží vašeho hlasu), Chatterbox (4 GB, 23 jazyků, v angličtině velmi věrný), ZONOS3-Mini (2,7 GB, 43 jazyků, umí šeptat, křičet a znít smutně, vesele nebo naštvaně), dots.tts (5,9 GB, 53 jazyků) a Qwen3-TTS (8,9 GB, 10 jazyků, umí i nové hlasy podle popisu). VoxCPM2 je asi 7× pomalejší než OmniVoice, Chatterbox a Qwen3-TTS asi 3× a dots.tts asi 2×; ZONOS3-Mini je rychlejší než OmniVoice. |
| **Aktualizace přímo v aplikaci** | Na novou verzi upozorní banner: **Aktualizovat** ji stáhne, ověří její podpis a nainstaluje, až aplikaci zavřete nebo kliknete na **Restartovat hned** (Windows, macOS, AppImage; u `.deb` je odkaz na stránku ke stažení). Číslo verze v záhlaví otevře okno **Aktualizace**: všechny verze s poznámkami, **Zkontrolovat aktualizace** a instalaci kterékoli verze, i starší. |

---

## Jak to funguje

```
 vaše nahrávka ──► referenční nahrávka (15–30 s) ──┐
                                                   ▼
 napsaný text ──► OmniVoice (zero-shot TTS, 70 jazyků, mluví jako vy podle referenční nahrávky)
                                                   │  řeč 24 kHz
                                                   ▼
                        model barvy hlasu RVC natrénovaný na vaší nahrávce (Applio)
                                                   │  40 kHz, převzorkováno na 44,1 kHz
                                                   ▼
                                          řeč vaším hlasem
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) je model pro převod textu na řeč typu zero-shot. Z
   krátké referenční nahrávky řekne podobným hlasem jakýkoli text v 70 jazycích. To samo o sobě je předloha *Rychlá*:
   úplně bez tréninku. Nahradil IndexTTS-2.5 (jen angličtina a čtyři další jazyky): na stejném anglickém textu a hlasu
   byl stejně zřetelný, věrnější mluvčímu a asi čtyřikrát rychlejší s méně než polovinou paměti.
2. **RVC** (Retrieval-based Voice Conversion, trénuje se pomocí [Applio](https://github.com/IAHispano/Applio)) se pak
   trénuje na vaší delší nahrávce. Převádí řeč zero-shot tak, aby její barva byla bližší vašemu hlasu. Podle míry
   podobnosti mluvčího (ECAPA) zvedne RVC anglický odstavec asi z 0,81 na 0,94, přičemž 0,93 je skóre vašich skutečných
   nahrávek mezi sebou. V jiných jazycích, než ve kterém jste nahrávali, se index RVC používá méně, aby slova zůstala
   zřetelná. Podrobnosti: [docs/performance.md](../../docs/performance.md).
3. **Trvale běžící jádro.** Aplikace jednou spustí jádro v Pythonu (podřízený proces). Jádro načte OmniVoice a pro
   natrénovaný hlas i RVC, až když jsou poprvé potřeba, a během práce je drží v paměti GPU, takže první zvuk věty přijde
   asi za 1–3 s; po 10 minutách nečinnosti paměť opustí a další věta je znovu načte (asi 10 s). Aplikace a jádro spolu
   mluví řádky JSON přes stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **Aplikace** je napsaná v Rustu na [Rune](https://github.com/anomalyco/rune), mikrofon a přehrávání zajišťují `cpal`
   a `hound`. Rozhraní se nikdy nezasekne a nikdy se neptá dokola: zprávy jádra i zvuk přicházejí jako události.

Víc: [docs/architecture.md](../../docs/architecture.md).

---

## Požadavky

| | |
| --- | --- |
| **GPU** | **Doporučuje se GPU NVIDIA s 8 GB VRAM nebo víc** (Windows a Linux). Aplikace vznikala a měřila se na RTX 4070 s 12 GB. Kolik který model zabere, je v části [Platformy a hardware](#platformy-a-hardware). |
| **GPU AMD** | **Méně otestované než NVIDIA; ve Windows novinka.** Karta Radeon, kterou podporují sestavení PyTorch pro ROCm (RX 6000 nebo novější), s 8 GB VRAM nebo víc. Instalace ji najde a nainstaluje PyTorch pro ROCm; samostatné ROCm není potřeba. V Linuxu potřebuje váš uživatel přístup k `/dev/kfd` (skupiny `render` a `video`); vyzkoušeno na RX 9070 XT. Ve Windows mějte aktuální ovladač AMD. |
| **GPU Intel** | **Vyzkoušeno ve Windows, v Linuxu ještě ne.** Karta Intel Arc (řada A nebo B) nebo procesor Core Ultra s grafikou Arc, ve Windows nebo Linuxu. Instalace ji najde a nainstaluje PyTorch pro XPU. Mějte aktuální grafický ovladač Intel; v Linuxu instalace napíše, který balíček Level Zero doinstalovat, pokud chybí. RVC (trénink a natrénované hlasy) běží také na GPU; část, která kartu Intel použít nemůže, přejde na procesor a aplikace to oznámí. |
| **macOS** | Apple Silicon přes MPS, ověřeno na MacBooku Pro s M5 Pro. Počítače Mac s procesorem Intel podporované nejsou. |
| **Jen procesor** | Funguje, ale pomalu: krátká věta trvá asi 1–4 minuty. Asi 12 GB RAM pro OmniVoice a 16 GB pro VoxCPM2 (orientačně, viz tabulka); s 8 GB mluví Chatterbox; nejrychlejší je tu ZONOS3-Mini, na stolním procesoru asi 0,6 s práce na sekundu řeči (viz [Platformy a hardware](#platformy-a-hardware)). |
| **Místo na disku** | **13 až 70 GB** (s kartou AMD na Linuxu 22 až 88 GB) podle toho, co nainstalujete: asi 13 GB pro hlasové jádro a jeden hlasový model, 70 GB se vším všudy, plus ~0,1 GB na hlas. Instalační obrazovka ukazuje velikost každé části. Instalace se zeptá na umístění (výchozí je místní složka s daty aplikací) a potřebuje tolik místa plus 4 GB volné (`--force` kontrolu přeskočí); `setup --move-to <dir>` přesune existující instalaci. Složka `runtime/index-tts` ze starší instalace (IndexTTS, ~19 GB) se už nepoužívá: instalace nabídne její smazání (`--remove-indextts`). |
| **Mikrofon** | Jakýkoli slušný mikrofon; stačí náhlavní souprava nebo stolní mikrofon 15–20 cm od úst. Viz [průvodce nahráváním](../../docs/recording-guide.md). |
| **Síť** | Je potřeba jednou, při instalaci, ke stažení nástrojů, běhového prostředí a modelů (několik GB z Hugging Face). |
| **Jazyk** | Řeč v 70 jazycích (jazyk textu se nastavuje). Nahrávat můžete anglicky; nejpřirozenějšímu akcentu v jiném jazyce pomůže krátká referenční nahrávka v tomto jazyce. |

---

## Rychlý start

1. Stáhněte instalační soubor pro svůj systém z
   [nejnovějšího vydání](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, nebo `.deb` pro Debian a Ubuntu); Windows a Linux na x64.
2. Spusťte Mimvox, vyberte, co nainstalovat, a klikněte na **Spustit instalaci**. Aplikace sama nainstaluje hlasové
   jádro a modely a v okně ukazuje průběh: asi 13 GB pro řeč s jedním modelem pro klonování hlasu, asi 33 GB i s
   tréninkem hlasu, překladem, nativním akcentem a odstraněním hudby. Co vynecháte, doinstalujete později jedním
   kliknutím na obrazovce, která to potřebuje.
3. Na **Hlas** > **Nahrávání** přetáhněte nahrávky, které už máte, nebo vyberte předlohu (či vložte vlastní text) a
   přečtěte ji. Začněte psát; **Hlas** > **Trénink** vytvoří věrnější kopii hlasu.

Podrobnosti (varování při prvním spuštění nepodepsaných instalačních souborů, umístění instalace, aktualizace) jsou
v [návodu k použití](../../docs/usage.md#1-install-and-first-start).

### Ze zdrojového kódu

Pro práci na samotném Mimvoxu:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux a macOS (.\setup.cmd ve Windows)
cd crates/desktop && cargo run --release
```

Instalační skript nainstaluje i nástroje, kterými se aplikace sestavuje (Rust, překladač C/C++), vytvoří dvě prostředí
Pythonu (hlasové jádro a Applio), stáhne modely a zapíše `runtime.toml`. Můžete ho kdykoli spustit znovu; co je hotové,
přeskočí.

## Použití

[Návod k použití](../../docs/usage.md) provede krok za krokem celou aplikací: instalace a složka s daty, nahrávání
(předlohy, vlastní text, mikrofon, import souborů), hlasy a referenční nahrávky, trénink s pozastavením a pokračováním,
mluvení v jiných jazycích, Úpravy (překlad a dabing videa, převod hlasu, nové namluvení), rady ke kvalitě a řešení
potíží.

## Místní API a MCP

Mimvox mohou používat i jiné programy a asistenti AI, na tomto počítači nebo v místní síti. Obojí je vypnuté, dokud to
nezapnete, a všechno stále běží na vašem počítači.

- **Místní HTTP API:** endpointy pro řeč a přepis kompatibilní s OpenAI (`POST /v1/audio/speech`, `POST
  /v1/audio/transcriptions`), všechny metody jádra přes `POST /rpc` (hlasy, řeč, audioknihy, Úpravy, trénink), živý
  průběh přes `GET /events` (Server-Sent Events) a nahrávání i stahování souborů přes `/files`.
- **Server MCP:** díky `mimvox-mcp` mohou Claude Desktop, Claude Code a další klienti Model Context Protocol vypsat vaše
  hlasy, namluvit text a vrátit zvuk, přečíst dokument jako audioknihu, pozastavit ji a pokračovat, sledovat dlouhé
  úlohy, přenášet soubory do API i z něj a volat kteroukoli metodu jádra.

**Zapnutí.** Tlačítkem se stavem vpravo nahoře (*Připraveno*) otevřete **Nastavení**, rozbalte **API** a klikněte na
**Zapnout API**: aplikace ho bude nabízet na `http://127.0.0.1:8765`, dokud je otevřená. Bez okna spusťte místo toho
`mimvox-server` (instaluje se vedle aplikace: `mimvox-server.exe` v instalační složce ve Windows,
`/usr/bin/mimvox-server` z `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` v macOS, nebo `./Mimvox.AppImage serve`).
Na jedné složce s daty běží jen jedno jádro, proto nejdřív zavřete aplikaci.

**Docker.** `ghcr.io/tarpetos/mimvox` spustí API i server MCP bez okna; viz
[V Dockeru](../../docs/usage.md#in-docker).

**Token a síť.** Programy na tomto počítači token nepotřebují, dokud není zapnuto **Vyžadovat token**; webové stránky
v prohlížeči se bez něj nedostanou dovnitř nikdy. **Místní síť** zpřístupní API z jiných počítačů a token vyžaduje vždy,
posílá se jako `Authorization: Bearer <token>`. Nastavení ho ukáže a zkopíruje; `mimvox-server token show` ho vypíše.

**Dokumentace.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) je interaktivní přehled všech endpointů a
metod jádra, které tu můžete rovnou vyzkoušet; `/openapi.json` je totéž jako soubor OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "Můj hlas", "input": "Ahoj! Tohle je můj vlastní hlas."}' \
  -o ahoj.mp3
```

Klientské knihovny OpenAI fungují se základní URL `http://127.0.0.1:8765/v1` a s tokenem jako klíčem API (dokud token
není vyžadován, stačí jakýkoli klíč). `voice` je název nebo id hlasu; `response_format` může být `mp3`, `wav`, `flac`,
`opus`, `aac` nebo `pcm`.

**MCP.** Se zapnutým API přidejte `mimvox-mcp` ke svému asistentovi. Claude Desktop (Settings, Developer,
**Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<vy>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

V macOS je příkaz `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, z `.deb` `/usr/bin/mimvox-mcp` a u AppImage
cesta k němu s `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <tato cesta>`. Na tomto počítači najde
`mimvox-mcp` token sám; pro jiný počítač předejte `--url http://<adresa>:8765` a token v `MIMVOX_API_TOKEN`. Pak
požádejte například: „Přečti tento odstavec mým hlasem a ulož ho jako MP3.“

Podrobnosti jsou v [návodu k použití](../../docs/usage.md#settings-the-local-api): všechna nastavení, konfigurace pro
každý systém, server bez okna a nástroje MCP. Na všechno, co takto vznikne, platí stejná pravidla o souhlasu a
licenci.

## Sestavení

Instalační soubory aplikace vytvářejí skripty ve `scripts/build/`, jeden pro každý operační systém (jmenují se
`build-*.sh` a `build-*.ps1`); výstup jde do `dist/`. Volby každého skriptu jsou popsané v jeho záhlaví. Nastavení
balíčků je v `crates/desktop/Packager.toml`, ikony v `tools/release/icons/`.

Modely jsou velké a mají vlastní licence, proto je na počítač každého uživatele stahuje instalace a nejsou přibalené;
viz [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Struktura projektu

```
crates/desktop/        aplikace v Rustu, program mimvox (rozhraní Rune, mikrofon a přehrávání)
  src/audio/           nahrávání a přehrávání (cpal, hound)
  src/ui/              obrazovky: úvod, nahrávání, trénink, hlasy, řeč (s režimem Kniha, book.rs), úpravy
crates/engine-client/  klient procesu jádra a typy protokolu (sdílí je aplikace a server)
crates/api/            místní HTTP API nad protokolem jádra (nabízí ho aplikace z Nastavení, nebo mimvox-server)
crates/server/         mimvox-server: HTTP API bez okna
crates/mcp/            mimvox-mcp: server MCP pro asistenty AI, klient HTTP API
engine/                jádro v Pythonu (mimvox_engine), běží ve virtuálním prostředí jádra
  src/mimvox_engine/
    server.py          server s řádky JSON
    tts.py, rvc.py     generování řeči a klient RVC (rvc_worker.py běží v prostředí Applio)
    textimport.py      dokumenty na čistý text a kapitoly (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audioknihy: čtení knihy s pokračováním; dělení textu, pauzy a úrovně
    backends/          hlasový model: proces OmniVoice, normalizace textu (čísla, zkratky)
    dataset/           kontrola nahrávek, rozbor textu, správa dat
    training/          řízení tréninku RVC
presets/<lang>/        texty ke čtení (Quick, Standard, Pro) pro každý jazyk: en uk de fr es pl ro
tools/setup/           setup.py (spouští ho aplikace při prvním startu, vývojáři přes setup.sh / setup.cmd)
tools/release/         ikony a pomůcky pro vydání
scripts/build/         sestavení instalačních souborů pro jednotlivé systémy
docs/                  architektura, průvodce nahráváním, výkon, snímky obrazovky
```

Kde jsou vaše data (hlasy, nahrávky, natrénované modely, vygenerovaný zvuk), popisuje
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Snímky obrazovky

<!-- The screenshots are produced from the real app by the UI build; see docs/screenshots/. -->

| Hlas > Nahrávání | Hlas > Trénink |
| --- | --- |
| ![Nahrávání části předlohy Standardní](../../docs/screenshots/record.png) | ![Průběh tréninku](../../docs/screenshots/train.png) |

| Řeč | Hlasy |
| --- | --- |
| ![Psaní textu a jeho přehrání vaším hlasem](../../docs/screenshots/speak.png) | ![Vaše hlasy](../../docs/screenshots/voices.png) |

| Kniha | Kniha ve třech hlasech |
| --- | --- |
| ![Čtení knihy do audioknihy, kapitolu po kapitole](../../docs/screenshots/book.png) | ![Hlas pro vypravěče, muže a ženy, mluvčí našel místní model](../../docs/screenshots/book-voices.png) |

| Úpravy | Video s titulky |
| --- | --- |
| ![Video nadabované do angličtiny vaším hlasem](../../docs/screenshots/redub.png) | ![Titulky přes vaše fotky, každá začíná ve svůj čas](../../docs/screenshots/redub-subtitles.png) |

| Návrh | Ukázky v Návrhu |
| --- | --- |
| ![Vytvoření nového hlasu podle pohlaví, věku, výšky a akcentu](../../docs/screenshots/design.png) | ![Ukázky nových hlasů, jedna se ukládá jako hlas](../../docs/screenshots/design-takes.png) |

| Export jako video | Nastavení |
| --- | --- |
| ![Exportovat jako: video s titulky přes fotky](../../docs/screenshots/usage-export-video.png) | ![Nastavení: volitelné části hlasového jádra](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Nastavení: místní API pro skripty a asistenty AI](../../docs/screenshots/usage-settings-api.png) | |

---

## Řešení potíží

| Problém | Co dělat |
| --- | --- |
| **Stahování modelu skončí vypršením času nebo chybou připojení k Hugging Face.** Soubory modelů jsou velké (několik GB). | Spusťte instalaci znovu: stahování pokračuje a hotové soubory se přeskočí. Pokud je připojení k huggingface.co pomalé nebo filtrované, nastavte `HF_ENDPOINT` na zrcadlo nebo `HF_HUB_DOWNLOAD_TIMEOUT=120` pro delší limit a zkuste to znovu. |
| **„Není dost volné paměti GPU“ nebo „není dost volné paměti (RAM)“.** Mimvox dá každému modelu jen paměť, která je volná, a úlohu, která se nevejde, zastaví, místo aby počítači došla paměť. | Zavřete jiné programy, které používají grafickou kartu nebo hodně paměti (hry, video, prohlížeče s hardwarovou akcelerací, jiné modely), a zkuste to znovu. Praktické minimum je 8 GB paměti grafické karty; s 12 GB je to pohodlné. Netrénujte během generování. |
| **„... teď to nejde spustit, není dost volné RAM / na grafické kartě není dost volné paměti“.** Model se nevešel do právě volné paměti (kvůli jiným programům, nebo je na tento počítač příliš velký); uvolnil se a nic jiného se nezastavilo. Zpráva uvádí model a kolik bylo volno. | Zavřete programy, které používají grafickou kartu nebo hodně paměti, a zkuste to znovu, nebo v nabídce Model zvolte jiný model (Chatterbox běží na 4GB kartě nebo s 8 GB RAM). |
| **První věta trvá dlouho.** | První věta načítá modely (samotné RVC trvá asi 16 s studené a 1,7 s zahřáté). Další věty jsou mnohem rychlejší. Po 10 minutách bez použití modely paměť opustí, takže první věta po přestávce je znovu načte (asi 10 s). |
| **Moje nahrávka je „příliš tichá“.** | Dejte mikrofon 15–20 cm od úst, zvyšte vstupní úroveň v nastavení zvuku systému a nahrajte to znovu. Vyhněte se mikrofonu notebooku, který je daleko od vás. |
| **Moje nahrávka je „přebuzená“ nebo „příliš hlasitá“.** | Dejte mikrofon dál, snižte vstupní úroveň a nemluvte přímo do něj (dejte ho trochu stranou, ať nezachytí výdech u hlásek jako p a b). Danou část nahrajte znovu. |
| **Hlas má v jiném jazyce cizí akcent.** | OmniVoice přenáší akcent referenční nahrávky do cílového jazyka: s anglickou referencí zní ukrajinština lehce anglicky. Uložte do složky hlasu 7–12 s své řeči v daném jazyce jako `reference_<lang>.wav` (například `reference_uk.wav`); použije se pro tento jazyk. Pro angličtinu je tu i **Akcent: Nativní (americký)** (bez tréninku; viz návod k použití). |
| **„Nativní (americký)“ je u nenatrénovaného hlasu zašedlý.** | Není nainstalovaný převodník hlasu zero-shot (Chatterbox). Zavřete aplikaci a spusťte instalaci znovu (přidá asi 1,1 GB), nebo hlas natrénujte. |
| **Hlas mluví nesrozumitelně nebo jiným jazykem.** | Zkontrolujte, zda nastavený jazyk odpovídá textu. V jazyce, ve kterém jste nenahrávali, držte *Podobnost hlasu* na střední hodnotě: vysoký index RVC táhne hlásky k jazyku nahrávky (jádro ho tam už omezuje na 0,3). |
| **U několika krátkých úseků se při tréninku objeví varování, že určování výšky (rmvpe) přešlo na CPU.** | Neškodné. Několik velmi krátkých úseků nemůže běžet na GPU, a tak se zpracují na procesoru. |
| **Export do MP3 zní špatně nebo selže.** | RVC vytváří zvuk 40 kHz, který MP3 neumí uložit. Aplikace ho nejdřív převzorkuje na 44,1 kHz; když exportujete sami, udělejte totéž. |
| **Výsledek nezní dost jako já.** | Použijte předlohu **Standardní** nebo **Pro** (Rychlá je jen zero-shot), nahrávejte všechny části ve stejné místnosti a stejným mikrofonem a zvyšte *Podobnost hlasu*. Viz [průvodce nahráváním](../../docs/recording-guide.md). |

Něco jiného? Zeptejte se v [Discussions](https://github.com/tarpetos/mimvox/discussions) nebo na [Discordu](https://discord.gg/Vkcd8dRpQe), nebo u chyby [založte
issue](https://github.com/tarpetos/mimvox/issues/new/choose).

---

## Dokumentace

Tyto stránky jsou v angličtině.

| Stránka | O čem je |
| --- | --- |
| [Návod k použití](../../docs/usage.md) | Všechny obrazovky krok za krokem, Nastavení, místní API a MCP, řešení potíží |
| [Architektura](../../docs/architecture.md) | Aplikace, jádro a proces RVC, uložení dat, přehled protokolu |
| [Průvodce nahráváním](../../docs/recording-guide.md) | Mikrofon, místnost, vzdálenost, úrovně, předlohy, kolik dat potřebujete |
| [Výkon](../../docs/performance.md) | Změřená rychlost, doba tréninku a míra podobnosti |
| [Protokol jádra](../../docs/protocol/README.md) | Protokol mezi aplikací a jádrem |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Souhlas a odpovědnost |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | Licence pro placenou práci |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licence použitého softwaru a modelů |
| [Seznam změn](../changelog/CHANGELOG_CS.md) | Co se změnilo |

## Licence

Copyright 2026 [tarpetos](https://github.com/tarpetos). Všechna práva vyhrazena s výjimkou těch, která uděluje licence.

Zdrojový kód je dostupný pod licencí [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): smíte ho používat,
měnit a sdílet k jakémukoli **nekomerčnímu** účelu (osobní použití, studium, výzkum, koníčky a použití v charitách,
školách a veřejných institucích). **Placená práce s aplikací vyžaduje [komerční licenci](../../COMMERCIAL-LICENSE.md)**:
jednou 29 $ + DPH (při nákupu z Česka 799 Kč včetně DPH), bez omezení platnosti, [koupit ji můžete
tady](https://hevlich.com/mimvox/commercial). Nevztahuje se na komerční použití zdrojového kódu; na to se zeptejte
autora. Příspěvky se přijímají za podmínek uvedených v [CONTRIBUTING.md](../../CONTRIBUTING.md).

Součásti třetích stran a modely, které stahuje instalace, mají vlastní licence: viz
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Zodpovědné používání: [DISCLAIMER.md](../../DISCLAIMER.md).
Otázky a hlášení chyb: založte issue na stránce projektu na GitHubu.
