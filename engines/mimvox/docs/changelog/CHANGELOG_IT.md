# Registro delle modifiche

## Unreleased

* **Niente più falso «RAM libera insufficiente» su Linux:** un modello veniva fermato durante il caricamento quando un
  altro programma aspettava memoria, anche con molta memoria libera. Ora Mimvox ferma un modello solo quando è Mimvox
  stesso ad aspettare memoria.
* **Qwen3-TTS, un altro modello vocale:** clona la tua voce in dieci lingue (tedesco, inglese, spagnolo, francese,
  italiano, giapponese, coreano, portoghese, russo e cinese) e in Design crea nuove voci con parole tue. Se è
  installato anche dots.tts, quelle voci parlano tutte le 70 lingue. Funziona in modalità commerciale. Si installa in
  **Impostazioni** > **Moduli**.
* **Stile mostra solo ciò che funziona:** Espressività e Qualità non compaiono più per un modello vocale che non li usa.
* **Design legge fino a 30 secondi:** in un testo più lungo la voce cambiava e i modelli aggiungevano suoni propri. Ora
  Design chiede un testo più breve; Parla legge i testi lunghi con la voce che tieni.
* **Design con dots.tts legge fino a 12 secondi:** in un testo più lungo dots.tts spesso si fermava prima della fine.
  Dove dots.tts legge la lingua, Design ora chiede un testo di al massimo 12 secondi di parlato.
* **RX 6700, 6600 e 6500 su Linux:** queste schede ora eseguono i modelli sulla scheda grafica; la build di PyTorch per
  Linux contiene codice solo per il chip delle RX 6800 e 6900, che anche le altre RX 6000 eseguono. Non ancora provato
  su una di queste schede.

## 0.13.3

* **I segni d'accento nel testo russo arrivano a Chatterbox:** Chatterbox legge tutte le lettere in minuscolo, e un
  segno d'accento (un + prima della vocale accentata o un accento acuto) gli arrivava come maiuscola, quindi andava
  perso. Ora gli arriva come accento acuto dopo la vocale.
* **Una lettera accanto a un numero:** in ucraino, russo e bielorusso una maiuscola scritta attaccata a un numero
  (classe 5А, casa 12А, Ту-154А) si fondeva con il numero e veniva letta come vocale accentata. Ora viene letta da sola:
  п'ять А.
* **I segni d'accento funzionano in più punti:** un accento scritto come maiuscola (замОк) ora arriva anche a HolosTTS e
  Chatterbox, un segno in una parola tutta maiuscola (ЗАМ+ОК) non va più perso e una parola con il segno accanto a un
  numero mantiene la grammatica: 5 тр+авня.
* **I fonemi di OmniVoice vengono letti bene:** le cifre dell'accento in [B EY1 S] venivano lette come parole.
* **Turco con Chatterbox:** la ı non diventa più i.
* **Libri in persiano e nelle lingue indiane:** i caratteri di unione invisibili, che fanno parte dell'ortografia, non
  vengono più rimossi durante l'importazione.
* **Meno etichette in modalità commerciale:** un modello o modulo solo per uso personale è in grigio e dice perché al
  passaggio del puntatore; l’etichetta «Solo per uso personale» accanto non c’è più.
* **Installare un modulo non ferma più l’app:** il motore vocale resta attivo mentre un modulo si installa, quindi si
  possono eliminare le registrazioni e generare voce; si riavvia quando l’installazione e il lavoro in corso sono
  finiti.
* **Niente seconda offerta di installazione:** dopo un’installazione, le schermate non propongono più per qualche
  secondo di installare di nuovo il modulo.
* **Avanzamento del download corretto:** il download di un modello conta solo i propri file, quindi ciò che altri
  programmi scrivono sul disco non lo gonfia più e la barra non si ferma più al 97%.

## 0.13.2

* **Testo di licenza della versione per il Mac App Store:** ora indica Vadym Hevlich, che pubblica Mimvox sull'App
  Store, come colui che lì concede la licenza. Non cambia nient'altro, e nulla cambia nelle altre versioni.

## 0.13.1

* **Crea voci con VoxCPM2 in molte più lingue:** se è installato anche dots.tts, una voce che descrivi a VoxCPM2 parla
  anche lingue come ucraino, ceco e rumeno, con la pronuncia di un madrelingua. Funziona anche in modalità commerciale.
* **L'elenco delle lingue in Design dice di più:** mostra quanto è chiara ogni lingua e se richiede dots.tts. Se scegli
  una lingua che lo richiede o un modello non installato, l'app propone di installarlo.
* **dots.tts crea molte meno clip mute:** ogni tanto restituiva qualche secondo di silenzio al posto di una frase.
* **L'avviso dell'API corrisponde alla modalità:** quando attivi l'API in modalità commerciale, non dice più che l'uso
  commerciale non è consentito.
* **Una voce in un solo file:** **Salva in un file…** su una voce la salva, con le clip di riferimento e il modello
  addestrato, in un file `.mimvoice`. Su un altro computer si apre con **Importa modello vocale…** > **Apri un file di
  voce…**.

## 0.13.0

* **Suggerimento sull'accento per il russo:** con il russo scelto in **Stile** > **Lingua**, Parla e Libro spiegano come
  segnare l'accento di una parola: un + prima della vocale accentata, come in м+ука.
* **Un segno proprio di Mimvox nel suono:** il parlato generato porta ora variazioni molto piccole del volume al posto
  della filigrana Perth di Resemble AI, così Mimvox può riconoscere il proprio parlato. Quello di Chatterbox porta
  ancora anche Perth.
* **Controlla un file:** **Impostazioni** > **Controlla un file** cerca quel segno nel suono di un file audio o video e
  dice dove è stato sentito. Funziona senza internet. I file creati con la versione 0.12.3 o precedenti non hanno un
  segno leggibile.
* **Una licenza per l'uso commerciale:** il nuovo selettore **Personale** / **Commerciale** in alto nella finestra ti
  permette di vendere ciò che crei, con una licenza che si acquista una sola volta: [licenza
  commerciale](https://hevlich.com/mimvox/commercial). La modalità commerciale disattiva OmniVoice, le voci inventate
  con esso in «Design» e l'accento tonico ucraino esatto, e inserisce il tuo numero di licenza nel parlato che crei lì.
  La modalità personale resta gratuita. Per la modalità commerciale serve un modello vocale che permetta l'uso
  commerciale, per esempio ZONOS3-Mini (2,7 GB): installane uno prima, se hai solo OmniVoice.
* **La licenza commerciale con `mimvox-server`:** `mimvox-server licence` carica una licenza, sceglie la modalità e
  mostra lo stato. Se è scelta la modalità commerciale, il server non si avvia senza una licenza valida.
* **Una piccola scheda sulla licenza:** senza licenza, l'app la mostra nell'angolo al massimo una volta al giorno, da 5
  a 10 minuti dopo l'avvio e mai mentre lavora. **Non mostrare più** la nasconde per sempre.

### Modifiche importanti

* **Versioni precedenti:** la finestra degli aggiornamenti non offre più le versioni precedenti a questa. Non conoscono
  né le modalità Personale e Commerciale né la licenza. Restano nella [pagina delle versioni](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini parla in modo chiaro su un Mac:** su Apple Silicon diceva per lo più cose senza senso e ci metteva
  minuti. Ora lì funziona sul processore, che per questo modello è diverse volte più veloce della GPU del Mac.
* **Numeri, date e orari vengono letti correttamente:** nella maggior parte delle lingue un numero prima di una nuova
  frase veniva spezzato in due («2026. Poi» diventava «duecentodue, 6»), e così anche date come `28. října` e `28.
  Oktober`. Date (`28.10.2026`), orari (`17:45`), numeri grandi (`1.250.000`) e intervalli (`10–20`) ora si leggono come
  li dicono le persone, nelle 39 lingue in cui Mimvox trasforma i numeri in parole.
* **Unità e abbreviazioni ceche vengono lette per intero:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` e `ul.`
  venivano compitate o diventavano rumore. Ora si leggono come parole nella forma giusta, e così anche `2 knihy` («dvě
  knihy»), `do 5 km` e `Karel IV.`.
* **L'app in ceco:** ogni schermata, i messaggi del motore vocale, le note di versione e il README. Su un sistema in
  ceco viene scelto al primo avvio; la bandiera nella barra superiore permette di passarci.
* **L'addestramento della voce usa una GPU Intel anche senza git:** l'installazione poteva prepararlo per le GPU Intel
  solo su un computer con git; altrove girava sul processore. Su un computer con GPU Intel, un Mimvox già installato
  chiede di eseguire di nuovo l'installazione. Quando la GPU non riesce a eseguire un passo dell'addestramento, continua
  il processore. Inoltre l'addestramento su una GPU Intel ora è più veloce e occupa meno memoria.

## 0.12.2

* **Niente più falsi errori durante l'installazione di un modulo:** ogni scheda diceva che il motore non era in funzione
  e chiedeva di premere **Riprova**, anche se quel pulsante non era sullo schermo. Ora l'app dice che l'installazione è
  in corso e che il motore si riavvia da solo.
* **ZONOS3-Mini dice le frasi brevi una volta sola:** una frase di 3-5 parole veniva spesso ripetuta o finiva in un
  borbottio, soprattutto con l'accento americano nativo.
* **I segni di stile di ZONOS3-Mini funzionano in inglese:** il convertitore di accento cancellava `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` e `[angry]`. ZONOS3-Mini prende dal campione solo il timbro della voce, quindi ora parla
  senza quel convertitore, e la scelta **Accento** non viene mostrata per questo modello.
* **Converti voce funziona con una voce non addestrata:** un file viene convertito a partire dal suo breve campione, con
  il convertitore del modulo **Accento nativo**. Una voce addestrata usa ancora il proprio modello e somiglia di più,
  quindi la modalità consiglia l'addestramento e ha un pulsante per farlo.
* **Le impostazioni dell'API sono tradotte del tutto:** il pulsante accanto alla porta (**Applica**) e i messaggi sul
  perché l'API non può avviarsi restavano in inglese in tutte le lingue.
* **ZONOS3-Mini non salta nulla e grida davvero:** con alcune voci a volte dava silenzio al posto di una frase, e una
  battuta di una o due parole finiva spesso in un farfuglio. Ogni segno di stile ora ha un suono proprio: `[whisper]` è
  un vero sussurro, `[sad]` è più grave, lento e sommesso, `[happy]` e `[angry]` non gridano più, mentre `[shout]`
  grida.
* **I messaggi su una parte mancante dicono cosa fare nell'app:** per la traduzione, la rimozione della musica e
  l'accento nativo nominavano l'installazione o i suoi script. Ora rimandano a **Impostazioni** > **Moduli**.
* **L'accento nativo occupa la metà dello spazio:** il modulo ora è di 1,1 GB invece di 2 GB. Usa il convertitore vocale
  di Chatterbox al posto di Seed-VC e ne condivide il file con il modulo **Chatterbox**. Dopo l'aggiornamento l'app
  chiede di eseguire una volta l'installazione, che poi elimina il vecchio convertitore.
* **ffmpeg si installa in modo affidabile:** l'installazione su Windows e Linux poteva fallire con "HTTP Error 404"
  mentre la build più recente di ffmpeg veniva sostituita sul suo server. Ora usa una build fissa, ffmpeg 9.1, e
  controlla il file prima di usarlo.

## 0.12.1

* **L'installazione di un modello non sembra più bloccata:** nella 0.12.0 l'avanzamento si fermava a 1,3 GB mentre il
  download continuava. Ora l'installazione chiede ai server la dimensione reale prima di scaricare, e l'app mostra quale
  modello viene installato. Dopo **Annulla**, il tentativo successivo conta solo ciò che manca.
* **Dimensioni reali dei moduli:** la dimensione accanto a ogni modulo è ora ciò che il computer deve ancora scaricare,
  chiesto ai server, o lo spazio che si libera rimuovendo il modulo. Prima l'app mostrava numeri fissi.

## 0.12.0

* **Altri due modelli di clonazione vocale:** ZONOS3-Mini (3,7 GB, 43 lingue) è più veloce di OmniVoice e segue
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` e `[angry]`. dots.tts (6,6 GB, 52 lingue) è circa 2 volte più lento.
  Entrambi funzionano sulla scheda grafica e sul processore. Si installano in **Impostazioni** > **Moduli**.
* **Mimvox in Docker:** l'immagine `ghcr.io/tarpetos/mimvox` esegue l'API locale e il server MCP senza finestra, su una
  scheda NVIDIA o sul processore, con i modelli in un volume.
* **Configurare un server senza schermo:** il pacchetto Linux ora si configura dal terminale, come spiega [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); prima la configurazione si fermava
  perché non trovava uv. Avviato senza schermo, `mimvox` lo dice invece di bloccarsi, e `mimvox --version` mostra la
  versione.
* **Aggiornamenti per il .deb:** un'installazione `.deb` ora si aggiorna come le altre. **Aggiorna** nell'app installa
  la nuova versione senza password, e anche `apt upgrade` la porta. Per questo il pacchetto aggiunge il proprio
  repository firmato; la versione attuale richiede un'ultima installazione manuale.
* **Le schede cambiano subito:** il passaggio tra Voce, Parla, Modifica e Design non usa più la dissolvenza, che era
  lenta e a scatti su uno schermo 4K.
* **Eliminazione senza salti:** dopo aver eliminato una voce o una versione in Design, il resto dell'elenco scorre al
  suo posto e la voce successiva dell'elenco diventa attiva. I pulsanti di riproduzione delle versioni hanno un
  contorno.
* **MP3, MP4 e altri formati si aprono sul Mac:** Mimvox non vi trovava ffmpeg, nemmeno quello di Homebrew, e rifiutava
  tutto tranne WAV, FLAC, OGG e AIFF. La configurazione ora installa una propria copia, e un'app che non ce l'ha chiede
  di eseguire di nuovo la configurazione. Quando un file viene rifiutato, il messaggio elenca i formati che funzionano
  sul tuo computer ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Traduzione migliore in Modifica:** Traduci e doppia usa ora Hy-MT3 (Apache-2.0) al posto di NLLB-200. Non salta
  quasi mai una frase ed è più preciso nella maggior parte delle lingue. Il prossimo aggiornamento lo scarica (1,4 GB,
  più 5,1 GB con la traduzione migliore) ed elimina i vecchi modelli. Il bosniaco viene tradotto come croato.
* **Tre nuove lingue:** Mimvox parla gujarati, oriya e macedone, con OmniVoice o dots.tts, e ha testi da leggere per
  registrare una voce in queste lingue.
* **Tutte le lingue senza OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini e dots.tts parlano insieme tutte le 70 lingue.
  [Con quale chiarezza ogni modello parla ogni lingua](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Trascrizioni corrette in altre 19 lingue:** il modulo facoltativo Omnilingual ASR (3,9 GB) trascrive bene georgiano,
  birmano, khmer, lao, ebraico, bengalese, malayalam e altre 12 lingue in cui Whisper sbaglia: le parole del campione di
  una voce, da cui la voce viene copiata, e le trascrizioni di **Modifica**. L'app lo propone dove è scelta una di
  queste lingue, e si trova in **Impostazioni** > **Moduli**.
* **L'API e gli assistenti IA fanno di più:** gli strumenti MCP accettano le opzioni di voce dell'app (qualità,
  espressività, fedeltà della voce, accento americano nativo, accento tonico ucraino esatto) e il modello e il
  traduttore in `dub_video`, che ora doppia anche file audio. Nuovi strumenti danno a una voce un campione per lingua
  (`voice_sample`) e aggiungono capitoli a un libro, li rileggono o ne cambiano le impostazioni (`manage_book`);
  `voice_recordings` toglie il rumore da una registrazione. L'API compatibile con OpenAI elenca solo i modelli
  installati, accetta le stesse opzioni e trascrive il parlato con `/v1/audio/transcriptions`.
* **Chatterbox finisce le frasi:** troncava le frasi lunghe in cinese, giapponese e coreano.
* **L'accento nativo non supera più il volume della tua registrazione:** usciva fino a 6 dB più forte e i suoni più
  intensi venivano tagliati.
* **Rimozione della musica più pulita:** Modifica e i riferimenti vocali separano ora voce e musica con Mel-Band
  RoFormer al posto di Hybrid Demucs. Sia la voce sia lo sfondo risultano più puliti. È più lento: 10 minuti di audio
  richiedono circa 20 secondi su una RTX 4070 e oltre 20 minuti senza scheda grafica. Il prossimo aggiornamento lo
  scarica (0,9 GB) ed elimina il vecchio modello.
* **Auto sceglie il modello più chiaro:** in Parla, Libro e Modifica, **Auto** usa il modello installato che parla la
  lingua più chiaramente secondo le nostre misure, non più il primo della lista. Scegli un modello per nome per usare
  sempre quello.
* **Righe centrate in Libro:** la riga sulla divisione dei capitoli lunghi e quella sulla lista d'attesa ora stanno al
  centro tra i loro separatori.
* **Elenco dei libri più chiaro:** un libro fermato prima di leggere qualcosa ora mostra «non ancora letto» invece di «0
  s», e una riga non si spezza più tra un numero e la sua unità.
* **Qualità e velocità di ogni modello:** il menu Modello mostra quanto chiaramente ogni modello parla la lingua scelta
  (**Buona**, **Discreta** o **Debole**) e quanto è veloce, e l'elenco delle lingue in Parla e Modifica mostra la
  chiarezza di ogni lingua. Lascia il puntatore su un'etichetta per leggerne il significato. Tutto viene dalle nostre
  misure.

## 0.11.1

* **Configurazione su openSUSE e altri sistemi Linux che tengono i certificati in un posto diverso da Ubuntu:**
  l'AppImage scarica i modelli; prima ogni download falliva con `FileNotFoundError`.
* **API locale e MCP di nuovo al passo con l'app:** gli errori indicano il loro `reason` (come `loading` o
  `path.denied`), la descrizione dell'API in `/docs` comprende le schede grafiche AMD e Intel, tutti i componenti e le
  impostazioni con cui prosegue la lettura di un libro, e gli assistenti IA conoscono ogni metodo del motore.

## 0.11.0

* **La rimozione del rumore migliore funziona solo sulla scheda grafica:** una registrazione pulita mentre si addestrava
  una voce, o quando la scheda non aveva spazio, finiva a Inworld Voice Isolator sul processore, che impiegava più del
  tempo concesso dal motore (decine di minuti per un minuto di parlato con la build di AMD) e falliva. Ora quella copia
  la fa la rimozione del rumore integrata, in pochi secondi, e un computer senza scheda grafica non installa più questo
  modulo.
* **GPU AMD su Windows:** le schede Radeon RX 6000 e successive eseguono Mimvox sulla GPU su Windows, con la build ROCm
  di PyTorch di AMD. Un'installazione configurata sul processore passa alla scheda al prossimo aggiornamento.
* **GPU Intel, novità non ancora testata su hardware reale:** le schede Intel Arc e i processori Core Ultra con grafica
  Arc eseguono Mimvox sulla GPU su Windows e Linux. Se ne hai una, raccontaci com'è andata in
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **L'installazione accetta `--backend cuda|rocm|xpu|cpu`** per una scheda che non trova da sola.
* **Un modulo fermato a metà si installa al tentativo successivo:** se l'aggiunta di Addestramento vocale o Accento
  nativo si fermava mentre i suoi file venivano estratti (Annulla, app chiusa, arresto improvviso), ogni tentativo
  successivo falliva in un secondo e l'app mostrava solo «qualcosa è andato storto durante l'installazione». Ora la
  configurazione completa il modulo sopra ciò che era rimasto.
* **I moduli si installano anche con un altro git per primo nel PATH:** su Windows l'aggiunta di Addestramento vocale o
  Accento nativo falliva subito quando il git di un altro programma (come quello di devkitPro) veniva prima di Git for
  Windows nel `PATH` e non riusciva a verificare il certificato di GitHub. Ora, se git non riesce a scaricare il codice
  sorgente del modulo, la configurazione lo scarica come archivio.
* **L'installazione tiene un registro:** tutto ciò che l'installazione scrive mentre installa, aggiorna o sposta la
  cartella dati viene ora salvato in `logs/setup.log` nella cartella dati (nella cartella delle impostazioni di Mimvox
  se la cartella dati non è utilizzabile), e un'installazione o un modulo che fallisce mostra il pulsante Apri il
  registro, così il motivo si può leggere.
* **La disinstallazione rimuove una cartella dati con un nome non inglese o un percorso lungo:** su Windows, rimuovere
  il motore vocale e i suoi modelli, o tutto, lasciava intatta la cartella dati quando il suo percorso conteneva lettere
  come quelle cirilliche (`D:\Мої голоси\дані`) o superava i 260 caratteri, così decine di gigabyte restavano sul disco.
* **Aggiornamenti in una cartella dati con `:` nel percorso:** su Linux e macOS l'app non riusciva ad aggiornare
  un'installazione la cui cartella dati ha un `:` nel percorso (come `~/old:install`): la configurazione si fermava
  subito e l'app mostrava solo un errore generico. Ora l'app aggiorna un'installazione del genere come fa `setup.sh`.
* **I percorsi li controlla il sistema:** un file, una cartella o un nome di file che non si possono usare (una cartella
  dove serve un file, un nome che Windows cambierebbe, per esempio con un punto alla fine, un percorso troppo lungo per
  Windows, una cartella che non c'è) ora vengono rifiutati con una frase chiara, invece di un errore tecnico, un arresto
  improvviso o un file salvato in un'altra cartella.
* **`MIMVOX_FFMPEG` e `MIMVOX_UV` sono rigide:** se una è impostata e non indica alcun ffmpeg o uv, Mimvox lo dice e non
  si avvia, invece di usare in silenzio un'altra copia; le altre impostazioni di cartelle e file `MIMVOX_*` vengono
  controllate allo stesso modo.
* **Una nota del percorso di installazione danneggiata apre la schermata iniziale:** se `location.toml`, che annota dove
  è installato Mimvox, non si può leggere o indica una cartella che non si può usare, l'app apre la schermata iniziale
  con un avviso per scegliere di nuovo il percorso di installazione, e l'installazione si ferma, invece di usare
  entrambe la cartella predefinita.
* **I percorsi arrivano intatti agli altri programmi:** ffmpeg, uv, il motore e il gestore file ricevono un percorso che
  leggono come lo stesso file; le tue voci di `PATH` e `PYTHONPATH` restano invariate; spostare i dati, rimuovere
  l'ambiente e disinstallare funzionano in cartelle più profonde di 260 caratteri. Una cartella il cui nome contiene `;`
  (Windows) o `:` (Linux, macOS) viene rifiutata con una frase quando la scegli, perché i programmi al suo interno non
  verrebbero trovati. Una cartella dei dati raggiunta tramite un collegamento (symlink) ora si sposta come le altre, e
  uno spostamento che fallisce lascia Mimvox sulla cartella precedente.
* **Un disco pieno, un file occupato o una cartella dei dati scomparsa vengono detti chiaramente:** quando il disco si
  riempie, un altro programma tiene aperto un file, una cartella è di sola lettura o l'unità della cartella dei dati
  scompare mentre Mimvox lavora, lo dice con una frase chiara invece di «Qualcosa è andato storto», e un risultato,
  un'esportazione o dei sottotitoli interrotti non restano come se fossero finiti. L'esportazione come WAV su un disco
  pieno conserva il file che c'era già, e se le impostazioni non si possono salvare (disco pieno, unità di sola lettura)
  un avviso lo dice e le impostazioni precedenti restano com'erano.
* **Uno spostamento dei dati interrotto si può ripetere:** uno spostamento della cartella dei dati che si ferma, per un
  disco pieno o perché è stato fermato, finisce quando lo esegui di nuovo, senza lasciare tagliato nessun file
  dell'ambiente; rimuovere una parte su un'unità di sola lettura termina con un messaggio invece che con un errore
  tecnico.
* **Una voce la cui eliminazione si è fermata resta nell'elenco:** quando un altro programma tiene aperto un file di una
  voce che elimini, la voce resta nell'elenco e l'app dice perché, finché non si può eliminare.
* **Anche i file indicati dal motore vengono controllati:** un risultato o un altro file di una risposta del motore
  viene controllato dal sistema prima che l'app lo usi, e uno che non si può usare viene rifiutato con una frase.

## 0.10.5

* **uv 0.13.13:** gli installer e `setup.sh` / `setup.cmd` includono ora uv 0.13.13 invece di 0.12.18, l'ultima di una
  serie precedente che tagliava ancora i percorsi con spazi in alcuni argomenti.
* **Percorso di installazione su Windows:** una cartella dati con un percorso troppo lungo per Windows (oltre 80
  caratteri, con i percorsi lunghi disattivati) viene rifiutata subito con una frase chiara, invece di far fallire
  l'installazione a metà; le virgolette attorno a un percorso incollato vengono tolte, e l'app avvia il suo motore anche
  da una cartella con `;` nel percorso.
* **I libri lunghi non esauriscono più la memoria:** la filigrana impercettibile tratteneva circa 20 MB di memoria per
  ogni pezzo di voce marcato, quindi un libro lungo poteva riempire tutta la memoria del computer in poche ore; su
  Windows il desktop poteva smettere di rispondere. Ora la filigrana resta sotto 1 GB, per quanto lungo sia il libro.
* **La protezione della memoria su Windows conta solo il file di paging che Windows può davvero ingrandire:** supponeva
  che un file di paging gestito da Windows potesse arrivare al triplo della RAM, ma Windows lo ferma a un ottavo del suo
  disco, quindi la protezione poteva lasciare che Mimvox usasse più memoria di quella del computer.

## 0.10.4

* **L'installazione funziona di nuovo su Windows:** nella 0.10.2 e nella 0.10.3 l'app installata non riusciva a
  installare il motore vocale e i modelli di voce su Windows («invalid value ... for '--constraints'»). L'app passava la
  sua cartella all'installazione nella forma lunga di Windows `\\?\D:\...`, che l'installazione trasformava in un
  indirizzo di file sbagliato. Linux e macOS non erano interessati.
* **La nota sulla lista d'attesa compare subito per un libro lungo:** Libro mostrava la nota sulla lettura più veloce
  nel cloud solo quando il tempo per crearlo era già noto, quindi su un Mac, e con i modelli senza stima della velocità,
  compariva solo dopo il primo capitolo. Finché la velocità non è nota, ora compare quando il libro è lungo per
  qualsiasi velocità che il computer può raggiungere: più di mezz'ora di audio su un Mac o sul processore, più di cinque
  ore su una scheda grafica. Il tempo per crearlo compare sempre solo quando è noto.

## 0.10.3

* **Il tempo per creare un libro è di nuovo giusto:** la 0.10.2 teneva una sola velocità misurata per ogni modo di
  leggere, così dopo un libro in ucraino letto da HolosTTS, circa 50 volte più veloce del tempo reale, un libro in
  inglese letto da OmniVoice mostrava minuti invece di ore. Ora una velocità misurata vale solo per lo stesso modello,
  la stessa qualità, voce e lingua e lo stesso numero di voci; con altre impostazioni Libro mostra la stima in base alla
  scheda grafica finché non è stato letto un capitolo. Senza capitoli scelti non mostra alcun tempo.
* **Riavvio dopo un aggiornamento:** la voce dell'AppImage nel menu punta alla nuova versione appena è installata, anche
  quando l'aggiornamento si installa alla chiusura, e l'app riavviata aspetta che la vecchia si chiuda invece di non
  aprirsi, come succedeva a volte.

## 0.10.2

* **L'installazione funziona in cartelle con spazi:** l'installazione del motore vocale e dei modelli vocali falliva
  con «File not found» quando Mimvox o la sua cartella dei dati si trovava in un percorso con uno spazio, come
  `D:\Program Files`. Corretto su Windows, macOS e Linux.
* **Altri percorsi con caratteri insoliti:** le foto con `%` nel nome o nella cartella ora si vedono ed entrano nei
  video; **Mostra nella cartella** su Windows seleziona il file anche quando il percorso contiene spazi o virgole; il
  programma di disinstallazione trova una cartella dei dati con lettere non ASCII, come `D:\Тарас\mimvox`; anche le
  voci dei personaggi partono da cartelle del genere; la voce dell'AppImage nel menu di Linux avvia l'app anche quando
  la cartella home ha un `%` nel nome.
* **Su Linux ffmpeg arriva da GitHub:** se ffmpeg non è installato, l'installazione scarica una build portatile. Il
  sito da cui arrivava spesso non rispondeva in tempo e quel passaggio falliva; ora l'installazione usa le stesse
  build di Windows.
* **Quanto dura un lavoro, prima che inizi:** Libro mostra il tempo per creare i capitoli scelti, prima in base alla
  scheda grafica o al processore e, appena un capitolo è stato letto, in base alla velocità reale di questo computer.
  Parla lo mostra accanto al numero di parole quando il parlato supera un minuto, Addestra dice quanto è durato un
  addestramento su questo computer e Modifica lo indica prima di un doppiaggio in base ai risultati precedenti.
* **Una lista d'attesa per una licenza a pagamento unico in arrivo:** Libro (per lavori di oltre 30 minuti), Addestra
  e l'avviso «Nessuna GPU trovata» hanno una riga con **Iscriviti alla lista d'attesa**, che apre una pagina web;
  l'app di per sé non invia nulla. **Non mostrare più** nasconde la riga per sempre. Mimvox resta gratuito.
* **OmniVoice parla sei lingue in più:** ebraico, malese, tagalog, khmer, lao e birmano, che quindi funzionano senza
  VoxCPM2 o Chatterbox. Se VoxCPM2 è installato, Auto e Design lo scelgono comunque per ebraico, khmer, lao e birmano,
  perché in queste lingue parla in modo più chiaro.
* **Anche le note di rilascio seguono il cambio di lingua:** fino al riavvio, la finestra Aggiornamenti mostrava le
  note nella lingua con cui l'app era stata avviata. Ora cambiano subito anche i titoli nel lettore, le note di
  registrazione, i messaggi del setup e dell'addestramento e l'errore sulla porta dell'API.

## 0.10.1

* **Rimuovere il rumore di fondo da una ripresa registrata:** una ripresa salvata ha un selettore **Originale | Senza
  rumore** accanto ad **Ascolta**. **Senza rumore** usa una copia senza il rumore di fondo per l'addestramento, la clip
  di riferimento e Parla; **Originale** riporta la registrazione com'era. Il rumore viene rimosso mentre registri
  (DPDFNet2 di Ceva, basato su DeepFilterNet, un modello da 10 MB che gira sul processore), così la copia è pronta
  appena ti fermi, anche su un computer senza scheda grafica. Se cambi mentre la ripresa è in riproduzione, l'ascolto
  prosegue dallo stesso punto, così è facile confrontare le due. Il componente facoltativo **Rimozione del rumore
  migliore** in Impostazioni > Moduli dà copie più pulite (Inworld Voice Isolator), create la prima volta che premi
  **Senza rumore**. Questa versione richiede un aggiornamento dell'installazione.
  Su macOS 13 funziona solo **Rimozione del rumore migliore**, perché DPDFNet2 richiede macOS 14.
* **Il parlato generato è contrassegnato come creato dall'IA:** tutto il parlato che generano Parla, Libro, Modifica e
  Design (anche tramite l'API e MCP) porta una filigrana non udibile (Perth di Resemble AI), e i suoi file un tag
  «AI-generated with Mimvox», che resta nelle esportazioni e nei video.
* **L'addestramento non viene più fermato per mancanza di memoria quando ce n'è in abbondanza:** su Linux un breve
  blocco, per esempio mentre un addestramento salva i progressi, contava come memoria insufficiente anche con gran parte
  della RAM libera. Ora Mimvox ferma un modello solo quando il computer deve anche rileggere memoria dal disco.
* **OmniVoice può usare una nuova voce su schede come la GTX 1650:** lì il controllo di una nuova clip di riferimento
  falliva, perché i pesi a mezza precisione di Whisper danno risultati non validi su queste schede. Ora Whisper viene
  rieseguito a precisione piena e la mantiene per il resto della sessione.
* **MCP elenca i modelli:** il nuovo strumento `list_models` restituisce ogni modello di clonazione vocale installato
  con le sue lingue e i segni vocali che usa. Gli strumenti per i libri e per Ripronuncia indicano che i segni
  funzionano anche lì, e ora gli strumenti chiamano Redub come l'app: Edit (Modifica).
* **Cambiare la lingua dell'app cambia tutti i testi in una volta:** le schede di registrazione si ricaricano nella
  nuova lingua, le vecchie righe di errore spariscono e i passaggi del setup mostrano i loro nomi nella nuova lingua.
* **Auto torna nell'elenco dei modelli di Parla per l'ucraino:** con HolosTTS installato, l'elenco mostrava HolosTTS ma
  non Auto.
* **I testi restano lontani dai bordi:** una parte di registrazione con un titolo su due righe ha spazio sopra e sotto,
  e il pulsante di esportazione della scheda Risultati di Parla resta dentro la scheda in ogni lingua.

## 0.10.0

* **L'app in 15 lingue:** un pulsante con la bandiera nella barra superiore sceglie la lingua: inglese, ucraino, russo,
  tedesco, francese, spagnolo, italiano, giapponese, cinese semplificato, portoghese brasiliano, coreano, hindi, turco,
  polacco e indonesiano. Al primo avvio viene scelta la lingua del sistema. Ogni schermata la segue: il setup, Voce,
  Parla, Libro, Modifica, Design, Impostazioni, il lettore, gli aggiornamenti, le finestre dei file, i messaggi di
  errore e i messaggi del motore vocale stesso (errori, passaggi del setup, note di registrazione, livelli di lettura e
  preset). Le descrizioni di Design per VoxCPM2 restano in inglese, perché le legge il modello. I client dell'API e di
  MCP restano in inglese, a meno che non chiedano un'altra lingua con `engine.language`.
* **Note di rilascio nella tua lingua:** la finestra Aggiornamenti e la proposta di aggiornamento mostrano le note di
  ogni versione nella lingua dell'app.
* **Voce del menu e richiesta del microfono tradotte:** la voce dell'app nel menu di Linux e la domanda di macOS per
  l'accesso al microfono seguono la lingua del sistema nelle stesse 15 lingue.
* **Il README in 15 lingue,** ognuno con i propri pulsanti di download; una barra delle lingue sotto il titolo passa
  dall'una all'altra.
* **Ogni testo entra nella finestra più piccola:** in tutte le 15 lingue a 1040×620, i titoli delle modalità di
  Modifica vanno a capo su due righe invece di invadere la scheda successiva, Libro tiene in vista i pulsanti Leggi il
  libro e Pausa (la parte delle voci scorre), il menu delle lingue scorre invece di uscire dalla finestra, il menu di
  esportazione mostra tutti i controlli delle foto e i testi che venivano tagliati con «…» ora vanno a capo. Un test
  controlla ogni schermata in ogni lingua a quella dimensione.
* **Segni vocali per ogni modello:** scrivi `[laugh]`, `[sigh]`, `[oh]`, `[ah]` o `[hmm]` per un suono, `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` o `[angry]` per leggere il resto della frase in quello stile, e `[slow]` o `[fast]` per
  la sua velocità. Il pulsante **Segni** in Parla li inserisce e dice quali gruppi il modello scelto non usa e quale
  modello invece li usa; sono evidenziati nel testo, e una riga sotto elenca i segni che il modello ignora. Gli stessi
  segni funzionano in Libro, Modifica, nell'API e in MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Una guida in Parla:** **Come funzionano i segni**, nell'elenco dei Segni, spiega i segni, l'accento delle parole
  (`+` prima della vocale accentata) e i fonemi di OmniVoice, con un esempio per ciascuno; la sua freccia riporta
  all'elenco. Il conteggio delle parole e la durata del parlato sono passati alla riga sotto la casella di testo e
  **Apri file di testo** è diventato un'icona, così la riga sopra il testo entra in ogni lingua.
* **Parla si accorge del testo in un'altra lingua:** quando il testo sembra in una lingua diversa da quella scelta, una
  riga sotto **Lingua** lo segnala, e **Cambia** sceglie la lingua del testo.
* **Quattro schede:** Voce (Registra e Addestra dietro un selettore «1 Registra | 2 Addestra», con l'avanzamento
  dell'addestramento sulla scheda), Parla, Modifica (prima Redub), Design; le schede sono larghe quanto i loro nomi in
  ogni lingua.
* **Un video si riproduce nella barra del lettore:** la sua immagine è una miniatura accanto al titolo in ogni
  schermata. Un clic la mostra in grande, dove un clic mette in pausa o riprende; Esc, un clic accanto o un'altra
  scheda la rimettono al suo posto. Un doppio clic (o il pulsante dello schermo intero) mostra solo l'immagine su tutto
  lo schermo; Esc ne esce.
* **Volume nella barra del lettore:** un cursore e un pulsante per disattivare l'audio; il livello viene conservato
  per il prossimo avvio.
* **I messaggi non coprono più i pulsanti:** ora un messaggio compare sotto la barra superiore; prima copriva per
  qualche secondo Genera e gli altri pulsanti in fondo a una schermata.
* **Modifica senza voce:** la riga che ti chiede di aggiungere una voce va a capo invece di finire sotto il pulsante
  principale.
* **La modalità Libro resta rapida con i libri lunghi:** vengono costruiti solo i capitoli vicini alla parte visibile
  dell'elenco, e l'hash dei capitoli di un libro letto non viene più ricalcolato a ogni ridisegno. Con un libro di 46
  capitoli, ridisegnare Parla richiede 0,85 ms invece di 1,3-2,1 ms, e il puntatore che ci si muove sopra 0,35 ms per
  fotogramma invece di 0,5. Le build di sviluppo compilano le dipendenze ottimizzate, il che le rende circa tre volte
  più veloci.
* **Un Mac carico fa girare i modelli invece di fermarli:** con molti programmi aperti, macOS sposta la loro memoria
  inattiva nello swap mentre un modello si carica, e per questo Mimvox fermava OmniVoice con il 30% della RAM
  disponibile, così niente poteva parlare. Ora un modello viene fermato solo quando il Mac rilegge la memoria dallo
  swap, che è il momento in cui rallenta. Su un Mac da 24 GB con Chrome, Telegram e Cursor aperti, OmniVoice torna a
  parlare; accanto a un programma che tiene occupati 13 GB viene comunque fermato entro un secondo.
