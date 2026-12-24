# Änderungsprotokoll

## Unreleased

* **Kein falsches „nicht genug freier Arbeitsspeicher“ mehr unter Linux:** Ein Modell wurde beim Laden gestoppt, wenn
  ein anderes Programm auf Speicher wartete, auch bei reichlich freiem Speicher. Mimvox stoppt ein Modell jetzt nur,
  wenn Mimvox selbst auf Speicher wartet.
* **Qwen3-TTS, ein weiteres Stimmmodell:** Es klont Ihre Stimme in zehn Sprachen (Deutsch, Englisch, Spanisch,
  Französisch, Italienisch, Japanisch, Koreanisch, Portugiesisch, Russisch und Chinesisch) und erzeugt in Gestaltung
  neue Stimmen nach Ihren eigenen Worten. Ist auch dots.tts installiert, sprechen diese Stimmen alle 70 Sprachen. Es
  funktioniert im kommerziellen Modus. Installiert wird es unter **Einstellungen** > **Module**.
* **Stil zeigt nur, was wirkt:** Ausdruck und Qualität erscheinen nicht mehr bei einem Stimmmodell, das sie nicht nutzt.
* **Gestaltung liest bis zu 30 Sekunden:** In einem längeren Text veränderte sich die Stimme, und die Modelle fügten
  eigene Laute hinzu. Gestaltung bittet jetzt um einen kürzeren Text; lange Texte liest Sprechen in der Stimme, die Sie
  behalten.
* **Gestaltung mit dots.tts liest bis zu 12 Sekunden:** In einem längeren Text hörte dots.tts oft vor dem Ende auf. Wo
  dots.tts die Sprache liest, bittet Gestaltung jetzt um einen Text von höchstens 12 Sekunden Sprache.
* **RX 6700, 6600 und 6500 unter Linux:** Diese Karten führen die Modelle jetzt auf der Grafikkarte aus; der Linux-Build
  von PyTorch enthält Code nur für den Chip der RX 6800 und 6900, den auch die anderen RX-6000-Karten ausführen. Noch
  nicht auf einer solchen Karte getestet.

## 0.13.3

* **Betonungszeichen in russischem Text erreichen Chatterbox:** Chatterbox liest jeden Buchstaben klein, und ein
  Betonungszeichen (ein + vor dem betonten Vokal oder ein Akut) kam als Großbuchstabe an und ging so verloren. Jetzt
  erreicht es Chatterbox als Akut nach dem Vokal.
* **Ein Buchstabe an einer Zahl:** Im Ukrainischen, Russischen und Belarussischen verschmolz ein Großbuchstabe, der mit
  einer Zahl zusammengeschrieben ist (Klasse 5А, Haus 12А, Ту-154А), mit der Zahl und wurde als betonter Vokal gelesen.
  Jetzt wird er für sich gelesen: п'ять А.
* **Betonungszeichen wirken an mehr Stellen:** Eine als Großbuchstabe geschriebene Betonung (замОк) erreicht jetzt auch
  HolosTTS und Chatterbox, ein Zeichen in einem Wort aus Großbuchstaben (ЗАМ+ОК) geht nicht mehr verloren, und ein
  markiertes Wort neben einer Zahl behält die Grammatik: 5 тр+авня.
* **Phoneme von OmniVoice werden richtig gelesen:** Die Betonungsziffern in [B EY1 S] wurden als Wörter vorgelesen.
* **Türkisch mit Chatterbox:** ı wird nicht mehr zu i.
* **Bücher auf Persisch und in indischen Sprachen:** Unsichtbare Verbindungszeichen, die zur Schreibung gehören, werden
  beim Import nicht mehr entfernt.
* **Weniger Hinweise im kommerziellen Modus:** Ein Modell oder Modul nur für private Nutzung ist ausgegraut und sagt
  beim Darüberfahren, warum; das Schild „Nur für private Nutzung“ daneben ist weg.
* **Ein Modul installieren hält die App nicht mehr an:** Die Sprach-Engine läuft weiter, während ein Modul installiert
  wird, sodass Takes gelöscht und Sprache erzeugt werden können; sie startet neu, sobald die Installation und laufende
  Arbeit fertig sind.
* **Kein zweites Installationsangebot:** Nach einer Installation bieten die Seiten nicht mehr für einige Sekunden an,
  das Modul erneut zu installieren.
* **Richtiger Download-Fortschritt:** Ein Modell-Download zählt nur seine eigenen Dateien, sodass andere Programme, die
  auf das Laufwerk schreiben, ihn nicht mehr aufblähen, und der Balken bleibt nicht mehr bei 97 % stehen.

## 0.13.2

* **Lizenztext der Mac-App-Store-Version:** Er nennt jetzt Vadym Hevlich, der Mimvox im App Store veröffentlicht, als
  denjenigen, der dort die Lizenz erteilt. Sonst ändert sich nichts, auch nicht in den anderen Versionen.

## 0.13.1

* **Stimmen mit VoxCPM2 in viel mehr Sprachen gestalten:** Ist auch dots.tts installiert, spricht eine Stimme, die du
  VoxCPM2 beschreibst, zum Beispiel auch Ukrainisch, Tschechisch und Rumänisch, mit der Aussprache eines
  Muttersprachlers. Das geht auch im kommerziellen Modus.
* **Die Sprachliste in „Gestaltung“ verrät mehr:** Sie zeigt, wie deutlich jede Sprache gesprochen wird und ob sie
  dots.tts benötigt. Wählst du eine solche Sprache oder ein nicht installiertes Modell, bietet „Gestaltung“ die
  Installation an.
* **Viel weniger stumme Aufnahmen von dots.tts:** Ab und zu lieferte es statt eines Satzes ein paar Sekunden Stille.
* **Der API-Hinweis passt zum Modus:** Wer die API im kommerziellen Modus einschaltet, liest nicht mehr, dass
  kommerzielle Nutzung verboten ist.
* **Eine Stimme als eine Datei:** **In eine Datei sichern…** an einer Stimme sichert sie samt Referenzaufnahmen und
  trainiertem Modell als eine `.mimvoice`-Datei. Auf einem anderen Computer öffnest du sie mit **Stimmmodell
  importieren…** > **Stimmdatei öffnen…**.

## 0.13.0

* **Betonungshinweis für Russisch:** Ist unter **Stil** > **Sprache** Russisch gewählt, zeigen „Sprechen“ und „Buch“,
  wie man die Betonung eines Wortes setzt: ein + vor dem betonten Vokal, etwa м+ука.
* **Eine eigene Markierung von Mimvox im Ton:** Erzeugte Sprache trägt jetzt sehr kleine Änderungen der Lautstärke statt
  des Wasserzeichens Perth von Resemble AI, damit Mimvox seine eigene Sprache erkennen kann. Sprache von Chatterbox
  trägt Perth weiterhin zusätzlich.
* **Eine Datei prüfen:** **Einstellungen** > **Datei prüfen** sucht im Ton einer Audio- oder Videodatei nach dieser
  Markierung und sagt, wo sie zu hören war. Das geht ohne Internet. Dateien aus Version 0.12.3 oder älter haben keine
  lesbare Markierung.
* **Eine Lizenz für die kommerzielle Nutzung:** Mit dem neuen Schalter **Privat** / **Kommerziell** oben im Fenster
  darfst du verkaufen, was du erstellst; die Lizenz kaufst du einmal: [kommerzielle
  Lizenz](https://hevlich.com/mimvox/commercial). Der kommerzielle Modus graut OmniVoice, damit entworfene Stimmen und
  die exakte ukrainische Betonung aus und schreibt deine Lizenznummer in die Sprache, die du dort erzeugst. Der private
  Modus bleibt kostenlos. Der kommerzielle Modus braucht ein Stimmmodell, das kommerziell genutzt werden darf, zum
  Beispiel ZONOS3-Mini (2,7 GB): Installiere vorher eines, wenn du nur OmniVoice hast.
* **Kommerzielle Lizenz mit `mimvox-server`:** `mimvox-server licence` lädt eine Lizenz, wählt den Modus und zeigt den
  Stand. Ist der kommerzielle Modus gewählt, startet der Server nicht ohne gültige Lizenz.
* **Eine kleine Karte zur Lizenz:** Ohne Lizenz zeigt die App sie höchstens einmal am Tag in der Ecke, 5 bis 10 Minuten
  nach dem Start und nie während sie arbeitet. **Nicht mehr anzeigen** blendet sie dauerhaft aus.

### Wichtige Änderungen

* **Ältere Versionen:** Das Fenster „Updates“ bietet keine Versionen vor dieser mehr an. Sie kennen weder die Modi
  „Privat“ und „Kommerziell“ noch die Lizenz. Sie bleiben auf der [Release-Seite](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini spricht auf dem Mac verständlich:** Auf Apple Silicon sprach es meist Unsinn und brauchte dafür Minuten.
  Dort läuft es jetzt auf dem Prozessor, der für dieses Modell um ein Mehrfaches schneller ist als die GPU des Macs.
* **Zahlen, Daten und Uhrzeiten werden richtig gesprochen:** In den meisten Sprachen wurde eine Zahl vor einem neuen
  Satz in zwei Teile geschnitten („2026. Dann“ klang wie „zweihundertzwei, 6“), ebenso Daten wie `28. Oktober`. Daten
  (`28.10.2026`), Uhrzeiten (`17:45`), große Zahlen (`1.250.000`) und Bereiche (`10–20`) werden jetzt so gelesen, wie
  man sie sagt, in den 39 Sprachen, in denen Mimvox Zahlen in Wörter umwandelt.
* **Tschechische Einheiten und Abkürzungen werden ausgesprochen:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` und
  `ul.` wurden buchstabiert oder klangen wie Geräusche. Jetzt werden sie als Wörter in der richtigen Form gelesen,
  ebenso `2 knihy` („dvě knihy“), `do 5 km` und `Karel IV.`.
* **Die App auf Tschechisch:** jeder Bildschirm, die Meldungen der Sprach-Engine, die Versionshinweise und die README.
  Auf einem tschechischen System wird es beim ersten Start gewählt; die Flagge in der oberen Leiste schaltet darauf um.
* **Das Stimmtraining nutzt eine Intel-GPU auch ohne git:** Das Setup konnte es nur auf einem Computer mit git für
  Intel-GPUs vorbereiten, sonst lief es auf dem Prozessor. Ein bereits installiertes Mimvox bittet auf einem Computer
  mit Intel-GPU darum, das Setup erneut auszuführen. Wenn die GPU einen Schritt des Trainings nicht ausführen kann,
  macht der Prozessor weiter. Das Training auf einer Intel-GPU ist jetzt auch schneller und braucht weniger Speicher.

## 0.12.2

* **Keine falschen Fehler, während ein Modul installiert wird:** Jeder Tab meldete, dass die Engine nicht läuft, und
  verwies auf **Erneut versuchen**, obwohl es diese Schaltfläche nicht gab. Jetzt sagt die App, dass die Installation
  läuft und die Engine danach von selbst neu startet.
* **ZONOS3-Mini spricht kurze Zeilen nur einmal:** Eine Zeile mit 3 bis 5 Wörtern wurde oft doppelt gesprochen oder
  endete in unverständlichem Gemurmel, vor allem mit dem amerikanischen Akzent.
* **Die Stilmarken von ZONOS3-Mini wirken auf Englisch:** Der Akzent-Konverter löschte `[whisper]`, `[shout]`, `[sad]`,
  `[happy]` und `[angry]`. ZONOS3-Mini übernimmt aus der Aufnahme nur den Klang der Stimme und spricht deshalb jetzt
  ohne diesen Konverter; die Auswahl **Akzent** wird dafür nicht angezeigt.
* **„Stimme umwandeln“ funktioniert mit einer nicht trainierten Stimme:** Eine Datei wird anhand ihrer kurzen Aufnahme
  umgewandelt, mit dem Konverter des Moduls **Muttersprachlicher Akzent**. Eine trainierte Stimme nutzt weiterhin ihr
  eigenes Modell und klingt ähnlicher; deshalb empfiehlt der Modus das Training und hat eine Schaltfläche dafür.
* **Die API-Einstellungen sind vollständig übersetzt:** Die Schaltfläche neben dem Port (**Anwenden**) und die
  Meldungen, warum die API nicht starten kann, blieben in jeder Sprache englisch.
* **ZONOS3-Mini lässt nichts aus und ruft wirklich laut:** Bei manchen Stimmen kam gelegentlich Stille statt eines
  Satzes, und eine Zeile mit ein oder zwei Wörtern endete oft in Gebrabbel. Jede Stilmarke klingt jetzt eigen:
  `[whisper]` ist ein echtes Flüstern, `[sad]` ist tiefer, langsamer und leiser, `[happy]` und `[angry]` schreien nicht
  mehr, `[shout]` dagegen schon.
* **Meldungen über einen fehlenden Teil sagen, was in der App zu tun ist:** Bei Übersetzung, Musikentfernung und
  muttersprachlichem Akzent nannten sie die Installation oder deren Skripte. Jetzt verweisen sie auf **Einstellungen** >
  **Module**.
* **Muttersprachlicher Akzent braucht nur noch halb so viel Platz:** Das Modul ist jetzt 1,1 GB statt 2 GB groß. Es
  nutzt den Stimmwandler von Chatterbox statt Seed-VC und teilt sich dessen Datei mit dem Modul **Chatterbox**. Nach dem
  Update bittet die App einmal darum, die Einrichtung auszuführen; diese löscht danach den alten Stimmwandler.
* **ffmpeg wird zuverlässig installiert:** Die Einrichtung unter Windows und Linux konnte mit „HTTP Error 404“
  fehlschlagen, während der neueste ffmpeg-Build auf dem Server ersetzt wurde. Sie nimmt jetzt einen festen Build,
  ffmpeg 9.1, und prüft die Datei vor der Verwendung.

## 0.12.1

* **Die Installation eines Modells wirkt nicht mehr eingefroren:** In 0.12.0 blieb der Fortschritt bei 1,3 GB stehen,
  während der Download weiterlief. Jetzt fragt die Einrichtung vor dem Download die Server nach der tatsächlichen Größe,
  und die App zeigt, welches Modell installiert wird. Nach **Abbrechen** zählt der nächste Versuch nur, was noch fehlt.
* **Echte Größen der Module:** Die Größe neben jedem Modul ist jetzt das, was Ihr Computer noch herunterladen muss (bei
  den Servern abgefragt), oder das, was beim Entfernen frei wird. Vorher zeigte die App feste Zahlen.

## 0.12.0

* **Zwei weitere Modelle zum Stimmklonen:** ZONOS3-Mini (3,7 GB, 43 Sprachen) ist schneller als OmniVoice und befolgt
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` und `[angry]`. dots.tts (6,6 GB, 52 Sprachen) ist etwa 2-mal langsamer.
  Beide laufen auf der Grafikkarte und auf dem Prozessor. Installiert werden sie unter **Einstellungen** > **Module**.
* **Mimvox in Docker:** das Image `ghcr.io/tarpetos/mimvox` führt die lokale API und den MCP-Server ohne Fenster aus,
  auf einer NVIDIA-Karte oder dem Prozessor, mit den Modellen in einem Volume.
* **Einrichtung auf einem Server ohne Bildschirm:** Das Linux-Paket lässt sich jetzt im Terminal einrichten, wie [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server) erklärt; bisher brach die
  Einrichtung ab, weil sie uv nicht fand. Ohne Bildschirm gestartet, sagt `mimvox` das jetzt, statt abzustürzen, und
  `mimvox --version` gibt die Version aus.
* **Updates für das .deb:** Ein installiertes `.deb` aktualisiert sich jetzt wie die anderen. **Aktualisieren** in der
  App installiert die neue Version ohne Passwort, und `apt upgrade` bringt sie ebenfalls. Dafür fügt das Paket eine
  eigene, signierte Paketquelle hinzu; die jetzige Version müssen Sie ein letztes Mal von Hand aktualisieren.
* **Tabs wechseln sofort:** der Wechsel zwischen Stimme, Sprechen, Bearbeitung und Gestaltung wird nicht mehr
  überblendet; das war auf einem 4K-Bildschirm langsam und ruckelig.
* **Löschen ohne Sprung:** nach dem Löschen einer Stimme oder eines Takes in Gestaltung gleitet der Rest der Liste an
  seinen Platz, und die nächste Stimme der Liste wird aktiv. Die Wiedergabetasten der Takes haben einen Rand.
* **MP3, MP4 und andere Formate lassen sich auf dem Mac öffnen:** Mimvox fand dort ffmpeg nicht, auch nicht das von
  Homebrew, und lehnte alles außer WAV, FLAC, OGG und AIFF ab. Die Einrichtung installiert jetzt eine eigene Kopie, und
  eine App ohne ffmpeg bittet darum, die Einrichtung erneut auszuführen. Wird eine Datei abgelehnt, nennt die Meldung
  die Formate, die auf Ihrem Computer funktionieren ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Bessere Übersetzung in der Bearbeitung:** „Übersetzen & vertonen“ verwendet jetzt Hy-MT3 (Apache-2.0) statt
  NLLB-200. Es lässt fast nie einen Satz aus und ist in den meisten Sprachen genauer. Das nächste Update lädt es
  herunter (1,4 GB, mit „Bessere Übersetzung“ weitere 5,1 GB) und löscht die alten Modelle. Bosnisch wird als Kroatisch
  übersetzt.
* **Drei neue Sprachen:** Mimvox spricht Gujarati, Odia und Mazedonisch, mit OmniVoice oder dots.tts, und bringt
  Lesetexte für Stimmaufnahmen in diesen Sprachen mit.
* **Alle Sprachen auch ohne OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini und dots.tts sprechen zusammen alle 70
  Sprachen. [Wie deutlich jedes Modell jede Sprache spricht](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Richtige Transkripte in 19 weiteren Sprachen:** Das optionale Omnilingual ASR (3,9 GB) schreibt Georgisch,
  Birmanisch, Khmer, Laotisch, Hebräisch, Bengalisch, Malayalam und 12 weitere Sprachen richtig auf, bei denen Whisper
  Fehler macht: die Worte im Beispiel einer Stimme, nach dem die Stimme kopiert wird, und die Transkripte in
  **Bearbeitung**. Die App bietet es an, wo eine solche Sprache gewählt ist, und es steht unter **Einstellungen** >
  **Module**.
* **Mehr für die API und KI-Assistenten:** Die MCP-Werkzeuge nehmen die Sprechoptionen der App (Qualität, Ausdruck,
  Stimmtreue, amerikanischer Akzent, exakte ukrainische Betonung) sowie Modell und Übersetzer in `dub_video`, das jetzt
  auch Audiodateien vertont. Neue Werkzeuge geben einer Stimme ein Beispiel pro Sprache (`voice_sample`) und fügen einem
  Buch Kapitel hinzu, lesen sie neu oder ändern seine Einstellungen (`manage_book`); `voice_recordings` entfernt das
  Rauschen aus einer Aufnahme. Die OpenAI-kompatible API listet nur installierte Modelle, nimmt dieselben Optionen und
  schreibt Sprache unter `/v1/audio/transcriptions` auf.
* **Chatterbox spricht Sätze zu Ende:** Längere Sätze auf Chinesisch, Japanisch und Koreanisch brachen ab.
* **Muttersprachlicher Akzent nicht mehr lauter als deine Aufnahme:** Er war bis zu 6 dB lauter, und die lautesten
  Stellen wurden abgeschnitten.
* **Sauberere Musikentfernung:** Die Bearbeitung und die Stimmreferenzen trennen Stimme und Musik jetzt mit Mel-Band
  RoFormer statt mit Hybrid Demucs. Stimme und Hintergrund klingen beide sauberer. Es ist langsamer: 10 Minuten Ton
  brauchen auf einer RTX 4070 etwa 20 Sekunden und ohne Grafikkarte über 20 Minuten. Das nächste Update lädt das Modell
  herunter (0,9 GB) und löscht das alte.
* **Auto nimmt das deutlichste Modell:** In „Sprechen“, „Buch“ und „Bearbeitung“ nimmt **Auto** das installierte Modell,
  das die Sprache nach unseren Messungen am deutlichsten spricht, nicht mehr das erste in der Liste. Wählen Sie ein
  Modell beim Namen, um immer dieses zu verwenden.
* **Gleichmäßige Zeilen in „Buch“:** Die Zeile zum Aufteilen langer Kapitel und die zur Warteliste stehen jetzt mittig
  zwischen ihren Trennlinien.
* **Klarere Bücherliste:** Ein Buch, das vor dem ersten gelesenen Satz stoppte, zeigt jetzt „noch nicht gelesen“ statt
  „0 s“, und eine Zeile endet nicht mehr zwischen Zahl und Einheit.
* **Qualität und Tempo jedes Modells:** Das Menü „Modell“ zeigt, wie deutlich jedes Modell die gewählte Sprache spricht
  (**Gut**, **Mittel** oder **Schwach**) und wie schnell es ist. Die Sprachliste in „Sprechen“ und „Bearbeitung“ zeigt
  die Deutlichkeit für jede Sprache. Was eine Markierung bedeutet, steht im Hinweis, wenn der Mauszeiger darauf ruht.
  Alle Angaben stammen aus unseren Messungen.

## 0.11.1

* **Einrichtung unter openSUSE und anderen Linux-Systemen, die Zertifikate woanders als Ubuntu ablegen:** das AppImage
  lädt die Modelle herunter; vorher brach jeder Download mit `FileNotFoundError` ab.
* **Lokale API und MCP wieder auf dem Stand der App:** Fehler nennen ihren `reason` (etwa `loading` oder `path.denied`),
  die Beschreibung der API unter `/docs` enthält AMD- und Intel-Grafikkarten, alle Komponenten und die Einstellungen,
  mit denen ein Buch weitergelesen wird, und KI-Assistenten erfahren von jeder Methode der Engine.

## 0.11.0

* **Bessere Rauschentfernung nur auf der Grafikkarte:** eine Aufnahme, die während des Trainings einer Stimme oder ohne
  freien Platz auf der Karte bereinigt wurde, ging an den Inworld Voice Isolator auf dem Prozessor, der länger brauchte,
  als die Engine wartet (zehn Minuten und mehr pro Minute Sprache mit AMDs Build), und scheiterte. Jetzt erstellt die
  eingebaute Rauschentfernung diese Kopie in Sekunden, und ein Computer ohne Grafikkarte installiert dieses Modul nicht
  mehr.
* **AMD-Grafikkarten unter Windows:** Radeon RX 6000 und neuere Karten führen Mimvox unter Windows auf der Grafikkarte
  aus, mit AMDs ROCm-Build von PyTorch. Eine Installation, die auf dem Prozessor eingerichtet wurde, wechselt beim
  nächsten Update auf die Karte.
* **Intel-Grafikkarten, neu und noch nicht auf echter Hardware getestet:** Intel-Arc-Karten und Core-Ultra-Prozessoren
  mit Arc-Grafik führen Mimvox unter Windows und Linux auf der Grafikkarte aus. Wenn du eine hast, erzähl bitte in
  [#233](https://github.com/tarpetos/mimvox/issues/233), wie es lief.
* **Die Einrichtung nimmt `--backend cuda|rocm|xpu|cpu`** für eine Karte, die sie nicht selbst findet.
* **Ein halb installiertes Modul wird beim nächsten Versuch fertig:** Brach das Hinzufügen von Stimmtraining oder
  Muttersprachlicher Akzent ab, während seine Dateien entpackt wurden (Abbrechen, App geschlossen, Absturz), scheiterte
  jeder weitere Versuch innerhalb einer Sekunde, und die App zeigte nur „beim Installieren ist etwas schiefgegangen“.
  Jetzt installiert die Einrichtung das Modul über dem Zurückgebliebenen fertig.
* **Module installieren sich auch, wenn ein anderes git zuerst im PATH steht:** Unter Windows scheiterte das Hinzufügen
  von Stimmtraining oder Muttersprachlicher Akzent sofort, wenn das git eines anderen Programms (etwa von devkitPro) vor
  Git for Windows im `PATH` stand und das Zertifikat von GitHub nicht prüfen konnte. Kann git den Quellcode des Moduls
  nicht laden, lädt die Einrichtung ihn jetzt als Archiv.
* **Das Setup führt ein Protokoll:** alles, was das Setup beim Installieren, Aktualisieren oder Verschieben des
  Datenordners ausgibt, wird jetzt in `logs/setup.log` im Datenordner gespeichert (im Einstellungsordner von Mimvox,
  wenn der Datenordner nicht nutzbar ist). Nach einem fehlgeschlagenen Setup oder Modul-Install erscheint die
  Schaltfläche „Protokoll öffnen“, damit sich der Grund nachlesen lässt.
* **Die Deinstallation entfernt einen Datenordner mit nicht englischem Namen oder langem Pfad:** Unter Windows blieb der
  Datenordner beim Entfernen der Sprach-Engine und ihrer Modelle oder von allem unberührt, wenn sein Pfad Buchstaben wie
  Kyrillisch enthielt (`D:\Мої голоси\дані`) oder länger als 260 Zeichen war, sodass Dutzende Gigabyte auf der
  Festplatte blieben.
* **Updates in einem Datenordner mit `:` im Pfad:** Unter Linux und macOS konnte die App eine Installation nicht
  aktualisieren, deren Datenordner ein `:` im Pfad hat (etwa `~/old:install`): Die Einrichtung brach sofort ab, und die
  App zeigte nur einen allgemeinen Fehler. Jetzt aktualisiert die App eine solche Installation so wie `setup.sh`.
* **Pfade prüft das System:** Eine Datei, ein Ordner oder ein Dateiname, die sich nicht verwenden lassen (ein Ordner, wo
  eine Datei erwartet wird, ein Name, den Windows ändern würde, etwa mit einem Punkt am Ende, ein für Windows zu langer
  Pfad, ein Ordner, den es nicht gibt), werden jetzt mit einem verständlichen Satz abgelehnt statt mit einem technischen
  Fehler, einem Absturz oder einer Datei in einem anderen Ordner.
* **`MIMVOX_FFMPEG` und `MIMVOX_UV` sind streng:** Ist eine davon gesetzt und nennt kein ffmpeg oder uv, sagt Mimvox das
  und startet nicht, statt still eine andere Kopie zu nehmen; die übrigen Ordner- und Dateieinstellungen `MIMVOX_*`
  werden genauso geprüft.
* **Ein beschädigter Vermerk zum Installationsort öffnet den Startbildschirm:** Lässt sich `location.toml`, das
  festhält, wo Mimvox installiert ist, nicht lesen oder nennt es einen Ordner, der sich nicht verwenden lässt, öffnet
  die App den Startbildschirm mit einem Hinweis, den Installationsort neu zu wählen, und die Installation hält an, statt
  dass beide den Standardordner nehmen.
* **Pfade kommen unverändert bei anderen Programmen an:** ffmpeg, uv, die Engine und der Dateimanager erhalten einen
  Pfad, den sie als dieselbe Datei lesen; Ihre eigenen Einträge in `PATH` und `PYTHONPATH` bleiben unverändert; Daten
  verschieben, die Laufzeitumgebung entfernen und Deinstallieren funktionieren in Ordnern, die tiefer als 260 Zeichen
  liegen. Ein Ordner mit `;` (Windows) oder `:` (Linux, macOS) im Namen wird bei der Auswahl mit einem Satz abgelehnt,
  weil Programme darin nicht gefunden würden. Ein Datenordner, der über einen Link (Symlink) erreicht wird, lässt sich
  jetzt wie jeder andere verschieben, und ein fehlgeschlagenes Verschieben lässt Mimvox beim alten Ordner.
* **Volle Festplatte, belegte Datei oder verschwundener Datenordner werden klar gesagt:** Wird die Festplatte voll,
  belegt ein anderes Programm eine Datei, ist ein Ordner schreibgeschützt oder verschwindet das Laufwerk des
  Datenordners, während Mimvox arbeitet, sagt es das in einem verständlichen Satz statt „Etwas ist schiefgelaufen“, und
  ein abgebrochenes Ergebnis, ein Export oder Untertitel bleiben nicht wie fertig liegen. Beim Export als WAV auf eine
  volle Festplatte bleibt die vorhandene Datei erhalten, und lassen sich die Einstellungen nicht speichern (volle
  Festplatte, schreibgeschütztes Laufwerk), sagt eine Warnung das, und die alten Einstellungen bleiben, wie sie waren.
* **Ein angehaltenes Verschieben der Daten lässt sich wiederholen:** Hält das Verschieben des Datenordners an, weil die
  Festplatte voll ist oder es gestoppt wurde, wird es beim nächsten Aufruf fertig, und keine Datei der Laufzeitumgebung
  bleibt abgeschnitten zurück; das Entfernen eines Teils auf einem schreibgeschützten Laufwerk endet mit einer Meldung
  statt mit einem technischen Fehler.
* **Eine Stimme, deren Löschen angehalten wurde, bleibt in der Liste:** Belegt ein anderes Programm eine Datei einer
  Stimme, die Sie löschen, bleibt die Stimme in der Liste und die App sagt warum, bis sie sich löschen lässt.
* **Dateien, die die Engine nennt, werden ebenfalls geprüft:** Ein Ergebnis oder eine andere Datei aus einer Antwort der
  Engine wird vom System geprüft, bevor die App sie verwendet, und eine, die sich nicht verwenden lässt, wird mit einem
  Satz abgelehnt.

## 0.10.5

* **uv 0.13.13:** Die Installationsprogramme und `setup.sh` / `setup.cmd` bringen jetzt uv 0.13.13 statt 0.12.18 mit,
  der letzten Version einer älteren Reihe, die Pfade mit Leerzeichen in manchen Argumenten noch abschnitt.
* **Installationsort unter Windows:** Ein Datenordner, dessen Pfad für Windows zu lang ist (über 80 Zeichen bei
  ausgeschalteten langen Pfaden), wird jetzt sofort mit einem verständlichen Satz abgelehnt, statt dass die Einrichtung
  auf halbem Weg scheitert; Anführungszeichen um einen eingefügten Ort werden entfernt, und die App startet ihre Engine
  auch aus einem Ordner mit `;` im Pfad.
* **Lange Bücher verbrauchen nicht mehr den ganzen Speicher:** Das unhörbare Wasserzeichen behielt für jedes markierte
  Sprachstück etwa 20 MB Speicher, sodass ein langes Buch nach einigen Stunden den ganzen Speicher des Computers füllen
  konnte; unter Windows konnte der Desktop nicht mehr reagieren. Jetzt bleibt das Wasserzeichen unter 1 GB, egal wie
  lang das Buch ist.
* **Der Speicherschutz unter Windows zählt nur die Auslagerungsdatei, die Windows wirklich vergrößern kann:** Er nahm
  an, eine von Windows verwaltete Auslagerungsdatei könne auf das Dreifache des RAM wachsen, doch Windows begrenzt sie
  auf ein Achtel ihres Laufwerks, sodass der Schutz Mimvox mehr Speicher nutzen lassen konnte, als der Computer hatte.

## 0.10.4

* **Die Installation funktioniert unter Windows wieder:** In 0.10.2 und 0.10.3 konnte die installierte App unter Windows
  die Sprach-Engine und die Stimmmodelle nicht installieren („invalid value ... for '--constraints'“). Die App übergab
  der Installation ihren Ordner in der langen Windows-Form `\\?\D:\...`, aus der die Installation eine falsche
  Dateiadresse machte. Linux und macOS waren nicht betroffen.
* **Der Hinweis zur Warteliste erscheint bei einem langen Buch sofort:** „Buch“ zeigte den Hinweis auf schnelleres
  Vorlesen in der Cloud erst, wenn die Zeit zum Erstellen bekannt war, auf einem Mac und bei Modellen ohne
  Geschwindigkeitsschätzung also erst nach dem ersten Kapitel. Solange keine Geschwindigkeit bekannt ist, erscheint er
  jetzt, wenn das Buch für jede Geschwindigkeit lang ist, die der Computer erreichen kann: mehr als eine halbe Stunde
  Audio auf einem Mac oder dem Prozessor, mehr als fünf Stunden auf einer Grafikkarte. Die Zeit zum Erstellen erscheint
  weiterhin erst, wenn sie bekannt ist.

## 0.10.3

* **Die Zeit für ein Buch stimmt wieder:** 0.10.2 behielt eine gemessene Geschwindigkeit für jede Art des Vorlesens,
  sodass nach einem ukrainischen Buch, das HolosTTS etwa 50-mal schneller als Echtzeit las, ein englisches Buch mit
  OmniVoice Minuten statt Stunden anzeigte. Eine gemessene Geschwindigkeit gilt jetzt nur noch für dasselbe Modell,
  dieselbe Qualität, Stimme und Sprache und dieselbe Anzahl an Stimmen; bei anderen Einstellungen zeigt „Buch“ die
  Schätzung nach der Grafikkarte, bis ein Kapitel gelesen ist. Ist kein Kapitel ausgewählt, zeigt es keine Zeit.
* **Neustart nach einem Update:** Der Menüeintrag des AppImage verweist auf die neue Version, sobald sie installiert
  ist, auch wenn das Update beim Beenden installiert wird, und die neu gestartete App wartet, bis die alte geschlossen
  ist, statt manchmal gar nicht zu starten.

## 0.10.2

* **Die Einrichtung funktioniert in Ordnern mit Leerzeichen:** Die Installation der Sprach-Engine und der Stimmmodelle
  brach mit „File not found“ ab, wenn Mimvox oder sein Datenordner in einem Pfad mit Leerzeichen lag, etwa
  `D:\Program Files`. Behoben unter Windows, macOS und Linux.
* **Weitere Pfade mit ungewöhnlichen Zeichen:** Fotos mit `%` im Namen oder im Ordner werden jetzt angezeigt und
  kommen in Videos; **Im Ordner anzeigen** markiert unter Windows die Datei auch dann, wenn ihr Pfad Leerzeichen oder
  Kommas enthält; das Deinstallationsprogramm findet einen Datenordner mit Nicht-ASCII-Buchstaben wie
  `D:\Тарас\mimvox`; auch die Figurenstimmen starten aus solchen Ordnern; der Eintrag des AppImage im Linux-Menü
  startet die App, auch wenn der Name des Home-Ordners ein `%` enthält.
* **ffmpeg unter Linux kommt von GitHub:** Ist ffmpeg nicht installiert, lädt die Einrichtung eine portable Version
  herunter. Die Seite, von der sie bisher kam, antwortete oft nicht rechtzeitig, sodass dieser Schritt fehlschlug;
  jetzt nimmt die Einrichtung dieselben Builds wie unter Windows.
* **Wie lange eine Aufgabe dauert, schon vor dem Start:** „Buch“ zeigt die Zeit für die gewählten Kapitel, zuerst
  geschätzt nach Grafikkarte oder Prozessor und, sobald ein Kapitel gelesen ist, nach der tatsächlichen
  Geschwindigkeit dieses Computers. „Sprechen“ zeigt sie ab mehr als einer Minute Sprache neben der Wortzahl,
  „Training“ sagt, wie lange ein Training auf diesem Computer gedauert hat, und „Bearbeitung“ nennt sie vor einer
  Neuvertonung anhand früherer Ergebnisse.
* **Eine Warteliste für eine geplante einmalige Lizenz:** „Buch“ (bei Arbeiten über 30 Minuten), „Training“ und der
  Hinweis „Keine GPU gefunden“ haben eine Zeile mit **Auf die Warteliste**, die eine Webseite öffnet; die App selbst
  sendet nichts. **Nicht mehr anzeigen** blendet die Zeile dauerhaft aus. Mimvox selbst bleibt kostenlos.
* **OmniVoice spricht sechs weitere Sprachen:** Hebräisch, Malaiisch, Tagalog, Khmer, Laotisch und Birmanisch, die
  damit ohne VoxCPM2 oder Chatterbox funktionieren. Ist VoxCPM2 installiert, wählen „Auto“ und „Gestaltung“ für
  Hebräisch, Khmer, Laotisch und Birmanisch weiterhin VoxCPM2, da es diese Sprachen deutlicher spricht.
* **Auch die Versionshinweise folgen einem Sprachwechsel:** Das Fenster „Updates“ zeigte die Hinweise bis zu einem
  Neustart in der Sprache, in der die App gestartet war. Titel im Player, Aufnahmehinweise, Meldungen von Einrichtung
  und Training sowie der Fehler zum API-Port wechseln jetzt ebenfalls sofort.

## 0.10.1

* **Hintergrundrauschen aus einer Aufnahme entfernen:** Eine gespeicherte Aufnahme hat neben **Anhören** einen
  Umschalter **Original | Ohne Rauschen**. **Ohne Rauschen** verwendet für das Training, den Referenzclip und „Sprechen“
  eine Kopie ohne das Hintergrundrauschen; **Original** holt die Aufnahme unverändert zurück. Das Rauschen wird schon
  während der Aufnahme entfernt (DPDFNet2 von Ceva, basierend auf DeepFilterNet, ein 10-MB-Modell, das auf dem Prozessor
  läuft), sodass die Kopie bereitsteht, sobald Sie stoppen, auch auf einem Computer ohne Grafikkarte. Wer während der
  Wiedergabe umschaltet, hört an derselben Stelle weiter, so lassen sich beide leicht vergleichen. Der optionale Teil
  **Bessere Rauschentfernung** unter „Einstellungen“ > „Module“ liefert sauberere Kopien (Inworld Voice Isolator), die
  entstehen, wenn Sie zum ersten Mal **Ohne Rauschen** drücken. Diese Version benötigt ein Installations-Update.
  Unter macOS 13 funktioniert nur **Bessere Rauschentfernung**, da DPDFNet2 macOS 14 braucht.
* **Erzeugte Sprache ist als KI-erzeugt gekennzeichnet:** Alle Sprache, die „Sprechen“, „Buch“, „Bearbeitung“ und
  „Gestaltung“ erzeugen (auch über die API und MCP), trägt ein unhörbares Wasserzeichen (Perth von Resemble AI), und
  ihre Dateien tragen den Tag „AI-generated with Mimvox“, der in Exporten und Videos erhalten bleibt.
* **Das Training wird nicht mehr wegen Speichermangels gestoppt, wenn reichlich Speicher frei ist:** Unter Linux galt
  ein kurzes Stocken, etwa wenn ein Training seinen Fortschritt speichert, als knapper Speicher, auch wenn der größte
  Teil des RAM frei war. Mimvox stoppt ein Modell jetzt nur noch, wenn der Computer zusätzlich Speicher von der
  Festplatte zurücklesen muss.
* **OmniVoice kann auf Karten wie der GTX 1650 eine neue Stimme verwenden:** Dort schlug die Prüfung eines neuen
  Referenzclips fehl, weil die Gewichte von Whisper in halber Genauigkeit auf solchen Karten ungültige Ergebnisse
  liefern. Whisper läuft jetzt erneut in voller Genauigkeit und bleibt für den Rest der Sitzung dabei.
* **MCP listet die Modelle auf:** Das neue Tool `list_models` nennt jedes installierte Modell zum Stimmklonen mit seinen
  Sprachen und den Sprechmarken, die es nutzt. Die Tools für Bücher und „Neu sprechen“ sagen, dass Marken auch dort
  funktionieren, und die Tools nennen Redub jetzt wie die App: Edit („Bearbeitung“).
* **Ein Wechsel der App-Sprache ändert alle Texte auf einmal:** Die Aufnahmekarten laden in der neuen Sprache neu, alte
  Fehlerzeilen verschwinden, und die Einrichtungsschritte zeigen ihre Namen in der neuen Sprache.
* **„Auto“ steht für Ukrainisch wieder in der Modellliste von „Sprechen“:** Mit installiertem HolosTTS zeigte die Liste
  HolosTTS, aber nicht „Auto“.
* **Texte halten Abstand zu den Rändern:** Ein Aufnahmeteil mit zweizeiligem Titel hat oben und unten Platz, und die
  Export-Schaltfläche auf der Karte „Ergebnisse“ in „Sprechen“ bleibt in jeder Sprache innerhalb der Karte.

## 0.10.0

* **Die App in 15 Sprachen:** Eine Flaggen-Schaltfläche in der oberen Leiste wählt die Sprache: Englisch, Ukrainisch,
  Russisch, Deutsch, Französisch, Spanisch, Italienisch, Japanisch, vereinfachtes Chinesisch, brasilianisches
  Portugiesisch, Koreanisch, Hindi, Türkisch, Polnisch und Indonesisch. Beim ersten Start wird die Sprache des Systems
  gewählt. Jeder Bildschirm folgt ihr: Einrichtung, „Stimme“, „Sprechen“, „Buch“, „Bearbeitung“, „Gestaltung“,
  „Einstellungen“, der Player, Updates, Dateidialoge, Fehlermeldungen und die eigenen Meldungen der Sprach-Engine
  (Fehler, Einrichtungsschritte, Aufnahmehinweise, Lesestufen und Vorlagen). Die Beschreibungen in „Gestaltung“ für
  VoxCPM2 bleiben auf Englisch, da das Modell sie liest. API- und MCP-Clients erhalten Englisch, sofern sie nicht mit
  `engine.language` eine andere Sprache anfordern.
* **Versionshinweise in Ihrer Sprache:** Das Fenster „Updates“ und das Update-Angebot zeigen die Hinweise jeder
  Version in der Sprache der App.
* **Menüeintrag und Mikrofonabfrage übersetzt:** Der Eintrag der App im Linux-Menü und die Frage von macOS nach dem
  Mikrofonzugriff folgen der Systemsprache in denselben 15 Sprachen.
* **Die README in 15 Sprachen,** jede mit eigenen Download-Schaltflächen; eine Sprachleiste unter dem Titel wechselt
  zwischen ihnen.
* **Jeder Text passt ins kleinste Fenster:** In allen 15 Sprachen bei 1040×620 brechen die Modustitel in
  „Bearbeitung“ auf zwei Zeilen um, statt in die nächste Karte zu laufen, „Buch“ behält die Schaltflächen „Buch
  vorlesen“ und „Pausieren“ im Blick (der Bereich mit den Stimmen scrollt), das Sprachmenü scrollt, statt über das
  Fenster hinauszuragen, das Exportmenü zeigt alle Fotoeinstellungen, und Texte, die mit „…“ abgeschnitten wurden,
  brechen jetzt um. Ein Test prüft jeden Bildschirm in jeder Sprache in dieser Größe.
* **Sprechmarken für jedes Modell:** Schreiben Sie `[laugh]`, `[sigh]`, `[oh]`, `[ah]` oder `[hmm]` für einen Laut,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` oder `[angry]`, damit der Rest des Satzes in diesem Stil gelesen wird,
  und `[slow]` oder `[fast]` für sein Tempo. Die Schaltfläche **Marken** in „Sprechen“ fügt sie ein und sagt, welche
  Gruppen das gewählte Modell nicht nutzt und welches Modell sie nutzt; im Text sind sie hervorgehoben, und eine Zeile
  darunter nennt die Marken, die das Modell auslässt. Dieselben Marken funktionieren in „Buch“, „Bearbeitung“, der API
  und MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Eine Anleitung in „Sprechen“:** **So funktionieren Marken** in der Markenliste erklärt Sprechmarken, die Betonung
  (`+` vor dem betonten Vokal) und OmniVoice-Phoneme, mit je einem Beispiel; ihr Pfeil führt zurück zur Liste.
  Wortanzahl und Sprechdauer stehen jetzt in der Zeile unter dem Textfeld, und **Textdatei öffnen** ist zu einem
  Symbol geworden, sodass die Zeile über dem Text in jeder Sprache passt.
* **„Sprechen“ bemerkt Text in einer anderen Sprache:** Wenn der Text nach einer anderen als der gewählten Sprache
  aussieht, sagt das eine Zeile unter **Sprache**, und **Wechseln** wählt die Sprache des Textes.
* **Vier Reiter:** „Stimme“ („Aufnahme“ und „Training“ hinter einem Umschalter „1 Aufnahme | 2 Training“, der
  Trainingsfortschritt auf dem Reiter), „Sprechen“, „Bearbeitung“ (früher Redub), „Gestaltung“; die Reiter sind in
  jeder Sprache so breit wie ihre Namen.
* **Ein Video läuft in der Player-Leiste:** Sein Bild ist auf jedem Bildschirm ein Vorschaubild neben dem Titel. Ein
  Klick zeigt es groß, wo ein Klick pausiert oder fortsetzt; Esc, ein Klick daneben oder ein anderer Reiter bringt es
  zurück. Ein Doppelklick (oder die Schaltfläche „Vollbild“) zeigt nur das Bild über den ganzen Bildschirm; Esc
  verlässt es.
* **Lautstärke in der Player-Leiste:** ein Regler und eine Stummschalttaste; die Lautstärke bleibt für den nächsten
  Start erhalten.
* **Meldungen verdecken keine Schaltflächen mehr:** Eine Meldung erscheint jetzt unter der oberen Leiste; früher
  verdeckte sie für einige Sekunden „Erzeugen“ und die anderen Schaltflächen unten auf einem Bildschirm.
* **„Bearbeitung“ ohne Stimme:** Die Zeile, die Sie bittet, eine Stimme hinzuzufügen, bricht um, statt unter die
  Hauptschaltfläche zu laufen.
* **Der Modus „Buch“ bleibt bei langen Büchern schnell:** Nur die Kapitel nahe dem sichtbaren Teil der Liste werden
  aufgebaut, und die Kapitel eines gelesenen Buchs werden nicht mehr bei jedem Neuzeichnen neu gehasht. Mit einem Buch
  aus 46 Kapiteln dauert ein Neuzeichnen von „Sprechen“ 0.85 ms statt 1.3 bis 2.1 ms und die Mausbewegung darüber
  0.35 ms pro Frame statt 0.5. Entwicklungs-Builds kompilieren ihre Abhängigkeiten optimiert, wodurch sie etwa dreimal
  so schnell sind.
* **Ein ausgelasteter Mac führt Modelle aus, statt sie zu stoppen:** Mit vielen geöffneten Programmen lagert macOS
  deren ungenutzten Speicher aus, während ein Modell lädt, und Mimvox stoppte deshalb OmniVoice, obwohl 30% des RAM
  verfügbar waren, sodass nichts sprechen konnte. Ein Modell wird jetzt nur gestoppt, wenn der Mac ausgelagerten
  Speicher zurückliest, also wenn er langsamer wird. Auf einem Mac mit 24 GB, auf dem Chrome, Telegram und Cursor
  geöffnet sind, spricht OmniVoice wieder; neben einem Programm, das 13 GB belegt hält, wird es weiterhin innerhalb
  einer Sekunde gestoppt.
