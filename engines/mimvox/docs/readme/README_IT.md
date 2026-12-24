<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <strong>🇮🇹 Italiano</strong> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-it.svg?label=versione" alt="Ultima versione"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI dell'ultima pull request unita"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-it.svg?label=download" alt="Download"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-it.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-it.svg" alt="sito web: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Chatta su Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-it-it.svg" alt="Scarica per Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-it-it.svg" alt="Scarica per macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-it-it.svg" alt="Scarica per Linux" height="48"></a>
  </p>
  <p><strong>Clona la tua voce sul tuo computer, poi scrivi un testo in una delle 70 lingue e ascoltalo con la tua voce.</strong></p>
</div>

Mimvox è un'applicazione desktop. Trascini registrazioni che hai già, oppure leggi al microfono un breve testo guidato;
l'app può addestrare un modello vocale a partire da questo materiale, e da quel momento scrivi qualsiasi testo in una
delle 70 lingue e lo senti pronunciato con la tua voce. Tutto gira sul tuo computer: le tue registrazioni, i tuoi
modelli vocali e il parlato generato non vengono mai caricati da nessuna parte.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: installazione, una voce dalle tue registrazioni o da una lettura, addestramento, sintesi vocale, un audiolibro e un doppiaggio con la tua voce" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Tutorial di Mimvox su YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Video sulla licenza commerciale di Mimvox su YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">In questo video vedremo tutta l'app: installazione, registrazione di una voce, addestramento, sintesi vocale, audiolibri, doppiaggio e creazione di nuove voci.</td>
    <td valign="top">Questo video parla di come guadagnare con Mimvox: qualche idea, e cosa ti offre la licenza commerciale.</td>
  </tr>
</table>

## Sostieni Mimvox

Mimvox è gratuito per uso personale: niente pubblicità, niente account, niente telemetria. Lo sviluppo da solo, a tempo
pieno, e cerco lavoro da sei mesi. Se Mimvox ti è utile, una donazione mi aiuta a continuare a lavorarci.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Sono anche aperto a offerte di lavoro: Rust, Python e ML del parlato. Se il tuo team assume, scrivimi su
[X](https://x.com/hevlichtaras).

## Piattaforme e hardware

Dove gira Mimvox e su cosa esegue i calcoli. Sintesi vocale, addestramento e Modifica girano sulla GPU quando ce n'è
una supportata; altrimenti girano sul processore, che funziona ma è parecchie volte più lento (addestrare una voce
richiede molte ore).

| Sistema | GPU NVIDIA | GPU AMD (RX 6000 e successive) | GPU Intel (Arc, Core Ultra; non testato su Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Sì** (CUDA) | **Sì** (ROCm) | **Sì** (XPU) | Sì, lento |
| **Linux** x64 | **Sì** (CUDA) | **Sì** (ROCm) | **Sì** (XPU) | Sì, lento |

| Sistema | Apple Silicon (M1 e successivi) | Intel |
| --- | --- | --- |
| **macOS** | **Sì** (MPS) | No |

Le schede AMD su Windows e le GPU Intel sono una novità della 0.11.0. La grafica Intel è stata testata su Windows con una Arc 140V (voce e addestramento), ma non ancora su Linux: se ne hai una su Linux, raccontaci com'è andata in [#233](https://github.com/tarpetos/mimvox/issues/233). La grafica Intel più vecchia (Iris Xe, UHD) usa il processore.

I Mac Intel non sono supportati: le build ufficiali di PyTorch per questi Mac si sono fermate alla 2.2, e il motore
vocale richiede la 2.11 o successiva. Windows e Linux ARM64 (portatili Snapdragon, schede ARM) non vengono compilati: le
loro GPU non sono supportate da PyTorch, quindi tutto girerebbe sul processore, e nessuno li ha provati.

- **Installer:** Windows `setup.exe`, Linux `.AppImage` e `.deb` (tutti x64) e un `.dmg` per macOS su Apple Silicon;
  ogni [versione](https://github.com/tarpetos/mimvox/releases/latest) li include tutti.
- **Memoria video:** si consigliano 8 GB o più; con 12 GB girano tutti i modelli.
- **Quanto richiede ogni modello:** il picco di un modello al lavoro, misurato su una RTX 4070 (Linux) con un testo di
  145 parole o una registrazione di 60 s; input più lunghi richiedono un po' di più, e Windows riserva parte della scheda
  al desktop. Questi valori sono solo indicativi: Mimvox non verifica nulla in base a essi. Ogni modello prova la scheda
  grafica, poi il processore; un modello che non entra nella memoria libera in quel momento viene scaricato, e l'app
  indica quale modello non è riuscito a partire e cosa mancava. Quando la RAM scarseggia lo decide il sistema operativo
  (Linux: la sua pressione sulla memoria; Windows: l'espulsione di memoria in uso e il suo limite di commit), quindi
  vale lo stesso su qualsiasi hardware.

  | Modello | Memoria grafica | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB con l'accento nativo) | 3,1 GB; 6,4-7,5 GB sul processore |
  | VoxCPM2 | 6,1 GB | 10,9 GB durante il caricamento, anche con una scheda |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (ucraino) | 1,2 GB (1,9 GB su una GTX 1650) | 2,1 GB |
  | Whisper (Modifica, controlli della voce) | 2,4 GB | 2,2 GB; 5,1 GB sul processore |
  | Traduzione (Modifica) | 5,6 GB; 1,8 GB con il modello più piccolo | 5,2 GB; 2,0 GB sul processore |
  | Rimozione della musica | 2,0 GB | 1,6 GB; 2,5 GB sul processore |
  | Addestramento della voce | 5,8 GB (batch più piccoli se la scheda ne ha meno) | 2,6 GB |
  | Adattamento della voce (RVC) | 1,9 GB | 2,1 GB |
  | Voci dei personaggi (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Quindi un portatile con una scheda da 4 GB e 8 GB di RAM parla con Chatterbox (e HolosTTS per l'ucraino); OmniVoice
  lì non ci sta (Windows concede a un singolo programma circa 3,1 GB di una scheda del genere).
- **Cosa è stato provato:** Windows 11 con una NVIDIA RTX 4070 (ogni giorno), Windows 11 e Arch Linux con una AMD RX
  9070 XT, macOS su un MacBook Pro con M5 Pro. Tutto il resto viene compilato, ma è meno testato: le segnalazioni sono
  benvenute.

## Consenso e aspetti legali: leggi prima questo

> **Clona solo la tua voce, o una voce il cui proprietario ti ha dato un permesso esplicito.** La clonazione vocale può
> essere usata per ingannare le persone. Questo progetto esiste perché tu possa avere una copia sintetica della *tua*
> voce. Non deve mai essere usato per imitare qualcun altro senza il suo permesso.

- **La tua voce, o un permesso esplicito.** Registra solo te stesso, o una persona che ha acconsentito chiaramente
  (idealmente per iscritto) a essere clonata e all'uso che farai del risultato. Non usare mai una registrazione presa da
  una telefonata, un video, un podcast o qualsiasi altra fonte della voce di qualcun altro.
- **Niente sostituzione di persona, frodi o inganni.** Non usare il parlato generato per spacciarti per qualcun altro,
  per raggirare le persone (truffe telefoniche, falsi messaggi vocali, false raccomandazioni), per molestare, diffamare
  o trarre in inganno chiunque, per aggirare l'identificazione vocale o per produrre contenuti illegali nel luogo in cui
  vivi tu o chi ascolta. Se pubblichi parlato generato, dichiara che è sintetico dove la legge o la comune decenza lo
  richiedono.
- **Uso non commerciale, a meno che tu non abbia una licenza.** Mimvox è gratuito per l'uso personale e non commerciale.
  Per i lavori a pagamento c'è una [licenza commerciale](https://hevlich.com/mimvox/commercial). Copre ciò che crei in
  modalità commerciale, che esclude il modello vocale OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), a causa dei suoi dati di
  addestramento), le voci inventate con esso in «Design» e l'accento tonico ucraino esatto. Lì ti serve quindi un altro
  modello vocale, per esempio ZONOS3-Mini (2,7 GB).
- **Rispetta la legge locale.** Le norme su dati biometrici, diritti sulla voce, deepfake e media sintetici variano da
  Paese a Paese e da stato a stato. Sei solo tu a decidere come usare l'app e sei tu il responsabile del loro rispetto.
- **Non è una consulenza legale.** Il testo completo è in [DISCLAIMER.md](../../DISCLAIMER.md). Le licenze di terze
  parti sono elencate in [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Ascolta

Esempi senza addestramento: una breve registrazione di una persona, poi un testo che non ha mai pronunciato, nella
stessa lingua. Generati da Mimvox su una sola RTX 4070. Dopo l'addestramento (RVC) la tua voce si avvicina ancora di
più.

| | Clip | Testo |
| --- | --- | --- |
| Inglese: Riferimento | [reference.mp3](../../docs/samples/reference.mp3) | Cinque brevi frasi di CMU ARCTIC unite in una sola clip: circa 13 secondi di parlato, il resto sono pause |
| Inglese | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ucraino: Riferimento | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ucraino | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Tedesco: Riferimento | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Tedesco | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

Il riferimento inglese viene da [CMU ARCTIC](http://festvox.org/cmu_arctic/), quelli ucraino e tedesco da
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0), con il solo volume modificato.
Le registrazioni CMU ARCTIC sono Copyright (c) 2003 Carnegie Mellon University; la loro licenza è in
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). La clip di riferimento è modificata
(cinque registrazioni unite con brevi pause).

## Funzionalità

| Funzionalità | Descrizione |
| --- | --- |
| **Una voce dalle registrazioni che hai già** | Trascina su **Voce** > **Registra** audio o video di una sola persona (un memo vocale, un podcast, un video): niente lettura e nessun preset. L'app chiede di chi è la voce (una voce nuova o altre registrazioni di quella selezionata), pulisce e unisce i file, e la voce parla subito; con tre minuti o più si può anche addestrare. |
| **Preset di registrazione guidata** | Oppure leggi il testo sullo schermo: **Rapido** (circa 1 minuto, utilizzabile subito senza addestramento), **Standard** (circa 6-7 minuti, addestra un modello di timbro, la configurazione validata) o **Pro** (circa 15-20 minuti, massima somiglianza), con testi di lettura scritti per ciascuna delle 70 lingue parlate dai modelli vocali. Una parte alla volta, testo grande, un solo tasto per avviare e fermare, salvataggio automatico e passaggio automatico alla parte successiva. |
| **Il tuo testo** | Preferisci leggere qualcos'altro? Incolla il tuo testo e l'app lo analizza: numero di parole, tempo di lettura stimato, **copertura dei fonemi** (quali suoni della lingua copre il tuo testo e quali mancano) e un verdetto (troppo corto, zero-shot, addestrabile, ottimo). Poi divide il testo in parti di circa 60-90 secondi. |
| **Controlli di qualità della registrazione** | Ogni ripresa viene controllata subito: durata, livello di picco, clipping, volume percepito, rumore di fondo, rapporto segnale/rumore e silenzio. Ricevi un verdetto semplice (ok, attenzione, scarso) con consigli come «Volume troppo basso: parla più vicino al microfono», così registri di nuovo prima dell'addestramento, non dopo. |
| **Rimozione del rumore di fondo** | Una ventola, un ronzio, la strada o persone che parlano vicino vengono rimossi mentre registri (DPDFNet2, sul processore, senza bisogno di una scheda grafica). Ogni ripresa ha un selettore **Originale \| Senza rumore**, così scegli quale addestra la voce e diventa la clip di riferimento. Il componente facoltativo **Rimozione del rumore migliore** (Inworld Voice Isolator) dà copie più pulite. |
| **Addestramento con un clic** | Premi **Avvia l'addestramento** in **Voce** > **Addestra**. L'app prepara il dataset, estrae le caratteristiche, addestra il modello di timbro, ne costruisce l'indice, mostra l'avanzamento e un tempo stimato, e si può annullare. Il numero di epoche viene scelto in base alla durata della registrazione. |
| **Generazione rapida in streaming** | Scrivi un testo in inglese, in ucraino o in un'altra lingua supportata e premi **Parla**. Un testo lungo viene diviso in segmenti e ogni segmento viene riprodotto appena è pronto, mentre il resto è ancora in generazione. I modelli restano caricati mentre lavori, quindi la seconda frase è molto più veloce della prima. |
| **Segni vocali** | Scrivi `[laugh]`, `[sigh]`, `[oh]`, `[ah]` o `[hmm]` per un suono, `[whisper]`, `[shout]`, `[sad]`, `[happy]` o `[angry]` per lo stile del resto di una frase, e `[slow]` o `[fast]` per la sua velocità. Il pulsante **Segni** in Parla li inserisce, li evidenzia e dice quali usa il modello scelto. Gli stessi segni funzionano in Libro, Modifica, nell'API e in MCP. |
| **L'app nella tua lingua** | Ogni schermata, i messaggi del motore vocale e le note di rilascio sono in inglese, ucraino, russo, tedesco, francese, spagnolo, italiano, giapponese, cinese semplificato, portoghese brasiliano, coreano, hindi, turco, polacco, indonesiano e ceco. La bandiera nella barra superiore cambia la lingua; al primo avvio viene scelta quella del sistema. |
| **Leggero a riposo, sicuro quando la memoria è piena** | I modelli si caricano quando servono e lasciano la memoria dopo 10 minuti di inattività: un Mimvox inattivo occupa circa 0,3 GB di RAM e niente sulla scheda grafica. Ogni processo di modello è confinato alla memoria libera, quindi una generazione che non ci sta si ferma con un messaggio chiaro; non può esaurire la memoria del computer. |
| **Audiolibri** | Apri un libro (EPUB, DOCX, ODT, FB2, PDF con testo, TXT in qualsiasi codifica, Markdown, HTML, RTF, sottotitoli) e la modalità **Libro** lo legge con la tua voce, un file per capitolo (WAV, MP3, ...; facoltativamente un unico M4B con i marcatori dei capitoli). I capitoli vengono individuati dalla struttura del libro e si possono spuntare, rinominare, dividere o unire. Frasi intere, pause che seguono la punteggiatura, ogni capitolo portato allo stesso volume. Metti in pausa e riprendi in qualsiasi momento, anche dopo aver chiuso l'app; l'avanzamento mostra il capitolo, il tempo rimanente e la velocità. I file di testo brevi si aprono direttamente in Parla. **Una, due o tre voci:** un modello linguistico locale (Gemma 4, facoltativo) capisce chi pronuncia ogni battuta, e il narratore, gli uomini e le donne leggono ciascuno con la propria voce, la tua o una generata per il libro. |
| **Accento inglese nativo** | Una voce registrata in ucraino (o in qualsiasi altra lingua) parlerebbe inglese con il tuo accento. **Nativo (americano)**, l'impostazione predefinita quando la clip di riferimento non è in inglese, fa pronunciare il testo a un parlante nativo statunitense del corpus pubblico CMU ARCTIC, poi gli dà il tuo timbro: senza alcun addestramento, dalla tua clip di riferimento (conversione vocale zero-shot Chatterbox, installata dal setup), oppure, una volta addestrata la voce, con il tuo modello vocale alla tua altezza tonale, che è più vicino a te. Disponibile anche in «Traduci e doppia» e «Ripronuncia in inglese» di Modifica. |
| **Doppiare un video mantenendo la musica** | Trascina un video su **Modifica** e l'app lo traduce e lo doppia (oppure lo ripronuncia, o ne converte la voce) con la tua voce, poi scrive una copia del video con la nuova voce: la musica e gli effetti sonori originali vengono separati dalla vecchia voce e mantenuti sotto la tua, con il bilanciamento originale, e l'immagine viene copiata senza ricodifica. Oppure salva solo l'audio. |
| **Cronologia ed esportazione** | Ogni risultato viene salvato come un unico file nel formato che scegli (WAV per impostazione predefinita, oppure MP3, FLAC, OGG, Opus, M4A, AIFF). Riascoltalo o esportalo in un altro formato. |
| **Più voci** | Tieni più di una voce (per esempio «Studio» e «Informale»), rinominale o eliminale, e vedi quanti dati ha ciascuna. |
| **Importare un modello RVC** | Hai già un modello RVC o Applio (`.pth`, `.index` facoltativo) della tua voce, o di qualcuno che ha acconsentito? **Importa modello vocale…** lo trasforma, insieme a una breve clip pulita, in una voce addestrata, senza addestramento. |
| **Due cursori** | **Espressività** e **Somiglianza voce**. I valori predefiniti validati sono già impostati; non serve toccare nient'altro. |
| **API locale e MCP** | Attiva **Impostazioni** > **API** e altri programmi usano Mimvox via HTTP: endpoint vocali e di trascrizione compatibili con OpenAI, tutti i metodi del motore, l'avanzamento in tempo reale e un riferimento interattivo su `/docs`. `mimvox-mcp` permette a Claude e ad altri assistenti IA di parlare con la tua voce e leggere libri. `mimvox-server` fa girare tutto senza la finestra. Vedi [API locale e MCP](#api-locale-e-mcp). |
| **Privato per progettazione** | Nessun account, nessun cloud, nessuna telemetria. L'installazione scarica i modelli una volta; dopo, l'app funziona offline. L'unica richiesta che fa di sua iniziativa è il controllo di una nuova versione all'avvio (si può disattivare). Un'eccezione: con una licenza commerciale, l'app interroga il server delle licenze quando si attiva la modalità commerciale, quando si carica o si trasferisce una licenza e quando si avvia in quella modalità. Invia il file della licenza (con il tuo nome e il numero di licenza), un identificativo casuale del computer, la versione dell'app e se vuoi trasferire la licenza. |
| **Contrassegnato come creato dall'IA** | Tutto il parlato che Mimvox genera porta un segno nel suono, e i suoi file un tag «AI-generated with Mimvox», così il parlato creato con l'app si distingue da una registrazione vera. **Impostazioni** > **Controlla un file** lo cerca in un file audio o video. |
| **Accento tonico ucraino esatto** | Un componente facoltativo (1,9 GB) legge l'ucraino dai fonemi con l'accento tonico indicato: un dizionario e la grammatica della frase decidono ogni parola, ed è questo che viene pronunciato (HolosTTS). Senza di esso, l'ucraino viene pronunciato da OmniVoice come prima. |
| **Altri modelli di clonazione vocale** | Cinque componenti facoltativi aggiungono altri modelli tra cui scegliere in Parla e Libro: VoxCPM2 (6,6 GB, 30 lingue, resta il più vicino alla tua voce in un'altra lingua), Chatterbox (4 GB, 23 lingue, molto vicino alla tua voce in inglese), ZONOS3-Mini (2,7 GB, 43 lingue, sa sussurrare, gridare e suonare triste, felice o arrabbiato), dots.tts (5,9 GB, 53 lingue) e Qwen3-TTS (8,9 GB, 10 lingue, crea anche nuove voci da una descrizione). VoxCPM2 è circa 7 volte più lento di OmniVoice, Chatterbox e Qwen3-TTS circa 3 volte e dots.tts circa 2 volte; ZONOS3-Mini è più veloce di OmniVoice. |
| **Aggiornamenti dall'app** | Una nuova versione mostra un banner: **Aggiorna** la scarica, ne verifica la firma e la installa quando chiudi l'app o premi **Riavvia ora** (Windows, macOS, AppImage; un `.deb` riceve un link alla pagina di download). La versione nell'intestazione apre la finestra **Aggiornamenti**: ogni versione con le sue note, **Cerca aggiornamenti** e qualsiasi versione da installare, anche quelle più vecchie. |

---

## Come funziona

```
 la tua registrazione ──► clip di riferimento (15-30 s) ──┐
                                                          ▼
 testo digitato ──► OmniVoice (TTS zero-shot, 70 lingue, parla come te a partire dalla clip di riferimento)
                                                          │  parlato a 24 kHz
                                                          ▼
                    modello di timbro RVC addestrato sulla tua registrazione (Applio)
                                                          │  40 kHz, ricampionato a 44,1 kHz
                                                          ▼
                                                parlato con la tua voce
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) è un modello di sintesi vocale zero-shot. Da una breve
   clip di riferimento della tua voce pronuncia qualsiasi testo, in 70 lingue, con una voce simile. Da
   solo costituisce il preset *Rapido*: nessun addestramento. Ha sostituito IndexTTS-2.5 (solo inglese e altre quattro
   lingue): sullo stesso testo inglese e con la stessa voce era altrettanto chiaro, più vicino al parlante e circa
   quattro volte più veloce, con meno della metà della memoria.
2. **RVC** (Retrieval-based Voice Conversion, addestrato con [Applio](https://github.com/IAHispano/Applio)) viene poi
   addestrato sulla tua registrazione più lunga. Converte il parlato zero-shot in modo che il timbro sia più vicino al
   tuo. Misurato con un punteggio di somiglianza del parlante (ECAPA), RVC porta un paragrafo in inglese da circa 0,81 a
   circa 0,94, dove 0,93 è il punteggio delle tue registrazioni reali confrontate tra loro. Per lingue diverse da quella
   in cui hai registrato, l'indice RVC viene applicato con un peso minore perché le parole restino chiare. Dettagli:
   [docs/performance.md](../../docs/performance.md).
3. **Un motore persistente.** L'app avvia una sola volta un motore Python (un processo figlio). Il motore carica
   OmniVoice, e il worker RVC per una voce addestrata, la prima volta che servono e li tiene nella memoria della GPU
   mentre lavori, così il primo suono di una frase arriva dopo circa 1-3 s; dopo 10 minuti di inattività lasciano la
   memoria e la frase successiva li ricarica (circa 10 s). L'app e il motore comunicano con JSON lines su
   stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **L'app** è scritta in Rust su [Rune](https://github.com/anomalyco/rune), con acquisizione dal microfono e
   riproduzione tramite `cpal` e `hound`. L'interfaccia non si blocca mai e non fa mai polling: i messaggi del motore e
   l'audio arrivano come eventi.

Altro: [docs/architecture.md](../../docs/architecture.md).

---

## Requisiti

| | |
| --- | --- |
| **GPU** | **Consigliata una GPU NVIDIA con 8 GB di VRAM o più** (Windows e Linux). Mimvox è stato sviluppato e misurato su una RTX 4070 da 12 GB. Quanto richiede ogni modello è indicato in [Piattaforme e hardware](#piattaforme-e-hardware). |
| **GPU AMD** | **Meno testata di NVIDIA; novità su Windows.** Una scheda Radeon supportata dalle build ROCm di PyTorch (RX 6000 o successiva), con 8 GB di VRAM o più. L'installazione la rileva e installa le build ROCm di PyTorch; non serve un'installazione separata di ROCm. Su Linux il tuo utente deve avere accesso a `/dev/kfd` (gruppi `render` e `video`); testato su una RX 9070 XT. Su Windows tieni aggiornato il driver AMD. |
| **GPU Intel** | **Testata su Windows, non ancora su Linux.** Una scheda Intel Arc (serie A o B) o un processore Core Ultra con grafica Arc, su Windows o Linux. L'installazione la rileva e installa le build XPU di PyTorch. Tieni aggiornato il driver grafico Intel; su Linux l'installazione indica il pacchetto Level Zero da installare se manca. Anche RVC (addestramento della voce e voci addestrate) gira sulla GPU, e ogni parte che non può usare la scheda Intel passa al processore e l'app lo segnala. |
| **macOS** | Apple Silicon tramite MPS, validato su un MacBook Pro con M5 Pro. I Mac Intel non sono supportati. |
| **Solo processore** | Funziona, lentamente: una frase breve richiede circa 1-4 minuti. Circa 12 GB di RAM per OmniVoice e 16 GB per VoxCPM2 (valori indicativi, vedi la tabella); con 8 GB parla Chatterbox; qui il più veloce è ZONOS3-Mini, con circa 0,6 s di calcolo per ogni secondo di parlato su un processore desktop (vedi [Piattaforme e hardware](#piattaforme-e-hardware)). |
| **Spazio su disco** | **Da 13 a 70 GB** (con una scheda AMD su Linux da 22 a 88 GB), a seconda di cosa installi: circa 13 GB per il motore vocale e un modello di voce, 70 GB con tutto, più ~0,1 GB per voce. La schermata di installazione mostra ogni parte con la sua dimensione. L'installazione chiede dove installare (predefinito: la cartella locale dei dati delle app) e richiede quello spazio più 4 GB liberi (`--force` salta il controllo); `setup --move-to <dir>` sposta un'installazione esistente. Il `runtime/index-tts` di un'installazione precedente (IndexTTS, ~19 GB) non è più usato: l'installazione propone di eliminarlo (`--remove-indextts`). |
| **Microfono** | Qualsiasi microfono decente; va bene una cuffia con microfono o un microfono da tavolo a 15-20 cm dalla bocca. Vedi la [guida alla registrazione](../../docs/recording-guide.md). |
| **Rete** | Serve una sola volta, durante l'installazione, per scaricare le toolchain, l'ambiente di esecuzione e i modelli (diversi GB da Hugging Face). |
| **Lingua** | Sintesi vocale in 70 lingue (la lingua del testo è un'impostazione). Puoi registrare in inglese; per l'accento più naturale in un'altra lingua aiuta una breve clip di riferimento in quella lingua. |

---

## Avvio rapido

1. Scarica l'installer per il tuo sistema dall'[ultima versione](https://github.com/tarpetos/mimvox/releases/latest):
   Windows (`setup.exe`), macOS (`.dmg`, Apple Silicon), Linux (`.AppImage`, oppure `.deb` per Debian e Ubuntu);
   Windows e Linux su x64.
2. Avvia Mimvox, scegli cosa installare e premi **Avvia installazione**. L'app installa da sola il motore vocale e i
   modelli, con un elenco di avanzamento nella sua finestra: circa 13 GB per la sintesi vocale con un modello di
   clonazione vocale, circa 33 GB includendo anche addestramento della voce, traduzione, accento nativo e rimozione
   della musica. Un componente escluso si installa più tardi con un clic, nella schermata che ne ha bisogno.
3. Trascina su **Voce** > **Registra** registrazioni che hai già, oppure scegli un preset (o incolla un tuo testo) e
   leggilo. Inizia a scrivere; **Voce** > **Addestra** dà una copia più fedele della voce.

La [guida all'uso](../../docs/usage.md#1-install-and-first-start) spiega i dettagli (gli avvisi al primo avvio degli
installer non firmati, il percorso di installazione, gli aggiornamenti).

### Dal codice sorgente

Per lavorare su Mimvox stesso:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Lo script di setup installa anche le toolchain con cui viene compilata l'app (Rust, un compilatore C/C++), crea i due
ambienti Python (il motore vocale e Applio), scarica i modelli e scrive `runtime.toml`. Si può rieseguire in qualsiasi
momento; salta ciò che è già fatto.

## Utilizzo

La [guida all'uso](../../docs/usage.md) accompagna passo passo attraverso tutta l'app: installazione e cartella dei
dati, registrazione (preset, il tuo testo, microfono, importazione di file), voci e clip di riferimento, addestramento
con pausa e ripresa, sintesi vocale in altre lingue, Modifica (tradurre e doppiare un video, convertire,
ripronunciare), consigli per la qualità e risoluzione dei problemi.

## API locale e MCP

Anche altri programmi e assistenti IA possono usare Mimvox, su questo computer o nella tua rete locale. Entrambi sono
disattivati finché non li attivi, e tutto continua a girare sul tuo computer.

- **API HTTP locale:** endpoint vocali e di trascrizione compatibili con OpenAI (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), tutti i metodi del motore tramite `POST /rpc` (voci, sintesi vocale, audiolibri,
  Modifica, addestramento), l'avanzamento in tempo reale tramite `GET /events` (Server-Sent Events), e caricamento e
  download di file tramite `/files`.
- **Server MCP:** `mimvox-mcp` permette a Claude Desktop, Claude Code e altri client Model Context Protocol di elencare
  le tue voci, pronunciare un testo e riceverne l'audio, leggere un documento come audiolibro, metterlo in pausa e
  riprenderlo, seguire i job lunghi, trasferire file da e verso l'API e chiamare qualsiasi metodo del motore.

**Come attivarla.** Premi il pulsante di stato in alto a destra (*Pronto*) per aprire **Impostazioni**, espandi **API** e
premi **Attiva API**: l'app la espone su `http://127.0.0.1:8765` finché resta aperta. Senza la finestra, avvia invece
`mimvox-server` (installato accanto all'app: `mimvox-server.exe` nella cartella di installazione su Windows,
`/usr/bin/mimvox-server` dal `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` su macOS, oppure
`./Mimvox.AppImage serve`). Per ogni cartella dei dati gira un solo motore, quindi chiudi prima l'app.

**Docker.** `ghcr.io/tarpetos/mimvox` esegue l'API e il server MCP senza finestra; vedi la [guida
all'uso](../../docs/usage.md#in-docker).

**Token e rete.** I programmi su questo computer non hanno bisogno di un token, a meno che **Richiedi token** sia
attivo; le pagine web in un browser non entrano mai senza token. **Rete locale** rende l'API raggiungibile da altri computer e
richiede sempre il token, inviato come `Authorization: Bearer <token>`. Le Impostazioni lo mostrano e lo copiano;
`mimvox-server token show` lo stampa.

**Documentazione.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) è un riferimento interattivo di ogni
endpoint e metodo del motore, dove puoi provarli; `/openapi.json` contiene lo stesso come file OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Ciao! Questa è la mia voce."}' \
  -o hello.mp3
```

Le librerie client di OpenAI funzionano con l'URL di base `http://127.0.0.1:8765/v1` e il token come chiave API
(qualsiasi chiave finché il token non è richiesto). `voice` è il nome o l'id di una voce; `response_format` può essere
`mp3`, `wav`, `flac`, `opus`, `aac` o `pcm`.

**MCP.** Con l'API attiva, aggiungi `mimvox-mcp` al tuo assistente. Claude Desktop (Settings, Developer,
**Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

Su macOS il comando è `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, dal `.deb` `/usr/bin/mimvox-mcp`, e con
l'AppImage il suo stesso percorso con `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`. Su questo
computer `mimvox-mcp` trova il token da solo; per un altro computer passa `--url http://<address>:8765` e il token in
`MIMVOX_API_TOKEN`. Poi chiedi, per esempio, «Leggi questo paragrafo con la mia voce e salvalo in MP3».

La [guida all'uso](../../docs/usage.md#settings-the-local-api) contiene i dettagli: ogni impostazione, le configurazioni
per ciascun sistema, il server senza interfaccia e gli strumenti MCP. Le stesse regole sul consenso e sulla licenza
valgono per tutto ciò che viene prodotto attraverso di essi.

## Compilazione

Gli installer dell'app desktop vengono creati dagli script in `scripts/build/`, uno per sistema operativo (i file si
chiamano `build-*.sh` e `build-*.ps1`); il risultato finisce in `dist/`. Leggi l'intestazione di ogni script per le sue
opzioni. La configurazione del packaging è `crates/desktop/Packager.toml`, le icone sono in `tools/release/icons/`.

I modelli sono grandi e hanno licenze proprie, quindi vengono scaricati dall'installazione sul computer di ogni utente
invece di essere inclusi; vedi [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Struttura del progetto

```
crates/desktop/        app desktop in Rust, il binario mimvox (interfaccia Rune, microfono e riproduzione)
  src/audio/           acquisizione e riproduzione (cpal, hound)
  src/ui/              schermate: benvenuto, registrazione, addestramento, voci, sintesi (con la modalità Libro, book.rs), doppiaggio
crates/engine-client/  client del processo del motore e tipi del protocollo (condivisi dall'app e dal server)
crates/api/            API HTTP locale sopra il protocollo del motore (la espone l'app dalle Impostazioni, oppure mimvox-server)
crates/server/         mimvox-server: l'API HTTP senza la finestra
crates/mcp/            mimvox-mcp: un server MCP per assistenti IA, client dell'API HTTP
engine/                motore Python (mimvox_engine), gira nel virtualenv del motore
  src/mimvox_engine/
    server.py          server JSON lines
    tts.py, rvc.py     pipeline di generazione e client RVC (rvc_worker.py gira nel venv di Applio)
    textimport.py      da documenti a testo pulito e capitoli (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audiolibri: il job del libro riprendibile; segmentazione, pause e livelli per la narrazione
    backends/          modello vocale: worker OmniVoice, normalizzazione del testo (numeri, abbreviazioni)
    dataset/           controlli delle registrazioni, analisi del testo, gestione del dataset
    training/          driver dell'addestramento RVC
presets/<lang>/        i testi di lettura guidata (Rapido, Standard, Pro) per lingua: en uk de fr es pl ro
tools/setup/           setup.py (eseguito dall'app al primo avvio, e da setup.sh / setup.cmd per gli sviluppatori)
tools/release/         icone e strumenti per le release
scripts/build/         build degli installer per sistema operativo
docs/                  architettura, guida alla registrazione, prestazioni, screenshot
```

Dove si trovano i tuoi dati (voci, dataset, modelli addestrati, audio generato) è descritto in
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Screenshot

<!-- Gli screenshot vengono prodotti dall'app reale con la build dell'interfaccia; vedi docs/screenshots/. -->

| Voce > Registra | Voce > Addestra |
| --- | --- |
| ![Registrazione di una parte del preset Standard](../../docs/screenshots/record.png) | ![Avanzamento dell'addestramento](../../docs/screenshots/train.png) |

| Parla | Voci |
| --- | --- |
| ![Scrivere un testo e riprodurlo con la tua voce](../../docs/screenshots/speak.png) | ![Le tue voci](../../docs/screenshots/voices.png) |

| Libro | Libro a tre voci |
| --- | --- |
| ![Lettura di un libro in un audiolibro, capitolo per capitolo](../../docs/screenshots/book.png) | ![Una voce per il narratore, una per gli uomini e una per le donne, con i parlanti individuati da un modello locale](../../docs/screenshots/book-voices.png) |

| Modifica | Video con sottotitoli |
| --- | --- |
| ![Un video doppiato in inglese con la tua voce](../../docs/screenshots/redub.png) | ![Sottotitoli sulle tue foto, ognuno con il proprio tempo di inizio](../../docs/screenshots/redub-subtitles.png) |

| Creazione | Riprese create |
| --- | --- |
| ![Creazione di una nuova voce da genere, età, altezza e accento](../../docs/screenshots/design.png) | ![Riprese di nuove voci, una delle quali viene tenuta come voce](../../docs/screenshots/design-takes.png) |

| Esporta come video | Impostazioni |
| --- | --- |
| ![Esporta come: un video con sottotitoli sopra le foto](../../docs/screenshots/usage-export-video.png) | ![Impostazioni: i componenti facoltativi del motore vocale](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Impostazioni: l'API locale per script e assistenti IA](../../docs/screenshots/usage-settings-api.png) | |

---

## Risoluzione dei problemi

| Problema | Cosa fare |
| --- | --- |
| **Il download di un modello si interrompe con un timeout o un errore di connessione a Hugging Face.** I file dei modelli sono grandi (diversi GB). | Esegui di nuovo l'installazione: i download riprendono e i file completati vengono saltati. Se la tua connessione a huggingface.co è lenta o filtrata, imposta `HF_ENDPOINT` su un mirror, oppure `HF_HUB_DOWNLOAD_TIMEOUT=120` per un timeout più lungo, e riprova. |
| **«Memoria GPU libera insufficiente» o «memoria libera (RAM) insufficiente».** Mimvox dà a ogni modello solo la memoria libera, e ferma un'attività che non ci sta invece di lasciare il computer senza memoria. | Chiudi gli altri programmi che usano la scheda grafica o molta memoria (giochi, video, browser con accelerazione hardware, altri modelli) e riprova. 8 GB di memoria video sono il minimo pratico; con 12 GB si sta comodi. Non addestrare mentre generi. |
| **«... non può partire ora: non c'è abbastanza RAM libera / la scheda grafica non ha abbastanza memoria libera».** Un modello non stava nella memoria libera in quel momento (altri programmi, o un modello troppo grande per questo computer); è stato scaricato e nient'altro si è fermato. Il messaggio indica il modello e quanta memoria era libera. | Chiudi i programmi che usano la scheda grafica o molta memoria e riprova, oppure scegli un altro modello nel menu Modello (Chatterbox gira su una scheda da 4 GB o con 8 GB di RAM). |
| **La prima frase richiede molto tempo.** | La prima frase carica i modelli (solo RVC impiega circa 16 s a freddo contro 1,7 s a caldo). Le frasi successive sono molto più veloci. Dopo 10 minuti di inutilizzo i modelli lasciano la memoria, quindi la prima frase dopo una pausa li ricarica (circa 10 s). |
| **La mia registrazione ha il «volume troppo basso».** | Sposta il microfono a 15-20 cm dalla bocca, alza il livello di ingresso nelle impostazioni audio del sistema e registra di nuovo. Evita i microfoni del portatile lontani da te. |
| **La mia registrazione «satura» o ha il «volume troppo alto».** | Allontana il microfono, abbassa il livello di ingresso e non parlarci direttamente dentro (tienilo leggermente di lato per evitare le consonanti esplosive). Registra di nuovo quella parte. |
| **La voce ha un accento straniero in un'altra lingua.** | OmniVoice trasferisce l'accento della clip di riferimento nella lingua di destinazione: un riferimento in inglese dà un ucraino con una leggera inflessione inglese. Metti nella cartella della voce una clip di 7-12 s in cui parli quella lingua, chiamata `reference_<lang>.wav` (per esempio `reference_uk.wav`); verrà usata per quella lingua. Per l'inglese c'è anche **Accento: nativo (americano)** (nessun addestramento necessario; vedi la guida all'uso). |
| **«Nativo (americano)» è disattivato per una voce non addestrata.** | Il convertitore vocale zero-shot (Chatterbox) non è installato. Chiudi l'app ed esegui di nuovo l'installazione (aggiunge circa 1,1 GB), oppure addestra la voce. |
| **La voce produce parole incomprensibili o parla la lingua sbagliata.** | Controlla che l'impostazione della lingua corrisponda al testo. In una lingua in cui non hai registrato, tieni *Somiglianza voce* su un valore moderato: un indice RVC alto spinge i suoni verso la lingua che hai registrato (lì il motore lo limita già a 0.3). |
| **Alcuni segmenti molto brevi avvisano che l'estrattore dell'altezza tonale (rmvpe) è passato alla CPU durante l'addestramento.** | Innocuo. Alcuni segmenti molto brevi non possono essere elaborati sulla GPU e vengono elaborati invece sulla CPU. |
| **L'esportazione in MP3 suona male o non riesce.** | RVC produce audio a 40 kHz, che l'MP3 non può memorizzare. L'app ricampiona prima a 44,1 kHz; se esporti per conto tuo, fai lo stesso. |
| **Il risultato non mi somiglia abbastanza.** | Usa il preset **Standard** o **Pro** (il preset Rapido è solo zero-shot), mantieni la stessa stanza e lo stesso microfono per tutte le parti e alza *Somiglianza voce*. Vedi la [guida alla registrazione](../../docs/recording-guide.md). |

Altro? Chiedi nelle [Discussions](https://github.com/tarpetos/mimvox/discussions) o su [Discord](https://discord.gg/Vkcd8dRpQe), oppure [apri una issue](https://github.com/tarpetos/mimvox/issues/new/choose) per un bug.

---

## Documentazione

| Pagina | Contenuto |
| --- | --- |
| [Guida all'uso](../../docs/usage.md) | Ogni schermata passo passo, Impostazioni, API locale e MCP, risoluzione dei problemi |
| [Architettura](../../docs/architecture.md) | App, motore e worker RVC, struttura dei dati, riepilogo del protocollo |
| [Guida alla registrazione](../../docs/recording-guide.md) | Microfono, stanza, distanza, livelli, preset, quanti dati servono |
| [Prestazioni](../../docs/performance.md) | Velocità misurata, tempi di addestramento e punteggi di somiglianza |
| [Protocollo del motore](../../docs/protocol/README.md) | Il protocollo app <-> motore |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Consenso e responsabilità |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | La licenza per i lavori a pagamento |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licenze del software e dei modelli usati |
| [CHANGELOG.md](../../CHANGELOG.md) | Cosa è cambiato |

## Licenza

Copyright 2026 [tarpetos](https://github.com/tarpetos). Tutti i diritti riservati, salvo quanto concesso dalla licenza.

Il codice sorgente è disponibile con la [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): puoi usarlo,
modificarlo e condividerlo per qualsiasi scopo **non commerciale** (uso personale, studio, ricerca, progetti amatoriali
e uso da parte di enti di beneficenza, scuole e istituzioni pubbliche). **Il lavoro a pagamento con l'app richiede la
[licenza commerciale](../../COMMERCIAL-LICENSE.md)**: 29 $ + IVA una sola volta, senza scadenza, [in vendita
qui](https://hevlich.com/mimvox/commercial). Non copre l'uso commerciale del codice sorgente; per quello, chiedi
all'autore. I contributi sono accettati alle condizioni indicate in [CONTRIBUTING.md](../../CONTRIBUTING.md).

I componenti di terze parti e i modelli scaricati dall'installazione mantengono le proprie licenze: vedi
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Uso responsabile: [DISCLAIMER.md](../../DISCLAIMER.md). Domande e
segnalazioni di bug: apri una issue sulla pagina GitHub del progetto.
