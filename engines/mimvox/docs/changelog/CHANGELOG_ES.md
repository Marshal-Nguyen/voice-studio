# Registro de cambios

## Unreleased

* **Se acabó el falso «no hay suficiente RAM libre» en Linux:** un modelo se detenía al cargarse cuando otro programa
  esperaba memoria, aunque hubiera mucha libre. Ahora Mimvox detiene un modelo solo cuando el propio Mimvox espera
  memoria.
* **Qwen3-TTS, un modelo de voz más:** clona tu voz en diez idiomas (alemán, inglés, español, francés, italiano,
  japonés, coreano, portugués, ruso y chino) y en Diseñar crea voces nuevas a partir de tus propias palabras. Si
  también está instalado dots.tts, esas voces hablan los 70 idiomas. Funciona en el modo comercial. Se instala en
  **Ajustes** > **Módulos**.
* **Estilo muestra solo lo que funciona:** Expresividad y Calidad ya no aparecen con un modelo de voz que no los usa.
* **Diseñar lee hasta 30 segundos:** en un texto más largo la voz cambiaba y los modelos añadían sonidos propios.
  Diseñar ahora pide un texto más corto; Hablar lee los textos largos con la voz que guardes.
* **Diseñar con dots.tts lee hasta 12 segundos:** en un texto más largo dots.tts solía detenerse antes del final. Donde
  dots.tts lee el idioma, Diseñar ahora pide un texto de hasta 12 segundos de voz.
* **RX 6700, 6600 y 6500 en Linux:** estas tarjetas ahora ejecutan los modelos en la tarjeta gráfica; la compilación de
  PyTorch para Linux solo trae código para el chip de las RX 6800 y 6900, que las demás RX 6000 también ejecutan. Aún
  sin probar en una de esas tarjetas.

## 0.13.3

* **Las marcas de acento en texto ruso llegan a Chatterbox:** Chatterbox lee todas las letras en minúscula, y una marca
  de acento (un + antes de la vocal tónica o una tilde) le llegaba como mayúscula, así que se perdía. Ahora le llega
  como tilde después de la vocal.
* **Una letra junto a un número:** en ucraniano, ruso y bielorruso, una mayúscula escrita junto a un número (clase 5А,
  casa 12А, Ту-154А) se unía al número y se leía como vocal tónica. Ahora se lee por separado: п'ять А.
* **Las marcas de acento funcionan en más sitios:** un acento escrito como mayúscula (замОк) ahora llega también a
  HolosTTS y Chatterbox, una marca en una palabra en mayúsculas (ЗАМ+ОК) ya no se pierde, y una palabra marcada junto a
  un número conserva la gramática: 5 тр+авня.
* **Los fonemas de OmniVoice se leen bien:** los dígitos de acento en [B EY1 S] se leían como palabras.
* **Turco con Chatterbox:** la ı ya no se convierte en i.
* **Libros en persa y en lenguas de la India:** al importar ya no se eliminan los caracteres de unión invisibles, que
  forman parte de la ortografía.
* **Menos etiquetas en el modo comercial:** un modelo o módulo solo para uso personal aparece en gris y dice por qué al
  pasar el puntero; la etiqueta «Solo para uso personal» a su lado ya no está.
* **Instalar un módulo ya no detiene la app:** el motor de voz sigue funcionando mientras se instala un módulo, así que
  se pueden borrar tomas y generar voz; se reinicia cuando terminan la instalación y el trabajo en curso.
* **Sin segunda oferta de instalación:** tras instalar un módulo, las pantallas ya no ofrecen durante unos segundos
  instalarlo otra vez.
* **Progreso de descarga correcto:** la descarga de un modelo cuenta solo sus propios archivos, así que lo que otros
  programas escriben en el disco ya no la infla, y la barra ya no se queda en el 97 %.

## 0.13.2

* **Texto de licencia de la versión del Mac App Store:** ahora nombra a Vadym Hevlich, que publica Mimvox en el App
  Store, como quien concede allí la licencia. No cambia nada más, ni nada en las demás versiones.

## 0.13.1

* **Diseña voces con VoxCPM2 en muchos más idiomas:** si también está instalado dots.tts, la voz que describes a VoxCPM2
  habla además idiomas como ucraniano, checo y rumano, con la pronunciación de un hablante nativo. Funciona en el modo
  comercial.
* **La lista de idiomas de Diseñar dice más:** muestra con qué claridad se habla cada idioma y si necesita dots.tts. Al
  elegir un idioma que lo necesita o un modelo que no está instalado, Diseñar ofrece instalarlo.
* **dots.tts crea muchos menos audios en silencio:** de vez en cuando devolvía unos segundos de silencio en lugar de una frase.
* **El aviso de la API se ajusta al modo:** al activar la API en el modo comercial, ya no dice que el uso comercial no
  está permitido.
* **Una voz en un solo archivo:** **Guardar en un archivo…** en una voz la guarda, con sus clips de referencia y su
  modelo entrenado, como un archivo `.mimvoice`. En otro ordenador se abre con **Importar modelo de voz…** > **Abrir un
  archivo de voz…**.

## 0.13.0

* **Indicación del acento para el ruso:** con el ruso elegido en **Estilo** > **Idioma**, Hablar y Libro indican cómo
  marcar el acento de una palabra: un + antes de la vocal tónica, como en м+ука.
* **Una marca propia de Mimvox en el sonido:** la voz generada lleva ahora cambios muy pequeños de volumen en lugar de
  la marca de agua Perth de Resemble AI, para que Mimvox pueda reconocer su propia voz. La voz de Chatterbox sigue
  llevando además Perth.
* **Comprobar un archivo:** **Ajustes** > **Comprobar un archivo** busca esa marca en el sonido de un archivo de audio o
  vídeo y dice dónde se oyó. Funciona sin internet. Los archivos hechos con la versión 0.12.3 o anterior no tienen una
  marca que se pueda leer.
* **Una licencia para uso comercial:** el nuevo selector **Personal** / **Comercial**, arriba en la ventana, te permite
  vender lo que haces con una licencia que se compra una sola vez: [licencia
  comercial](https://hevlich.com/mimvox/commercial). El modo comercial atenúa OmniVoice, las voces diseñadas con él y la
  acentuación ucraniana exacta, y pone tu número de licencia en la voz que creas en ese modo. El modo personal sigue
  siendo gratuito. El modo comercial necesita un modelo de voz que permita el uso comercial, por ejemplo ZONOS3-Mini
  (2,7 GB): instala uno antes si solo tienes OmniVoice.
* **La licencia comercial con `mimvox-server`:** `mimvox-server licence` carga una licencia, elige el modo y muestra el
  estado. Si está elegido el modo comercial, el servidor no arranca sin una licencia válida.
* **Una pequeña tarjeta sobre la licencia:** sin licencia, la aplicación la muestra en la esquina como máximo una vez al
  día, de 5 a 10 minutos después del inicio y nunca mientras trabaja. **No volver a mostrar** la quita para siempre.

### Cambios importantes

* **Versiones anteriores:** la ventana de actualizaciones ya no ofrece versiones anteriores a esta. No conocen ni los
  modos Personal y Comercial ni la licencia. Siguen en la [página de versiones](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **ZONOS3-Mini habla con claridad en un Mac:** en Apple Silicon decía casi solo cosas sin sentido y tardaba minutos.
  Ahora funciona allí en el procesador, que para este modelo es varias veces más rápido que la GPU del Mac.
* **Los números, las fechas y las horas se leen bien:** en la mayoría de los idiomas, un número antes de una frase nueva
  se partía en dos («2026. Luego» sonaba como «doscientos dos, 6»), igual que fechas como `28. října` o `28. Oktober`.
  Las fechas (`28.10.2026`), las horas (`17:45`), los números grandes (`1.250.000`) y los intervalos (`10–20`) se leen
  ahora como los dice la gente, en los 39 idiomas en los que Mimvox convierte los números en palabras.
* **Las unidades y abreviaturas checas se leen completas:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` y `ul.` se
  deletreaban o sonaban a ruido. Ahora se leen como palabras en la forma correcta, igual que `2 knihy` («dvě knihy»),
  `do 5 km` y `Karel IV.`.
* **La aplicación en checo:** todas las pantallas, los mensajes del motor de voz, las notas de la versión y el README.
  En un sistema en checo se elige en el primer inicio; la bandera de la barra superior permite cambiar a él.
* **El entrenamiento de la voz usa una GPU Intel también sin git:** la instalación solo podía prepararlo para GPU Intel
  en un ordenador con git; en los demás se ejecutaba en el procesador. En un ordenador con GPU Intel, un Mimvox ya
  instalado pide ejecutar de nuevo la instalación. Cuando la GPU no puede hacer un paso del entrenamiento, sigue el
  procesador. Además, el entrenamiento en una GPU Intel ahora es más rápido y ocupa menos memoria.

## 0.12.2

* **Sin errores falsos mientras se instala un módulo:** cada pestaña decía que el motor no funcionaba y pedía pulsar
  **Reintentar**, aunque ese botón no estaba en la pantalla. Ahora la aplicación dice que la instalación está en curso y
  que el motor se reinicia solo.
* **ZONOS3-Mini dice las frases cortas una sola vez:** una frase de 3 a 5 palabras a menudo se repetía o terminaba en un
  balbuceo, sobre todo con el acento estadounidense nativo.
* **Las marcas de estilo de ZONOS3-Mini funcionan en inglés:** el conversor de acento borraba `[whisper]`, `[shout]`,
  `[sad]`, `[happy]` y `[angry]`. ZONOS3-Mini toma de la muestra solo el timbre de la voz, así que ahora habla sin ese
  conversor, y la opción **Acento** no se muestra para este modelo.
* **Convertir voz funciona con una voz sin entrenar:** convierte un archivo a partir de su muestra corta, con el
  conversor del módulo **Acento nativo**. Una voz entrenada sigue usando su propio modelo y se parece más, así que el
  modo recomienda entrenar y tiene un botón para ello.
* **Los ajustes de la API están traducidos por completo:** el botón junto al puerto (**Aplicar**) y los mensajes sobre
  por qué la API no puede iniciarse seguían en inglés en todos los idiomas.
* **ZONOS3-Mini no se salta nada y grita de verdad:** con algunas voces a veces daba silencio en lugar de una frase, y
  una línea de una o dos palabras a menudo terminaba en balbuceos. Cada marca de estilo suena ahora distinta:
  `[whisper]` es un susurro de verdad, `[sad]` es más grave, lento y bajo, `[happy]` y `[angry]` ya no gritan, y
  `[shout]` sí.
* **Los mensajes sobre una parte que falta dicen qué hacer en la aplicación:** para la traducción, la eliminación de
  música y el acento nativo mencionaban la instalación o sus scripts. Ahora llevan a **Ajustes** > **Módulos**.
* **El acento nativo ocupa la mitad:** el módulo ocupa ahora 1,1 GB en lugar de 2 GB. Usa el conversor de voz de
  Chatterbox en lugar de Seed-VC y comparte su archivo con el módulo **Chatterbox**. Tras la actualización, la
  aplicación pide ejecutar la instalación una vez, y esta borra después el conversor antiguo.
* **ffmpeg se instala de forma fiable:** la instalación en Windows y Linux podía fallar con «HTTP Error 404» mientras se
  reemplazaba en su servidor la compilación más reciente de ffmpeg. Ahora usa una compilación fija, ffmpeg 9.1, y
  comprueba el archivo antes de usarlo.

## 0.12.1

* **La instalación de un modelo ya no parece bloqueada:** en 0.12.0 el progreso se detenía en 1,3 GB mientras la
  descarga continuaba. Ahora la instalación pregunta a los servidores el tamaño real antes de descargar, y la aplicación
  muestra qué modelo se instala. Después de **Cancelar**, el siguiente intento cuenta solo lo que falta.
* **Tamaños reales de los módulos:** el tamaño junto a cada módulo es ahora lo que tu ordenador aún tiene que descargar,
  según los servidores, o lo que se libera al quitar el módulo. Antes la aplicación mostraba números fijos.

## 0.12.0

* **Dos modelos más de clonación de voz:** ZONOS3-Mini (3,7 GB, 43 idiomas) es más rápido que OmniVoice y sigue
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` y `[angry]`. dots.tts (6,6 GB, 52 idiomas) es unas 2 veces más lento. Los
  dos funcionan en la tarjeta gráfica y en el procesador. Se instalan en **Ajustes** > **Módulos**.
* **Mimvox en Docker:** la imagen `ghcr.io/tarpetos/mimvox` ejecuta la API local y el servidor MCP sin ventana, en una
  tarjeta NVIDIA o en el procesador, con los modelos en un volumen.
* **Configurar un servidor sin pantalla:** el paquete de Linux ya se puede configurar desde la terminal, como explica
  [On a server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); antes la configuración se
  detenía porque no encontraba uv. Si se inicia sin pantalla, `mimvox` lo dice en lugar de cerrarse con un error, y
  `mimvox --version` muestra la versión.
* **Actualizaciones para el .deb:** una instalación `.deb` ahora se actualiza como las demás. **Actualizar** en la
  aplicación instala la versión nueva sin contraseña, y `apt upgrade` también la trae. Para ello el paquete añade su
  propio repositorio firmado; la versión que tienes ahora necesita una última instalación manual.
* **Las pestañas cambian al instante:** pasar entre Voz, Hablar, Editar y Diseñar ya no usa un fundido, que era lento y
  brusco en una pantalla 4K.
* **Borrar sin saltos:** después de borrar una voz o una toma en Diseñar, el resto de la lista se desliza a su sitio y
  la siguiente voz de la lista pasa a ser la activa. Los botones de reproducción de las tomas tienen un contorno.
* **MP3, MP4 y otros formatos se abren en un Mac:** Mimvox no encontraba ffmpeg allí, ni siquiera el de Homebrew, y
  rechazaba todo salvo WAV, FLAC, OGG y AIFF. La instalación pone ahora su propia copia, y una aplicación que no la
  tiene pide ejecutar la instalación de nuevo. Al rechazar un archivo se indican los formatos que funcionan en tu
  ordenador ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Mejor traducción en Editar:** Traducir y doblar usa ahora Hy-MT3 (Apache-2.0) en lugar de NLLB-200. Casi nunca se
  salta una frase y es más preciso en la mayoría de los idiomas. La próxima actualización lo descarga (1,4 GB, más 5,1
  GB con la traducción mejorada) y borra los modelos antiguos. El bosnio se traduce como croata.
* **Tres idiomas nuevos:** Mimvox habla guyaratí, oriya y macedonio, con OmniVoice o dots.tts, e incluye textos de
  lectura para grabar una voz en ellos.
* **Todos los idiomas sin OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini y dots.tts hablan entre todos los 70 idiomas.
  [Con qué claridad habla cada modelo cada idioma](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Transcripciones correctas en 19 idiomas más:** el módulo opcional Omnilingual ASR (3,9 GB) transcribe bien
  georgiano, birmano, jemer, lao, hebreo, bengalí, malayalam y otros 12 idiomas en los que Whisper se equivoca: las
  palabras de la muestra de una voz, de la que se copia la voz, y las transcripciones de **Editar**. La aplicación lo
  ofrece donde se elige uno de esos idiomas, y está en **Ajustes** > **Módulos**.
* **La API y los asistentes de IA pueden hacer más:** las herramientas MCP aceptan las opciones de voz de la aplicación
  (calidad, expresividad, fidelidad de la voz, acento estadounidense nativo, acentuación exacta del ucraniano) y el
  modelo y el traductor en `dub_video`, que ahora también dobla archivos de audio. Herramientas nuevas dan a una voz una
  muestra por idioma (`voice_sample`) y añaden capítulos a un libro, los vuelven a leer o cambian sus ajustes
  (`manage_book`); `voice_recordings` quita el ruido de una toma. La API compatible con OpenAI solo lista los modelos
  instalados, acepta las mismas opciones y transcribe voz en `/v1/audio/transcriptions`.
* **Chatterbox termina las frases:** cortaba las frases largas en chino, japonés y coreano.
* **El acento nativo ya no suena más alto que tu grabación:** salía hasta 6 dB más alto y los sonidos más fuertes se
  recortaban.
* **Eliminación de música más limpia:** Editar y las referencias de voz separan ahora la voz y la música con Mel-Band
  RoFormer en lugar de Hybrid Demucs. Tanto la voz como el fondo quedan más limpios. Es más lento: 10 minutos de sonido
  tardan unos 20 segundos en una RTX 4070, y más de 20 minutos sin tarjeta gráfica. La próxima actualización lo descarga
  (0,9 GB) y borra el modelo antiguo.
* **Auto elige el modelo más claro:** en Hablar, Libro y Editar, **Auto** usa el modelo instalado que habla el idioma
  con más claridad según nuestras mediciones, ya no el primero de la lista. Elige un modelo por su nombre para usar
  siempre ese.
* **Filas alineadas en Libro:** la línea sobre dividir capítulos largos y la de la lista de espera quedan ahora
  centradas entre sus separadores.
* **Lista de libros más clara:** un libro detenido antes de leer nada muestra ahora «aún sin leer» en lugar de «0 s», y
  una línea ya no se corta entre un número y su unidad.
* **Calidad y velocidad de cada modelo:** el menú Modelo muestra con qué claridad habla cada modelo el idioma elegido
  (**Buena**, **Regular** o **Floja**) y lo rápido que es, y la lista de idiomas de Hablar y Editar muestra la claridad
  de cada idioma. Deja el puntero sobre una marca para ver qué significa. Todo sale de nuestras mediciones.

## 0.11.1

* **Instalación en openSUSE y otros sistemas Linux que guardan los certificados en un lugar distinto al de Ubuntu:** la
  AppImage descarga los modelos; antes cada descarga fallaba con `FileNotFoundError`.
* **La API local y MCP, al día con la aplicación:** los errores indican su `reason` (como `loading` o `path.denied`), la
  descripción de la API en `/docs` incluye las tarjetas gráficas AMD e Intel, todos los componentes y los ajustes con
  los que se sigue leyendo un libro, y los asistentes de IA conocen todos los métodos del motor.

## 0.11.0

* **La eliminación de ruido mejorada funciona solo en la tarjeta gráfica:** una grabación limpiada mientras se entrenaba
  una voz, o cuando la tarjeta no tenía espacio, iba al Inworld Voice Isolator en el procesador, que tardaba más de lo
  que espera el motor (decenas de minutos por minuto de voz con la compilación de AMD) y fallaba. Ahora esa copia la
  hace la eliminación de ruido integrada, en segundos, y un equipo sin tarjeta gráfica ya no instala este módulo.
* **GPU de AMD en Windows:** las tarjetas Radeon RX 6000 y posteriores ejecutan Mimvox en la GPU en Windows, con la
  compilación ROCm de PyTorch de AMD. Una instalación configurada en el procesador pasa a la tarjeta en la próxima
  actualización.
* **GPU de Intel, nuevo y aún no probado en hardware real:** las tarjetas Intel Arc y los procesadores Core Ultra con
  gráficos Arc ejecutan Mimvox en la GPU en Windows y Linux. Si tienes una, cuéntanos cómo fue en
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **La configuración acepta `--backend cuda|rocm|xpu|cpu`** para una tarjeta que no encuentra por sí misma.
* **Un módulo que se detuvo a medias se instala en el siguiente intento:** si añadir Entrenamiento de voz o Acento
  nativo se detenía mientras se desempaquetaban sus archivos (Cancelar, la app cerrada, un cierre inesperado), cada
  intento posterior fallaba en un segundo y la app solo mostraba «algo salió mal al instalarlo». Ahora la configuración
  termina el módulo sobre lo que quedó.
* **Los módulos se instalan aunque otro git esté primero en el PATH:** en Windows, añadir Entrenamiento de voz o Acento
  nativo fallaba al instante cuando el git de otro programa (como el de devkitPro) estaba antes que Git for Windows en
  el `PATH` y no podía comprobar el certificado de GitHub. Ahora, si git no puede descargar el código fuente del módulo,
  la configuración lo descarga como archivo comprimido.
* **La instalación guarda un registro:** todo lo que escribe la instalación al instalar, actualizar o mover la carpeta
  de datos se guarda ahora en `logs/setup.log` dentro de la carpeta de datos (en la carpeta de ajustes de Mimvox si la
  carpeta de datos no se puede usar), y una instalación o un módulo que falla muestra el botón Abrir el registro, para
  poder leer el motivo.
* **La desinstalación borra una carpeta de datos con nombre no inglés o ruta larga:** en Windows, quitar el motor de voz
  y sus modelos, o todo, dejaba intacta la carpeta de datos cuando su ruta tenía letras como las cirílicas
  (`D:\Мої голоси\дані`) o superaba los 260 caracteres, así que decenas de gigabytes seguían en el disco.
* **Actualizaciones en una carpeta de datos con `:` en la ruta:** en Linux y macOS la app no podía actualizar una
  instalación cuya carpeta de datos tiene un `:` en la ruta (como `~/old:install`): la configuración se detenía al
  instante y la app solo mostraba un fallo general. Ahora la app actualiza esa instalación igual que `setup.sh`.
* **El sistema comprueba las rutas:** un archivo, una carpeta o un nombre de archivo que no se pueden usar (una carpeta
  donde se espera un archivo, un nombre que Windows cambiaría, como uno que termina en punto, una ruta demasiado larga
  para Windows, una carpeta que no existe) se rechazan ahora con una frase clara, en lugar de un error técnico, un
  cierre inesperado o un archivo guardado en otra carpeta.
* **`MIMVOX_FFMPEG` y `MIMVOX_UV` son estrictas:** si una está definida y no indica ningún ffmpeg o uv, Mimvox lo dice y
  no se inicia, en lugar de usar otra copia sin avisar; los demás ajustes de carpetas y archivos `MIMVOX_*` se
  comprueban igual.
* **Una nota dañada del lugar de instalación abre la pantalla de inicio:** si `location.toml`, que anota dónde está
  instalado Mimvox, no se puede leer o indica una carpeta que no se puede usar, la app abre la pantalla de inicio con un
  aviso para elegir de nuevo el lugar de instalación, y la instalación se detiene, en lugar de que ambas usen la carpeta
  predeterminada.
* **Las rutas llegan intactas a otros programas:** ffmpeg, uv, el motor y el gestor de archivos reciben una ruta que
  leen como el mismo archivo; sus propias entradas de `PATH` y `PYTHONPATH` se mantienen sin cambios; mover los datos,
  quitar el entorno y desinstalar funcionan en carpetas de más de 260 caracteres de profundidad. Una carpeta cuyo nombre
  tiene `;` (Windows) o `:` (Linux, macOS) se rechaza con una frase al elegirla, porque los programas que contiene no se
  encontrarían. Una carpeta de datos a la que se llega por un enlace (symlink) ahora se mueve como cualquier otra, y un
  traslado que falla deja a Mimvox usando la carpeta anterior.
* **Un disco lleno, un archivo ocupado o una carpeta de datos perdida se dicen con claridad:** cuando el disco se llena,
  otro programa tiene un archivo abierto, una carpeta es de solo lectura o la unidad de la carpeta de datos desaparece
  mientras Mimvox trabaja, lo dice con una frase clara en lugar de «Algo salió mal», y un resultado, una exportación o
  unos subtítulos cortados no se quedan como si estuvieran terminados. Exportar como WAV en un disco lleno conserva el
  archivo que ya estaba, y si los ajustes no se pueden guardar (disco lleno, unidad de solo lectura) un aviso lo dice y
  los ajustes anteriores se quedan como estaban.
* **Un traslado de datos detenido se puede volver a ejecutar:** si el traslado de la carpeta de datos se detiene, por un
  disco lleno o porque se paró, termina al ejecutarlo de nuevo, sin dejar cortado ningún archivo del entorno; quitar una
  parte en una unidad de solo lectura termina con un mensaje en lugar de un error técnico.
* **Una voz cuyo borrado se detuvo sigue en la lista:** cuando otro programa tiene abierto un archivo de una voz que
  borras, la voz sigue en la lista y la app dice por qué, hasta que se pueda borrar.
* **Los archivos que nombra el motor también se comprueban:** un resultado u otro archivo de una respuesta del motor se
  comprueba con el sistema antes de que la app lo use, y uno que no se puede usar se rechaza con una frase.

## 0.10.5

* **uv 0.13.13:** los instaladores y `setup.sh` / `setup.cmd` traen ahora uv 0.13.13 en lugar de 0.12.18, la última de
  una serie anterior que todavía cortaba las rutas con espacios en algunos argumentos.
* **Ubicación de instalación en Windows:** una carpeta de datos cuya ruta es demasiado larga para Windows (más de 80
  caracteres, con las rutas largas desactivadas) se rechaza al instante con una frase clara, en lugar de que la
  instalación falle a medio camino; se quitan las comillas alrededor de una ubicación pegada, y la app arranca su motor
  también desde una carpeta con `;` en la ruta.
* **Los libros largos ya no agotan la memoria:** la marca de agua inaudible retenía unos 20 MB de memoria por cada
  fragmento de voz que marcaba, así que un libro largo podía llenar toda la memoria del ordenador en pocas horas; en
  Windows el escritorio podía dejar de responder. Ahora la marca de agua se queda por debajo de 1 GB, por largo que sea
  el libro.
* **La protección de memoria en Windows cuenta solo el archivo de paginación que Windows puede ampliar de verdad:**
  suponía que un archivo de paginación administrado por Windows podía llegar al triple de la RAM, pero Windows lo
  detiene en una octava parte de su disco, así que la protección podía dejar que Mimvox usara más memoria de la que
  tenía el ordenador.

## 0.10.4

* **La instalación vuelve a funcionar en Windows:** en 0.10.2 y 0.10.3 la aplicación instalada no podía instalar el
  motor de voz ni los modelos de voz en Windows («invalid value ... for '--constraints'»). La aplicación pasaba su
  carpeta a la instalación en la forma larga de Windows `\\?\D:\...`, que la instalación convertía en una dirección de
  archivo errónea. Linux y macOS no se vieron afectados.
* **El aviso de la lista de espera aparece desde el principio en un libro largo:** Libro mostraba el aviso sobre la
  lectura más rápida en la nube solo cuando ya se conocía el tiempo para crearlo, así que en un Mac, y con los modelos
  sin estimación de velocidad, aparecía solo después del primer capítulo. Mientras no se conoce la velocidad, ahora
  aparece cuando el libro es largo para cualquier velocidad que pueda alcanzar el ordenador: más de media hora de audio
  en un Mac o en el procesador, más de cinco horas en una tarjeta gráfica. El tiempo para crearlo sigue apareciendo solo
  cuando se conoce.

## 0.10.3

* **El tiempo para crear un libro vuelve a ser correcto:** 0.10.2 guardaba una sola velocidad medida para todas las
  formas de leer, así que después de un libro en ucraniano leído por HolosTTS, unas 50 veces más rápido que el tiempo
  real, un libro en inglés leído por OmniVoice mostraba minutos en lugar de horas. Ahora una velocidad medida solo vale
  para el mismo modelo, calidad, voz, idioma y número de voces; con otros ajustes, Libro muestra la estimación según la
  tarjeta gráfica hasta que se lee un capítulo. Si no hay ningún capítulo elegido, no muestra ningún tiempo.
* **Reinicio tras una actualización:** la entrada de la AppImage en el menú apunta a la nueva versión en cuanto se
  instala, también cuando la actualización se instala al cerrar la aplicación, y la aplicación reiniciada espera a que
  se cierre la anterior en lugar de, a veces, no abrirse.

## 0.10.2

* **La instalación funciona en carpetas con espacios:** instalar el motor de voz y los modelos de voz fallaba con
  «File not found» cuando Mimvox o su carpeta de datos estaba en una ruta con un espacio, como `D:\Program Files`.
  Corregido en Windows, macOS y Linux.
* **Otras rutas con caracteres poco habituales:** las fotos con `%` en el nombre o en la carpeta ahora se muestran y
  entran en los vídeos; **Mostrar en la carpeta** en Windows selecciona el archivo aunque su ruta tenga espacios o
  comas; el desinstalador encuentra una carpeta de datos con letras que no son ASCII, como `D:\Тарас\mimvox`; las
  voces de personajes también arrancan desde esas carpetas; la entrada de la AppImage en el menú de Linux abre la
  aplicación aunque la carpeta personal tenga un `%` en el nombre.
* **ffmpeg en Linux se descarga de GitHub:** si ffmpeg no está instalado, la instalación descarga una versión
  portable. El sitio del que venía a menudo no respondía a tiempo y ese paso fallaba; ahora la instalación usa las
  mismas versiones que en Windows.
* **Cuánto tarda un trabajo, antes de empezar:** Libro muestra el tiempo que llevará crear los capítulos elegidos,
  primero según la tarjeta gráfica o el procesador y, en cuanto se ha leído un capítulo, según la velocidad real de
  este ordenador. Hablar lo muestra junto al número de palabras cuando hay más de un minuto de voz, Entrenar indica
  cuánto tardó un entrenamiento en este ordenador y Editar lo da antes de un doblaje a partir de resultados
  anteriores.
* **Una lista de espera para una licencia de pago único prevista:** Libro (para trabajos de más de 30 minutos),
  Entrenar y el aviso «No se encontró ninguna GPU» tienen una línea con **Unirse a la lista de espera**, que abre una
  página web; la aplicación en sí no envía nada. **No volver a mostrar** oculta la línea para siempre. Mimvox sigue
  siendo gratis.
* **OmniVoice habla seis idiomas más:** hebreo, malayo, tagalo, jemer, lao y birmano, que así funcionan sin VoxCPM2 ni
  Chatterbox. Si VoxCPM2 está instalado, Auto y Diseñar siguen eligiéndolo para hebreo, jemer, lao y birmano, porque
  en ellos habla con más claridad.
* **Las notas de la versión también siguen el cambio de idioma:** la ventana Actualizaciones mostraba las notas en el
  idioma con el que se abrió la aplicación hasta reiniciarla. Los títulos del reproductor, las notas de grabación, los
  mensajes de la instalación y del entrenamiento y el error del puerto de la API ahora también cambian al momento.

## 0.10.1

* **Quitar el ruido de fondo de una toma grabada:** una toma guardada tiene un selector **Original | Sin ruido** junto a
  **Escuchar toma**. **Sin ruido** usa una copia sin el ruido de fondo para el entrenamiento, el clip de referencia y
  Hablar; **Original** recupera la grabación sin cambios. El ruido se quita mientras grabas (DPDFNet2 de Ceva, basado en
  DeepFilterNet, un modelo de 10 MB que funciona en el procesador), así que la copia está lista en cuanto paras, incluso
  en un ordenador sin tarjeta gráfica. Si cambias mientras suena la toma, sigue en el mismo punto, así que es fácil
  comparar las dos. El componente opcional **Mejor eliminación de ruido** de Ajustes > Módulos da copias más limpias
  (Inworld Voice Isolator), que se crean la primera vez que pulsas **Sin ruido**. Esta versión necesita una
  actualización de la instalación.
  En macOS 13 solo funciona **Mejor eliminación de ruido**, porque DPDFNet2 necesita macOS 14.
* **La voz generada se marca como creada por IA:** toda la voz que generan Hablar, Libro, Editar y Diseñar (también a
  través de la API y MCP) lleva una marca de agua inaudible (Perth de Resemble AI), y sus archivos, una etiqueta
  «AI-generated with Mimvox» que se conserva en las exportaciones y los vídeos.
* **El entrenamiento ya no se detiene por falta de memoria cuando sobra:** en Linux, una pausa breve, como cuando un
  entrenamiento guarda su progreso, contaba como falta de memoria aunque la mayor parte de la RAM estuviera libre. Ahora
  Mimvox detiene un modelo solo cuando el ordenador además tiene que volver a leer memoria del disco.
* **OmniVoice puede usar una voz nueva en tarjetas como la GTX 1650:** allí fallaba la comprobación de un clip de
  referencia nuevo, porque los pesos de media precisión de Whisper dan resultados no válidos en esas tarjetas. Ahora
  Whisper se vuelve a ejecutar con precisión completa y la mantiene durante el resto de la sesión.
* **MCP enumera los modelos:** la nueva herramienta `list_models` da cada modelo de clonación de voz instalado con sus
  idiomas y las marcas de voz que usa. Las herramientas de libros y de Relocutar indican que las marcas también
  funcionan ahí, y ahora las herramientas llaman a Redub como la aplicación: Edit (Editar).
* **Cambiar el idioma de la aplicación cambia todos los textos a la vez:** las tarjetas de grabación se vuelven a cargar
  en el nuevo idioma, las líneas de error antiguas desaparecen y los pasos de la instalación muestran sus nombres en el
  nuevo idioma.
* **Auto vuelve a estar en la lista de modelos de Hablar para el ucraniano:** con HolosTTS instalado, la lista mostraba
  HolosTTS pero no Auto.
* **Los textos se apartan de los bordes:** una parte de grabación con un título de dos líneas tiene espacio arriba y
  abajo, y el botón de exportar de la tarjeta Resultados de Hablar se queda dentro de la tarjeta en todos los idiomas.

## 0.10.0

* **La aplicación en 15 idiomas:** un botón con una bandera en la barra superior elige el idioma: inglés, ucraniano,
  ruso, alemán, francés, español, italiano, japonés, chino simplificado, portugués de Brasil, coreano, hindi, turco,
  polaco e indonesio. Al primer inicio se elige el idioma del sistema. Todas las pantallas lo siguen: la instalación,
  Voz, Hablar, Libro, Editar, Diseñar, Ajustes, el reproductor, las actualizaciones, los diálogos de archivos, los
  mensajes de error y los propios mensajes del motor de voz (errores, pasos de la instalación, notas de grabación,
  niveles de lectura y preajustes). Las descripciones de Diseñar para VoxCPM2 siguen en inglés, porque las lee el
  modelo. Los clientes de la API y de MCP siguen en inglés salvo que pidan otro idioma con `engine.language`.
* **Notas de la versión en tu idioma:** la ventana Actualizaciones y el aviso de actualización muestran las notas de
  cada versión en el idioma de la aplicación.
* **Entrada del menú y aviso del micrófono traducidos:** la entrada de la aplicación en el menú de Linux y la pregunta
  de macOS para acceder al micrófono siguen el idioma del sistema en los mismos 15 idiomas.
* **El README en 15 idiomas,** cada uno con sus propios botones de descarga; una barra de idiomas bajo el título permite
  pasar de uno a otro.
* **Todos los textos caben en la ventana más pequeña:** en los 15 idiomas a 1040×620, los títulos de los modos de
  Editar pasan a dos líneas en lugar de invadir la tarjeta siguiente, Libro mantiene a la vista sus botones Leer el
  libro y Pausar (la parte de las voces se desplaza), el menú de idiomas se desplaza en lugar de salirse de la ventana,
  el menú de exportación muestra todos sus controles de fotos y los textos que se cortaban con «…» ahora continúan en
  la línea siguiente. Una prueba comprueba cada pantalla en cada idioma a ese tamaño.
* **Marcas de voz para todos los modelos:** escribe `[laugh]`, `[sigh]`, `[oh]`, `[ah]` o `[hmm]` para un sonido,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` o `[angry]` para leer el resto de la frase con ese estilo, y `[slow]` o
  `[fast]` para su velocidad. El botón **Marcas** de Hablar las inserta y dice qué grupos no usa el modelo elegido y
  qué modelo sí; se resaltan en el texto, y una línea debajo enumera las marcas que el modelo omite. Las mismas marcas
  funcionan en Libro, Editar, la API y MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Una guía en Hablar:** **Cómo funcionan las marcas**, en la lista de Marcas, explica las marcas, el acento de las
  palabras (`+` antes de la vocal tónica) y los fonemas de OmniVoice, con un ejemplo de cada uno; su flecha vuelve a la
  lista. El número de palabras y la duración del audio pasaron a la línea bajo el cuadro de texto, y **Abrir archivo de
  texto** se convirtió en un icono, así que la fila sobre el texto cabe en todos los idiomas.
* **Hablar detecta texto en otro idioma:** cuando el texto parece estar en un idioma distinto del elegido, una línea
  bajo **Idioma** lo indica, y **Cambiar** elige el idioma del texto.
* **Cuatro pestañas:** Voz (Grabar y Entrenar tras un selector «1 Grabar | 2 Entrenar», con el progreso del
  entrenamiento en la pestaña), Hablar, Editar (antes Redub), Diseñar; las pestañas son tan anchas como sus nombres en
  todos los idiomas.
* **Un vídeo se reproduce en la barra del reproductor:** su imagen es una miniatura junto al título en todas las
  pantallas. Un clic la muestra en grande, donde un clic pausa o reanuda; Esc, un clic fuera de ella u otra pestaña la
  devuelven a su sitio. Un doble clic (o el botón de pantalla completa) muestra solo la imagen en toda la pantalla; Esc
  sale de ella.
* **Volumen en la barra del reproductor:** un control deslizante y un botón para silenciar; el nivel se guarda para el
  próximo inicio.
* **Los mensajes ya no tapan botones:** ahora un mensaje aparece bajo la barra superior; antes tapaba durante unos
  segundos Generar y los demás botones de la parte inferior de una pantalla.
* **Editar sin voz:** el texto que te pide añadir una voz continúa en la línea siguiente en lugar de meterse bajo el
  botón principal.
* **El modo Libro sigue siendo rápido con libros largos:** solo se construyen los capítulos cercanos a la parte visible
  de la lista, y ya no se vuelve a calcular el hash de los capítulos de un libro leído en cada redibujado. Con un libro
  de 46 capítulos, redibujar Hablar tarda 0,85 ms en lugar de 1,3 a 2,1 ms, y mover el puntero sobre él, 0,35 ms por
  fotograma en lugar de 0,5. Las compilaciones de desarrollo compilan sus dependencias optimizadas, lo que las hace
  unas tres veces más rápidas.
* **Un Mac ocupado ejecuta los modelos en lugar de detenerlos:** con muchos programas abiertos, macOS pasa su memoria
  inactiva a swap mientras se carga un modelo, y Mimvox detenía OmniVoice por ello con el 30% de la RAM disponible, así
  que nada podía hablar. Ahora un modelo solo se detiene cuando el Mac vuelve a leer memoria del swap, que es cuando se
  ralentiza. En un Mac de 24 GB con Chrome, Telegram y Cursor abiertos, OmniVoice vuelve a hablar; junto a un programa
  que mantiene ocupados 13 GB, sigue deteniéndose en menos de un segundo.
