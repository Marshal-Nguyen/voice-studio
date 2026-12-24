# Journal des modifications

## Unreleased

* **Plus de faux « pas assez de mémoire vive libre » sous Linux :** un modèle était arrêté pendant son chargement quand
  un autre programme attendait de la mémoire, même avec beaucoup de mémoire libre. Mimvox n’arrête désormais un modèle
  que lorsque Mimvox lui-même attend de la mémoire.
* **Qwen3-TTS, un modèle vocal de plus :** il clone votre voix dans dix langues (allemand, anglais, espagnol, français,
  italien, japonais, coréen, portugais, russe et chinois) et, dans Créer, il invente de nouvelles voix à partir de vos
  propres mots. Si dots.tts est installé aussi, ces voix parlent les 70 langues. Il fonctionne en mode commercial. Il
  s'installe dans **Réglages** > **Modules**.
* **Style ne montre que ce qui agit :** Expressivité et Qualité n'apparaissent plus pour un modèle vocal qui ne les
  utilise pas.
* **Créer lit jusqu’à 30 secondes :** dans un texte plus long, la voix changeait et les modèles ajoutaient leurs propres
  sons. Créer demande désormais un texte plus court ; Parler lit les textes longs avec la voix que vous gardez.
* **Créer avec dots.tts lit jusqu’à 12 secondes :** dans un texte plus long, dots.tts s’arrêtait souvent avant la fin.
  Là où dots.tts lit la langue, Créer demande désormais un texte de 12 secondes de parole au plus.
* **RX 6700, 6600 et 6500 sous Linux :** ces cartes exécutent désormais les modèles sur la carte graphique ; la version
  Linux de PyTorch ne contient du code que pour la puce des RX 6800 et 6900, que les autres cartes RX 6000 exécutent
  aussi. Pas encore testé sur une telle carte.

## 0.13.3

* **Les marques d'accent tonique en russe arrivent jusqu'à Chatterbox :** Chatterbox lit toutes les lettres en
  minuscules, et une marque d'accent (un + devant la voyelle accentuée ou un accent aigu) lui parvenait sous forme de
  majuscule, donc se perdait. Elle lui parvient désormais sous forme d'accent aigu après la voyelle.
* **Une lettre collée à un nombre :** en ukrainien, en russe et en biélorusse, une majuscule collée à un nombre (classe
  5А, maison 12А, Ту-154А) se fondait dans le nombre et était lue comme une voyelle accentuée. Elle est désormais lue
  séparément : п'ять А.
* **Les marques d'accent tonique fonctionnent à plus d'endroits :** un accent écrit en majuscule (замОк) parvient
  désormais aussi à HolosTTS et à Chatterbox, une marque dans un mot en majuscules (ЗАМ+ОК) ne se perd plus, et un mot
  marqué à côté d'un nombre garde la bonne grammaire : 5 тр+авня.
* **Les phonèmes d'OmniVoice sont bien lus :** les chiffres d'accent de [B EY1 S] étaient lus comme des mots.
* **Turc avec Chatterbox :** le ı ne devient plus un i.
* **Livres en persan et en langues indiennes :** les caractères de liaison invisibles, qui font partie de l'orthographe,
  ne sont plus supprimés à l'importation.
* **Moins d’étiquettes en mode commercial :** un modèle ou un module réservé à l’usage personnel est grisé et dit
  pourquoi au survol ; l’étiquette « Usage personnel uniquement » à côté a disparu.
* **Installer un module n’arrête plus l’application :** le moteur vocal continue de tourner pendant l’installation d’un
  module, on peut donc supprimer des prises et produire de la parole ; il redémarre une fois l’installation et le
  travail en cours terminés.
* **Plus de seconde proposition d’installation :** après une installation, les écrans ne proposent plus pendant quelques
  secondes d’installer à nouveau le module.
* **Progression de téléchargement juste :** le téléchargement d’un modèle ne compte que ses propres fichiers ; ce que
  d’autres programmes écrivent sur le disque ne la gonfle plus, et la barre ne s’arrête plus à 97 %.

## 0.13.2

* **Texte de licence de la version du Mac App Store :** il nomme désormais Vadym Hevlich, qui publie Mimvox sur l'App
  Store, comme celui qui y accorde la licence. Rien d'autre ne change, et rien ne change dans les autres versions.

## 0.13.1

* **Créer des voix avec VoxCPM2 dans bien plus de langues :** si dots.tts est aussi installé, une voix décrite à VoxCPM2
  parle aussi des langues comme l'ukrainien, le tchèque et le roumain, avec la prononciation d'un locuteur natif. Cela
  fonctionne en mode commercial.
* **La liste des langues de Créer en dit plus :** elle indique la clarté de chaque langue et si elle nécessite dots.tts.
  Si vous choisissez une telle langue ou un modèle qui n'est pas installé, l'application propose de l'installer.
* **dots.tts produit beaucoup moins d'extraits muets :** il renvoyait parfois quelques secondes de silence au lieu d'une
  phrase.
* **L'avertissement de l'API correspond au mode :** quand vous activez l'API en mode commercial, il ne dit plus que
  l'usage commercial est interdit.
* **Une voix en un seul fichier :** **Enregistrer dans un fichier…** sur une voix l’enregistre, avec ses extraits de
  référence et son modèle entraîné, dans un fichier `.mimvoice`. Sur un autre ordinateur, ouvre-le avec **Importer un
  modèle de voix…** > **Ouvrir un fichier de voix…**.

## 0.13.0

* **Indication de l'accent tonique pour le russe :** quand le russe est choisi dans **Style** > **Langue**, « Parler »
  et « Livre » indiquent comment marquer l'accent d'un mot : un + devant la voyelle accentuée, comme dans м+ука.
* **Une marque propre à Mimvox dans le son :** la parole générée porte désormais de très petites variations de volume au
  lieu du filigrane Perth de Resemble AI, pour que Mimvox puisse reconnaître sa propre parole. Celle de Chatterbox porte
  toujours Perth en plus.
* **Vérifier un fichier :** **Réglages** > **Vérifier un fichier** cherche cette marque dans le son d'un fichier audio
  ou vidéo et dit où elle a été entendue. Cela fonctionne sans internet. Les fichiers créés avec la version 0.12.3 ou
  antérieure n'ont pas de marque lisible.
* **Une licence pour l'usage commercial :** le nouveau sélecteur **Personnel** / **Commercial** en haut de la fenêtre
  vous permet de vendre ce que vous créez, avec une licence achetée une seule fois : [licence
  commerciale](https://hevlich.com/mimvox/commercial). Le mode commercial grise OmniVoice, les voix inventées avec lui
  dans « Créer » et l'accent tonique ukrainien exact, et inscrit votre numéro de licence dans la parole que vous y
  créez. Le mode personnel reste gratuit. Il faut au mode commercial un modèle vocal qui autorise l'usage commercial,
  par exemple ZONOS3-Mini (2,7 Go) : installez-en un avant si vous n'avez qu'OmniVoice.
* **La licence commerciale avec `mimvox-server` :** `mimvox-server licence` charge une licence, choisit le mode et
  affiche l'état. Si le mode commercial est choisi, le serveur ne démarre pas sans licence valide.
* **Une petite carte sur la licence :** sans licence, l'application l'affiche dans le coin au plus une fois par jour, 5
  à 10 minutes après le démarrage et jamais pendant qu'elle travaille. **Ne plus afficher** la masque pour de bon.

### Changements majeurs

* **Versions antérieures :** la fenêtre des mises à jour ne propose plus les versions antérieures à celle-ci. Elles ne
  connaissent ni les modes Personnel et Commercial ni la licence. Elles restent sur la [page des versions](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini parle clairement sur un Mac :** sur Apple Silicon, il disait surtout du charabia et y passait des
  minutes. Il y fonctionne maintenant sur le processeur, plusieurs fois plus rapide que le GPU du Mac pour ce modèle.
* **Les nombres, les dates et les heures sont bien lus :** dans la plupart des langues, un nombre placé avant une
  nouvelle phrase était coupé en deux (« 2026. Puis » donnait « deux cent deux, 6 »), tout comme des dates telles que
  `28. října` ou `28. Oktober`. Les dates (`28.10.2026`), les heures (`17:45`), les grands nombres (`1.250.000`) et les
  intervalles (`10–20`) sont maintenant lus comme on les dit, dans les 39 langues où Mimvox écrit les nombres en toutes
  lettres.
* **Les unités et abréviations tchèques sont lues en entier :** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` et `ul.`
  étaient épelés ou devenaient du bruit. Ils sont maintenant lus comme des mots à la bonne forme, tout comme `2 knihy`
  (« dvě knihy »), `do 5 km` et `Karel IV.`.
* **L'application en tchèque :** chaque écran, les messages du moteur vocal, les notes de version et le README. Sur un
  système en tchèque, le premier démarrage le choisit ; le drapeau de la barre du haut permet d'y passer.
* **L'entraînement de la voix utilise un GPU Intel même sans git :** l'installation ne pouvait le préparer pour les GPU
  Intel que sur un ordinateur avec git ; ailleurs, il tournait sur le processeur. Sur un ordinateur avec un GPU Intel,
  un Mimvox déjà installé demande de relancer l'installation. Quand le GPU ne peut pas faire une étape de
  l'entraînement, le processeur prend le relais. L'entraînement sur un GPU Intel est aussi plus rapide et prend moins de
  mémoire.

## 0.12.2

* **Plus de fausses erreurs pendant l'installation d'un module :** chaque onglet indiquait que le moteur ne fonctionnait
  pas et demandait d'appuyer sur **Réessayer**, alors que ce bouton n'était pas à l'écran. L'application indique
  maintenant que l'installation est en cours et que le moteur redémarrera de lui-même.
* **ZONOS3-Mini dit les phrases courtes une seule fois :** une phrase de 3 à 5 mots était souvent répétée ou finissait
  en charabia, surtout avec l'accent américain natif.
* **Les marques de style de ZONOS3-Mini fonctionnent en anglais :** le convertisseur d'accent effaçait `[whisper]`,
  `[shout]`, `[sad]`, `[happy]` et `[angry]`. ZONOS3-Mini ne prend dans l'extrait que le timbre de la voix ; il parle
  donc maintenant sans ce convertisseur, et le choix **Accent** n'est pas affiché pour lui.
* **« Convertir la voix » fonctionne avec une voix non entraînée :** un fichier est converti à partir de son court
  extrait, avec le convertisseur du module **Accent natif**. Une voix entraînée utilise toujours son propre modèle et
  ressemble davantage ; le mode recommande donc l'entraînement et a un bouton pour cela.
* **Les réglages de l'API sont entièrement traduits :** le bouton à côté du port (**Appliquer**) et les messages
  expliquant pourquoi l'API ne peut pas démarrer restaient en anglais dans toutes les langues.
* **ZONOS3-Mini ne saute plus rien et crie vraiment :** avec certaines voix, il produisait parfois un silence à la place
  d'une phrase, et une réplique d'un ou deux mots finissait souvent en charabia. Chaque marque de style a maintenant son
  propre son : `[whisper]` est un vrai chuchotement, `[sad]` est plus grave, plus lent et plus doux, `[happy]` et
  `[angry]` ne crient plus, et `[shout]` crie.
* **Les messages sur un élément manquant disent quoi faire dans l'application :** pour la traduction, la suppression de
  la musique et l'accent natif, ils citaient l'installation ou ses scripts. Ils renvoient maintenant à **Réglages** >
  **Modules**.
* **L'accent natif prend deux fois moins de place :** le module fait maintenant 1,1 Go au lieu de 2 Go. Il utilise le
  convertisseur de voix de Chatterbox au lieu de Seed-VC et partage son fichier avec le module **Chatterbox**. Après la
  mise à jour, l'application demande de relancer l'installation une fois ; celle-ci supprime ensuite l'ancien
  convertisseur.
* **ffmpeg s'installe de façon fiable :** l'installation sous Windows et Linux pouvait échouer avec « HTTP Error 404 »
  pendant le remplacement de la dernière version de ffmpeg sur son serveur. Elle prend maintenant une version fixe,
  ffmpeg 9.1, et vérifie le fichier avant de l'utiliser.

## 0.12.1

* **L'installation d'un modèle ne semble plus bloquée :** dans la version 0.12.0, la progression s'arrêtait à 1,3 Go
  alors que le téléchargement continuait. L'installation demande maintenant la taille réelle aux serveurs avant de
  télécharger, et l'application indique quel modèle est installé. Après **Annuler**, l'essai suivant ne compte que ce
  qui reste.
* **Tailles réelles des modules :** la taille affichée à côté de chaque module est désormais ce que votre ordinateur
  doit encore télécharger, demandé aux serveurs, ou ce que libère la suppression du module. L'application affichait
  auparavant des nombres fixes.

## 0.12.0

* **Deux modèles de clonage vocal de plus :** ZONOS3-Mini (3,7 Go, 43 langues) est plus rapide qu'OmniVoice et suit
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` et `[angry]`. dots.tts (6,6 Go, 52 langues) est environ 2 fois plus lent.
  Les deux tournent sur la carte graphique et sur le processeur. Ils s'installent dans **Réglages** > **Modules**.
* **Mimvox dans Docker :** l'image `ghcr.io/tarpetos/mimvox` fait tourner l'API locale et le serveur MCP sans fenêtre,
  sur une carte NVIDIA ou le processeur, avec les modèles dans un volume.
* **Installer sur un serveur sans écran :** le paquet Linux se configure désormais depuis le terminal, comme l'explique
  [On a server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server) ; auparavant, la configuration
  s'arrêtait parce qu'elle ne trouvait pas uv. Lancé sans écran, `mimvox` le dit au lieu de planter, et `mimvox
  --version` affiche la version.
* **Mises à jour du .deb :** une installation `.deb` se met désormais à jour comme les autres. **Mettre à jour** dans
  l'application installe la nouvelle version sans mot de passe, et `apt upgrade` l'apporte aussi. Pour cela, le paquet
  ajoute son propre dépôt signé ; la version actuelle demande une dernière installation manuelle.
* **Les onglets changent aussitôt :** passer entre Voix, Parler, Montage et Créer ne se fait plus en fondu, ce qui était
  lent et saccadé sur un écran 4K.
* **Suppression sans à-coup :** après la suppression d'une voix ou d'une prise dans Créer, le reste de la liste glisse à
  sa place et la voix suivante de la liste devient active. Les boutons de lecture des prises ont un contour.
* **MP3, MP4 et d'autres formats s'ouvrent sur un Mac :** Mimvox n'y trouvait pas ffmpeg, même celui de Homebrew, et
  refusait tout sauf WAV, FLAC, OGG et AIFF. L'installation ajoute maintenant sa propre copie, et une application qui
  n'en a pas demande de relancer l'installation. Quand un fichier est refusé, le message cite les formats qui
  fonctionnent sur votre ordinateur ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Meilleure traduction dans le Montage :** « Traduire et doubler » utilise maintenant Hy-MT3 (Apache-2.0) au lieu de
  NLLB-200. Il n'oublie presque jamais une phrase et il est plus précis dans la plupart des langues. La prochaine mise à
  jour le télécharge (1,4 Go, plus 5,1 Go avec la meilleure traduction) et supprime les anciens modèles. Le bosnien est
  traduit en croate.
* **Trois nouvelles langues :** Mimvox parle gujarati, odia et macédonien, avec OmniVoice ou dots.tts, et propose des
  textes à lire pour enregistrer une voix dans ces langues.
* **Toutes les langues sans OmniVoice :** VoxCPM2, Chatterbox, ZONOS3-Mini et dots.tts parlent à eux quatre les 70
  langues. [La clarté de chaque modèle dans chaque langue](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Des transcriptions justes dans 19 langues de plus :** le module facultatif Omnilingual ASR (3,9 Go) transcrit
  correctement le géorgien, le birman, le khmer, le lao, l'hébreu, le bengali, le malayalam et 12 autres langues où
  Whisper se trompe : les mots de l'extrait d'une voix, à partir duquel la voix est copiée, et les transcriptions de
  **Montage**. L'application le propose là où une de ces langues est choisie, et il est dans **Réglages** > **Modules**.
* **L'API et les assistants IA en font plus :** les outils MCP acceptent les options de voix de l'application (qualité,
  expressivité, fidélité de la voix, accent américain natif, accent tonique ukrainien exact) ainsi que le modèle et le
  traducteur dans `dub_video`, qui double aussi des fichiers audio. De nouveaux outils donnent à une voix un extrait par
  langue (`voice_sample`) et ajoutent des chapitres à un livre, les relisent ou changent ses réglages (`manage_book`) ;
  `voice_recordings` retire le bruit d'une prise. L'API compatible OpenAI ne liste que les modèles installés, accepte
  les mêmes options et transcrit la parole avec `/v1/audio/transcriptions`.
* **Chatterbox finit ses phrases :** il coupait les phrases longues en chinois, en japonais et en coréen.
* **L'accent natif ne dépasse plus le volume de votre enregistrement :** il sortait jusqu'à 6 dB plus fort, et les sons les
  plus forts étaient écrêtés.
* **Suppression de la musique plus propre :** le Montage et les références de voix séparent maintenant la voix et la
  musique avec Mel-Band RoFormer au lieu de Hybrid Demucs. La voix et le fond sonore sont tous deux plus propres. C'est
  plus lent : 10 minutes de son prennent environ 20 secondes sur une RTX 4070, et plus de 20 minutes sans carte
  graphique. La prochaine mise à jour le télécharge (0,9 Go) et supprime l'ancien modèle.
* **Auto choisit le modèle le plus clair :** dans « Parler », « Livre » et « Montage », **Auto** prend le modèle
  installé qui parle la langue le plus clairement selon nos mesures, et non plus le premier de la liste. Choisissez un
  modèle par son nom pour toujours utiliser celui-là.
* **Lignes bien centrées dans « Livre » :** la ligne sur la division des longs chapitres et celle sur la liste d'attente
  sont maintenant au milieu entre leurs séparateurs.
* **Liste de livres plus claire :** un livre arrêté avant toute lecture affiche maintenant « pas encore lu » au lieu de
  « 0 s », et une ligne ne se coupe plus entre un nombre et son unité.
* **Qualité et vitesse de chaque modèle :** le menu « Modèle » indique avec quelle clarté chaque modèle parle la langue
  choisie (**Bonne**, **Moyenne** ou **Faible**) et sa vitesse, et la liste des langues de « Parler » et « Montage »
  indique la clarté de chaque langue. Laissez le pointeur sur une marque pour lire ce qu'elle signifie. Tout vient de
  nos mesures.

## 0.11.1

* **Installation sur openSUSE et les autres systèmes Linux qui rangent les certificats ailleurs qu'Ubuntu :** l'AppImage
  télécharge les modèles ; avant, chaque téléchargement échouait avec `FileNotFoundError`.
* **L'API locale et MCP de nouveau à jour avec l'application :** les erreurs donnent leur `reason` (comme `loading` ou
  `path.denied`), la description de l'API sur `/docs` couvre les cartes graphiques AMD et Intel, tous les composants et
  les réglages avec lesquels la lecture d'un livre continue, et les assistants IA connaissent toutes les méthodes du
  moteur.

## 0.11.0

* **La suppression du bruit améliorée tourne uniquement sur la carte graphique :** un enregistrement nettoyé pendant
  l'entraînement d'une voix, ou quand la carte manquait de place, partait vers Inworld Voice Isolator sur le processeur,
  qui prenait plus de temps que le moteur n'en accorde (des dizaines de minutes par minute de parole avec la version
  d'AMD) et échouait. La suppression du bruit intégrée fait maintenant cette copie en quelques secondes, et un
  ordinateur sans carte graphique n'installe plus ce module.
* **GPU AMD sous Windows :** les cartes Radeon RX 6000 et plus récentes font tourner Mimvox sur le GPU sous Windows,
  avec la version ROCm de PyTorch d'AMD. Une installation configurée sur le processeur passe sur la carte à la prochaine
  mise à jour.
* **GPU Intel, nouveau et pas encore testé sur du vrai matériel :** les cartes Intel Arc et les processeurs Core Ultra
  avec graphismes Arc font tourner Mimvox sur le GPU sous Windows et Linux. Si vous en avez un, dites-nous comment ça
  s'est passé dans [#233](https://github.com/tarpetos/mimvox/issues/233).
* **L'installation accepte `--backend cuda|rocm|xpu|cpu`** pour une carte qu'elle ne trouve pas d'elle-même.
* **Un module arrêté à mi-chemin s'installe à l'essai suivant :** quand l'ajout d'Entraînement de voix ou d'Accent natif
  s'arrêtait pendant la décompression de ses fichiers (Annuler, application fermée, plantage), chaque essai suivant
  échouait en une seconde et l'application n'affichait que « un problème est survenu pendant l'installation ».
  L'installation termine désormais le module par-dessus ce qui restait.
* **Les modules s'installent même quand un autre git passe en premier dans le PATH :** sous Windows, l'ajout
  d'Entraînement de voix ou d'Accent natif échouait aussitôt quand le git d'un autre programme (comme celui de
  devkitPro) passait avant Git for Windows dans le `PATH` et ne pouvait pas vérifier le certificat de GitHub. Quand git
  ne peut pas récupérer le code source du module, l'installation le télécharge désormais sous forme d'archive.
* **L'installation garde un journal :** tout ce que l'installation affiche en installant, mettant à jour ou déplaçant le
  dossier de données est désormais écrit dans `logs/setup.log` du dossier de données (dans le dossier de réglages de
  Mimvox si le dossier de données est inutilisable), et une installation ou un module qui échoue affiche un bouton
  Ouvrir le journal, pour pouvoir lire la raison.
* **La désinstallation supprime un dossier de données au nom non anglais ou au chemin long :** sous Windows, retirer le
  moteur vocal et ses modèles, ou tout, laissait le dossier de données intact quand son chemin contenait des lettres
  comme le cyrillique (`D:\Мої голоси\дані`) ou dépassait 260 caractères, si bien que des dizaines de gigaoctets
  restaient sur le disque.
* **Mises à jour dans un dossier de données avec `:` dans son chemin :** sous Linux et macOS, l'application ne pouvait
  pas mettre à jour une installation dont le dossier de données a un `:` dans son chemin (comme `~/old:install`) :
  l'installation s'arrêtait aussitôt et l'application n'affichait qu'un échec général. L'application met désormais à
  jour une telle installation comme le fait `setup.sh`.
* **Le système vérifie les chemins :** un fichier, un dossier ou un nom de fichier inutilisable (un dossier là où un
  fichier est attendu, un nom que Windows changerait, par exemple terminé par un point, un chemin trop long pour
  Windows, un dossier qui n'existe pas) est désormais refusé avec une phrase claire, au lieu d'une erreur technique,
  d'un plantage ou d'un fichier enregistré dans un autre dossier.
* **`MIMVOX_FFMPEG` et `MIMVOX_UV` sont stricts :** si l'une est définie et ne désigne aucun ffmpeg ou uv, Mimvox le dit
  et ne démarre pas, au lieu de prendre une autre copie sans rien dire ; les autres réglages de dossiers et de fichiers
  `MIMVOX_*` sont vérifiés de la même façon.
* **Une note d'emplacement d'installation abîmée ouvre l'écran d'accueil :** si `location.toml`, qui note où Mimvox est
  installé, ne peut pas être lu ou désigne un dossier inutilisable, l'app ouvre l'écran d'accueil avec un avertissement
  pour choisir de nouveau l'emplacement d'installation, et l'installation s'arrête, au lieu que les deux prennent le
  dossier par défaut.
* **Les chemins arrivent intacts aux autres programmes:** ffmpeg, uv, le moteur et le gestionnaire de fichiers reçoivent
  un chemin qu'ils lisent comme le même fichier ; vos propres entrées `PATH` et `PYTHONPATH` restent inchangées ;
  déplacer les données, retirer l'environnement et désinstaller fonctionnent dans des dossiers à plus de 260 caractères
  de profondeur. Un dossier dont le nom contient `;` (Windows) ou `:` (Linux, macOS) est refusé par une phrase quand
  vous le choisissez, car les programmes qu'il contient seraient introuvables. Un dossier de données atteint par un lien
  (symlink) se déplace désormais comme les autres, et un déplacement qui échoue laisse Mimvox sur l'ancien dossier.
* **Un disque plein, un fichier occupé ou un dossier de données disparu sont dits clairement :** quand le disque se
  remplit, qu'un autre programme tient un fichier, qu'un dossier est en lecture seule ou que le lecteur du dossier de
  données disparaît pendant que Mimvox travaille, il le dit en une phrase claire au lieu de « Une erreur s'est produite
  », et un résultat, un export ou des sous-titres coupés ne restent pas comme s'ils étaient terminés. L'export en WAV
  sur un disque plein garde le fichier déjà présent, et des réglages qui ne peuvent pas être enregistrés (disque plein,
  lecteur en lecture seule) sont signalés par un avertissement, les anciens réglages restant tels quels.
* **Un déplacement des données arrêté peut être relancé :** un déplacement du dossier de données qui s'arrête, sur un
  disque plein ou parce qu'il a été arrêté, se termine quand vous le relancez, sans laisser de fichier de
  l'environnement coupé ; retirer une partie sur un lecteur en lecture seule se termine par un message au lieu d'une
  erreur technique.
* **Une voix dont la suppression a été arrêtée reste dans la liste :** quand un autre programme tient un fichier d'une
  voix que vous supprimez, la voix reste dans la liste et l'application dit pourquoi, jusqu'à ce qu'elle puisse être
  supprimée.
* **Les fichiers que nomme le moteur sont vérifiés aussi :** un résultat ou un autre fichier d'une réponse du moteur est
  vérifié par le système avant que l'application l'utilise, et un fichier inutilisable est refusé avec une phrase.

## 0.10.5

* **uv 0.13.13 :** les installateurs et `setup.sh` / `setup.cmd` embarquent désormais uv 0.13.13 au lieu de 0.12.18, la
  dernière d'une ancienne série qui coupait encore les chemins avec des espaces dans certains arguments.
* **Emplacement d'installation sous Windows :** un dossier de données dont le chemin est trop long pour Windows (plus de
  80 caractères, chemins longs désactivés) est refusé tout de suite avec une phrase claire, au lieu que l'installation
  échoue à mi-chemin ; les guillemets autour d'un emplacement collé sont retirés, et l'app démarre son moteur même
  depuis un dossier dont le chemin contient `;`.
* **Les longs livres n'épuisent plus la mémoire :** le filigrane inaudible gardait environ 20 MB de mémoire pour chaque
  morceau de voix marqué, si bien qu'un long livre pouvait remplir toute la mémoire de l'ordinateur en quelques heures ;
  sous Windows, le bureau pouvait cesser de répondre. Le filigrane reste maintenant sous 1 GB, quelle que soit la
  longueur du livre.
* **La protection de la mémoire sous Windows ne compte que le fichier d'échange que Windows peut vraiment agrandir :**
  elle supposait qu'un fichier d'échange géré par Windows pouvait atteindre trois fois la RAM, mais Windows l'arrête à
  un huitième de son disque, si bien que la protection pouvait laisser Mimvox utiliser plus de mémoire que l'ordinateur
  n'en avait.

## 0.10.4

* **L'installation fonctionne de nouveau sous Windows :** dans la 0.10.2 et la 0.10.3, l'application installée ne pouvait
  pas installer le moteur vocal ni les modèles de voix sous Windows (« invalid value ... for '--constraints' »).
  L'application transmettait son dossier à l'installation sous la forme longue de Windows `\\?\D:\...`, que
  l'installation transformait en adresse de fichier erronée. Linux et macOS n'étaient pas concernés.
* **La note sur la liste d'attente s'affiche dès le début pour un long livre :** Livre n'affichait la note sur la lecture
  plus rapide dans le cloud qu'une fois la durée de création connue : sur un Mac, et avec les modèles sans estimation de
  vitesse, elle n'apparaissait qu'après le premier chapitre. Tant qu'aucune vitesse n'est connue, elle s'affiche
  désormais quand le livre est long pour toute vitesse que l'ordinateur peut atteindre : plus d'une demi-heure d'audio
  sur un Mac ou le processeur, plus de cinq heures sur une carte graphique. La durée de création n'apparaît toujours
  qu'une fois connue.

## 0.10.3

* **La durée de création d'un livre est de nouveau juste :** la 0.10.2 gardait une seule vitesse mesurée pour toutes les
  façons de lire, si bien qu'après un livre ukrainien lu par HolosTTS, environ 50 fois plus vite que le temps réel, un
  livre anglais lu par OmniVoice affichait des minutes au lieu d'heures. Une vitesse mesurée ne vaut désormais que pour
  le même modèle, la même qualité, la même voix, la même langue et le même nombre de voix ; avec d'autres réglages,
  « Livre » affiche l'estimation d'après la carte graphique jusqu'à ce qu'un chapitre soit lu. Sans chapitre choisi, il
  n'affiche aucune durée.
* **Redémarrage après une mise à jour :** l'entrée de l'AppImage dans le menu pointe vers la nouvelle version dès
  qu'elle est installée, y compris quand la mise à jour s'installe à la fermeture, et l'application redémarrée attend
  que l'ancienne se ferme au lieu de parfois ne pas s'ouvrir.

## 0.10.2

* **L'installation fonctionne dans des dossiers avec des espaces :** l'installation du moteur de parole et des modèles
  de voix échouait avec « File not found » quand Mimvox ou son dossier de données se trouvait dans un chemin contenant
  un espace, comme `D:\Program Files`. Corrigé sous Windows, macOS et Linux.
* **Autres chemins avec des caractères inhabituels :** les photos avec un `%` dans leur nom ou leur dossier
  s'affichent désormais et entrent dans les vidéos ; sous Windows, **Afficher dans le dossier** sélectionne le fichier
  même quand son chemin contient des espaces ou des virgules ; le programme de désinstallation trouve un dossier de
  données avec des lettres hors ASCII, comme `D:\Тарас\mimvox` ; les voix des personnages démarrent aussi depuis ces
  dossiers ; la ligne de l'AppImage dans le menu Linux lance l'application même quand le dossier personnel a un `%`
  dans son nom.
* **Sous Linux, ffmpeg vient de GitHub :** quand ffmpeg n'est pas installé, l'installation télécharge une version
  portable. Le site d'où elle venait ne répondait souvent pas à temps, et cette étape échouait ; l'installation prend
  désormais les mêmes versions que sous Windows.
* **La durée d'une tâche, avant qu'elle commence :** « Livre » affiche le temps nécessaire pour les chapitres choisis,
  d'abord d'après la carte graphique ou le processeur puis, dès qu'un chapitre est lu, d'après la vitesse réelle de
  cet ordinateur. « Parler » l'affiche à côté du nombre de mots au-delà d'une minute de parole, « Entraîner » indique
  combien de temps un entraînement a pris sur cet ordinateur, et « Montage » le donne avant un doublage, d'après les
  résultats précédents.
* **Une liste d'attente pour une licence à paiement unique prévue :** « Livre » (pour un travail de plus de 30
  minutes), « Entraîner » et l'avis « Aucun GPU trouvé » ont une ligne avec **Rejoindre la liste d'attente**, qui
  ouvre une page web ; l'application elle-même n'envoie rien. **Ne plus afficher** masque la ligne définitivement.
  Mimvox reste gratuit.
* **OmniVoice parle six langues de plus :** l'hébreu, le malais, le tagalog, le khmer, le lao et le birman, qui
  fonctionnent donc sans VoxCPM2 ni Chatterbox. Quand VoxCPM2 est installé, « Auto » et « Créer » le choisissent
  toujours pour l'hébreu, le khmer, le lao et le birman, qu'il prononce plus distinctement.
* **Les notes de version suivent aussi le changement de langue :** jusqu'au redémarrage, la fenêtre « Mises à jour »
  affichait les notes dans la langue avec laquelle l'application avait démarré. Les titres du lecteur, les notes
  d'enregistrement, les messages d'installation et d'entraînement et l'erreur sur le port de l'API changent désormais
  eux aussi tout de suite.

## 0.10.1

* **Supprimer le bruit de fond d'une prise enregistrée :** une prise sauvegardée a un sélecteur **Original | Sans
  bruit** à côté de **Écouter**. **Sans bruit** utilise une copie sans le bruit de fond pour l'entraînement, l'extrait
  de référence et « Parler » ; **Original** rétablit l'enregistrement tel quel. Le bruit est supprimé pendant que vous
  enregistrez (DPDFNet2 de Ceva, basé sur DeepFilterNet, un modèle de 10 MB qui tourne sur le processeur), si bien que
  la copie est prête dès que vous arrêtez, même sur un ordinateur sans carte graphique. Si vous changez pendant la
  lecture de la prise, elle continue au même endroit, ce qui permet de comparer facilement les deux. Le composant
  optionnel **Suppression du bruit améliorée**, dans « Réglages » > « Modules », donne des copies plus propres (Inworld
  Voice Isolator), créées la première fois que vous appuyez sur **Sans bruit**. Cette version nécessite une mise à jour
  de l'installation.
  Sous macOS 13, seule la **Suppression du bruit améliorée** fonctionne, car DPDFNet2 exige macOS 14.
* **La parole générée est marquée comme créée par IA :** toute la parole que produisent « Parler », « Livre »,
  « Montage » et « Créer » (y compris via l'API et MCP) porte un filigrane inaudible (Perth de Resemble AI), et ses
  fichiers une étiquette « AI-generated with Mimvox », conservée dans les exports et les vidéos.
* **L'entraînement n'est plus arrêté faute de mémoire quand il en reste beaucoup :** sous Linux, un court blocage, par
  exemple quand un entraînement enregistre sa progression, comptait comme un manque de mémoire même avec la plus grande
  partie de la RAM libre. Mimvox n'arrête désormais un modèle que si l'ordinateur doit en plus relire de la mémoire
  depuis le disque.
* **OmniVoice peut utiliser une nouvelle voix sur des cartes comme la GTX 1650 :** la vérification d'un nouvel extrait
  de référence y échouait, car les poids en demi-précision de Whisper donnent des résultats invalides sur ces cartes.
  Whisper se relance désormais en pleine précision et la garde pour le reste de la session.
* **MCP liste les modèles :** le nouvel outil `list_models` donne chaque modèle de clonage vocal installé avec ses
  langues et les marques vocales qu'il utilise. Les outils pour les livres et pour « Redire » indiquent que les marques
  y fonctionnent aussi, et les outils appellent désormais Redub comme l'application : Edit (« Montage »).
* **Changer la langue de l'application change tous les textes d'un coup :** les cartes d'enregistrement se rechargent
  dans la nouvelle langue, les anciennes lignes d'erreur disparaissent, et les étapes d'installation affichent leur nom
  dans la nouvelle langue.
* **« Auto » revient dans la liste des modèles de « Parler » pour l'ukrainien :** avec HolosTTS installé, la liste
  affichait HolosTTS mais pas « Auto ».
* **Les textes restent à distance des bords :** une partie d'enregistrement avec un titre sur deux lignes a de la place
  au-dessus et en dessous, et le bouton d'export de la carte « Résultats » de « Parler » reste dans la carte dans toutes
  les langues.

## 0.10.0

* **L'application en 15 langues :** un bouton avec un drapeau dans la barre du haut choisit la langue : anglais,
  ukrainien, russe, allemand, français, espagnol, italien, japonais, chinois simplifié, portugais du Brésil, coréen,
  hindi, turc, polonais et indonésien. Au premier lancement, c'est la langue du système qui est choisie. Chaque écran
  la suit : l'installation, « Voix », « Parler », « Livre », « Montage », « Créer », « Réglages », le lecteur,
  les mises à jour, les boîtes de dialogue de fichiers, les messages d'erreur et les propres messages du moteur de
  parole (erreurs, étapes d'installation, notes d'enregistrement, niveaux de lecture et préréglages). Les descriptions
  de « Créer » pour VoxCPM2 restent en anglais, car c'est le modèle qui les lit. Les clients API et MCP gardent
  l'anglais, sauf s'ils demandent une autre langue avec `engine.language`.
* **Les notes de version dans votre langue :** la fenêtre « Mises à jour » et la proposition de mise à jour affichent
  les notes de chaque version dans la langue de l'application.
* **Ligne du menu et demande d'accès au micro traduites :** la ligne de l'application dans le menu Linux et la
  question de macOS pour l'accès au micro suivent la langue du système, dans les mêmes 15 langues.
* **Le README en 15 langues,** chacun avec ses propres boutons de téléchargement ; une barre de langues sous le titre
  permet de passer de l'un à l'autre.
* **Chaque texte tient dans la plus petite fenêtre :** dans les 15 langues à 1040×620, les titres des modes de
  « Montage » passent sur deux lignes au lieu de déborder sur la carte suivante, « Livre » garde ses boutons « Lire le
  livre » et « Pause » en vue (la partie des voix défile), le menu des langues défile au lieu de sortir de la fenêtre,
  le menu d'export affiche toutes ses options pour les photos, et les textes qui étaient coupés par « … » passent
  désormais à la ligne. Un test vérifie chaque écran dans chaque langue à cette taille.
* **Des marques vocales pour tous les modèles :** écrivez `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ou `[hmm]` pour un son,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` ou `[angry]` pour lire le reste de la phrase dans ce style, et `[slow]` ou
  `[fast]` pour son débit. Le bouton **Marques** de « Parler » les insère et indique quels groupes le modèle choisi
  n'utilise pas et quel modèle les utilise ; elles sont surlignées dans le texte, et une ligne en dessous liste les
  marques que le modèle ignore. Les mêmes marques fonctionnent dans « Livre », « Montage », l'API et MCP
  ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Un guide dans « Parler » :** **Fonctionnement des marques**, dans la liste des marques, explique les marques
  vocales, l'accent tonique (`+` avant la voyelle accentuée) et les phonèmes d'OmniVoice, avec un exemple pour
  chacun ; sa flèche ramène à la liste. Le nombre de mots et la durée de la parole sont passés sur la ligne sous la
  zone de texte, et **Ouvrir un fichier texte** est devenu une icône, si bien que la rangée au-dessus du texte tient
  dans toutes les langues.
* **« Parler » remarque un texte dans une autre langue :** quand le texte semble être dans une autre langue que celle
  choisie, une ligne sous **Langue** le signale, et **Changer** choisit la langue du texte.
* **Quatre onglets :** « Voix » (« Enregistrer » et « Entraîner » derrière un sélecteur
  « 1 Enregistrer | 2 Entraîner », la progression de l'entraînement sur l'onglet), « Parler », « Montage »
  (anciennement Redub), « Créer » ; les onglets font la largeur de leur nom dans toutes les langues.
* **Une vidéo se lit dans la barre du lecteur :** son image apparaît en miniature à côté du titre sur chaque écran. Un
  clic l'affiche en grand, où un clic la met en pause ou la reprend ; Échap, un clic à côté ou un autre onglet la remet
  à sa place. Un double-clic (ou le bouton « Plein écran ») n'affiche que l'image sur tout l'écran ; Échap en sort.
* **Le volume dans la barre du lecteur :** un curseur et un bouton pour couper le son ; le niveau est conservé pour
  le prochain lancement.
* **Les messages ne cachent plus les boutons :** un message apparaît désormais sous la barre du haut, alors qu'il
  cachait auparavant « Générer » et les autres boutons en bas d'un écran pendant quelques secondes.
* **« Montage » sans voix :** la ligne qui vous demande d'ajouter une voix passe à la ligne au lieu de glisser sous le
  bouton principal.
* **Le mode « Livre » reste rapide avec les longs livres :** seuls les chapitres proches de la partie visible de la
  liste sont construits, et les chapitres d'un livre lu ne sont plus hachés à nouveau à chaque rafraîchissement. Avec
  un livre de 46 chapitres, un rafraîchissement de « Parler » prend 0.85 ms au lieu de 1.3 à 2.1 ms, et le pointeur
  qui le survole 0.35 ms par image au lieu de 0.5. Les builds de développement compilent leurs dépendances avec
  optimisation, ce qui les rend environ trois fois plus rapides.
* **Un Mac chargé fait tourner les modèles au lieu de les arrêter :** avec beaucoup de programmes ouverts, macOS
  déplace leur mémoire inactive vers le swap pendant le chargement d'un modèle, et Mimvox arrêtait OmniVoice pour
  cela alors que 30% de la RAM était disponible, si bien que rien ne pouvait parler. Un modèle n'est désormais arrêté
  que quand le Mac relit la mémoire placée dans le swap, c'est-à-dire quand il ralentit. Sur un Mac de 24 GB avec
  Chrome, Telegram et Cursor ouverts, OmniVoice parle de nouveau ; à côté d'un programme qui occupe 13 GB, il est
  toujours arrêté en moins d'une seconde.
