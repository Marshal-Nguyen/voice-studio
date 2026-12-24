# Seznam změn

## Unreleased

* **Už žádné falešné „nedostatek volné paměti RAM“ na Linuxu:** model se zastavil při načítání, když na paměť čekal jiný
  program, i když volné paměti bylo dost. Mimvox teď model zastaví, jen když na paměť čeká sám Mimvox.
* **Qwen3-TTS, další hlasový model:** klonuje váš hlas v deseti jazycích (němčina, angličtina, španělština,
  francouzština, italština, japonština, korejština, portugalština, ruština a čínština) a v Návrhu vytváří nové hlasy
  podle vašich vlastních slov. Je-li nainstalovaný i dots.tts, mluví tyto hlasy všemi 70 jazyky. Funguje v komerčním
  režimu. Nainstalujete ho v **Nastavení** > **Moduly**.
* **Styl ukazuje jen to, co funguje:** Výraznost a Kvalita se už nezobrazují u hlasového modelu, který je nepoužívá.
* **Návrh přečte nejvýše 30 sekund:** v delším textu se hlas měnil a modely přidávaly vlastní zvuky. Návrh teď žádá
  kratší text; dlouhé texty hlasem, který si ponecháte, čte Řeč.
* **Návrh s dots.tts přečte nejvýše 12 sekund:** v delším textu se dots.tts často zastavil před koncem. Kde jazyk čte
  dots.tts, žádá teď Návrh text nejvýše na 12 sekund řeči.
* **RX 6700, 6600 a 6500 na Linuxu:** tyto karty teď spouštějí modely na grafické kartě; sestavení PyTorch pro Linux má
  kód jen pro čip RX 6800 a 6900, který zvládnou i ostatní karty RX 6000. Na takové kartě zatím nevyzkoušeno.

## 0.13.3

* **Značky přízvuku v ruském textu se dostanou k modelu Chatterbox:** Chatterbox čte všechna písmena jako malá a značka
  přízvuku (+ před přízvučnou samohláskou nebo čárka) k němu přicházela jako velké písmeno, takže se ztratila. Teď k
  němu přichází jako čárka za samohláskou.
* **Písmeno u čísla:** v ukrajinštině, ruštině a běloruštině velké písmeno napsané dohromady s číslem (třída 5А, dům
  12А, Ту-154А) splynulo s číslem a četlo se jako přízvučná samohláska. Teď se čte samostatně: п'ять А.
* **Značky přízvuku fungují na více místech:** přízvuk zapsaný velkým písmenem (замОк) se teď dostane i k modelům
  HolosTTS a Chatterbox, značka ve slově psaném velkými písmeny (ЗАМ+ОК) se už neztratí a slovo se značkou vedle čísla
  si zachová gramatiku: 5 тр+авня.
* **Fonémy modelu OmniVoice se čtou správně:** číslice přízvuku v [B EY1 S] se četly jako slova.
* **Turečtina s modelem Chatterbox:** ı se už nemění na i.
* **Knihy v perštině a indických jazycích:** neviditelné spojovací znaky, které patří k pravopisu, se při importu už
  neodstraňují.
* **Méně štítků v komerčním režimu:** model nebo modul jen pro osobní použití je šedý a po najetí ukazatelem řekne proč;
  štítek „Jen pro osobní použití“ vedle něj zmizel.
* **Instalace modulu nezastaví aplikaci:** řečový engine teď běží, i když se modul instaluje, takže lze mazat nahrávky a
  vytvářet řeč; restartuje se, až instalace a probíhající práce skončí.
* **Žádná druhá nabídka instalace:** obrazovky po instalaci modulu už několik sekund nenabízejí jeho instalaci znovu.
* **Správný průběh stahování:** stahování modelu počítá jen své soubory, takže zápisy jiných programů na disk ho už
  nenafukují a lišta se už nezastaví na 97 %.

## 0.13.2

* **Licenční text verze pro Mac App Store:** nově uvádí Vadyma Hevliche, který Mimvox v App Storu vydává, jako toho,
  kdo tam licenci uděluje. Nic dalšího se nemění a v ostatních verzích se nemění nic.

## 0.13.1

* **Návrh hlasu s VoxCPM2 v mnohem více jazycích:** když je nainstalovaný i dots.tts, hlas, který VoxCPM2 popíšete,
  mluví také například ukrajinsky, česky a rumunsky, s výslovností rodilého mluvčího. Funguje to i v komerčním režimu.
* **Seznam jazyků v Návrhu říká víc:** ukazuje, jak srozumitelně každý jazyk zní a zda vyžaduje dots.tts. Když vyberete
  jazyk, který ho vyžaduje, nebo model, který není nainstalovaný, Návrh nabídne instalaci.
* **dots.tts vytváří mnohem méně tichých nahrávek:** občas vrátil místo věty několik sekund ticha.
* **Upozornění k API odpovídá režimu:** když zapnete API v komerčním režimu, Mimvox už netvrdí, že komerční použití není
  dovoleno.
* **Hlas jako jeden soubor:** **Uložit do souboru…** u hlasu ho uloží i s referenčními nahrávkami a natrénovaným modelem
  jako jeden soubor `.mimvoice`. Na jiném počítači ho otevřeš přes **Importovat hlasový model…** > **Otevřít soubor s
  hlasem…**.

## 0.13.0

* **Nápověda k přízvuku pro ruštinu:** když je v **Styl** > **Jazyk** vybraná ruština, Řeč a Kniha ukazují, jak označit
  přízvuk slova: + před přízvučnou samohláskou, například м+ука.
* **Vlastní značka Mimvoxu ve zvuku:** vytvořená řeč teď místo vodoznaku Perth od Resemble AI nese velmi malé změny
  hlasitosti, aby Mimvox poznal svou vlastní řeč. Řeč z modelu Chatterbox nese dál i Perth.
* **Kontrola souboru:** **Nastavení** > **Zkontrolovat soubor** hledá tuto značku ve zvuku zvukového souboru nebo videa
  a řekne, kde je slyšet. Funguje bez internetu. Soubory vytvořené ve verzi 0.12.3 nebo starší nemají značku, kterou by
  šlo přečíst.
* **Licence pro komerční použití:** nový přepínač **Osobní** / **Komerční** nahoře v okně vám dovolí prodávat to, co
  vytvoříte, s licencí, která se kupuje jednou: [komerční licence](https://hevlich.com/mimvox/commercial). V komerčním
  režimu jsou zašedlé OmniVoice, hlasy navržené s ním a přesný přízvuk v ukrajinštině a řeč, kterou v něm vytvoříte,
  nese číslo vaší licence. Osobní režim zůstává zdarma. Komerční režim potřebuje hlasový model, který se smí používat
  komerčně, například ZONOS3-Mini (2,7 GB): pokud máte jen OmniVoice, nejdřív nějaký nainstalujte.
* **Komerční licence s `mimvox-server`:** `mimvox-server licence` načte licenci, vybere režim a ukáže stav. Když je
  vybraný komerční režim, server se bez platné licence nespustí.
* **Malá karta o licenci:** když licenci nemáte, aplikace ji ukáže v rohu nejvýš jednou denně, 5 až 10 minut po spuštění
  a nikdy, když pracuje. **Příště nezobrazovat** ji skryje natrvalo.

### Zásadní změny

* **Starší verze:** okno Aktualizace už nenabízí verze starší než tato. Neznají režimy Osobní a Komerční ani licenci.
  Zůstávají na [stránce vydání](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini mluví na Macu zřetelně:** na Apple Silicon říkal většinou nesmysly a trvalo mu to minuty. Teď tam běží
  na procesoru, který je pro tento model několikrát rychlejší než GPU Macu.
* **Čísla, data a časy se čtou správně:** ve většině jazyků se číslo před novou větou rozdělilo na dvě části (německé
  „2026. Dann“ znělo jako „zweihundertzwei, 6“) a stejně tak data jako `28. října` a `28. Oktober`. Data (`28.10.2026`),
  časy (`17:45`), velká čísla (`1.250.000`) a rozsahy (`10–20`) se teď čtou tak, jak je lidé říkají, ve 39 jazycích, ve
  kterých Mimvox převádí čísla na slova. V ukrajinštině už čas jako `0:39` nezastaví řeč chybou.
* **České jednotky a zkratky se čtou celé:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` a `ul.` se hláskovaly nebo
  zněly jako šum. Teď se čtou jako slova ve správném tvaru, stejně jako `2 knihy` („dvě knihy“), `do 5 km`
  a `Karel IV.`.
* **Aplikace v češtině:** všechny obrazovky, zprávy hlasového jádra, poznámky k vydáním i README. V českém systému se
  čeština vybere při prvním spuštění; přepnout na ni můžete vlajkou v horní liště.
* **Trénink hlasu využije GPU Intel i bez gitu:** instalace ho uměla připravit pro GPU Intel jen na počítači s gitem,
  jinde běžel na procesoru. Už nainstalovaný Mimvox na počítači s GPU Intel požádá o nové spuštění instalace. Když GPU
  nezvládne některý krok tréninku, pokračuje v něm procesor. Trénink na GPU Intel je teď také rychlejší a zabere méně
  paměti.

## 0.12.2

* **Žádné falešné chyby při instalaci modulu:** během instalace hlásila každá karta „Jádro neběží. Klikněte nahoře na
  ‚Zkusit znovu‘.“, i když takové tlačítko na obrazovce nebylo. Aplikace teď říká, že probíhá instalace a že se jádro
  samo znovu spustí.
* **ZONOS3-Mini řekne krátké řádky jen jednou:** řádek o 3 až 5 slovech často zazněl dvakrát nebo skončil blábolením,
  nejvíc s nativním americkým akcentem.
* **Značky stylu modelu ZONOS3-Mini fungují i v angličtině:** převodník pro nativní akcent mazal `[whisper]`, `[shout]`,
  `[sad]`, `[happy]` a `[angry]`. ZONOS3-Mini si z nahrávky bere jen zvuk hlasu, proto teď mluví bez tohoto převodníku a
  volba **Akcent** se u něj nezobrazuje.
* **Převod hlasu funguje i s nenatrénovaným hlasem:** Úpravy převedou soubor podle jeho krátké ukázky pomocí převodníku
  zero-shot z modulu **Nativní akcent**. Natrénovaný hlas dál používá vlastní model a je věrnější, proto režim trénink
  doporučuje a má pro něj tlačítko.
* **Nastavení API je celé přeložené:** tlačítko vedle portu (**Použít**) a zprávy o tom, proč se API nemůže spustit,
  zůstávaly ve všech jazycích anglicky.
* **ZONOS3-Mini nic nevynechá a opravdu křičí:** s některými hlasy občas místo věty zaznělo ticho a řádek o jednom nebo
  dvou slovech často skončil blábolením. Každá značka stylu teď zní po svém: `[whisper]` je skutečný šepot, `[sad]` je
  nižší, pomalejší a tišší, `[happy]` a `[angry]` už nekřičí a `[shout]` ano.
* **Zprávy o chybějící části říkají, co udělat v aplikaci:** u překladu, odstranění hudby a nativního akcentu odkazovaly
  na instalaci nebo její skripty. Teď odkazují na **Nastavení** > **Moduly**.
* **Nativní akcent zabere poloviční místo:** modul má 1,1 GB místo 2 GB. Místo Seed-VC používá převodník hlasu z modelu
  Chatterbox a jeho soubor sdílí s modulem **Chatterbox**. Po aktualizaci aplikace jednou požádá o spuštění instalace;
  ta pak starý převodník smaže.
* **Instalace spolehlivě získá ffmpeg:** ve Windows a Linuxu mohla selhat s „HTTP Error 404“, když se na serveru právě
  vyměňovalo nejnovější sestavení ffmpeg. Teď bere jedno pevné sestavení, ffmpeg 9.1, a soubor před použitím
  zkontroluje.

## 0.12.1

* **Instalace modelu už nevypadá zaseknutá:** ve verzi 0.12.0 se průběh zastavil na 1,3 GB, i když stahování
  pokračovalo. Instalace se teď před stahováním zeptá serverů na skutečnou velikost a aplikace ukazuje, který model
  instaluje. Po **Zrušit** počítá další pokus jen to, co zbývá.
* **Skutečné velikosti modulů:** velikost u každého modulu je teď to, co počítač ještě musí stáhnout, podle údajů ze
  serverů, nebo co se odebráním modulu uvolní. Dřív aplikace ukazovala pevná čísla.

## 0.12.0

* **Dva další modely pro klonování hlasu:** ZONOS3-Mini (3,7 GB, 43 jazyků) je rychlejší než OmniVoice a řídí se
  značkami `[whisper]`, `[shout]`, `[sad]`, `[happy]` a `[angry]`. dots.tts (6,6 GB, 52 jazyků) je asi 2× pomalejší. Oba
  běží na grafické kartě i na procesoru. Nainstalujte je v **Nastavení** > **Moduly**.
* **Mimvox v Dockeru:** obraz `ghcr.io/tarpetos/mimvox` spustí místní API a server MCP bez okna, na kartě NVIDIA nebo na
  procesoru, s modely ve svazku.
* **Příprava serveru bez obrazovky:** linuxový balíček lze teď připravit z terminálu, jak popisuje
  [On a server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); dřív se instalace zastavila,
  protože nenašla uv. Když `mimvox` spustíte bez obrazovky, řekne to místo pádu, a `mimvox --version` vypíše verzi.
* **Aktualizace pro .deb:** instalace z `.deb` se teď aktualizuje jako ostatní. **Aktualizovat** v aplikaci nainstaluje
  novou verzi bez hesla a přinese ji i `apt upgrade`. Balíček k tomu přidá vlastní podepsaný zdroj; verze, kterou máte
  teď, potřebuje ještě jednu ruční instalaci.
* **Karty se přepínají hned:** přechod mezi Hlasem, Řečí, Úpravami a Návrhem už se neprolíná, což bylo na 4K obrazovce
  pomalé a trhané.
* **Mazání bez poskočení:** když smažete hlas nebo ukázku v Návrhu, zbytek seznamu plynule dojede na místo a aktivním se
  stane další hlas v seznamu. Tlačítka přehrávání u ukázek mají obrys.
* **MP3, MP4 a další formáty se na Macu otevřou:** Mimvox tam nenašel ffmpeg, ani z Homebrew, a odmítal všechno kromě
  WAV, FLAC, OGG a AIFF. Instalace teď přidá vlastní kopii a aplikace, která žádnou nemá, požádá o nové spuštění
  instalace. Když se soubor odmítne, zpráva vyjmenuje formáty, které na vašem počítači fungují
  ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Lepší překlad v Úpravách:** Překlad a dabing teď používá Hy-MT3 (Apache-2.0) místo NLLB-200. Téměř nikdy nevynechá
  větu a ve většině jazyků je přesnější. Příští aktualizace ho stáhne (1,4 GB a s Lepším překladem dalších 5,1 GB)
  a staré modely smaže. Bosenština se překládá jako chorvatština.
* **Tři nové jazyky:** Mimvox mluví gudžarátsky, urijsky a makedonsky, s modelem OmniVoice nebo dots.tts, a má v nich
  texty ke čtení nahlas pro nahrání hlasu.
* **Všechny jazyky i bez OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini a dots.tts dohromady mluví všemi 70 jazyky. [Jak
  zřetelně který model mluví kterým jazykem](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Správné přepisy v 19 dalších jazycích:** volitelný Omnilingual ASR (3,9 GB) přepisuje gruzínštinu, barmštinu,
  khmerštinu, laoštinu, hebrejštinu, bengálštinu, malajálamštinu a 12 dalších jazyků, ve kterých Whisper chybuje: slova
  v ukázce hlasu, ze které se hlas kopíruje, i přepisy v Úpravách. Aplikace ho nabídne tam, kde takový jazyk vyberete,
  a je v **Nastavení** > **Moduly**.
* **API a asistenti AI toho umí víc:** nástroje MCP přijímají volby řeči z aplikace (kvalitu, výraznost, podobnost
  hlasu, nativní americký akcent, přesný ukrajinský přízvuk) a v `dub_video`, které teď dabuje i zvukové soubory, také
  model a překladač. Nové nástroje dají hlasu ukázku pro každý jazyk (`voice_sample`) a přidají do knihy kapitoly,
  přečtou je znovu nebo změní její nastavení (`manage_book`); `voice_recordings` odstraní z nahrávky šum. API
  kompatibilní s OpenAI vypisuje jen nainstalované modely, přijímá stejné volby a přepisuje řeč na
  `/v1/audio/transcriptions`.
* **Chatterbox dokončí své věty:** delší věty v čínštině, japonštině a korejštině usekával.
* **Nativní akcent není hlasitější než vaše nahrávka:** býval až o 6 dB hlasitější a nejhlasitější zvuky se ořezávaly.
* **Čistší odstranění hudby:** Úpravy a reference hlasu teď oddělují hlas od hudby pomocí Mel-Band RoFormer místo Hybrid
  Demucs. Hlas i pozadí jsou čistší. Je to pomalejší: 10 minut zvuku trvá na RTX 4070 asi 20 sekund a bez grafické karty
  přes 20 minut. Příští aktualizace ho stáhne (0,9 GB) a starý model smaže.
* **Auto vybere nejzřetelnější model:** v Řeči, Knize a Úpravách vezme **Auto** nainstalovaný model, který podle našich
  měření mluví daným jazykem nejzřetelněji, už ne první v seznamu. Když model vyberete jménem, použije se vždy on.
* **Vyrovnané řádky v Knize:** řádek o dělení dlouhých kapitol i řádek o čekací listině jsou teď uprostřed mezi svými
  oddělovači.
* **Přehlednější seznam knih:** kniha zastavená dřív, než se něco přečetlo, teď ukazuje „ještě nepřečteno“ místo „0 s“ a
  řádek už nekončí mezi číslem a jednotkou.
* **Kvalita a rychlost každého modelu:** nabídka Model ukazuje, jak zřetelně který model mluví zvoleným jazykem
  (**Dobrá**, **Ucházející** nebo **Slabá**) a jak je rychlý, a seznam jazyků v Řeči a Úpravách ukazuje totéž pro každý
  jazyk. Když na značku najedete ukazatelem, vysvětlí se. Všechno vychází z našich měření.

## 0.11.1

* **Instalace na openSUSE a dalších Linuxech, které mají certifikáty jinde než Ubuntu:** AppImage modely stáhne; dřív
  každé stahování skončilo chybou `FileNotFoundError`.
* **Místní API a MCP dohnaly aplikaci:** chyby uvádějí svůj `reason` (například `loading` nebo `path.denied`), popis API
  na `/docs` zahrnuje grafické karty AMD a Intel, všechny součásti i nastavení, se kterými kniha čte dál, a asistenti AI
  vědí o všech metodách jádra.

## 0.11.0

* **Lepší odstranění šumu běží jen na grafické kartě:** nahrávku čištěnou během tréninku hlasu, nebo když na kartě
  nebylo místo, zpracovával Inworld Voice Isolator na procesoru, což trvalo déle, než jádro čeká (se sestavením pro AMD
  desítky minut na minutu řeči), a selhalo to. Takovou kopii teď během sekund vytvoří vestavěné odstranění šumu a
  počítač bez grafické karty už tento modul neinstaluje.
* **GPU AMD ve Windows:** karty Radeon RX 6000 a novější spouštějí Mimvox na GPU i ve Windows, s PyTorch od AMD pro
  ROCm. Instalace připravená na procesoru přejde na kartu při příští aktualizaci.
* **GPU Intel, novinka nevyzkoušená na skutečném hardwaru:** karty Intel Arc a procesory Core Ultra s grafikou Arc
  spouštějí Mimvox na GPU ve Windows a Linuxu. Pokud takový hardware máte, napište prosím, jak to dopadlo, do
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **Instalace přijímá `--backend cuda|rocm|xpu|cpu`** pro kartu, kterou sama nenajde.
* **Modul, který se zastavil v půlce, se nainstaluje na další pokus:** když se přidávání Tréninku hlasu nebo Nativního
  akcentu zastavilo při rozbalování souborů (Zrušit, zavření aplikace, pád), každý další pokus během sekundy selhal a
  aplikace ukázala jen „při instalaci se něco pokazilo“. Instalace teď modul dokončí z toho, co zbylo.
* **Moduly se nainstalují, i když je v PATH první jiný git:** ve Windows přidání Tréninku hlasu nebo Nativního akcentu
  hned selhalo, když byl v `PATH` před Git for Windows git jiného programu (například z devkitPro) a neuměl ověřit
  certifikát GitHubu. Když git zdrojový kód modulu nezíská, instalace ho teď stáhne jako archiv.
* **Instalace si vede protokol:** všechno, co instalace vypisuje při instalaci, aktualizaci nebo přesunu složky s daty,
  se teď zapisuje do `logs/setup.log` ve složce s daty (do složky s nastavením Mimvoxu, když složku s daty nelze použít)
  a při neúspěchu se zobrazí tlačítko Otevřít protokol, takže si důvod můžete přečíst.
* **Odinstalace smaže i složku s daty s neanglickým názvem nebo dlouhou cestou:** ve Windows odebrání hlasového jádra
  s modely, nebo všeho, nechalo složku s daty beze změny, když její cesta obsahovala třeba azbuku (`D:\Мої голоси\дані`)
  nebo měla přes 260 znaků, takže na disku zůstaly desítky gigabajtů.
* **Aktualizace ve složce s daty, která má v cestě `:`:** v Linuxu a macOS aplikace takovou instalaci (například
  `~/old:install`) nemohla aktualizovat: instalace se hned zastavila a aplikace ukázala jen obecnou chybu. Teď ji
  aktualizuje stejně jako `setup.sh`.
* **Cesty se ověřují u systému:** soubor, složka nebo název souboru, které nelze použít (složka tam, kde se čeká soubor,
  název, který by Windows změnil, například s tečkou na konci, cesta pro Windows příliš dlouhá, neexistující složka), se
  teď odmítnou srozumitelnou větou místo technické chyby, pádu nebo uložení do jiné složky.
* **`MIMVOX_FFMPEG` a `MIMVOX_UV` jsou přísné:** když je některá nastavená a neukazuje na ffmpeg nebo uv, Mimvox to
  řekne a nespustí se, místo aby tiše použil jinou kopii; ostatní nastavení složek a souborů `MIMVOX_*` se kontrolují
  stejně.
* **Poškozený záznam o umístění instalace otevře úvodní obrazovku:** když `location.toml`, kde je uloženo umístění
  Mimvoxu, nelze přečíst nebo uvádí nepoužitelnou složku, aplikace otevře úvodní obrazovku s výzvou znovu zvolit
  umístění a instalace se zastaví, místo aby obě použily výchozí složku.
* **Cesty se předávají jiným programům beze změny:** ffmpeg, uv, jádro i správce souborů dostanou cestu, kterou čtou
  jako tentýž soubor; vaše položky v `PATH` a `PYTHONPATH` zůstávají, jak jsou; přesun dat, odebrání součástí i
  odinstalace fungují ve složkách s cestou přes 260 znaků. Složka, která má v názvu `;` (Windows) nebo `:` (Linux,
  macOS), se odmítne hned při výběru, protože programy v ní by nebylo možné najít. Složka s daty dostupná přes odkaz
  (symlink) se teď přesune jako každá jiná a po nezdařeném přesunu Mimvox dál používá starou složku.
* **Plný disk, obsazený soubor nebo ztracená složka s daty se ohlásí srozumitelně:** když se zaplní disk, soubor drží
  jiný program, složka je jen pro čtení nebo během práce zmizí disk se složkou s daty, Mimvox to řekne jasnou větou
  místo „Něco se pokazilo“ a nedokončený výsledek, export ani titulky po sobě nenechá tak, aby vypadaly hotové. Export
  do WAV na plný disk zachová soubor, který tam už byl, a na nastavení, které nelze uložit, upozorní, zatímco původní
  nastavení zůstane.
* **Zastavený přesun dat lze spustit znovu:** přesun složky s daty, který se zastavil kvůli plnému disku nebo ho někdo
  zastavil, se novým spuštěním dokončí a žádný soubor nezůstane useknutý; odebrání části na disku jen pro čtení skončí
  zprávou místo technické chyby.
* **Hlas, jehož smazání se zastavilo, zůstane v seznamu:** když jiný program drží soubor mazaného hlasu, hlas zůstane
  v seznamu a aplikace řekne proč, dokud ho nebude možné smazat.
* **Kontrolují se i soubory, které uvádí jádro:** výsledek nebo jiný soubor, který jádro vrátí, se před použitím ověří
  u systému, a když ho nelze použít, aplikace ho odmítne srozumitelnou větou.

## 0.10.5

* **uv 0.13.13:** instalační soubory a `setup.sh` / `setup.cmd` teď nesou uv 0.13.13 místo 0.12.18, poslední verze
  starší řady, která v některých argumentech ještě usekávala cesty s mezerami.
* **Umístění instalace ve Windows:** složka s daty, jejíž cesta je pro Windows příliš dlouhá (přes 80 znaků s vypnutými
  dlouhými cestami), se odmítne hned a srozumitelně, místo aby instalace selhala v půlce; uvozovky kolem vloženého
  umístění se odstraní a aplikace spustí jádro i ze složky, která má v cestě `;`.
* **Dlouhé knihy už nezaplní paměť:** neslyšitelný vodoznak si nechával asi 20 MB paměti za každý označený kousek řeči,
  takže dlouhá kniha mohla po několika hodinách zaplnit celou paměť počítače; ve Windows mohla přestat reagovat plocha.
  Teď zůstává pod 1 GB, ať je kniha jakkoli dlouhá.
* **Hlídání paměti ve Windows počítá jen se stránkovacím souborem, který Windows dokáže zvětšit:** předpokládalo, že
  stránkovací soubor spravovaný Windows může narůst na trojnásobek RAM, ale Windows ho zastaví na osmině disku, takže
  Mimvox mohl použít víc paměti, než počítač měl.

## 0.10.4

* **Instalace ve Windows zase funguje:** ve verzích 0.10.2 a 0.10.3 nemohla nainstalovaná aplikace ve Windows přidat
  hlasové jádro a hlasové modely („invalid value ... for '--constraints'“). Aplikace předávala instalaci svou složku v
  dlouhém tvaru Windows `\\?\D:\...` a instalace z něj udělala neplatnou adresu souboru. Linuxu a macOS se to netýkalo.
* **Poznámka o čekací listině se u dlouhé knihy ukáže od začátku:** Kniha ukazovala poznámku o rychlejším čtení v
  cloudu, až když znala čas na vytvoření, takže se na Macu a u modelů bez odhadu rychlosti objevila až po první
  kapitole. Když rychlost ještě není známá, ukáže se teď u knihy, která je dlouhá při jakékoli rychlosti, jakou počítač
  může dosáhnout: víc než půl hodiny zvuku na Macu nebo na procesoru, víc než pět hodin na grafické kartě. Samotný čas
  se dál zobrazí, až když je známý.

## 0.10.3

* **Čas na vytvoření knihy je zase správný:** verze 0.10.2 si pamatovala jednu změřenou rychlost pro všechny způsoby
  čtení, takže po ukrajinské knize čtené přes HolosTTS, asi 50× rychleji než v reálném čase, ukázala u anglické knihy
  čtené přes OmniVoice minuty místo hodin. Změřená rychlost teď platí jen pro stejný model, kvalitu, hlas, jazyk a počet
  hlasů; s jiným nastavením ukazuje Kniha odhad podle grafické karty, dokud se nepřečte kapitola. Když není vybraná
  žádná kapitola, neukazuje čas žádný.
* **Restart po aktualizaci:** položka AppImage v nabídce ukazuje na novou verzi hned po instalaci, i když se aktualizace
  instaluje při zavření, a restartovaná aplikace počká, až se stará zavře, místo aby se někdy neotevřela.

## 0.10.2

* **Instalace funguje i ze složek s mezerami:** instalace hlasového jádra a hlasových modelů skončila chybou „File not
  found“, když byl Mimvox nebo jeho složka s daty v cestě s mezerou, například `D:\Program Files`. Opraveno ve Windows,
  macOS i Linuxu.
* **Další cesty s neobvyklými znaky:** fotky s `%` v názvu nebo ve složce se teď zobrazí a dostanou se do videí;
  **Zobrazit ve složce** ve Windows vybere soubor, i když jsou v cestě mezery nebo čárky; odinstalace najde složku s
  daty s jinými než anglickými písmeny, například `D:\Тарас\mimvox`; z takových složek se spustí i hlasy postav; položka
  AppImage v linuxové nabídce se spustí, i když má domovská složka v názvu `%`.
* **ffmpeg pro Linux se bere z GitHubu:** když ffmpeg není nainstalovaný, instalace stáhne přenosné sestavení. Původní
  stránka často neodpovídala a krok selhal; instalace teď bere stejná sestavení jako ve Windows.
* **Jak dlouho úloha potrvá, ještě než začne:** Kniha ukazuje čas na vytvoření vybraných kapitol, nejdřív podle grafické
  karty nebo procesoru a po první kapitole podle skutečné rychlosti tohoto počítače. Řeč ho ukazuje vedle počtu slov
  u víc než minuty řeči, Trénink říká, jak dlouho trval trénink na tomto počítači, a Úpravy ho před dabingem odhadnou
  podle dřívějších výsledků.
* **Čekací listina na plánovanou jednorázovou licenci:** Kniha (u práce delší než 30 minut), Trénink a upozornění „Žádné
  GPU se nenašlo“ mají řádek s tlačítkem **Zapsat se na čekací listinu**, které otevře webovou stránku; aplikace sama
  nic neodesílá. **Příště nezobrazovat** řádek natrvalo skryje. Samotný Mimvox zůstává zdarma.
* **OmniVoice mluví šesti dalšími jazyky:** hebrejštinou, malajštinou, tagalogem, khmerštinou, laoštinou a barmštinou,
  takže fungují i bez VoxCPM2 nebo Chatterboxu. Když je VoxCPM2 nainstalovaný, Auto a Návrh ho pro hebrejštinu,
  khmerštinu, laoštinu a barmštinu dál vybírají, protože v nich mluví zřetelněji.
* **Přepnutí jazyka platí i pro poznámky k vydáním:** okno Aktualizace je až do restartu ukazovalo v jazyce, ve kterém
  se aplikace spustila. Hned se teď mění i názvy v přehrávači, poznámky k nahrávkám, zprávy instalace a tréninku a chyba
  portu API.

## 0.10.1

* **Odstranění šumu z hotové nahrávky:** uložená nahrávka má vedle **Přehrát nahrávku** přepínač **Původní | Bez šumu**.
  **Bez šumu** použije pro trénink, referenční nahrávku a Řeč kopii bez šumu v pozadí; **Původní** vrátí nahrávku beze
  změny. Šum se odstraňuje už při nahrávání (DPDFNet2 od Ceva, založený na DeepFilterNet, 10MB model běžící na
  procesoru), takže kopie je připravená, jakmile skončíte, i na počítači bez grafické karty. Když přepnete během
  přehrávání, pokračuje se na stejném místě, takže se obě verze snadno porovnají. Volitelný modul **Lepší odstranění
  šumu** v Nastavení > Moduly dává čistší kopie (Inworld Voice Isolator), které vzniknou při prvním kliknutí na **Bez
  šumu**. Tato verze potřebuje aktualizaci součástí. Na macOS 13 funguje jen **Lepší odstranění šumu**, protože DPDFNet2
  vyžaduje macOS 14.
* **Vygenerovaná řeč je označená jako dílo AI:** každý hlas, který vytvoří Řeč, Kniha, Úpravy a Návrh (i přes API a
  MCP), nese neslyšitelný vodoznak (Perth od Resemble AI) a jeho soubory značku „AI-generated with Mimvox“, která
  zůstává i v exportech a videích.
* **Trénink se už nezastaví kvůli paměti, když je jí dost:** v Linuxu se krátké zaseknutí, například když trénink
  ukládal svůj průběh, počítalo jako nedostatek paměti, i když byla většina RAM volná. Mimvox teď model zastaví, jen
  když počítač musí zároveň číst paměť zpátky z disku.
* **OmniVoice umí použít nový hlas i na kartách jako GTX 1650:** kontrola nové referenční nahrávky tam selhala, protože
  váhy Whisperu s poloviční přesností dávají na takových kartách neplatné výsledky. Whisper se teď spustí znovu s plnou
  přesností a drží ji do konce relace.
* **MCP vypíše modely:** nový nástroj `list_models` vrátí každý nainstalovaný model pro klonování hlasu s jeho jazyky
  a značkami řeči, které používá. Nástroje pro knihy a nové namluvení uvádějí, že značky fungují i tam, a Redub teď
  nazývají „Edit“ jako aplikace.
* **Přepnutí jazyka změní všechny texty hned:** karty nahrávání se znovu načtou v novém jazyce, staré řádky s chybami
  zmizí a kroky instalace ukazují své názvy v novém jazyce.
* **Auto je v ukrajinštině zpět v seznamu modelů na kartě Řeč:** s nainstalovaným HolosTTS seznam ukazoval HolosTTS, ale
  ne Auto.
* **Texty se nelepí na okraje:** část s dvouřádkovým názvem má při nahrávání místo nad sebou i pod sebou a tlačítko
  exportu na kartě Výsledky v Řeči zůstává v každém jazyce uvnitř karty.

## 0.10.0

* **Aplikace v 15 jazycích:** tlačítko s vlajkou v horní liště vybírá jazyk: angličtina, ukrajinština, ruština, němčina,
  francouzština, španělština, italština, japonština, zjednodušená čínština, brazilská portugalština, korejština,
  hindština, turečtina, polština a indonéština. Při prvním spuštění se vybere jazyk systému. Řídí se jím všechny
  obrazovky: instalace, Hlas, Řeč, Kniha, Úpravy, Návrh, Nastavení, přehrávač, aktualizace, dialogy pro výběr souborů,
  chybové zprávy i vlastní zprávy hlasového jádra (chyby, kroky instalace, poznámky k nahrávkám, úrovně čtení a
  předlohy). Popisy pro VoxCPM2 v Návrhu zůstávají anglicky, protože je čte model. Klienti API a MCP dostávají
  angličtinu, dokud si přes `engine.language` nevyžádají jiný jazyk.
* **Poznámky k vydáním ve vašem jazyce:** okno Aktualizace i nabídka aktualizace ukazují poznámky ke každé verzi v
  jazyce aplikace.
* **Přeložená položka v nabídce a dotaz na mikrofon:** řádek aplikace v linuxové nabídce a dotaz macOS na přístup
  k mikrofonu se řídí jazykem systému, ve stejných 15 jazycích.
* **README v 15 jazycích,** každé s vlastními tlačítky ke stažení; mezi nimi přepíná lišta jazyků pod názvem.
* **Každý text se vejde do nejmenšího okna:** ve všech 15 jazycích při 1040×620 se názvy režimů v Úpravách zalomí na dva
  řádky, místo aby zasahovaly do vedlejší karty, Kniha nechává tlačítka „Přečíst knihu“ a „Pozastavit“ na očích (část
  s hlasy se posouvá), nabídka jazyků se posouvá, místo aby přetékala z okna, nabídka exportu ukazuje všechna nastavení
  fotek a texty, které dřív končily „…“, se zalamují. Test kontroluje v této velikosti každou obrazovku v každém jazyce.
* **Značky řeči pro každý model:** napište `[laugh]`, `[sigh]`, `[oh]`, `[ah]` nebo `[hmm]` pro zvuk, `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` nebo `[angry]`, aby se zbytek věty přečetl v tomto stylu, a `[slow]` nebo `[fast]` pro
  jeho rychlost. Tlačítko **Značky** na kartě Řeč je vkládá a říká, které skupiny zvolený model nepoužívá a který model
  ano; v textu jsou zvýrazněné a řádek pod ním vypisuje značky, které model vynechá. Stejné značky fungují v Knize,
  v Úpravách, v API i v MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Průvodce na kartě Řeč:** **Jak značky fungují** v seznamu značek vysvětluje značky řeči, slovní přízvuk (`+` před
  přízvučnou samohláskou) a fonémy OmniVoice, vždy s příkladem; šipkou se vrátíte do seznamu. Počet slov a délka řeči se
  přesunuly do řádku pod textovým polem a **Otevřít textový soubor** je teď ikona, takže se řádek nad textem vejde
  v každém jazyce.
* **Řeč pozná text v jiném jazyce:** když text vypadá na jiný jazyk, než je vybraný, řekne to řádek pod položkou
  **Jazyk** a **Přepnout** vybere jazyk textu.
* **Čtyři karty:** Hlas (Nahrávání a Trénink za přepínačem „1 Nahrávání | 2 Trénink“, průběh tréninku přímo na kartě),
  Řeč, Úpravy (dřív Redub), Návrh; karty jsou v každém jazyce tak široké jako jejich názvy.
* **Video se přehrává v liště přehrávače:** jeho obraz je na každé obrazovce miniaturou vedle názvu. Kliknutím se zvětší
  a dalším kliknutím pozastaví nebo pokračuje; Esc, kliknutí vedle nebo jiná karta ho vrátí zpátky. Dvojklik (nebo
  tlačítko celé obrazovky) ukáže jen obraz přes celou obrazovku; Esc ji ukončí.
* **Hlasitost v liště přehrávače:** posuvník a tlačítko ztlumení; úroveň se pamatuje do příštího spuštění.
* **Zprávy už nezakrývají tlačítka:** zpráva se teď objeví pod horní lištou; dřív na několik sekund zakryla „Generovat“
  a další tlačítka dole na obrazovce.
* **Úpravy bez hlasu:** řádek s výzvou k přidání hlasu se zalomí, místo aby zajížděl pod hlavní tlačítko.
* **Režim Kniha zůstává svižný i s dlouhými knihami:** vytvářejí se jen kapitoly poblíž viditelné části seznamu a
  kapitoly přečtené knihy se už nepočítají znovu při každém překreslení. S knihou o 46 kapitolách trvá překreslení karty
  Řeč 0,85 ms místo 1,3 až 2,1 ms a pohyb ukazatele nad ní 0,35 ms na snímek místo 0,5. Vývojová sestavení překládají
  své závislosti s optimalizací, a jsou proto asi třikrát rychlejší.
* **Vytížený Mac modely spustí, místo aby je zastavil:** s mnoha otevřenými programy přesouvá macOS při načítání modelu
  jejich nevyužitou paměť do swapu a Mimvox kvůli tomu zastavil OmniVoice, když zbývalo 30 % RAM, takže nemohlo nic
  mluvit. Model se teď zastaví, až když Mac čte paměť ze swapu zpátky, tedy když začne zpomalovat. Na Macu s 24 GB
  a otevřenými programy Chrome, Telegram a Cursor OmniVoice zase mluví; vedle programu, který drží obsazených 13 GB, se
  stále zastaví do sekundy.
