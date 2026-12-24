<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <strong>🇩🇪 Deutsch</strong> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-de.svg?label=Version" alt="Neueste Version"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI des zuletzt gemergten Pull Requests"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-de.svg?label=Downloads" alt="Downloads"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-de.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-de.svg" alt="Website: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Chat auf Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-de-de.svg" alt="Download für Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-de-de.svg" alt="Download für macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-de-de.svg" alt="Download für Linux" height="48"></a>
  </p>
  <p><strong>Klone deine eigene Stimme auf deinem eigenen Computer, tippe dann Text in einer von 70 Sprachen ein und hör ihn mit deiner Stimme.</strong></p>
</div>

Mimvox ist eine Desktop-App. Du ziehst Aufnahmen hinein, die du schon hast, oder liest einen kurzen vorgegebenen Text
ins Mikrofon; daraus kann die App ein Stimmmodell trainieren, und von da an tippst du einen beliebigen Text in einer von
70 Sprachen ein und hörst ihn mit deiner eigenen Stimme. Alles läuft auf deinem Computer: Deine Aufnahmen, deine
Stimmmodelle und die erzeugte Sprache werden nirgendwohin hochgeladen.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: Einrichtung, eine Stimme aus deinen Aufnahmen oder einem vorgelesenen Text, Training, Sprechen, ein Hörbuch und eine Synchronisation mit deiner eigenen Stimme" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Mimvox-Anleitung auf YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Video zur kommerziellen Mimvox-Lizenz auf YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">In diesem Video gehen wir die ganze App durch: Einrichtung, eine Stimme aufnehmen, Training, Sprechen, Hörbücher, Vertonung und neue Stimmen gestalten.</td>
    <td valign="top">In diesem Video geht es darum, mit Mimvox Geld zu verdienen: ein paar Ideen und was die kommerzielle Lizenz Ihnen bringt.</td>
  </tr>
</table>

## Mimvox unterstützen

Mimvox ist für den privaten Gebrauch kostenlos: keine Werbung, kein Konto, keine Telemetrie. Ich entwickle es allein und
in Vollzeit und suche seit sechs Monaten eine Stelle. Wenn Mimvox dir nützt, hilft mir eine Spende, weiter daran zu
arbeiten.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Ich bin auch offen für eine Stelle: Rust, Python und Sprach-ML. Wenn dein Team sucht, schreib mir auf
[X](https://x.com/hevlichtaras).

## Plattformen und Hardware

Wo Mimvox läuft und worauf es rechnet. Sprachausgabe, Training und Bearbeitung laufen auf der GPU, wenn eine
unterstützte vorhanden ist; ohne sie laufen sie auf dem Prozessor, was funktioniert, aber um ein Mehrfaches langsamer
ist (das Training einer Stimme dauert viele Stunden).

| System | NVIDIA-GPU | AMD-GPU (RX 6000 und neuer) | Intel-GPU (Arc, Core Ultra; unter Linux nicht getestet) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Ja** (CUDA) | **Ja** (ROCm) | **Ja** (XPU) | Ja, langsam |
| **Linux** x64 | **Ja** (CUDA) | **Ja** (ROCm) | **Ja** (XPU) | Ja, langsam |

| System | Apple Silicon (M1 und neuer) | Intel |
| --- | --- | --- |
| **macOS** | **Ja** (MPS) | Nein |

AMD-Karten unter Windows und Intel-GPUs sind neu in 0.11.0. Intel-Grafik wurde unter Windows auf einer Arc 140V getestet (Sprechen und Stimmtraining), unter Linux noch nicht: Wenn Sie dort eine haben, berichten Sie bitte in [#233](https://github.com/tarpetos/mimvox/issues/233), wie es lief. Ältere Intel-Grafik (Iris Xe, UHD) nutzt den Prozessor.

Intel-Macs werden nicht unterstützt: Die offiziellen PyTorch-Builds für sie endeten bei 2.2, und die Sprach-Engine
braucht 2.11 oder neuer. Für Windows und Linux auf ARM64 (Snapdragon-Laptops, ARM-Boards) gibt es keine Builds: Ihre
GPUs werden von PyTorch nicht unterstützt, also liefe alles auf dem Prozessor, und niemand hat sie ausprobiert.

- **Installationsprogramme:** Windows `setup.exe`, Linux `.AppImage` und `.deb` (alle x64) sowie ein macOS-`.dmg` für
  Apple Silicon; jedes [Release](https://github.com/tarpetos/mimvox/releases/latest) enthält sie alle.
- **Grafikspeicher:** 8 GB oder mehr werden empfohlen; mit 12 GB laufen alle Modelle.
- **Was jedes Modell braucht:** der Spitzenwert eines einzelnen Modells bei der Arbeit, gemessen auf einer RTX 4070
  (Linux) mit einem Text von 145 Wörtern oder einer Aufnahme von 60 s; längere Eingaben brauchen etwas mehr, und
  Windows hält einen Teil der Karte für den Desktop zurück. Diese Zahlen dienen nur zur Orientierung: Mimvox gleicht
  nichts mit ihnen ab. Jedes Modell versucht es zuerst mit der Grafikkarte, dann mit dem Prozessor; eines, das nicht in
  den in diesem Moment freien Speicher passt, wird entladen, und die App sagt, welches Modell nicht laufen konnte und
  was gefehlt hat. Wann der RAM knapp wird, entscheidet das Betriebssystem (Linux: sein Speicherdruck; Windows: das
  Verdrängen von genutztem Speicher und sein Commit-Limit), daher gilt dasselbe auf jeder Hardware.

  | Modell | Grafikspeicher | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB mit muttersprachlichem Akzent) | 3,1 GB; 6,4-7,5 GB auf dem Prozessor |
  | VoxCPM2 | 6,1 GB | 10,9 GB beim Laden, auch mit Grafikkarte |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (Ukrainisch) | 1,2 GB (1,9 GB auf einer GTX 1650) | 2,1 GB |
  | Whisper (Bearbeitung, Stimmprüfungen) | 2,4 GB | 2,2 GB; 5,1 GB auf dem Prozessor |
  | Übersetzung (Bearbeitung) | 5,6 GB; 1,8 GB mit dem kleineren Modell | 5,2 GB; 2,0 GB auf dem Prozessor |
  | Musikentfernung | 2,0 GB | 1,6 GB; 2,5 GB auf dem Prozessor |
  | Stimmtraining | 5,8 GB (kleinere Batches, wenn die Karte weniger hat) | 2,6 GB |
  | Stimmangleichung (RVC) | 1,9 GB | 2,1 GB |
  | Figurenstimmen (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Ein Laptop mit einer 4-GB-Karte und 8 GB RAM spricht also mit Chatterbox (und HolosTTS für Ukrainisch); OmniVoice
  passt dort nicht hinein (Windows gibt einem Programm etwa 3,1 GB einer solchen Karte).
- **Was getestet wurde:** Windows 11 mit einer NVIDIA RTX 4070 (täglich), Windows 11 und Arch Linux mit einer AMD RX
  9070 XT, macOS auf einem MacBook Pro mit M5 Pro. Alles andere wird ebenfalls gebaut, ist aber weniger getestet:
  Berichte sind willkommen.

## Einwilligung und Recht: bitte zuerst lesen

> **Klone nur deine eigene Stimme oder eine Stimme, deren Inhaber dir ausdrücklich die Erlaubnis gegeben hat.**
> Stimmklonen kann dazu benutzt werden, Menschen zu täuschen. Dieses Projekt existiert, damit du eine synthetische
> Kopie *deiner eigenen* Stimme haben kannst. Es darf niemals dazu benutzt werden, jemand anderen ohne dessen Erlaubnis
> nachzuahmen.

- **Deine eigene Stimme oder ausdrückliche Erlaubnis.** Nimm nur dich selbst auf oder eine Person, die klar (idealerweise
  schriftlich) zugestimmt hat, dass sie geklont wird und wie du das Ergebnis verwenden wirst. Verwende
  niemals eine Aufnahme aus einem Anruf, einem Video, einem Podcast oder einer anderen Quelle mit der Stimme einer
  anderen Person.
- **Keine Identitätsanmaßung, kein Betrug, keine Täuschung.** Nutze erzeugte Sprache nicht, um dich als jemand anderes
  auszugeben, um Menschen hereinzulegen (Telefonbetrug, gefälschte Sprachnachrichten, gefälschte Empfehlungen), um
  jemanden zu belästigen, zu verleumden oder in die Irre zu führen, um eine Identifizierung per Stimme zu umgehen oder
  um Inhalte zu erzeugen, die dort illegal sind, wo du oder die Hörenden leben. Wenn du erzeugte Sprache
  veröffentlichst, weise darauf hin, dass sie synthetisch ist, wo das Gesetz oder der gewöhnliche Anstand es erwartet.
- **Nichtkommerzielle Nutzung, außer mit Lizenz.** Mimvox ist für die private, nichtkommerzielle Nutzung kostenlos. Für
  bezahlte Arbeit gibt es eine [kommerzielle Lizenz](https://hevlich.com/mimvox/commercial). Sie gilt für alles, was du
  im kommerziellen Modus erstellst. Dort fehlen das Stimmmodell OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), wegen seiner Trainingsdaten),
  damit entworfene Stimmen und die exakte ukrainische Betonung. Du brauchst dort also ein anderes Stimmmodell, zum
  Beispiel ZONOS3-Mini (2,7 GB).
- **Halte dich an das geltende Recht.** Die Regeln zu biometrischen Daten, Stimmrechten, Deepfakes und synthetischen
  Medien unterscheiden sich je nach Land und Bundesstaat. Du allein entscheidest, wie du die App nutzt, und du bist
  dafür verantwortlich, diese Regeln einzuhalten.
- **Keine Rechtsberatung.** Der vollständige Text steht in [DISCLAIMER.md](../../DISCLAIMER.md). Die Lizenzen von
  Drittanbietern sind in [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) aufgeführt.

---

## Hörproben

Zero-Shot-Beispiele (ohne Training): eine kurze Aufnahme einer Person, dann Text, den sie nie gesagt hat, in derselben
Sprache. Erzeugt von Mimvox auf einer einzelnen RTX 4070. Deine eigene Stimme wird nach dem Training (RVC) noch
genauer getroffen.

| | Clip | Text |
| --- | --- | --- |
| Englisch: Referenz | [reference.mp3](../../docs/samples/reference.mp3) | Fünf kurze Sätze aus CMU ARCTIC, zu einem Clip zusammengefügt: etwa 13 Sekunden Sprache, der Rest sind Pausen |
| Englisch | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukrainisch: Referenz | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukrainisch | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Deutsch: Referenz | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Deutsch | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

Die englische Referenz stammt aus [CMU ARCTIC](http://festvox.org/cmu_arctic/), die ukrainische und die deutsche aus
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0); bei diesen wurde nur die Lautstärke geändert.
Die CMU-ARCTIC-Aufnahmen sind Copyright (c) 2003 Carnegie Mellon University; ihre Lizenz steht in
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). Der Referenzclip ist verändert (fünf
Aufnahmen, mit kurzen Pausen aneinandergefügt).

## Funktionen

| Funktion | Beschreibung |
| --- | --- |
| **Eine Stimme aus Aufnahmen, die du schon hast** | Zieh Audio oder Video einer einzelnen Person auf **Stimme** > **Aufnahme** (eine Sprachnotiz, einen Podcast, ein Video): kein Vorlesen und keine Vorlage. Die App fragt, wessen Stimme es ist (eine neue Stimme oder weitere Aufnahmen der ausgewählten), bereinigt und verbindet die Dateien, und die Stimme spricht sofort; ab drei Minuten lässt sie sich auch trainieren. |
| **Geführte Aufnahmevorlagen** | Oder lies den Text auf dem Bildschirm vor: **Schnell** (etwa 1 Minute, sofort ohne Training nutzbar), **Standard** (etwa 6-7 Minuten, trainiert ein Klangfarbenmodell, die erprobte Konfiguration) oder **Pro** (etwa 15-20 Minuten, größte Ähnlichkeit), mit Lesetexten, die für jede der 70 Sprachen der Sprachmodelle eigens geschrieben wurden. Ein Abschnitt nach dem anderen, mit großer Schrift, einer Taste zum Starten und Stoppen, automatischem Speichern und automatischem Weiterschalten. |
| **Dein eigener Text** | Du möchtest lieber etwas anderes vorlesen? Füge deinen Text ein, und die App analysiert ihn: Wortanzahl, geschätzte Lesezeit, **Phonemabdeckung** (welche Laute der Sprache dein Text abdeckt und welche fehlen) und eine Bewertung (zu kurz, Zero-Shot, trainierbar, sehr gut). Danach teilt sie den Text in Abschnitte von etwa 60-90 Sekunden. |
| **Prüfung der Aufnahmequalität** | Jede Aufnahme wird sofort geprüft: Dauer, Spitzenpegel, Übersteuerung, Lautheit, Grundrauschen, Signal-Rausch-Abstand und Stille. Du bekommst eine klare Bewertung (ok, Warnung, schlecht) mit Hinweisen wie „Zu leise: Sprich näher am Mikrofon“, sodass du vor dem Training neu aufnimmst und nicht erst danach. |
| **Entfernung von Hintergrundrauschen** | Lüfter, Brummen, Straßenlärm oder Gespräche in der Nähe werden schon während der Aufnahme entfernt (DPDFNet2, auf dem Prozessor, keine Grafikkarte nötig). Jede Aufnahme hat einen Umschalter **Original \| Ohne Rauschen**, so wählst du, welche Fassung die Stimme trainiert und zum Referenzclip wird. Der optionale Teil **Bessere Rauschentfernung** (Inworld Voice Isolator) liefert sauberere Kopien. |
| **Training mit einem Klick** | Drück **Training starten** unter **Stimme** > **Training**. Die App bereitet den Datensatz vor, extrahiert Merkmale, trainiert das Klangfarbenmodell, baut seinen Index, zeigt den Fortschritt und die geschätzte Dauer an und lässt sich abbrechen. Die Anzahl der Epochen richtet sich nach der Länge deiner Aufnahme. |
| **Schnelle Erzeugung per Streaming** | Tippe Text auf Englisch, Ukrainisch oder in einer anderen unterstützten Sprache und drück **Sprechen**. Langer Text wird in Segmente geteilt, und jedes Segment wird abgespielt, sobald es fertig ist, während der Rest noch erzeugt wird. Die Modelle bleiben geladen, während du arbeitest, daher ist der zweite Satz viel schneller als der erste. |
| **Sprechmarken** | `[laugh]`, `[sigh]`, `[oh]`, `[ah]` oder `[hmm]` stehen für einen Laut, `[whisper]`, `[shout]`, `[sad]`, `[happy]` oder `[angry]` für den Stil des restlichen Satzes und `[slow]` oder `[fast]` für sein Tempo. Die Schaltfläche **Marken** in **Sprechen** fügt sie ein, hebt sie hervor und zeigt, welche davon das gewählte Modell nutzt. Dieselben Marken funktionieren in **Buch**, **Bearbeitung**, der API und MCP. |
| **Die App in der eigenen Sprache** | Alle Bildschirme, die Meldungen der Sprach-Engine und die Versionshinweise gibt es auf Englisch, Ukrainisch, Russisch, Deutsch, Französisch, Spanisch, Italienisch, Japanisch, vereinfachtem Chinesisch, brasilianischem Portugiesisch, Koreanisch, Hindi, Türkisch, Polnisch, Indonesisch und Tschechisch. Die Flagge in der oberen Leiste wechselt die Sprache; beim ersten Start wird die des Systems gewählt. |
| **Leicht im Leerlauf, sicher bei vollem Speicher** | Die Modelle werden geladen, wenn sie gebraucht werden, und geben den Speicher nach 10 Minuten Leerlauf wieder frei: Ein untätiges Mimvox belegt etwa 0,3 GB RAM und nichts auf der Grafikkarte. Jeder Modellprozess ist auf den freien Speicher begrenzt, sodass eine Erzeugung, die nicht hineinpasst, mit einer verständlichen Meldung stoppt; dem Computer kann dadurch nicht der Speicher ausgehen. |
| **Hörbücher** | Öffne ein Buch (EPUB, DOCX, ODT, FB2, PDF mit Text, TXT in beliebiger Kodierung, Markdown, HTML, RTF, Untertitel), und der Modus **Buch** liest es mit deiner Stimme vor, eine Datei pro Kapitel (WAV, MP3, ...; wahlweise eine M4B mit Kapitelmarken). Die Kapitel werden anhand der Struktur des Buchs erkannt und lassen sich auswählen, umbenennen, teilen oder zusammenführen. Ganze Sätze, Pausen nach der Zeichensetzung, jedes Kapitel auf dieselbe Lautheit angeglichen. Pausieren und Fortsetzen jederzeit, auch nach dem Schließen der App; der Fortschritt zeigt das Kapitel, die verbleibende Zeit und die Geschwindigkeit. Kurze Textdateien öffnen sich direkt in **Sprechen**. **Eine, zwei oder drei Stimmen:** Ein lokales Sprachmodell (Gemma 4, optional) erkennt, wer welche Zeile spricht, und Erzähler, Männer und Frauen lesen mit eigenen Stimmen, deiner oder eigens für das Buch erzeugten. |
| **Muttersprachlicher englischer Akzent** | Eine auf Ukrainisch (oder in einer anderen Sprache) aufgenommene Stimme würde Englisch mit deinem Akzent sprechen. **Muttersprachlich (amerikanisch)**, die Voreinstellung, wenn der Referenzclip nicht englisch ist, lässt einen US-amerikanischen Muttersprachler aus dem öffentlichen CMU-ARCTIC-Korpus den Text sprechen und gibt ihm dann deine Klangfarbe: ganz ohne Training aus deinem Referenzclip (Zero-Shot-Stimmumwandlung mit Chatterbox, wird von der Einrichtung installiert) oder, sobald die Stimme trainiert ist, mit deinem eigenen Stimmmodell in deiner Tonhöhe, was dir näher kommt. Auch in „Übersetzen & vertonen“ und „Auf Englisch neu sprechen“ der **Bearbeitung**. |
| **Video neu vertonen, Musik bleibt** | Zieh ein Video auf **Bearbeitung**, und sie übersetzt und vertont es mit deiner Stimme (oder spricht es neu oder wandelt die Stimme um) und schreibt dann eine Kopie des Videos mit der neuen Stimme: Die Originalmusik und die Soundeffekte werden von der alten Stimme getrennt und unter deiner beibehalten, im ursprünglichen Mischverhältnis, und das Bild wird ohne Neukodierung kopiert. Oder speichere nur den Ton. |
| **Verlauf und Export** | Jedes Ergebnis wird als eine Datei im gewählten Format gespeichert (standardmäßig WAV, sonst MP3, FLAC, OGG, Opus, M4A, AIFF). Spiel es erneut ab oder exportiere es in ein anderes Format. |
| **Mehrere Stimmen** | Behalte mehr als eine Stimme (zum Beispiel „Studio“ und „Alltag“), benenne sie um oder lösche sie und sieh nach, wie viele Daten jede hat. |
| **RVC-Modell importieren** | Du hast schon ein RVC- oder Applio-Modell (`.pth`, optional `.index`) deiner eigenen Stimme oder einer Person, die zugestimmt hat? **Stimmmodell importieren…** macht daraus zusammen mit einem kurzen, sauberen Clip eine trainierte Stimme, ganz ohne Training. |
| **Zwei Regler** | **Ausdrucksstärke** und **Stimmähnlichkeit**. Die erprobten Standardwerte sind bereits eingestellt; sonst musst du nichts anfassen. |
| **Lokale API und MCP** | Schalte unter **Einstellungen** > **API** die API ein, dann nutzen andere Programme Mimvox über HTTP: OpenAI-kompatible Endpunkte für Sprache und Transkription, jede Engine-Methode, Live-Fortschritt und eine interaktive Referenz unter `/docs`. Mit `mimvox-mcp` sprechen Claude und andere KI-Assistenten mit deiner Stimme und lesen Bücher vor. `mimvox-server` betreibt das alles ohne Fenster. Siehe [Lokale API und MCP](#lokale-api-und-mcp). |
| **Privat von Grund auf** | Kein Konto, keine Cloud, keine Telemetrie. Die Einrichtung lädt die Modelle einmal herunter; danach funktioniert die App offline. Die einzige Anfrage, die sie von sich aus stellt, ist beim Start die Suche nach einer neuen Version (lässt sich abschalten). Eine Ausnahme: Mit einer kommerziellen Lizenz fragt die App den Lizenzserver, wenn der kommerzielle Modus eingeschaltet wird, wenn eine Lizenz geladen oder umgezogen wird und wenn sie in diesem Modus startet. Sie sendet die Lizenzdatei (mit deinem Namen und deiner Lizenznummer), eine zufällige Computer-ID, die Version der App und ob du die Lizenz umziehen willst. |
| **Als KI-erzeugt gekennzeichnet** | Alle Sprache, die Mimvox erzeugt, trägt eine Markierung im Ton, und ihre Dateien tragen den Tag „AI-generated with Mimvox“, sodass sich damit erzeugte Sprache von einer echten Aufnahme unterscheiden lässt. **Einstellungen** > **Datei prüfen** sucht in einer Audio- oder Videodatei danach. |
| **Exakte ukrainische Betonung** | Ein optionaler Teil (1,9 GB) liest Ukrainisch aus Phonemen mit eingetragener Betonung: Ein Wörterbuch und die Grammatik des Satzes bestimmen jedes Wort, und genau so wird es gesprochen (HolosTTS). Ohne ihn spricht OmniVoice Ukrainisch wie bisher. |
| **Weitere Modelle zum Stimmklonen** | Fünf optionale Teile fügen weitere Modelle hinzu, zwischen denen du in **Sprechen** und **Buch** wählen kannst: VoxCPM2 (6,6 GB, 30 Sprachen, bleibt in einer anderen Sprache am nächsten an deiner Stimme), Chatterbox (4 GB, 23 Sprachen, auf Englisch sehr nah an deiner Stimme), ZONOS3-Mini (2,7 GB, 43 Sprachen, kann flüstern, rufen und traurig, fröhlich oder wütend klingen), dots.tts (5,9 GB, 53 Sprachen) und Qwen3-TTS (8,9 GB, 10 Sprachen, erzeugt auch neue Stimmen nach einer Beschreibung). VoxCPM2 ist etwa 7-mal langsamer als OmniVoice, Chatterbox und Qwen3-TTS etwa 3-mal und dots.tts etwa 2-mal; ZONOS3-Mini ist schneller als OmniVoice. |
| **Updates direkt in der App** | Eine neue Version zeigt ein Banner: **Aktualisieren** lädt sie herunter, prüft ihre Signatur und installiert sie, wenn du die App schließt oder **Jetzt neu starten** drückst (Windows, macOS, AppImage; bei einem `.deb` gibt es einen Link zur Downloadseite). Die Versionsnummer in der Kopfzeile öffnet das Fenster **Updates**: jede Version mit ihren Versionshinweisen, **Nach Updates suchen** und jede beliebige Version zum Installieren, auch ältere. |

---

## So funktioniert es

```
 deine Aufnahme ──► Referenzclip (15-30 s) ────┐
                                               ▼
 getippter Text ──► OmniVoice (Zero-Shot-TTS, 70 Sprachen, spricht wie du anhand des Referenzclips)
                                               │  Sprache mit 24 kHz
                                               ▼
                 RVC-Klangfarbenmodell, trainiert auf deiner Aufnahme (Applio)
                                               │  40 kHz, umgerechnet auf 44,1 kHz
                                               ▼
                                   Sprache mit deiner Stimme
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) ist ein Zero-Shot-Text-to-Speech-Modell. Aus einem
   kurzen Referenzclip von dir spricht es jeden Text in 70 Sprachen mit einer ähnlichen Stimme. Das allein ist die
   Vorlage *Schnell*: ganz ohne Training. Es hat IndexTTS-2.5 ersetzt (nur Englisch und vier weitere Sprachen): Bei
   gleichem englischem Text und gleicher Stimme war es genauso verständlich, näher am Sprecher und etwa viermal
   schneller bei weniger als der Hälfte des Speichers.
2. **RVC** (Retrieval-based Voice Conversion, trainiert mit [Applio](https://github.com/IAHispano/Applio)) wird
   anschließend auf deiner längeren Aufnahme trainiert. Es wandelt die Zero-Shot-Sprache so um, dass ihre Klangfarbe
   deiner näher kommt. Gemessen mit einem Wert für Sprecherähnlichkeit (ECAPA) hebt RVC einen englischen Absatz von
   etwa 0,81 auf etwa 0,94, wobei 0,93 der Wert ist, den deine eigenen echten Aufnahmen untereinander erreichen. Für
   andere Sprachen als die, in der du aufgenommen hast, wird der RVC-Index schwächer gewichtet, damit die Wörter
   verständlich bleiben. Details: [docs/performance.md](../../docs/performance.md).
3. **Eine dauerhaft laufende Engine.** Die App startet einmalig eine Python-Engine (als Kindprozess). Die Engine lädt
   OmniVoice und, für eine trainierte Stimme, den RVC-Worker, wenn sie zum ersten Mal gebraucht werden, und hält sie
   im GPU-Speicher, während du arbeitest, sodass der erste Ton eines Satzes nach etwa 1-3 s kommt; nach 10 Minuten
   Leerlauf geben sie den Speicher frei, und der nächste Satz lädt sie erneut (etwa 10 s). App und Engine tauschen
   JSON-Zeilen über stdin/stdout aus: [docs/protocol](../../docs/protocol/README.md).
4. **Die App** ist in Rust auf [Rune](https://github.com/anomalyco/rune) geschrieben; Mikrofonaufnahme und Wiedergabe
   laufen über `cpal` und `hound`. Die Oberfläche blockiert nie und fragt nie ab: Engine-Nachrichten und Audio kommen
   als Ereignisse an.

Mehr: [docs/architecture.md](../../docs/architecture.md).

---

## Systemvoraussetzungen

| | |
| --- | --- |
| **GPU** | **Empfohlen: NVIDIA-GPU mit 8 GB VRAM oder mehr** (Windows und Linux). Entwickelt und gemessen wurde auf einer RTX 4070 mit 12 GB. Was jedes Modell braucht, steht unter [Plattformen und Hardware](#plattformen-und-hardware). |
| **AMD-GPU** | **Weniger getestet als NVIDIA; neu unter Windows.** Eine Radeon-Karte, die von den ROCm-Builds von PyTorch unterstützt wird (RX 6000 oder neuer), mit 8 GB VRAM oder mehr. Die Einrichtung erkennt sie und installiert die ROCm-Builds von PyTorch; eine separate ROCm-Installation ist nicht nötig. Unter Linux braucht dein Benutzer Zugriff auf `/dev/kfd` (die Gruppen `render` und `video`); getestet mit einer RX 9070 XT. Unter Windows halte den AMD-Treiber aktuell. |
| **Intel-GPU** | **Unter Windows getestet, unter Linux noch nicht.** Eine Intel-Arc-Karte (A- oder B-Serie) oder ein Core-Ultra-Prozessor mit Arc-Grafik, unter Windows oder Linux. Die Einrichtung erkennt sie und installiert die XPU-Builds von PyTorch. Halte den Intel-Grafiktreiber aktuell; unter Linux nennt die Einrichtung das Level-Zero-Paket, das installiert werden muss, wenn es fehlt. RVC (Stimmtraining und trainierte Stimmen) läuft ebenfalls auf der GPU; jeder Teil, der die Intel-Karte nicht nutzen kann, wechselt auf den Prozessor, und die App sagt es. |
| **macOS** | Apple Silicon über MPS, geprüft auf einem MacBook Pro mit M5 Pro. Intel-Macs werden nicht unterstützt. |
| **Nur Prozessor** | Funktioniert, aber langsam: Ein kurzer Satz dauert etwa 1-4 Minuten. Etwa 12 GB RAM für OmniVoice und 16 GB für VoxCPM2 (als Orientierung, siehe Tabelle); mit 8 GB spricht Chatterbox; am schnellsten ist hier ZONOS3-Mini mit etwa 0,6 s Rechenzeit pro Sekunde Sprache auf einem Desktop-Prozessor (siehe [Plattformen und Hardware](#plattformen-und-hardware)). |
| **Speicherplatz** | **13 bis 70 GB** (mit einer AMD-Karte unter Linux 22 bis 88 GB), je nachdem, was du installierst: etwa 13 GB für die Sprach-Engine und ein Stimmmodell, 70 GB mit allem, dazu ~0,1 GB pro Stimme. Der Einrichtungsbildschirm zeigt jeden Teil mit seiner Größe. Das Setup fragt nach dem Installationsort (Standard: der lokale App-Datenordner) und braucht so viel plus 4 GB frei (`--force` überspringt die Prüfung); `setup --move-to <dir>` verschiebt eine bestehende Installation. Das `runtime/index-tts` einer älteren Installation (IndexTTS, ~19 GB) wird nicht mehr verwendet: Das Setup bietet an, es zu löschen (`--remove-indextts`). |
| **Mikrofon** | Jedes ordentliche Mikrofon; ein Headset oder ein Tischmikrofon in 15-20 cm Abstand vom Mund reicht aus. Siehe den [Aufnahmeleitfaden](../../docs/recording-guide.md). |
| **Netzwerk** | Einmalig während der Einrichtung nötig, um die Toolchains, die Laufzeitumgebung und die Modelle herunterzuladen (mehrere GB von Hugging Face). |
| **Sprache** | Sprachausgabe in 70 Sprachen (die Sprache des Textes ist eine Einstellung). Du kannst auf Englisch aufnehmen; für den natürlichsten Akzent in einer anderen Sprache hilft ein kurzer Referenzclip in dieser Sprache. |

---

## Schnellstart

1. Lade das Installationsprogramm für dein System aus dem
   [neuesten Release](https://github.com/tarpetos/mimvox/releases/latest) herunter: Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage` oder `.deb` für Debian und Ubuntu); Windows und Linux auf x64.
2. Starte Mimvox, wähle aus, was installiert werden soll, und drück **Einrichtung starten**. Die App installiert die
   Sprach-Engine und die Modelle selbst, mit einer Fortschrittsliste in ihrem Fenster: etwa 13 GB für die
   Sprachausgabe mit einem Modell zum Stimmklonen, etwa 33 GB, wenn auch Stimmtraining, Übersetzung,
   muttersprachlicher Akzent und Musikentfernung dabei sind. Ein ausgelassener Teil lässt sich später mit einem Klick
   nachinstallieren, auf dem Bildschirm, der ihn braucht.
3. Zieh vorhandene Aufnahmen auf **Stimme** > **Aufnahme**, oder wähle eine Vorlage (oder füge deinen eigenen Text
   ein) und lies sie vor. Fang an zu tippen; **Stimme** > **Training** macht die Kopie der Stimme genauer.

Der [Benutzerleitfaden](../../docs/usage.md#1-install-and-first-start) erklärt die Details (die Warnungen beim ersten
Start unsignierter Installationsprogramme, den Installationsort, Updates).

### Aus dem Quellcode

Für die Arbeit an Mimvox selbst:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Das Setup-Skript installiert außerdem die Toolchains, mit denen die App gebaut wird (Rust, ein C/C++-Compiler),
richtet die beiden Python-Umgebungen ein (die Sprach-Engine und Applio), lädt die Modelle herunter und schreibt
`runtime.toml`. Es lässt sich jederzeit erneut ausführen; was bereits erledigt ist, überspringt es.

## Bedienung

Der [Benutzerleitfaden](../../docs/usage.md) führt Schritt für Schritt durch die ganze App: Einrichtung und
Datenordner, Aufnahme (Vorlagen, eigener Text, Mikrofon, Import von Dateien), Stimmen und Referenzclips, Training mit
Pausieren und Fortsetzen, Sprechen in anderen Sprachen, Bearbeitung (ein Video übersetzen und vertonen, umwandeln,
neu sprechen), Tipps zur Qualität und Fehlerbehebung.

## Lokale API und MCP

Auch andere Programme und KI-Assistenten können Mimvox nutzen, auf diesem Computer oder in deinem lokalen Netzwerk.
Beides ist ausgeschaltet, bis du es einschaltest, und alles läuft weiterhin auf deinem Computer.

- **Lokale HTTP-API:** OpenAI-kompatible Endpunkte für Sprache und Transkription (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), jede Engine-Methode über `POST /rpc` (Stimmen, Sprachausgabe, Hörbücher,
  Bearbeitung, Training), Live-Fortschritt über `GET /events` (Server-Sent Events) sowie Hoch- und Herunterladen von
  Dateien über `/files`.
- **MCP-Server:** Mit `mimvox-mcp` können Claude Desktop, Claude Code und andere Clients des Model Context Protocol
  deine Stimmen auflisten, Text sprechen und das Audio zurückbekommen, ein Dokument als Hörbuch vorlesen, es pausieren
  und fortsetzen, lange Aufträge verfolgen, Dateien zur API und von ihr übertragen und jede Engine-Methode aufrufen.

**Einschalten.** Drück die Statusschaltfläche oben rechts (*Bereit*), um die **Einstellungen** zu öffnen, klapp
**API** auf und drück **API einschalten**: Die App stellt sie unter `http://127.0.0.1:8765` bereit, solange sie
geöffnet ist. Ohne Fenster startest du stattdessen `mimvox-server` (neben der App installiert: `mimvox-server.exe` im
Installationsordner unter Windows, `/usr/bin/mimvox-server` aus dem `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server`
unter macOS oder `./Mimvox.AppImage serve`). Pro Datenordner läuft nur eine Engine, also schließe zuerst die App.

**Docker.** `ghcr.io/tarpetos/mimvox` führt die API und den MCP-Server ohne Fenster aus; siehe die
[Anleitung](../../docs/usage.md#in-docker).

**Token und Netzwerk.** Programme auf diesem Computer brauchen kein Token, außer wenn **Token verlangen** eingeschaltet
ist; Webseiten im Browser kommen ohne Token nie hinein. **Lokales Netzwerk** macht die API von anderen Computern aus
erreichbar und verlangt immer das Token, gesendet als `Authorization: Bearer <token>`. Die Einstellungen zeigen es an
und kopieren es; `mimvox-server token show` gibt es aus.

**Dokumentation.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) ist eine interaktive Referenz aller
Endpunkte und Engine-Methoden, in der du sie ausprobieren kannst; `/openapi.json` enthält dasselbe als Datei im Format
OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Hallo! Das ist meine eigene Stimme."}' \
  -o hello.mp3
```

Die Client-Bibliotheken von OpenAI funktionieren mit der Basis-URL `http://127.0.0.1:8765/v1` und dem Token als
API-Schlüssel (ein beliebiger Schlüssel, solange kein Token verlangt wird). `voice` ist der Name oder die ID einer
Stimme; `response_format` kann `mp3`, `wav`, `flac`, `opus`, `aac` oder `pcm` sein.

**MCP.** Schalte die API ein und füge `mimvox-mcp` zu deinem Assistenten hinzu. Claude Desktop (Settings, Developer,
**Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

Unter macOS lautet der Befehl `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, aus dem `.deb`
`/usr/bin/mimvox-mcp` und beim AppImage dessen eigener Pfad mit `"args": ["mcp"]`. Claude Code:
`claude mcp add mimvox -- <that path>`. Auf diesem Computer findet `mimvox-mcp` das Token von selbst; für einen anderen
Computer übergibst du `--url http://<address>:8765` und das Token in `MIMVOX_API_TOKEN`. Bitte dann zum Beispiel:
„Lies diesen Absatz mit meiner Stimme vor und speichere ihn als MP3“.

Der [Benutzerleitfaden](../../docs/usage.md#settings-the-local-api) enthält die Details: jede Einstellung,
Konfigurationen für jedes System, den Server ohne Oberfläche und die MCP-Werkzeuge. Für alles, was darüber erzeugt wird,
gelten dieselben Regeln zu Einwilligung und Lizenz.

## Selbst bauen

Die Installationsprogramme für die Desktop-App werden von den Skripten in `scripts/build/` erstellt, eines pro
Betriebssystem (die Dateien heißen `build-*.sh` und `build-*.ps1`); die Ausgabe landet in `dist/`. Die Optionen jedes
Skripts stehen in seinem Kopfteil. Die Paketierungskonfiguration ist `crates/desktop/Packager.toml`, die Icons liegen
in `tools/release/icons/`.

Die Modelle sind groß und haben eigene Lizenzen, deshalb lädt die Einrichtung sie auf dem Computer jedes Benutzers
herunter, statt sie mitzuliefern; siehe [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Projektstruktur

```
crates/desktop/        Rust-Desktop-App, die Binärdatei mimvox (Rune-Oberfläche, Mikrofon und Wiedergabe)
  src/audio/           Aufnahme und Wiedergabe (cpal, hound)
  src/ui/              Bildschirme: Onboarding, Aufnehmen, Trainieren, Stimmen, Sprechen (mit dem Modus Buch, book.rs), Neuvertonung
crates/engine-client/  Client für den Engine-Prozess und Protokolltypen (gemeinsam für App und Server)
crates/api/            lokale HTTP-API über dem Engine-Protokoll (die App stellt sie aus den Einstellungen bereit, oder mimvox-server)
crates/server/         mimvox-server: die HTTP-API ohne Fenster
crates/mcp/            mimvox-mcp: ein MCP-Server für KI-Assistenten, ein Client der HTTP-API
engine/                Python-Engine (mimvox_engine), läuft im virtualenv der Engine
  src/mimvox_engine/
    server.py          JSON-Lines-Server
    tts.py, rvc.py     Erzeugungspipeline und RVC-Client (rvc_worker.py läuft im Applio-venv)
    textimport.py      Dokumente zu bereinigtem Text und Kapiteln (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  Hörbücher: der fortsetzbare Buchauftrag; Segmentierung, Pausen und Pegel fürs Vorlesen
    backends/          Sprachmodell: OmniVoice-Worker, Textnormalisierung (Zahlen, Abkürzungen)
    dataset/           Aufnahmeprüfungen, Textanalyse, Datensatzverwaltung
    training/          Steuerung des RVC-Trainings
presets/<lang>/        die geführten Lesetexte (Schnell, Standard, Pro) pro Sprache: en uk de fr es pl ro
tools/setup/           setup.py (von der App beim ersten Start ausgeführt, und von setup.sh / setup.cmd für Entwickler)
tools/release/         Icons und Release-Hilfsmittel
scripts/build/         Builds der Installationsprogramme pro Betriebssystem
docs/                  Architektur, Aufnahmeleitfaden, Leistung, Screenshots
```

Wo deine Daten liegen (Stimmen, Datensätze, trainierte Modelle, erzeugtes Audio), ist in
[docs/architecture.md](../../docs/architecture.md#data-layout) beschrieben.

---

## Screenshots

<!-- Die Screenshots werden beim UI-Build aus der echten App erzeugt; siehe docs/screenshots/. -->

| Stimme > Aufnahme | Stimme > Training |
| --- | --- |
| ![Aufnahme eines Abschnitts der Vorlage Standard](../../docs/screenshots/record.png) | ![Trainingsfortschritt](../../docs/screenshots/train.png) |

| Sprechen | Stimmen |
| --- | --- |
| ![Text eintippen und mit deiner Stimme abspielen](../../docs/screenshots/speak.png) | ![Deine Stimmen](../../docs/screenshots/voices.png) |

| Buch | Buch mit drei Stimmen |
| --- | --- |
| ![Ein Buch Kapitel für Kapitel als Hörbuch vorlesen](../../docs/screenshots/book.png) | ![Eine Stimme für Erzähler, Männer und Frauen; die Sprecher erkennt ein lokales Modell](../../docs/screenshots/book-voices.png) |

| Bearbeitung | Untertitelvideo |
| --- | --- |
| ![Ein mit deiner Stimme ins Englische vertontes Video](../../docs/screenshots/redub.png) | ![Untertitel über deinen Fotos, jeder beginnt zu seiner eigenen Zeit](../../docs/screenshots/redub-subtitles.png) |

| Entwerfen | Entwurfsvarianten |
| --- | --- |
| ![Eine neue Stimme aus Geschlecht, Alter, Tonhöhe und Akzent erstellen](../../docs/screenshots/design.png) | ![Varianten neuer Stimmen, eine davon wird als Stimme behalten](../../docs/screenshots/design-takes.png) |

| Als Video exportieren | Einstellungen |
| --- | --- |
| ![Exportieren als: ein Video mit Untertiteln über Fotos](../../docs/screenshots/usage-export-video.png) | ![Einstellungen: die optionalen Teile der Sprach-Engine](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Einstellungen: die lokale API für Skripte und KI-Assistenten](../../docs/screenshots/usage-settings-api.png) | |

---

## Fehlerbehebung

| Problem | Was tun |
| --- | --- |
| **Ein Modell-Download bricht mit einer Zeitüberschreitung oder einem Verbindungsfehler zu Hugging Face ab.** Die Modelldateien sind groß (mehrere GB). | Führe die Einrichtung erneut aus: Downloads werden fortgesetzt und fertige Dateien übersprungen. Wenn deine Verbindung zu huggingface.co langsam ist oder gefiltert wird, setze `HF_ENDPOINT` auf einen Mirror oder `HF_HUB_DOWNLOAD_TIMEOUT=120` für ein längeres Timeout und versuche es erneut. |
| **„Nicht genug freier GPU-Speicher“ oder „Nicht genug freier Speicher (RAM)“.** Mimvox gibt jedem Modell nur den Speicher, der frei ist, und stoppt einen Auftrag, der nicht hineinpasst, statt dem Computer den Speicher ausgehen zu lassen. | Schließe andere Programme, die die Grafikkarte oder viel Speicher nutzen (Spiele, Videos, Browser mit Hardwarebeschleunigung, andere Modelle), und versuche es erneut. 8 GB Grafikspeicher sind das praktische Minimum; mit 12 GB ist es komfortabel. Trainiere nicht, während du Sprache erzeugst. |
| **„... kann gerade nicht laufen: Es ist nicht genug RAM frei / die Grafikkarte hat nicht genug freien Speicher“.** Ein Modell passte nicht in den Speicher, der in diesem Moment frei war (wegen anderer Programme oder weil das Modell für diesen Computer zu groß ist); es wurde entladen, und sonst wurde nichts gestoppt. Die Meldung nennt das Modell und wie viel frei war. | Schließe Programme, die die Grafikkarte oder viel Speicher nutzen, und versuche es erneut, oder wähle im Menü Modell ein anderes Modell (Chatterbox läuft auf einer 4-GB-Karte oder mit 8 GB RAM). |
| **Der erste Satz dauert lange.** | Der erste Satz lädt die Modelle (RVC allein braucht kalt etwa 16 s, warm 1,7 s). Spätere Sätze sind viel schneller. Nach 10 Minuten ohne Nutzung geben die Modelle den Speicher frei, daher lädt der erste Satz nach einer Pause sie erneut (etwa 10 s). |
| **Meine Aufnahme ist „zu leise“.** | Stell das Mikrofon in 15-20 cm Abstand vom Mund auf, erhöhe den Eingangspegel in den Soundeinstellungen deines Systems und nimm erneut auf. Vermeide Laptop-Mikrofone, die weit von dir entfernt sind. |
| **Meine Aufnahme „übersteuert“ oder ist „zu laut“.** | Stell das Mikrofon weiter weg, senke den Eingangspegel und sprich nicht direkt hinein (halte es leicht seitlich, um Plosivlaute zu vermeiden). Nimm diesen Abschnitt neu auf. |
| **Die Stimme hat in einer anderen Sprache einen fremden Akzent.** | OmniVoice überträgt den Akzent des Referenzclips in die Zielsprache: Eine englische Referenz ergibt Ukrainisch mit leicht englischer Färbung. Leg einen 7-12 s langen Clip, in dem du diese Sprache sprichst, als `reference_<lang>.wav` (zum Beispiel `reference_uk.wav`) in den Ordner der Stimme; er wird für diese Sprache verwendet. Für Englisch gibt es außerdem **Akzent: Muttersprachlich (amerikanisch)** (ohne Training; siehe Benutzerleitfaden). |
| **„Muttersprachlich (amerikanisch)“ ist bei einer untrainierten Stimme ausgegraut.** | Der Zero-Shot-Stimmwandler (Chatterbox) ist nicht installiert. Schließe die App und führe die Einrichtung erneut aus (das braucht etwa 1,1 GB mehr), oder trainiere die Stimme. |
| **Die Stimme klingt wie Kauderwelsch oder nach der falschen Sprache.** | Prüfe, ob die Spracheinstellung zum Text passt. In einer Sprache, in der du nicht aufgenommen hast, halte *Stimmähnlichkeit* moderat: Ein hoher RVC-Index zieht die Laute in Richtung deiner Aufnahmesprache (die Engine begrenzt ihn dort bereits auf 0.3). |
| **Einige sehr kurze Abschnitte warnen, dass der Tonhöhen-Extraktor (rmvpe) beim Training auf die CPU ausgewichen ist.** | Harmlos. Ein paar sehr kurze Abschnitte können nicht auf der GPU laufen und werden stattdessen auf der CPU verarbeitet. |
| **Der MP3-Export klingt falsch oder schlägt fehl.** | RVC erzeugt Audio mit 40 kHz, was MP3 nicht speichern kann. Die App rechnet zuerst auf 44,1 kHz um; wenn du selbst exportierst, mach es genauso. |
| **Das Ergebnis klingt mir nicht ähnlich genug.** | Verwende die Vorlage **Standard** oder **Pro** (die Vorlage Schnell ist nur Zero-Shot), halte Raum und Mikrofon für alle Abschnitte gleich und erhöhe *Stimmähnlichkeit*. Siehe den [Aufnahmeleitfaden](../../docs/recording-guide.md). |

Etwas anderes? Frag in den [Discussions](https://github.com/tarpetos/mimvox/discussions) oder auf [Discord](https://discord.gg/Vkcd8dRpQe), oder [öffne ein Issue](https://github.com/tarpetos/mimvox/issues/new/choose) für einen Fehler.

---

## Dokumentation

| Seite | Inhalt |
| --- | --- |
| [Benutzerleitfaden](../../docs/usage.md) | Jeder Bildschirm Schritt für Schritt, Einstellungen, die lokale API und MCP, Fehlerbehebung |
| [Architektur](../../docs/architecture.md) | App, Engine und RVC-Worker, Datenablage, Protokollübersicht |
| [Aufnahmeleitfaden](../../docs/recording-guide.md) | Mikrofon, Raum, Abstand, Pegel, Vorlagen, wie viele Daten du brauchst |
| [Leistung](../../docs/performance.md) | Gemessene Geschwindigkeit, Trainingsdauer und Ähnlichkeitswerte |
| [Engine-Protokoll](../../docs/protocol/README.md) | Das Protokoll App <-> Engine |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Einwilligung und Verantwortung |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | Die Lizenz für bezahlte Arbeit |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Lizenzen der verwendeten Software und Modelle |
| [CHANGELOG.md](../../CHANGELOG.md) | Was sich geändert hat |

## Lizenz

Copyright 2026 [tarpetos](https://github.com/tarpetos). Alle Rechte vorbehalten, soweit sie nicht durch die Lizenz
eingeräumt werden.

Der Quellcode ist unter der [PolyForm Noncommercial License 1.0.0](../../LICENSE.md) verfügbar: Du darfst ihn für jeden
**nichtkommerziellen** Zweck nutzen, ändern und weitergeben (private Nutzung, Studium, Forschung, Hobbyprojekte sowie
Nutzung durch gemeinnützige Organisationen, Schulen und öffentliche Einrichtungen). **Bezahlte Arbeit mit der App
erfordert die [kommerzielle Lizenz](../../COMMERCIAL-LICENSE.md)**: einmalig 29 $ zzgl. MwSt., ohne Ablaufdatum, [hier
erhältlich](https://hevlich.com/mimvox/commercial). Sie gilt nicht für die kommerzielle Nutzung des Quellcodes; frag
dafür den Autor. Beiträge werden zu den Bedingungen in [CONTRIBUTING.md](../../CONTRIBUTING.md) angenommen.

Komponenten von Drittanbietern und die Modelle, die die Einrichtung herunterlädt, behalten ihre eigenen Lizenzen:
siehe [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Verantwortungsvolle Nutzung:
[DISCLAIMER.md](../../DISCLAIMER.md). Fragen und Fehlerberichte: Eröffne ein Issue auf der GitHub-Seite des Projekts.
