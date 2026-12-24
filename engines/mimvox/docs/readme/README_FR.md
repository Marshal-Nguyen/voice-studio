<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <strong>🇫🇷 Français</strong> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-fr.svg?label=version" alt="Dernière version"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI de la dernière pull request fusionnée"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-fr.svg?label=t%C3%A9l%C3%A9chargements" alt="Téléchargements"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-fr.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-fr.svg" alt="site web: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Discuter sur Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-fr-fr.svg" alt="Télécharger pour Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-fr-fr.svg" alt="Télécharger pour macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-fr-fr.svg" alt="Télécharger pour Linux" height="48"></a>
  </p>
  <p><strong>Clonez votre propre voix sur votre propre ordinateur, puis tapez du texte dans l'une des 70 langues et entendez-le avec votre voix.</strong></p>
</div>

Mimvox est une application de bureau. Vous déposez des enregistrements que vous avez déjà, ou vous lisez un court texte
guidé au micro ; l'application peut en tirer un modèle de voix entraîné, et dès lors vous tapez n'importe quel texte
dans l'une des 70 langues et l'entendez prononcé avec votre propre voix. Tout tourne sur votre ordinateur : vos
enregistrements, vos modèles de voix et la parole générée ne sont jamais envoyés nulle part.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox : installation, une voix tirée de vos enregistrements ou d'une lecture, entraînement, parole, un livre audio et un doublage avec votre propre voix" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Tutoriel Mimvox sur YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Vidéo sur la licence commerciale de Mimvox sur YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">Dans cette vidéo, nous allons parcourir toute l'appli : l'installation, l'enregistrement d'une voix, l'entraînement, la parole, les livres audio, le doublage et la création de nouvelles voix.</td>
    <td valign="top">Cette vidéo explique comment gagner de l'argent avec Mimvox : quelques idées, et ce que la licence commerciale vous apporte.</td>
  </tr>
</table>

## Soutenir Mimvox

Mimvox est gratuit pour un usage personnel : sans publicité, sans compte, sans télémétrie. Je le développe seul, à plein
temps, et je cherche un emploi depuis six mois. Si Mimvox vous est utile, un don m'aide à continuer à y travailler.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Je suis aussi ouvert à un emploi : Rust, Python et ML de la parole. Si votre équipe recrute, écrivez-moi sur
[X](https://x.com/hevlichtaras).

## Plateformes et matériel

Où Mimvox fonctionne, et sur quoi il calcule. La parole, l'entraînement et le Montage tournent tous sur le GPU quand il
y en a un pris en charge ; sans lui, ils tournent sur le processeur, ce qui fonctionne mais est plusieurs fois plus lent
(entraîner une voix prend de nombreuses heures).

| Système | GPU NVIDIA | GPU AMD (RX 6000 et ultérieurs) | GPU Intel (Arc, Core Ultra ; non testé sous Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Oui** (CUDA) | **Oui** (ROCm) | **Oui** (XPU) | Oui, lent |
| **Linux** x64 | **Oui** (CUDA) | **Oui** (ROCm) | **Oui** (XPU) | Oui, lent |

| Système | Apple Silicon (M1 et ultérieurs) | Intel |
| --- | --- | --- |
| **macOS** | **Oui** (MPS) | Non |

Les cartes AMD sous Windows et les GPU Intel sont nouveaux dans la 0.11.0. Les graphiques Intel ont été testés sous Windows sur une Arc 140V (parole et entraînement), mais pas encore sous Linux : si vous en avez un sous Linux, dites-nous comment cela s'est passé dans [#233](https://github.com/tarpetos/mimvox/issues/233). Les anciens graphiques Intel (Iris Xe, UHD) utilisent le processeur.

Les Mac Intel ne sont pas pris en charge : les builds officiels de PyTorch pour ces machines se sont arrêtés à la 2.2, et
le moteur de parole exige la 2.11 ou plus récente. Windows et Linux ARM64 (portables Snapdragon, cartes ARM) ne sont pas
compilés : leurs GPU ne sont pas pris en charge par PyTorch, tout tournerait donc sur le processeur, et personne ne les a
essayés.

- **Installateurs :** Windows `setup.exe`, Linux `.AppImage` et `.deb` (tous en x64), et un `.dmg` macOS pour Apple
  Silicon ; chaque [version](https://github.com/tarpetos/mimvox/releases/latest) les contient tous.
- **Mémoire vidéo :** 8 Go ou plus recommandés ; 12 Go font tourner tous les modèles.
- **Ce que prend chaque modèle :** le pic d'un modèle en plein travail, mesuré sur une RTX 4070 (Linux) avec un texte de
  145 mots ou un enregistrement de 60 s ; des entrées plus longues prennent un peu plus, et Windows réserve une partie de
  la carte au bureau. Ces chiffres sont seulement indicatifs : Mimvox ne vérifie rien par rapport à eux. Chaque modèle
  essaie la carte graphique, puis le processeur ; un modèle qui ne tient pas dans ce qui est libre à ce moment-là est
  déchargé, et l'application indique quel modèle n'a pas pu tourner et ce qui manquait. C'est le système d'exploitation
  qui décide quand la RAM vient à manquer (Linux : sa pression mémoire ; Windows : l'éviction de mémoire en cours
  d'utilisation, et sa limite de mémoire validée), donc il en va de même sur n'importe quel matériel.

  | Modèle | Mémoire graphique | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 Go (5,7 Go avec l'accent natif) | 3,1 Go ; 6,4-7,5 Go sur le processeur |
  | VoxCPM2 | 6,1 Go | 10,9 Go pendant le chargement, même avec une carte |
  | Chatterbox | 3,2 Go | 5,1 Go |
  | ZONOS3-Mini | 3,0 Go | 3,1 Go |
  | dots.tts | 7,2 Go | 6,4 Go |
  | Qwen3-TTS | 6,4 Go | 6,0 Go |
  | HolosTTS (ukrainien) | 1,2 Go (1,9 Go sur une GTX 1650) | 2,1 Go |
  | Whisper (Montage, vérifications de voix) | 2,4 Go | 2,2 Go ; 5,1 Go sur le processeur |
  | Traduction (Montage) | 5,6 Go ; 1,8 Go avec le plus petit modèle | 5,2 Go ; 2,0 Go sur le processeur |
  | Suppression de la musique | 2,0 Go | 1,6 Go ; 2,5 Go sur le processeur |
  | Entraînement de voix | 5,8 Go (lots plus petits quand la carte en a moins) | 2,6 Go |
  | Correspondance de voix (RVC) | 1,9 Go | 2,1 Go |
  | Voix des personnages (Gemma 4 12B) | 7,3 Go | 6,9 Go |

  Ainsi, un portable avec une carte de 4 Go et 8 Go de RAM parle avec Chatterbox (et HolosTTS pour l'ukrainien) ;
  OmniVoice n'y tient pas (Windows accorde à un programme environ 3,1 Go d'une telle carte).
- **Ce qui a été essayé :** Windows 11 avec une NVIDIA RTX 4070 (au quotidien), Windows 11 et Arch Linux avec une AMD RX
  9070 XT, macOS sur un MacBook Pro avec M5 Pro. Tout le reste est compilé, mais moins testé : les retours sont les
  bienvenus.

## Consentement et cadre légal : à lire en premier

> **Ne clonez que votre propre voix, ou une voix dont le propriétaire vous a donné une autorisation explicite.** Le
> clonage vocal peut servir à tromper les gens. Ce projet existe pour que vous puissiez avoir une copie synthétique de
> *votre propre* voix. Il ne doit jamais servir à imiter quelqu'un d'autre sans son autorisation.

- **Votre propre voix, ou une autorisation explicite.** N'enregistrez que vous-même, ou une personne qui a clairement
  accepté (idéalement par écrit) d'être clonée, ainsi que l'usage que vous ferez du résultat. N'utilisez jamais un
  enregistrement tiré d'un appel, d'une vidéo, d'un podcast ou de toute autre source de la voix de quelqu'un d'autre.
- **Pas d'usurpation d'identité, de fraude ni de tromperie.** N'utilisez pas la parole générée pour vous faire passer
  pour quelqu'un d'autre, pour piéger des gens (arnaques téléphoniques, faux messages vocaux, fausses recommandations), pour
  harceler, diffamer ou induire en erreur qui que ce soit, pour contourner une identification vocale, ou pour produire un
  contenu illégal là où vous ou l'auditeur vivez. Si vous publiez de la parole générée, indiquez qu'elle est synthétique
  là où la loi ou la simple décence l'exige.
- **Usage non commercial, sauf avec une licence.** Mimvox est gratuit pour un usage personnel et non commercial. Pour un
  travail rémunéré, il existe une [licence commerciale](https://hevlich.com/mimvox/commercial). Elle couvre ce que vous
  créez en mode commercial, qui exclut le modèle vocal OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), en raison de ses données
  d'entraînement), les voix inventées avec lui dans « Créer » et l'accent tonique ukrainien exact. Il vous y faut donc
  un autre modèle vocal, par exemple ZONOS3-Mini (2,7 Go).
- **Respectez la loi de votre pays.** Les règles sur les données biométriques, les droits sur la voix, les deepfakes et
  les médias synthétiques varient selon les pays et les États. Vous seul décidez de l'usage que vous faites de
  l'application, et c'est à vous de les respecter.
- **Ceci n'est pas un conseil juridique.** Le texte complet se trouve dans [DISCLAIMER.md](../../DISCLAIMER.md). Les
  licences tierces sont listées dans [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Écouter

Exemples sans entraînement : un court enregistrement d'une personne, puis un texte qu'elle n'a jamais prononcé, dans
la même langue. Générés par Mimvox sur une seule RTX 4070. Votre propre voix s'en rapproche encore davantage après
entraînement (RVC).

| | Extrait | Texte |
| --- | --- | --- |
| Anglais: Référence | [reference.mp3](../../docs/samples/reference.mp3) | Cinq courtes phrases de CMU ARCTIC réunies en un seul extrait : environ 13 secondes de parole, le reste est constitué de pauses |
| Anglais | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ukrainien: Référence | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ukrainien | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Allemand: Référence | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Allemand | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

La référence anglaise provient de [CMU ARCTIC](http://festvox.org/cmu_arctic/), les références ukrainienne et
allemande de [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0) ; seul leur volume a été modifié.
Les enregistrements CMU ARCTIC sont sous Copyright (c) 2003 Carnegie Mellon University ; leur licence se trouve dans
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). L'extrait de référence est modifié
(cinq enregistrements réunis avec de courtes pauses).

## Fonctionnalités

| Fonctionnalité | Description |
| --- | --- |
| **Une voix tirée d'enregistrements que vous avez déjà** | Déposez de l'audio ou de la vidéo d'une seule personne sur **Voix** > **Enregistrer** (un mémo vocal, un podcast, une vidéo) : ni lecture ni préréglage. L'application demande à qui est la voix (une nouvelle voix, ou d'autres enregistrements de la voix sélectionnée), nettoie et assemble les fichiers, et la voix parle aussitôt ; avec trois minutes ou plus, elle peut aussi être entraînée. |
| **Préréglages d'enregistrement guidé** | Ou lisez le texte à l'écran : **Rapide** (environ 1 minute, utilisable aussitôt sans entraînement), **Standard** (environ 6-7 minutes, entraîne un modèle de timbre, la configuration validée) ou **Pro** (environ 15-20 minutes, meilleure ressemblance), avec des textes de lecture écrits pour chacune des 70 langues que parlent les modèles de parole. Une partie à la fois, en gros caractères, une seule touche pour démarrer et arrêter, sauvegarde automatique et passage automatique à la partie suivante. |
| **Votre propre texte** | Vous préférez lire autre chose ? Collez votre texte et l'application l'analyse : nombre de mots, temps de lecture estimé, **couverture des phonèmes** (quels sons de la langue votre texte couvre et lesquels manquent), et un verdict (trop court, zero-shot, entraînable, excellent). Elle découpe ensuite le texte en parties d'environ 60-90 secondes. |
| **Contrôle de la qualité des enregistrements** | Chaque prise est vérifiée immédiatement : durée, niveau de crête, écrêtage, sonie, bruit de fond, rapport signal/bruit et silence. Vous obtenez un verdict simple (ok, attention, mauvais) avec des conseils comme « Trop faible : parlez plus près du micro », pour réenregistrer avant l'entraînement, pas après. |
| **Suppression du bruit de fond** | Un ventilateur, un bourdonnement, la rue ou des gens qui parlent à côté sont supprimés pendant que vous enregistrez (DPDFNet2, sur le processeur, aucune carte graphique nécessaire). Chaque prise a un sélecteur **Original \| Sans bruit**, pour choisir laquelle entraîne la voix et devient l'extrait de référence. Le composant optionnel **Suppression du bruit améliorée** (Inworld Voice Isolator) donne des copies plus propres. |
| **Entraînement en un clic** | Appuyez sur **Lancer l'entraînement** dans **Voix** > **Entraîner**. L'application prépare le jeu de données, extrait les caractéristiques, entraîne le modèle de timbre, construit son index, affiche la progression et une durée estimée, et l'opération peut être annulée. Le nombre d'époques est choisi d'après la durée de votre enregistrement. |
| **Génération rapide en streaming** | Tapez du texte en anglais, en ukrainien ou dans une autre langue prise en charge et appuyez sur **Parler**. Un texte long est découpé en segments et chaque segment est joué dès qu'il est prêt, pendant que le reste est encore en cours de génération. Les modèles restent chargés pendant que vous travaillez, donc la deuxième phrase est bien plus rapide que la première. |
| **Marques vocales** | Écrivez `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ou `[hmm]` pour un son, `[whisper]`, `[shout]`, `[sad]`, `[happy]` ou `[angry]` pour le style du reste d'une phrase, et `[slow]` ou `[fast]` pour son débit. Le bouton **Marques** de Parler les insère, les surligne et indique lesquelles le modèle choisi utilise. Les mêmes marques fonctionnent dans Livre, Montage, l'API et MCP. |
| **L'application dans votre langue** | Chaque écran, les messages du moteur de parole et les notes de version sont disponibles en anglais, ukrainien, russe, allemand, français, espagnol, italien, japonais, chinois simplifié, portugais du Brésil, coréen, hindi, turc, polonais, indonésien et tchèque. Le drapeau de la barre du haut change la langue ; au premier lancement, c'est celle du système qui est choisie. |
| **Léger au repos, sûr quand la mémoire est pleine** | Les modèles se chargent quand on en a besoin et quittent la mémoire après 10 minutes d'inactivité : un Mimvox inactif garde environ 0,3 Go de RAM et rien sur la carte graphique. Chaque processus de modèle est cantonné à la mémoire libre, donc une génération qui ne tient pas s'arrête avec un message clair ; elle ne peut pas épuiser la mémoire de l'ordinateur. |
| **Livres audio** | Ouvrez un livre (EPUB, DOCX, ODT, FB2, PDF avec texte, TXT dans n'importe quel encodage, Markdown, HTML, RTF, sous-titres) et le mode **Livre** le lit avec votre voix, un fichier par chapitre (WAV, MP3, ... ; en option un seul M4B avec des marques de chapitre). Les chapitres sont repérés d'après la structure du livre et peuvent être cochés, renommés, scindés ou fusionnés. Des phrases entières, des pauses qui suivent la ponctuation, chaque chapitre ramené à la même sonie. Mettez en pause et reprenez à tout moment, même après avoir fermé l'application ; la progression affiche le chapitre, le temps restant et la vitesse. Les fichiers texte courts s'ouvrent directement dans Parler. **Une, deux ou trois voix :** un modèle de langage local (Gemma 4, optionnel) trouve qui prononce chaque réplique, et le narrateur, les hommes et les femmes lisent chacun avec leur voix, la vôtre ou une voix générée pour le livre. |
| **Accent anglais natif** | Une voix enregistrée en ukrainien (ou dans toute autre langue) parlerait anglais avec votre accent. **Natif (américain)**, le choix par défaut quand l'extrait de référence n'est pas en anglais, fait dire le texte par un locuteur natif américain du corpus public CMU ARCTIC, puis lui donne votre timbre : sans aucun entraînement, à partir de votre extrait de référence (conversion de voix zero-shot Chatterbox, ajoutée par l'installation), ou, une fois la voix entraînée, avec votre propre modèle de voix à votre hauteur, ce qui est plus proche de vous. Aussi disponible dans les modes « Traduire et doubler » et « Redire en anglais » du Montage. |
| **Doubler une vidéo, musique conservée** | Déposez une vidéo sur **Montage** et l'application la traduit et la double (ou la redit, ou en convertit la voix) avec votre voix, puis écrit une copie de la vidéo avec la nouvelle voix : la musique et les effets sonores d'origine sont séparés de l'ancienne voix et conservés sous la vôtre, avec l'équilibre d'origine, et l'image est copiée sans réencodage. Ou enregistrez uniquement l'audio. |
| **Historique et export** | Chaque résultat est enregistré dans un seul fichier au format choisi (WAV par défaut, ou MP3, FLAC, OGG, Opus, M4A, AIFF). Réécoutez-le ou exportez-le dans un autre format. |
| **Plusieurs voix** | Gardez plusieurs voix (par exemple « Studio » et « Décontractée »), renommez-les ou supprimez-les, et voyez la quantité de données de chacune. |
| **Importer un modèle RVC** | Vous avez déjà un modèle RVC ou Applio (`.pth`, `.index` facultatif) de votre propre voix, ou d'une personne qui a donné son accord ? **Importer un modèle de voix…** le transforme, avec un court extrait propre, en voix entraînée, sans entraînement. |
| **Deux curseurs** | **Expressivité** et **Ressemblance vocale**. Les valeurs par défaut validées sont déjà réglées ; vous n'avez rien d'autre à toucher. |
| **API locale et MCP** | Activez **Réglages** > **API** et d'autres programmes utilisent Mimvox via HTTP : des points de terminaison compatibles OpenAI pour la voix et la transcription, toutes les méthodes du moteur, la progression en direct et une référence interactive sur `/docs`. `mimvox-mcp` permet à Claude et à d'autres assistants IA de parler avec votre voix et de lire des livres. `mimvox-server` fait tourner le tout sans la fenêtre. Voir [API locale et MCP](#api-locale-et-mcp). |
| **Confidentiel par conception** | Pas de compte, pas de cloud, pas de télémétrie. L'installation télécharge les modèles une fois ; ensuite, l'application fonctionne hors ligne. La seule requête qu'elle envoie d'elle-même est la recherche d'une nouvelle version au lancement (désactivable). Une exception : avec une licence commerciale, l'application interroge le serveur de licences quand le mode commercial est activé, quand une licence est chargée ou transférée, et quand elle démarre dans ce mode. Elle envoie le fichier de licence (avec votre nom et votre numéro de licence), un identifiant aléatoire de l'ordinateur, la version de l'application et si vous voulez transférer la licence. |
| **Marqué comme créé par IA** | Toute la parole que génère Mimvox porte une marque dans le son, et ses fichiers une étiquette « AI-generated with Mimvox », si bien que la parole créée avec lui se distingue d'un vrai enregistrement. **Réglages** > **Vérifier un fichier** la cherche dans un fichier audio ou vidéo. |
| **Accent tonique ukrainien exact** | Un composant optionnel (1,9 Go) lit l'ukrainien à partir de phonèmes avec l'accent tonique indiqué : un dictionnaire et la grammaire de la phrase tranchent pour chaque mot, et c'est ce qui est prononcé (HolosTTS). Sans lui, l'ukrainien est prononcé par OmniVoice comme avant. |
| **D'autres modèles de clonage vocal** | Cinq composants optionnels ajoutent d'autres modèles au choix dans Parler et Livre : VoxCPM2 (6,6 Go, 30 langues, reste au plus près de votre voix dans une autre langue), Chatterbox (4 Go, 23 langues, très proche de votre voix en anglais), ZONOS3-Mini (2,7 Go, 43 langues, peut chuchoter, crier et prendre un ton triste, joyeux ou en colère), dots.tts (5,9 Go, 53 langues) et Qwen3-TTS (8,9 Go, 10 langues, crée aussi de nouvelles voix à partir d'une description). VoxCPM2 est environ 7 fois plus lent qu'OmniVoice, Chatterbox et Qwen3-TTS environ 3 fois et dots.tts environ 2 fois ; ZONOS3-Mini est plus rapide qu'OmniVoice. |
| **Mises à jour depuis l'application** | Une nouvelle version affiche une bannière : **Mettre à jour** la télécharge, vérifie sa signature et l'installe quand vous fermez l'application ou appuyez sur **Redémarrer maintenant** (Windows, macOS, AppImage ; un `.deb` reçoit un lien vers la page de téléchargement). La version affichée dans l'en-tête ouvre la fenêtre **Mises à jour** : chaque version avec ses notes, **Rechercher des mises à jour**, et n'importe quelle version à installer, y compris les plus anciennes. |

---

## Fonctionnement

```
 votre enregistrement ──► extrait de référence (15-30 s) ──┐
                                                           ▼
 texte saisi ──► OmniVoice (TTS zero-shot, 70 langues, parle comme vous d'après l'extrait de référence)
                                                           │  parole à 24 kHz
                                                           ▼
                    modèle de timbre RVC entraîné sur votre enregistrement (Applio)
                                                           │  40 kHz, rééchantillonné à 44,1 kHz
                                                           ▼
                                                 parole avec votre voix
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) est un modèle de synthèse vocale zero-shot. À partir
   d'un court extrait de référence de vous, il prononce n'importe quel texte, dans 70 langues, avec une
   voix semblable. À lui seul, il constitue le préréglage *Rapide* : aucun entraînement. Il a remplacé IndexTTS-2.5 (anglais et
   quatre autres langues seulement) : sur le même texte anglais et la même voix, il était aussi clair, plus proche du
   locuteur et environ quatre fois plus rapide, avec moins de la moitié de la mémoire.
2. **RVC** (Retrieval-based Voice Conversion, entraîné avec [Applio](https://github.com/IAHispano/Applio)) est ensuite
   entraîné sur votre enregistrement plus long. Il convertit la parole zero-shot pour que son timbre soit plus proche du
   vôtre. Mesuré avec un score de similarité du locuteur (ECAPA), RVC fait passer un paragraphe en anglais d'environ 0,81
   à environ 0,94, alors que 0,93 est le score de vos propres enregistrements réels comparés entre eux. Pour les langues
   autres que celle dans laquelle vous avez enregistré, l'index RVC est appliqué à un taux plus faible pour que les mots
   restent clairs. Détails : [docs/performance.md](../../docs/performance.md).
3. **Un moteur persistant.** L'application démarre une seule fois un moteur Python (un processus enfant). Le moteur
   charge OmniVoice, et le worker RVC pour une voix entraînée, la première fois qu'on en a besoin et les garde en mémoire
   GPU pendant que vous travaillez, si bien que le premier son d'une phrase arrive après environ 1-3 s ; après 10 minutes
   d'inactivité, ils quittent la mémoire et la phrase suivante les recharge (environ 10 s). L'application et le moteur
   communiquent en JSON lines via stdin/stdout : [docs/protocol](../../docs/protocol/README.md).
4. **L'application** est écrite en Rust avec [Rune](https://github.com/anomalyco/rune), avec la capture du micro et la
   lecture via `cpal` et `hound`. L'interface ne bloque jamais et ne fait jamais de polling : les messages du moteur et
   l'audio arrivent sous forme d'événements.

Plus de détails : [docs/architecture.md](../../docs/architecture.md).

---

## Configuration requise

| | |
| --- | --- |
| **GPU** | **GPU NVIDIA avec 8 Go de VRAM ou plus recommandé** (Windows et Linux). Mimvox a été développé et mesuré sur une RTX 4070 de 12 Go. Ce que prend chaque modèle est indiqué dans [Plateformes et matériel](#plateformes-et-matériel). |
| **GPU AMD** | **Moins testé que NVIDIA ; nouveau sous Windows.** Une carte Radeon prise en charge par les builds ROCm de PyTorch (RX 6000 ou plus récente), avec 8 Go de VRAM ou plus. L'installation la détecte et installe les builds ROCm de PyTorch ; une installation séparée de ROCm n'est pas nécessaire. Sous Linux, votre utilisateur doit avoir accès à `/dev/kfd` (groupes `render` et `video`) ; testé sur une RX 9070 XT. Sous Windows, gardez le pilote AMD à jour. |
| **GPU Intel** | **Testé sous Windows, pas encore sous Linux.** Une carte Intel Arc (série A ou B) ou un processeur Core Ultra avec graphiques Arc, sous Windows ou Linux. L'installation le détecte et installe les builds XPU de PyTorch. Gardez le pilote graphique Intel à jour ; sous Linux, l'installation indique le paquet Level Zero à installer s'il manque. RVC (entraînement de la voix et voix entraînées) tourne aussi sur le GPU, et toute partie qui ne peut pas utiliser la carte Intel passe sur le processeur, ce que l'application signale. |
| **macOS** | Apple Silicon via MPS, validé sur un MacBook Pro avec M5 Pro. Les Mac Intel ne sont pas pris en charge. |
| **Processeur seul** | Fonctionne, lentement : une phrase courte prend environ 1-4 minutes. Environ 12 Go de RAM pour OmniVoice et 16 Go pour VoxCPM2 (à titre indicatif, voir le tableau) ; avec 8 Go, Chatterbox parle ; ZONOS3-Mini est ici le plus rapide, avec environ 0,6 s de calcul par seconde de parole sur un processeur de bureau (voir [Plateformes et matériel](#plateformes-et-matériel)). |
| **Espace disque** | **De 13 à 70 Go** (avec une carte AMD sous Linux, de 22 à 88 Go), selon ce que vous installez : environ 13 Go pour le moteur vocal et un modèle de voix, 70 Go avec tout, plus ~0,1 Go par voix. L'écran d'installation affiche chaque partie avec sa taille. L'installation demande où installer (par défaut : le dossier local des données d'applications) et a besoin de cet espace plus 4 Go libres (`--force` ignore la vérification) ; `setup --move-to <dir>` déplace une installation existante. Le `runtime/index-tts` d'une ancienne installation (IndexTTS, ~19 Go) n'est plus utilisé : l'installation propose de le supprimer (`--remove-indextts`). |
| **Microphone** | N'importe quel micro correct ; un casque-micro ou un micro de bureau à 15-20 cm de votre bouche convient. Voir le [guide d'enregistrement](../../docs/recording-guide.md). |
| **Réseau** | Nécessaire une seule fois, pendant l'installation, pour télécharger les chaînes d'outils, l'environnement d'exécution et les modèles (plusieurs Go depuis Hugging Face). |
| **Langue** | Parole dans 70 langues (la langue du texte est un réglage). Vous pouvez enregistrer en anglais ; pour l'accent le plus naturel dans une autre langue, un court extrait de référence dans cette langue aide. |

---

## Démarrage rapide

1. Téléchargez l'installateur pour votre système depuis la
   [dernière version](https://github.com/tarpetos/mimvox/releases/latest) : Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, ou `.deb` pour Debian et Ubuntu) ; Windows et Linux en x64.
2. Lancez Mimvox, choisissez quoi installer et appuyez sur **Lancer l'installation**. L'application installe elle-même
   le moteur de parole et les modèles, avec une liste de progression dans sa fenêtre : environ 13 Go pour la parole avec
   un modèle de clonage vocal, environ 33 Go avec en plus l'entraînement de voix, la traduction, l'accent natif et la
   suppression de la musique. Un composant laissé de côté s'installe plus tard en un clic, sur l'écran qui en a besoin.
3. Déposez des enregistrements que vous avez déjà sur **Voix** > **Enregistrer**, ou choisissez un préréglage (ou
   collez votre propre texte) et lisez-le. Commencez à taper ; **Voix** > **Entraîner** donne une copie plus fidèle de
   la voix.

Le [guide d'utilisation](../../docs/usage.md#1-install-and-first-start) couvre les détails (les avertissements des
installateurs non signés au premier lancement, l'emplacement d'installation, les mises à jour).

### Depuis le code source

Pour travailler sur Mimvox lui-même :

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

Le script d'installation installe aussi les chaînes d'outils avec lesquelles l'application est compilée (Rust, un
compilateur C/C++), crée les deux environnements Python (le moteur de parole et Applio), télécharge les modèles et écrit
`runtime.toml`. Il peut être relancé à tout moment ; il saute ce qui est déjà fait.

## Utilisation

Le [guide d'utilisation](../../docs/usage.md) parcourt toute l'application étape par étape : l'installation et le dossier
de données, l'enregistrement (préréglages, votre propre texte, micro, import de fichiers), les voix et les extraits de
référence, l'entraînement avec pause et reprise, la parole dans d'autres langues, le Montage (traduire et doubler une
vidéo, convertir, redire), des conseils pour la qualité et le dépannage.

## API locale et MCP

D'autres programmes et des assistants IA peuvent aussi utiliser Mimvox, sur cet ordinateur ou sur votre réseau local.
Les deux sont désactivés tant que vous ne les activez pas, et tout continue de tourner sur votre ordinateur.

- **API HTTP locale :** des points de terminaison compatibles OpenAI pour la voix et la transcription
  (`POST /v1/audio/speech`, `POST /v1/audio/transcriptions`), toutes les méthodes du moteur via `POST /rpc` (voix,
  parole, livres audio, Montage, entraînement), la progression en direct via `GET /events` (Server-Sent Events), ainsi
  que l'envoi et le téléchargement de fichiers via `/files`.
- **Serveur MCP :** `mimvox-mcp` permet à Claude Desktop, à Claude Code et à d'autres clients Model Context Protocol de
  lister vos voix, de prononcer du texte et d'en récupérer l'audio, de lire un document sous forme de livre audio, de le
  mettre en pause et de le reprendre, de suivre les tâches longues, de transférer des fichiers vers et depuis l'API et
  d'appeler n'importe quelle méthode du moteur.

**L'activer.** Appuyez sur le bouton d'état en haut à droite (*Prêt*) pour ouvrir les **Réglages**, dépliez **API** et
appuyez sur **Activer l'API** : l'application la sert sur `http://127.0.0.1:8765` tant qu'elle est ouverte. Sans la
fenêtre, lancez plutôt `mimvox-server` (installé à côté de l'application : `mimvox-server.exe` dans le dossier
d'installation sous Windows, `/usr/bin/mimvox-server` depuis le `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` sous
macOS, ou `./Mimvox.AppImage serve`). Un seul moteur tourne par dossier de données : fermez donc d'abord l'application.

**Docker.** `ghcr.io/tarpetos/mimvox` fait tourner l'API et le serveur MCP sans fenêtre ; voir le [guide
d'utilisation](../../docs/usage.md#in-docker).

**Jeton et réseau.** Les programmes de cet ordinateur n'ont pas besoin de jeton, sauf si **Exiger un jeton** est activé ;
les pages web dans un navigateur n'entrent jamais sans jeton. **Réseau local** rend l'API accessible depuis d'autres
ordinateurs et exige toujours le jeton, envoyé sous la forme `Authorization: Bearer <token>`. Les Réglages l'affichent
et le copient ; `mimvox-server token show` l'affiche dans le terminal.

**Documentation.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) est une référence interactive de chaque
point de terminaison et de chaque méthode du moteur, où vous pouvez les essayer ; `/openapi.json` contient la même chose
sous forme de fichier OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Bonjour ! Voici ma propre voix."}' \
  -o hello.mp3
```

Les bibliothèques clientes d'OpenAI fonctionnent avec l'URL de base `http://127.0.0.1:8765/v1` et le jeton comme clé
d'API (n'importe quelle clé tant qu'aucun jeton n'est exigé). `voice` est le nom ou l'identifiant d'une voix ;
`response_format` peut valoir `mp3`, `wav`, `flac`, `opus`, `aac` ou `pcm`.

**MCP.** Avec l'API activée, ajoutez `mimvox-mcp` à votre assistant. Claude Desktop (Settings, Developer,
**Edit Config**) :

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

Sous macOS, la commande est `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, depuis le `.deb` `/usr/bin/mimvox-mcp`,
et avec l'AppImage son propre chemin avec `"args": ["mcp"]`. Claude Code : `claude mcp add mimvox -- <that path>`. Sur
cet ordinateur, `mimvox-mcp` trouve le jeton tout seul ; pour un autre ordinateur, passez `--url http://<address>:8765`
et le jeton dans `MIMVOX_API_TOKEN`. Ensuite, demandez par exemple « Lis ce paragraphe avec ma voix et enregistre-le en
MP3 ».

Le [guide d'utilisation](../../docs/usage.md#settings-the-local-api) donne les détails : chaque réglage, les
configurations pour chaque système, le serveur sans interface et les outils MCP. Les mêmes règles de consentement et de
licence s'appliquent à tout ce qui est produit par ce biais.

## Compilation

Les installateurs de l'application de bureau sont produits par les scripts de `scripts/build/`, un par système
d'exploitation (les fichiers s'appellent `build-*.sh` et `build-*.ps1`) ; le résultat va dans `dist/`. Lisez l'en-tête
de chaque script pour connaître ses options. La configuration du packaging est `crates/desktop/Packager.toml`, les
icônes sont dans `tools/release/icons/`.

Les modèles sont volumineux et ont leurs propres licences : ils sont donc téléchargés par l'installation sur l'ordinateur
de chaque utilisateur au lieu d'être inclus ; voir [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Structure du projet

```
crates/desktop/        application de bureau en Rust, le binaire mimvox (interface Rune, micro et lecture)
  src/audio/           capture et lecture (cpal, hound)
  src/ui/              écrans : accueil, enregistrement, entraînement, voix, parole (avec son mode Livre, book.rs), doublage
crates/engine-client/  client du processus moteur et types du protocole (partagés par l'application et le serveur)
crates/api/            API HTTP locale sur le protocole du moteur (servie par l'application depuis les Réglages, ou par mimvox-server)
crates/server/         mimvox-server : l'API HTTP sans la fenêtre
crates/mcp/            mimvox-mcp : un serveur MCP pour les assistants IA, client de l'API HTTP
engine/                moteur Python (mimvox_engine), tourne dans le virtualenv du moteur
  src/mimvox_engine/
    server.py          serveur JSON lines
    tts.py, rvc.py     pipeline de génération et client RVC (rvc_worker.py tourne dans le venv d'Applio)
    textimport.py      documents vers texte propre et chapitres (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  livres audio : la tâche de livre reprenable ; segmentation, pauses et niveaux pour la narration
    backends/          modèle de parole : worker OmniVoice, normalisation du texte (nombres, abréviations)
    dataset/           contrôles des enregistrements, analyse du texte, gestion du jeu de données
    training/          pilote de l'entraînement RVC
presets/<lang>/        les textes de lecture guidée (Rapide, Standard, Pro) par langue : en uk de fr es pl ro
tools/setup/           setup.py (lancé par l'application au premier démarrage, et par setup.sh / setup.cmd pour les développeurs)
tools/release/         icônes et outils de publication
scripts/build/         compilation des installateurs par système d'exploitation
docs/                  architecture, guide d'enregistrement, performances, captures d'écran
```

L'emplacement de vos données (voix, jeux de données, modèles entraînés, audio généré) est décrit dans
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Captures d'écran

<!-- Les captures d'écran sont produites à partir de la vraie application par le build de l'interface ; voir docs/screenshots/. -->

| Voix > Enregistrer | Voix > Entraîner |
| --- | --- |
| ![Enregistrement d'une partie du préréglage Standard](../../docs/screenshots/record.png) | ![Progression de l'entraînement](../../docs/screenshots/train.png) |

| Parler | Voix |
| --- | --- |
| ![Saisie d'un texte et lecture avec votre voix](../../docs/screenshots/speak.png) | ![Vos voix](../../docs/screenshots/voices.png) |

| Livre | Livre à trois voix |
| --- | --- |
| ![Lecture d'un livre en livre audio, chapitre par chapitre](../../docs/screenshots/book.png) | ![Une voix pour le narrateur, une pour les hommes et une pour les femmes, les locuteurs étant repérés par un modèle local](../../docs/screenshots/book-voices.png) |

| Montage | Vidéo sous-titrée |
| --- | --- |
| ![Une vidéo doublée en anglais avec votre voix](../../docs/screenshots/redub.png) | ![Des sous-titres sur vos photos, chacun commençant à son propre moment](../../docs/screenshots/redub-subtitles.png) |

| Création | Prises créées |
| --- | --- |
| ![Création d'une nouvelle voix à partir du genre, de l'âge, de la hauteur et de l'accent](../../docs/screenshots/design.png) | ![Des prises de nouvelles voix, dont l'une est conservée comme voix](../../docs/screenshots/design-takes.png) |

| Exporter en vidéo | Réglages |
| --- | --- |
| ![Exporter en : une vidéo avec des sous-titres sur des photos](../../docs/screenshots/usage-export-video.png) | ![Réglages : les composants optionnels du moteur de parole](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Réglages : l'API locale pour les scripts et les assistants IA](../../docs/screenshots/usage-settings-api.png) | |

---

## Dépannage

| Problème | Que faire |
| --- | --- |
| **Le téléchargement d'un modèle s'arrête sur un délai dépassé ou une erreur de connexion à Hugging Face.** Les fichiers des modèles sont volumineux (plusieurs Go). | Relancez l'installation : les téléchargements reprennent et les fichiers terminés sont ignorés. Si votre connexion à huggingface.co est lente ou filtrée, définissez `HF_ENDPOINT` vers un miroir, ou `HF_HUB_DOWNLOAD_TIMEOUT=120` pour un délai plus long, et réessayez. |
| **« Pas assez de mémoire GPU libre » ou « pas assez de mémoire libre (RAM) ».** Mimvox ne donne à chaque modèle que la mémoire libre, et arrête une tâche qui ne tient pas au lieu de laisser l'ordinateur en manquer. | Fermez les autres programmes qui utilisent la carte graphique ou beaucoup de mémoire (jeux, vidéo, navigateurs avec accélération matérielle, autres modèles) et réessayez. 8 Go de mémoire vidéo sont le minimum en pratique ; 12 Go sont confortables. N'entraînez pas de voix pendant une génération. |
| **« ... ne peut pas tourner maintenant : il n'y a pas assez de RAM libre / la carte graphique n'a pas assez de mémoire libre ».** Un modèle ne tenait pas dans ce qui était libre à ce moment-là (d'autres programmes, ou un modèle trop gros pour cet ordinateur) ; il a été déchargé et rien d'autre ne s'est arrêté. Le message nomme le modèle et la quantité de mémoire libre. | Fermez les programmes qui utilisent la carte graphique ou beaucoup de mémoire et réessayez, ou choisissez un autre modèle dans le menu Modèle (Chatterbox tourne sur une carte de 4 Go ou avec 8 Go de RAM). |
| **La première phrase prend beaucoup de temps.** | La première phrase charge les modèles (RVC seul prend environ 16 s à froid contre 1,7 s à chaud). Les phrases suivantes sont bien plus rapides. Après 10 minutes sans utilisation, les modèles quittent la mémoire, donc la première phrase après une pause les recharge (environ 10 s). |
| **Mon enregistrement est « trop faible ».** | Placez le micro à 15-20 cm de votre bouche, montez le niveau d'entrée dans les paramètres son de votre système, et réenregistrez. Évitez les micros de portable éloignés de vous. |
| **Mon enregistrement « sature » ou est « trop fort ».** | Éloignez le micro, baissez le niveau d'entrée et ne parlez pas droit dedans (placez-le légèrement de côté pour éviter les plosives). Réenregistrez cette partie. |
| **La voix a un accent étranger dans une autre langue.** | OmniVoice transporte l'accent de l'extrait de référence dans la langue cible : une référence en anglais donne un ukrainien avec une légère couleur anglaise. Placez un extrait de 7-12 s où vous parlez cette langue, nommé `reference_<lang>.wav` (par exemple `reference_uk.wav`), dans le dossier de la voix ; il sera utilisé pour cette langue. Pour l'anglais, il existe aussi **Accent : natif (américain)** (aucun entraînement nécessaire ; voir le guide d'utilisation). |
| **« Natif (américain) » est grisé pour une voix non entraînée.** | Le convertisseur de voix zero-shot (Chatterbox) n'est pas installé. Fermez l'application et relancez l'installation (elle ajoute environ 1,1 Go), ou entraînez la voix. |
| **La voix produit du charabia ou parle la mauvaise langue.** | Vérifiez que le réglage de langue correspond au texte. Dans une langue où vous n'avez pas enregistré, gardez *Ressemblance vocale* modérée : un index RVC élevé tire les sons vers la langue de votre enregistrement (le moteur le plafonne déjà à 0.3 dans ce cas). |
| **Quelques segments très courts signalent que l'extracteur de hauteur (rmvpe) s'est rabattu sur le CPU pendant l'entraînement.** | Sans conséquence. Quelques segments très courts ne peuvent pas tourner sur le GPU et sont traités sur le CPU à la place. |
| **L'export MP3 sonne faux ou échoue.** | RVC produit de l'audio à 40 kHz, que le MP3 ne peut pas stocker. L'application rééchantillonne d'abord à 44,1 kHz ; si vous exportez vous-même, faites de même. |
| **Le résultat ne me ressemble pas assez.** | Utilisez le préréglage **Standard** ou **Pro** (le préréglage Rapide est uniquement zero-shot), gardez la même pièce et le même micro pour toutes les parties, et augmentez *Ressemblance vocale*. Voir le [guide d'enregistrement](../../docs/recording-guide.md). |

Autre chose ? Posez votre question dans [Discussions](https://github.com/tarpetos/mimvox/discussions) ou sur [Discord](https://discord.gg/Vkcd8dRpQe), ou [ouvrez une issue](https://github.com/tarpetos/mimvox/issues/new/choose) pour un bug.

---

## Documentation

| Page | Contenu |
| --- | --- |
| [Guide d'utilisation](../../docs/usage.md) | Chaque écran étape par étape, les Réglages, l'API locale et MCP, le dépannage |
| [Architecture](../../docs/architecture.md) | Application, moteur et worker RVC, organisation des données, résumé du protocole |
| [Guide d'enregistrement](../../docs/recording-guide.md) | Micro, pièce, distance, niveaux, préréglages, quantité de données nécessaire |
| [Performances](../../docs/performance.md) | Vitesse mesurée, durée d'entraînement et scores de similarité |
| [Protocole du moteur](../../docs/protocol/README.md) | Le protocole application <-> moteur |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Consentement et responsabilité |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | La licence pour un travail rémunéré |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licences des logiciels et des modèles utilisés |
| [CHANGELOG.md](../../CHANGELOG.md) | Ce qui a changé |

## Licence

Copyright 2026 [tarpetos](https://github.com/tarpetos). Tous droits réservés, sauf ceux accordés par la licence.

Le code source est disponible sous la [PolyForm Noncommercial License 1.0.0](../../LICENSE.md) : vous pouvez l'utiliser,
le modifier et le partager à toute fin **non commerciale** (usage personnel, études, recherche, projets de loisir, et
usage par des associations caritatives, des écoles et des institutions publiques). **Un travail rémunéré avec
l'application nécessite la [licence commerciale](../../COMMERCIAL-LICENSE.md)** : 29 $ + TVA une seule fois, sans
expiration, [en vente ici](https://hevlich.com/mimvox/commercial). Elle ne couvre pas l'usage commercial du code
source ; pour cela, demandez à l'auteur. Les contributions sont acceptées selon les conditions de
[CONTRIBUTING.md](../../CONTRIBUTING.md).

Les composants tiers et les modèles que télécharge l'installation conservent leurs propres licences : voir
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Usage responsable : [DISCLAIMER.md](../../DISCLAIMER.md).
Questions et rapports de bugs : ouvrez une issue sur la page GitHub du projet.
