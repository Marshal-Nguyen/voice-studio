<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <strong>🇪🇸 Español</strong> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <a href="README_PT.md">🇧🇷 Português</a> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-es.svg?label=versi%C3%B3n" alt="Última versión"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI del último pull request fusionado"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-es.svg?label=descargas" alt="Descargas"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-es.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-es.svg" alt="sitio web: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Chatea en Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-es-es.svg" alt="Descargar para Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-es-es.svg" alt="Descargar para macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-es-es.svg" alt="Descargar para Linux" height="48"></a>
  </p>
  <p><strong>Clona tu propia voz en tu propio equipo; luego escribe texto en cualquiera de 70 idiomas y escúchalo con tu voz.</strong></p>
</div>

Mimvox es una aplicación de escritorio. Arrastras grabaciones que ya tienes o lees al micrófono un texto breve guiado;
con eso la aplicación puede entrenar un modelo de voz, y a partir de ese momento escribes cualquier texto en uno de 70
idiomas y lo escuchas con tu propia voz. Todo se ejecuta en tu equipo: tus grabaciones, tus modelos de voz y el habla
generada nunca se suben a ninguna parte.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: instalación, una voz a partir de tus grabaciones o de una lectura, entrenamiento, habla, un audiolibro y doblaje con tu propia voz" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Tutorial de Mimvox en YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Vídeo sobre la licencia comercial de Mimvox en YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">En este vídeo recorreremos toda la app: la instalación, grabar una voz, el entrenamiento, hablar, los audiolibros, el doblaje y el diseño de voces nuevas.</td>
    <td valign="top">Este vídeo trata de ganar dinero con Mimvox: algunas ideas y lo que te aporta la licencia comercial.</td>
  </tr>
</table>

## Apoya Mimvox

Mimvox es gratis para uso personal: sin anuncios, sin cuenta, sin telemetría. Lo desarrollo solo, a tiempo completo, y
llevo seis meses buscando trabajo. Si Mimvox te resulta útil, una donación me ayuda a seguir trabajando en él.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

También estoy abierto a ofertas de trabajo: Rust, Python y ML de voz. Si tu equipo busca gente, escríbeme en
[X](https://x.com/hevlichtaras).

## Plataformas y hardware

Dónde funciona Mimvox y con qué hace los cálculos. La voz, el entrenamiento y Editar se ejecutan en la GPU cuando
hay una compatible; sin ella se ejecutan en el procesador, lo que funciona pero es varias veces más lento (entrenar
una voz lleva muchas horas).

| Sistema | GPU NVIDIA | GPU AMD (RX 6000 y posteriores) | GPU Intel (Arc, Core Ultra; no probado en Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Sí** (CUDA) | **Sí** (ROCm) | **Sí** (XPU) | Sí, lento |
| **Linux** x64 | **Sí** (CUDA) | **Sí** (ROCm) | **Sí** (XPU) | Sí, lento |

| Sistema | Apple Silicon (M1 y posteriores) | Intel |
| --- | --- | --- |
| **macOS** | **Sí** (MPS) | No |

Las tarjetas AMD en Windows y las GPU Intel son novedad en la 0.11.0. Los gráficos Intel se probaron en Windows con una Arc 140V (voz y entrenamiento), pero aún no en Linux: si tienes uno allí, cuéntanos cómo fue en [#233](https://github.com/tarpetos/mimvox/issues/233). Los gráficos Intel más antiguos (Iris Xe, UHD) usan el procesador.

Los Mac con Intel no son compatibles: las compilaciones oficiales de PyTorch para ellos se quedaron en la 2.2, y el
motor de voz necesita la 2.11 o posterior. No se compila para Windows ni Linux en ARM64 (portátiles con Snapdragon,
placas ARM): PyTorch no es compatible con sus GPU, así que todo se ejecutaría en el procesador, y nadie lo ha probado.

- **Instaladores:** `setup.exe` para Windows, `.AppImage` y `.deb` para Linux (todos x64) y un `.dmg` para macOS en
  Apple Silicon; cada [versión](https://github.com/tarpetos/mimvox/releases/latest) los incluye todos.
- **Memoria de video:** se recomiendan 8 GB o más; con 12 GB funcionan todos los modelos.
- **Lo que ocupa cada modelo:** el pico de un modelo en funcionamiento, medido en una RTX 4070 (Linux) con un texto de
  145 palabras o una grabación de 60 s; las entradas más largas ocupan un poco más, y Windows reserva parte de la
  tarjeta para el escritorio. Estas cifras son solo orientativas: Mimvox no comprueba nada con ellas. Cada modelo
  prueba primero la tarjeta gráfica y luego el procesador; el que no cabe en la memoria libre en ese momento se
  descarga, y la aplicación indica qué modelo no pudo ejecutarse y qué faltó. Cuándo se queda corta la RAM lo decide
  el sistema operativo (Linux: su presión de memoria; Windows: el desalojo de memoria en uso y su límite de
  confirmación), así que lo mismo vale para cualquier hardware.

  | Modelo | Memoria gráfica | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB con el acento nativo) | 3,1 GB; 6,4-7,5 GB en el procesador |
  | VoxCPM2 | 6,1 GB | 10,9 GB mientras se carga, también con tarjeta |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (ucraniano) | 1,2 GB (1,9 GB en una GTX 1650) | 2,1 GB |
  | Whisper (Editar, comprobaciones de voz) | 2,4 GB | 2,2 GB; 5,1 GB en el procesador |
  | Traducción (Editar) | 5,6 GB; 1,8 GB con el modelo más pequeño | 5,2 GB; 2,0 GB en el procesador |
  | Eliminación de música | 2,0 GB | 1,6 GB; 2,5 GB en el procesador |
  | Entrenamiento de voz | 5,8 GB (lotes más pequeños si la tarjeta tiene menos) | 2,6 GB |
  | Ajuste de voz (RVC) | 1,9 GB | 2,1 GB |
  | Voces de personajes (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Así, un portátil con una tarjeta de 4 GB y 8 GB de RAM habla con Chatterbox (y con HolosTTS en ucraniano); OmniVoice
  no cabe ahí (Windows le da a un programa unos 3,1 GB de una tarjeta así).
- **Lo que se ha probado:** Windows 11 con una NVIDIA RTX 4070 (a diario), Windows 11 y Arch Linux con una AMD RX 9070
  XT, macOS en un MacBook Pro con M5 Pro. Todo lo demás se compila, pero está menos probado: los informes son
  bienvenidos.

## Consentimiento y aspectos legales: lee esto primero

> **Clona solo tu propia voz o una voz cuyo dueño te haya dado permiso explícito.** La clonación de voz puede usarse
> para engañar a la gente. Este proyecto existe para que puedas tener una copia sintética de *tu propia* voz. Nunca
> debe usarse para imitar a otra persona sin su permiso.

- **Tu propia voz o un permiso explícito.** Grábate solo a ti, o a una persona que haya aceptado claramente (a ser
  posible por escrito) que se la clone y el uso que vas a dar al resultado. Nunca uses una grabación sacada de una
  llamada, un video, un pódcast ni de ninguna otra fuente de la voz de otra persona.
- **Nada de suplantación, fraude ni engaño.** No uses el habla generada para hacerte pasar por otra persona, para
  engañar a la gente (estafas telefónicas, mensajes de voz falsos, recomendaciones falsas), para acosar, difamar o
  inducir a error a nadie, para burlar la identificación por voz ni para producir contenido ilegal en el lugar donde
  vives tú o quien lo escucha. Si publicas habla generada, indica que es sintética cuando la ley o la decencia lo
  esperen.
- **Uso no comercial, salvo que tengas una licencia.** Mimvox es gratis para uso personal y no comercial. Para trabajos
  remunerados hay una [licencia comercial](https://hevlich.com/mimvox/commercial). Cubre lo que haces en el modo
  comercial, que deja fuera el modelo de voz OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), por sus datos de
  entrenamiento), las voces diseñadas con él y la acentuación ucraniana exacta. Por eso allí necesitas otro modelo de
  voz, por ejemplo ZONOS3-Mini (2,7 GB).
- **Cumple la ley de tu país.** Las normas sobre datos biométricos, derechos sobre la voz, deepfakes y medios
  sintéticos varían según el país y el estado. Solo tú decides cómo usas la aplicación y eres responsable de
  cumplirlas.
- **No es asesoramiento legal.** El texto completo está en [DISCLAIMER.md](../../DISCLAIMER.md). Las licencias de
  terceros figuran en [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Escucha

Muestras sin entrenamiento: una grabación corta de una persona y, después, un texto que nunca dijo, en el mismo
idioma. Generadas por Mimvox en una sola RTX 4070. Tu propia voz se parece todavía más tras el entrenamiento (RVC).

| | Clip | Texto |
| --- | --- | --- |
| Inglés: Referencia | [reference.mp3](../../docs/samples/reference.mp3) | Cinco frases cortas de CMU ARCTIC unidas en un solo clip: unos 13 segundos de voz, el resto son pausas |
| Inglés | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ucraniano: Referencia | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ucraniano | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Alemán: Referencia | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Alemán | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

La referencia en inglés es de [CMU ARCTIC](http://festvox.org/cmu_arctic/); las de ucraniano y alemán son de
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0) y solo se cambió su volumen.
Las grabaciones de CMU ARCTIC tienen Copyright (c) 2003 Carnegie Mellon University; su licencia está en
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). El clip de referencia está
modificado (cinco grabaciones unidas con pausas cortas).

## Funciones

| Función | Descripción |
| --- | --- |
| **Una voz a partir de grabaciones que ya tienes** | Arrastra a **Voz** > **Grabar** audio o video de una sola persona (una nota de voz, un pódcast, un video): sin lectura y sin preajuste. La aplicación pregunta de quién es la voz (una voz nueva o más grabaciones de la seleccionada), limpia y une los archivos, y la voz habla al instante; con tres minutos o más también se puede entrenar. |
| **Preajustes de grabación guiada** | O lee el texto en pantalla: **Rápido** (alrededor de 1 minuto, se puede usar al instante sin entrenamiento), **Estándar** (unos 6-7 minutos, entrena un modelo de timbre, la configuración validada) o **Pro** (unos 15-20 minutos, la máxima similitud), con textos de lectura escritos para cada uno de los 70 idiomas que hablan los modelos de voz. Una parte cada vez, con letra grande, una sola tecla para empezar y parar, guardado automático y avance automático. |
| **Tu propio texto** | ¿Prefieres leer otra cosa? Pega tu texto y la aplicación lo analiza: número de palabras, tiempo de lectura estimado, **cobertura de fonemas** (qué sonidos del idioma cubre tu texto y cuáles faltan) y un veredicto (demasiado corto, zero-shot, entrenable, excelente). Después divide el texto en partes de unos 60-90 segundos. |
| **Comprobaciones de calidad de la grabación** | Cada toma se comprueba al momento: duración, nivel de pico, saturación, sonoridad, ruido de fondo, relación señal/ruido y silencio. Recibes un veredicto claro (bien, aviso, mal) con consejos como «Demasiado bajo: habla más cerca del micrófono», para que vuelvas a grabar antes de entrenar, no después. |
| **Eliminación del ruido de fondo** | Un ventilador, un zumbido, la calle o gente hablando cerca se quitan mientras grabas (DPDFNet2, en el procesador, sin necesidad de tarjeta gráfica). Cada toma tiene un selector **Original \| Sin ruido**, así que eliges cuál entrena la voz y pasa a ser el clip de referencia. El componente opcional **Mejor eliminación de ruido** (Inworld Voice Isolator) da copias más limpias. |
| **Entrenamiento con un clic** | Pulsa **Iniciar el entrenamiento** en **Voz** > **Entrenar**. La aplicación prepara el conjunto de datos, extrae las características, entrena el modelo de timbre, construye su índice, muestra el progreso y un tiempo estimado, y se puede cancelar. El número de épocas se elige según la duración de tu grabación. |
| **Generación rápida en streaming** | Escribe texto en inglés, ucraniano u otro idioma compatible y pulsa **Hablar**. El texto largo se divide en segmentos y cada uno se reproduce en cuanto está listo, mientras el resto se sigue generando. Los modelos siguen cargados mientras trabajas, así que la segunda frase sale mucho más rápido que la primera. |
| **Marcas de voz** | Escribe `[laugh]`, `[sigh]`, `[oh]`, `[ah]` o `[hmm]` para un sonido, `[whisper]`, `[shout]`, `[sad]`, `[happy]` o `[angry]` para el estilo del resto de una frase, y `[slow]` o `[fast]` para su velocidad. El botón **Marcas** de Hablar las inserta, las resalta y dice cuáles usa el modelo elegido. Las mismas marcas funcionan en Libro, Editar, la API y MCP. |
| **La aplicación en tu idioma** | Todas las pantallas, los mensajes del motor de voz y las notas de la versión están en inglés, ucraniano, ruso, alemán, francés, español, italiano, japonés, chino simplificado, portugués de Brasil, coreano, hindi, turco, polaco, indonesio y checo. La bandera de la barra superior cambia el idioma; al primer inicio se elige el del sistema. |
| **Ligero en reposo, seguro con la memoria llena** | Los modelos se cargan cuando se necesitan y liberan la memoria tras 10 minutos de inactividad: Mimvox en reposo ocupa unos 0,3 GB de RAM y nada en la tarjeta gráfica. Cada proceso de modelo está limitado a la memoria libre, así que una generación que no cabe se detiene con un mensaje claro; no puede dejar al equipo sin memoria. |
| **Audiolibros** | Abre un libro (EPUB, DOCX, ODT, FB2, PDF con texto, TXT en cualquier codificación, Markdown, HTML, RTF, subtítulos) y el modo **Libro** lo lee con tu voz, un archivo por capítulo (WAV, MP3, ...; opcionalmente un solo M4B con marcas de capítulo). Los capítulos se detectan a partir de la estructura del libro y se pueden marcar, renombrar, dividir o unir. Frases completas, pausas que siguen la puntuación y todos los capítulos nivelados a la misma sonoridad. Pausa y reanuda cuando quieras, incluso después de cerrar la aplicación; el progreso muestra el capítulo, el tiempo restante y la velocidad. Los archivos de texto cortos se abren directamente en Hablar. **Una, dos o tres voces:** un modelo de lenguaje local (Gemma 4, opcional) detecta quién dice cada línea, y el narrador, los hombres y las mujeres leen con sus propias voces, la tuya o voces generadas para el libro. |
| **Acento inglés nativo** | Una voz grabada en ucraniano (o en cualquier otro idioma) hablaría inglés con tu acento. **Nativo (estadounidense)**, la opción predeterminada cuando el clip de referencia no está en inglés, hace que un hablante nativo de EE. UU. del corpus público CMU ARCTIC diga el texto y luego le da tu timbre: sin ningún entrenamiento, a partir de tu clip de referencia (conversión de voz zero-shot de Chatterbox, que añade la instalación), o, una vez entrenada la voz, con tu propio modelo de voz a tu tono, lo que se parece más a ti. También en Traducir y doblar y en Volver a locutar en inglés, dentro de Editar. |
| **Dobla un video sin perder la música** | Arrastra un video a **Editar** y la aplicación lo traduce y lo dobla (o lo vuelve a locutar, o convierte la voz) con tu voz, y después escribe una copia del video con la nueva voz: la música y los efectos de sonido originales se separan de la voz antigua y se mantienen bajo la tuya, con el balance original, y la imagen se copia sin recodificar. O guarda solo el audio. |
| **Historial y exportación** | Cada resultado se guarda como un archivo en el formato que elijas (WAV por defecto, o MP3, FLAC, OGG, Opus, M4A, AIFF). Vuelve a reproducirlo o expórtalo a otro formato. |
| **Varias voces** | Ten más de una voz (por ejemplo, «Estudio» e «Informal»), renómbralas o elimínalas, y mira cuántos datos tiene cada una. |
| **Importa un modelo RVC** | ¿Ya tienes un modelo RVC o de Applio (`.pth`, `.index` opcional) de tu propia voz, o de alguien que dio su consentimiento? **Importar modelo de voz…** lo convierte, junto con un clip corto y limpio, en una voz entrenada, sin entrenar nada. |
| **Dos controles deslizantes** | **Expresividad** y **Similitud de voz**. Los valores predeterminados validados ya están configurados; no necesitas tocar nada más. |
| **API local y MCP** | Activa **Ajustes** > **API** y otros programas usarán Mimvox por HTTP: endpoints de voz y transcripción compatibles con OpenAI, todos los métodos del motor, el progreso en directo y una referencia interactiva en `/docs`. `mimvox-mcp` permite que Claude y otros asistentes de IA hablen con tu voz y lean libros. `mimvox-server` lo ejecuta todo sin la ventana. Consulta [API local y MCP](#api-local-y-mcp). |
| **Privado por diseño** | Sin cuenta, sin nube, sin telemetría. La instalación descarga los modelos una sola vez; después, la aplicación funciona sin conexión. La única solicitud que hace por su cuenta es comprobar si hay una versión nueva al iniciarse (se puede desactivar). Una excepción: con una licencia comercial, la aplicación consulta el servidor de licencias cuando se activa el modo comercial, cuando se carga o se traslada una licencia y cuando se inicia en ese modo. Envía el archivo de licencia (con tu nombre y tu número de licencia), un identificador aleatorio del ordenador, la versión de la aplicación y si quieres trasladar la licencia. |
| **Marcado como creado por IA** | Toda la voz que genera Mimvox lleva una marca en el sonido, y sus archivos, una etiqueta «AI-generated with Mimvox», así que la voz creada con él se puede distinguir de una grabación real. **Ajustes** > **Comprobar un archivo** la busca en un archivo de audio o vídeo. |
| **Acento tónico exacto en ucraniano** | Un componente opcional (1,9 GB) lee el ucraniano a partir de fonemas con el acento marcado: un diccionario y la gramática de la oración deciden cada palabra, y eso es lo que se pronuncia (HolosTTS). Sin él, el ucraniano lo habla OmniVoice como antes. |
| **Más modelos de clonación de voz** | Cinco componentes opcionales añaden otros modelos para elegir en Hablar y en Libro: VoxCPM2 (6,6 GB, 30 idiomas, el que más se parece a tu voz en otro idioma), Chatterbox (4 GB, 23 idiomas, muy parecido a tu voz en inglés), ZONOS3-Mini (2,7 GB, 43 idiomas, puede susurrar, gritar y sonar triste, alegre o enfadado), dots.tts (5,9 GB, 53 idiomas) y Qwen3-TTS (8,9 GB, 10 idiomas, también crea voces nuevas a partir de una descripción). VoxCPM2 es unas 7 veces más lento que OmniVoice, Chatterbox y Qwen3-TTS unas 3 veces y dots.tts unas 2 veces; ZONOS3-Mini es más rápido que OmniVoice. |
| **Actualizaciones desde la propia aplicación** | Cuando hay una versión nueva aparece un aviso: **Actualizar** la descarga, comprueba su firma y la instala cuando cierras la aplicación o pulsas **Reiniciar ahora** (Windows, macOS, AppImage; con un `.deb` recibes un enlace a la página de descarga). La versión que aparece en la cabecera abre la ventana **Actualizaciones**: cada versión con sus notas, **Buscar actualizaciones** y cualquier versión para instalar, también las anteriores. |

---

## Cómo funciona

```
 tu grabación ──► clip de referencia (15-30 s) ──┐
                                                 ▼
 texto escrito ──► OmniVoice (TTS zero-shot, 70 idiomas, habla como tú a partir del clip de referencia)
                                                 │  voz a 24 kHz
                                                 ▼
                     modelo de timbre RVC entrenado con tu grabación (Applio)
                                                 │  40 kHz, remuestreado a 44,1 kHz
                                                 ▼
                                         habla con tu voz
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) es un modelo de texto a voz zero-shot. A partir de un
   clip de referencia corto tuyo dice cualquier texto, en 70 idiomas, con una voz parecida. Eso por sí solo es el
   preajuste *Rápido*: sin ningún entrenamiento. Sustituyó a IndexTTS-2.5 (solo inglés y otros cuatro idiomas): con
   el mismo texto en inglés y la misma voz, era igual de claro, se parecía más al hablante y era unas cuatro veces más
   rápido con menos de la mitad de memoria.
2. **RVC** (Retrieval-based Voice Conversion, entrenado con [Applio](https://github.com/IAHispano/Applio)) se entrena
   después con tu grabación más larga. Convierte el habla zero-shot para que su timbre se acerque más al tuyo. Medido
   con una puntuación de similitud de hablante (ECAPA), RVC sube un párrafo en inglés de unos 0,81 a unos 0,94, donde
   0,93 es la puntuación de tus propias grabaciones reales comparadas entre sí. En idiomas distintos del que usaste al
   grabar, el índice RVC se aplica con menos intensidad para que las palabras sigan siendo claras. Detalles:
   [docs/performance.md](../../docs/performance.md).
3. **Un motor persistente.** La aplicación inicia una vez un motor en Python (un proceso hijo). El motor carga
   OmniVoice, y el worker de RVC para una voz entrenada, la primera vez que se necesitan y los mantiene en la memoria
   de la GPU mientras trabajas, así que el primer sonido de una frase llega en unos 1-3 s; tras 10 minutos de
   inactividad liberan la memoria y la siguiente frase los vuelve a cargar (unos 10 s). La aplicación y el motor se
   comunican con líneas JSON por stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **La aplicación** está escrita en Rust sobre [Rune](https://github.com/anomalyco/rune), con captura de micrófono y
   reproducción mediante `cpal` y `hound`. La interfaz nunca se bloquea ni hace sondeos: los mensajes del motor y el
   audio llegan como eventos.

Más: [docs/architecture.md](../../docs/architecture.md).

---

## Requisitos

| | |
| --- | --- |
| **GPU** | **Se recomienda una GPU NVIDIA con 8 GB de VRAM o más** (Windows y Linux). Se desarrolló y midió en una RTX 4070 con 12 GB. Lo que ocupa cada modelo está en [Plataformas y hardware](#plataformas-y-hardware). |
| **GPU AMD** | **Menos probado que NVIDIA; nuevo en Windows.** Una tarjeta Radeon compatible con las compilaciones ROCm de PyTorch (RX 6000 o posterior), con 8 GB de VRAM o más. La instalación la detecta e instala las compilaciones ROCm de PyTorch; no hace falta instalar ROCm por separado. En Linux tu usuario necesita acceso a `/dev/kfd` (los grupos `render` y `video`); probado en una RX 9070 XT. En Windows mantén actualizado el controlador de AMD. |
| **GPU Intel** | **Probado en Windows, aún no en Linux.** Una tarjeta Intel Arc (serie A o B) o un procesador Core Ultra con gráficos Arc, en Windows o Linux. La instalación la detecta e instala las compilaciones XPU de PyTorch. Mantén actualizado el controlador gráfico de Intel; en Linux la instalación indica el paquete de Level Zero que hay que instalar cuando falta. RVC (entrenamiento de voz y voces entrenadas) también funciona en la GPU, y cualquier parte que no pueda usar la tarjeta Intel pasa al procesador y la aplicación lo indica. |
| **macOS** | Apple Silicon mediante MPS, validado en un MacBook Pro con M5 Pro. Los Mac con Intel no son compatibles. |
| **Solo procesador** | Funciona, pero despacio: una frase corta tarda unos 1-4 minutos. Unos 12 GB de RAM para OmniVoice y 16 GB para VoxCPM2 (orientativo, consulta la tabla); con 8 GB habla Chatterbox; ZONOS3-Mini es aquí el más rápido, con unos 0,6 s de cálculo por segundo de voz en un procesador de escritorio (consulta [Plataformas y hardware](#plataformas-y-hardware)). |
| **Espacio en disco** | **De 13 a 70 GB** (con una tarjeta AMD en Linux, de 22 a 88 GB), según lo que instales: unos 13 GB para el motor de voz y un modelo de voz, 70 GB con todo, más ~0,1 GB por voz. La pantalla de instalación muestra cada parte con su tamaño. La instalación pregunta dónde instalar (por defecto: la carpeta local de datos de aplicaciones) y necesita ese espacio más 4 GB libres (`--force` omite la comprobación); `setup --move-to <dir>` mueve una instalación existente. El `runtime/index-tts` de una instalación anterior (IndexTTS, ~19 GB) ya no se usa: la instalación ofrece borrarlo (`--remove-indextts`). |
| **Micrófono** | Cualquier micrófono decente; sirven unos auriculares con micrófono o un micrófono de mesa a 15-20 cm de la boca. Consulta la [guía de grabación](../../docs/recording-guide.md). |
| **Red** | Se necesita una vez, durante la instalación, para descargar las herramientas de compilación, el entorno de ejecución y los modelos (varios GB desde Hugging Face). |
| **Idioma** | Voz en 70 idiomas (el idioma del texto es un ajuste). Puedes grabar en inglés; para conseguir el acento más natural en otro idioma, ayuda un clip de referencia corto en ese idioma. |

---

## Inicio rápido

1. Descarga el instalador para tu sistema desde la
   [última versión](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, o `.deb` para Debian y Ubuntu); Windows y Linux en x64.
2. Inicia Mimvox, elige qué instalar y pulsa **Iniciar instalación**. La aplicación instala por sí sola el motor de
   voz y los modelos, con una lista de progreso en su ventana: unos 13 GB para la voz con un modelo de clonación,
   unos 33 GB si añades también el entrenamiento de voz, la traducción, el acento nativo y la eliminación de música.
   Un componente que dejes fuera se instala más tarde con un clic, en la pantalla que lo necesita.
3. Arrastra a **Voz** > **Grabar** grabaciones que ya tengas, o elige un preajuste (o pega tu propio texto) y léelo.
   Empieza a escribir; **Voz** > **Entrenar** da una copia más fiel de la voz.

La [guía de uso](../../docs/usage.md#1-install-and-first-start) cubre los detalles (los avisos de los instaladores sin
firmar en el primer inicio, la ubicación de la instalación, las actualizaciones).

### Desde el código fuente

Para trabajar en el propio Mimvox:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

El script de instalación también instala las herramientas con las que se compila la aplicación (Rust, un compilador
de C/C++), crea los dos entornos de Python (el motor de voz y Applio), descarga los modelos y escribe `runtime.toml`.
Se puede volver a ejecutar en cualquier momento; omite lo que ya está hecho.

## Uso

La [guía de uso](../../docs/usage.md) recorre toda la aplicación paso a paso: la instalación y la carpeta de datos, la
grabación (preajustes, tu propio texto, micrófono, importación de archivos), las voces y los clips de referencia, el
entrenamiento con pausa y reanudación, hablar en otros idiomas, Editar (traducir y doblar un video, convertir, volver
a locutar), consejos de calidad y solución de problemas.

## API local y MCP

Otros programas y asistentes de IA también pueden usar Mimvox, en este equipo o en tu red local. Ambos están
desactivados hasta que los activas, y todo sigue ejecutándose en tu equipo.

- **API HTTP local:** endpoints de voz y transcripción compatibles con OpenAI (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), todos los métodos del motor mediante `POST /rpc` (voces, síntesis de voz,
  audiolibros, Editar, entrenamiento), el progreso en directo mediante `GET /events` (Server-Sent Events) y la subida y
  descarga de archivos mediante `/files`.
- **Servidor MCP:** `mimvox-mcp` permite que Claude Desktop, Claude Code y otros clientes de Model Context Protocol
  muestren tus voces, digan un texto y devuelvan el audio, lean un documento como audiolibro, lo pausen y lo reanuden,
  sigan trabajos largos, muevan archivos hacia y desde la API y llamen a cualquier método del motor.

**Actívalo.** Pulsa el botón de estado de arriba a la derecha (*Listo*) para abrir **Ajustes**, despliega **API**
y pulsa **Activar API**: la aplicación la sirve en `http://127.0.0.1:8765` mientras está abierta. Sin la ventana,
ejecuta `mimvox-server` en su lugar (se instala junto a la aplicación: `mimvox-server.exe` en la carpeta de
instalación en Windows, `/usr/bin/mimvox-server` desde el `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` en macOS,
o `./Mimvox.AppImage serve`). Solo se ejecuta un motor por carpeta de datos, así que cierra antes la aplicación.

**Docker.** `ghcr.io/tarpetos/mimvox` ejecuta la API y el servidor MCP sin ventana; consulta la [guía de
uso](../../docs/usage.md#in-docker).

**Token y red.** Los programas de este equipo no necesitan token salvo que **Exigir token** esté activado; las páginas
web de un navegador nunca entran sin él. **Red local** hace que la API sea accesible desde otros equipos y siempre
necesita el token, enviado como `Authorization: Bearer <token>`. Ajustes lo muestra y lo copia;
`mimvox-server token show` lo imprime.

**Documentación.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) es una referencia interactiva de cada
endpoint y método del motor, donde puedes probarlos; `/openapi.json` es lo mismo como archivo OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "¡Hola! Esta es mi propia voz."}' \
  -o hello.mp3
```

Las bibliotecas cliente de OpenAI funcionan con la URL base `http://127.0.0.1:8765/v1` y el token como clave de API
(cualquier clave mientras no se exija token). `voice` es el nombre o el id de una voz; `response_format` puede ser
`mp3`, `wav`, `flac`, `opus`, `aac` o `pcm`.

**MCP.** Con la API activada, añade `mimvox-mcp` a tu asistente. Claude Desktop (Settings, Developer, **Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

En macOS el comando es `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, desde el `.deb` `/usr/bin/mimvox-mcp`,
y con la AppImage, su propia ruta con `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`. En este
equipo, `mimvox-mcp` encuentra el token por sí solo; para otro equipo, pasa `--url http://<address>:8765` y el token
en `MIMVOX_API_TOKEN`. Después pide, por ejemplo, «Lee este párrafo con mi voz y guárdalo como MP3».

La [guía de uso](../../docs/usage.md#settings-the-local-api) tiene los detalles: cada ajuste, configuraciones para cada
sistema, el servidor sin interfaz y las herramientas MCP. Las mismas normas de consentimiento y de licencia se aplican a
todo lo que se haga a través de ellos.

## Compilación

Los instaladores de la aplicación de escritorio se crean con los scripts de `scripts/build/`, uno por sistema
operativo (los archivos se llaman `build-*.sh` y `build-*.ps1`); el resultado va a `dist/`. Lee la cabecera de cada
script para ver sus opciones. La configuración de empaquetado es `crates/desktop/Packager.toml` y los iconos están en
`tools/release/icons/`.

Los modelos son grandes y tienen sus propias licencias, así que la instalación los descarga en el equipo de cada
usuario en lugar de incluirlos; consulta [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Estructura del proyecto

```
crates/desktop/        aplicación de escritorio en Rust, el binario mimvox (interfaz Rune, micrófono y reproducción)
  src/audio/           captura y reproducción (cpal, hound)
  src/ui/              pantallas: bienvenida, grabar, entrenar, voces, hablar (con su modo Libro, book.rs), doblaje
crates/engine-client/  cliente del proceso del motor y tipos del protocolo (compartidos por la aplicación y el servidor)
crates/api/            API HTTP local sobre el protocolo del motor (la sirve la aplicación desde Ajustes, o mimvox-server)
crates/server/         mimvox-server: la API HTTP sin la ventana
crates/mcp/            mimvox-mcp: un servidor MCP para asistentes de IA, cliente de la API HTTP
engine/                motor en Python (mimvox_engine), se ejecuta en el virtualenv del motor
  src/mimvox_engine/
    server.py          servidor de líneas JSON
    tts.py, rvc.py     pipeline de generación y cliente RVC (rvc_worker.py se ejecuta en el venv de Applio)
    textimport.py      de documentos a texto limpio y capítulos (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audiolibros: el trabajo de libro reanudable; segmentación, pausas y niveles para la narración
    backends/          modelo de voz: worker de OmniVoice, normalización del texto (números, abreviaturas)
    dataset/           comprobaciones de grabación, análisis del texto, gestión del conjunto de datos
    training/          controlador del entrenamiento RVC
presets/<lang>/        los textos de lectura guiada (Rápido, Estándar, Pro) por idioma: en uk de fr es pl ro
tools/setup/           setup.py (lo ejecuta la aplicación en el primer inicio, y setup.sh / setup.cmd para desarrolladores)
tools/release/         iconos y utilidades de publicación
scripts/build/         compilación de instaladores por sistema operativo
docs/                  arquitectura, guía de grabación, rendimiento, capturas de pantalla
```

Dónde se guardan tus datos (voces, conjuntos de datos, modelos entrenados, audio generado) se describe en
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Capturas de pantalla

<!-- Las capturas de pantalla se generan a partir de la aplicación real en la compilación de la interfaz; consulta docs/screenshots/. -->

| Voz > Grabar | Voz > Entrenar |
| --- | --- |
| ![Grabando una parte del preajuste Estándar](../../docs/screenshots/record.png) | ![Progreso del entrenamiento](../../docs/screenshots/train.png) |

| Hablar | Voces |
| --- | --- |
| ![Escribir texto y reproducirlo con tu voz](../../docs/screenshots/speak.png) | ![Tus voces](../../docs/screenshots/voices.png) |

| Libro | Libro a tres voces |
| --- | --- |
| ![Convertir un libro en audiolibro, capítulo a capítulo](../../docs/screenshots/book.png) | ![Una voz para el narrador, otra para los hombres y otra para las mujeres; a los hablantes los detecta un modelo local](../../docs/screenshots/book-voices.png) |

| Editar | Video con subtítulos |
| --- | --- |
| ![Un video doblado al inglés con tu voz](../../docs/screenshots/redub.png) | ![Subtítulos sobre tus fotos, cada uno a partir de su propio momento](../../docs/screenshots/redub-subtitles.png) |

| Diseño | Tomas de Diseño |
| --- | --- |
| ![Crear una voz nueva a partir del género, la edad, el tono y el acento](../../docs/screenshots/design.png) | ![Tomas de voces nuevas; una se guarda como voz](../../docs/screenshots/design-takes.png) |

| Exportar como video | Ajustes |
| --- | --- |
| ![Exportar como: un video con subtítulos sobre fotos](../../docs/screenshots/usage-export-video.png) | ![Ajustes: los componentes opcionales del motor de voz](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Ajustes: la API local para scripts y asistentes de IA](../../docs/screenshots/usage-settings-api.png) | |

---

## Solución de problemas

| Problema | Qué hacer |
| --- | --- |
| **La descarga de un modelo se detiene por tiempo de espera agotado o por un error de conexión con Hugging Face.** Los archivos de los modelos son grandes (varios GB). | Vuelve a ejecutar la instalación: las descargas se reanudan y los archivos ya terminados se omiten. Si tu conexión con huggingface.co es lenta o está filtrada, define `HF_ENDPOINT` con un espejo, o `HF_HUB_DOWNLOAD_TIMEOUT=120` para un tiempo de espera más largo, y vuelve a intentarlo. |
| **«No hay suficiente memoria de GPU libre» o «no hay suficiente memoria libre (RAM)».** Mimvox da a cada modelo solo la memoria que está libre y detiene un trabajo que no cabe en lugar de dejar que el equipo se quede sin memoria. | Cierra otros programas que usen la tarjeta gráfica o mucha memoria (juegos, video, navegadores con aceleración por hardware, otros modelos) y vuelve a intentarlo. 8 GB de memoria de video es el mínimo práctico; con 12 GB se va holgado. No entrenes mientras generas. |
| **«... no se puede ejecutar ahora: no hay suficiente RAM libre / la tarjeta gráfica no tiene suficiente memoria libre».** Un modelo no cupo en la memoria libre en ese momento (por otros programas, o porque el modelo es demasiado grande para este equipo); se descargó y no se detuvo nada más. El mensaje indica el modelo y cuánta memoria había libre. | Cierra los programas que usen la tarjeta gráfica o mucha memoria y vuelve a intentarlo, o elige otro modelo en el menú Modelo (Chatterbox funciona con una tarjeta de 4 GB o con 8 GB de RAM). |
| **La primera frase tarda mucho.** | La primera frase carga los modelos (solo RVC tarda unos 16 s en frío frente a 1,7 s en caliente). Las frases siguientes son mucho más rápidas. Tras 10 minutos sin uso, los modelos liberan la memoria, así que la primera frase después de una pausa los vuelve a cargar (unos 10 s). |
| **Mi grabación está «demasiado baja».** | Coloca el micrófono a 15-20 cm de la boca, sube el nivel de entrada en la configuración de sonido del sistema y vuelve a grabar. Evita los micrófonos del portátil, que quedan lejos de ti. |
| **Mi grabación tiene «saturación» o está «demasiado alta».** | Aleja el micrófono, baja el nivel de entrada y no hables directamente hacia él (colócalo un poco de lado para evitar las oclusivas). Vuelve a grabar esa parte. |
| **La voz tiene acento extranjero en otro idioma.** | OmniVoice traslada el acento del clip de referencia al idioma de destino: una referencia en inglés da un ucraniano con un ligero matiz inglés. Pon en la carpeta de la voz un clip de 7-12 s en el que hables ese idioma, como `reference_<lang>.wav` (por ejemplo, `reference_uk.wav`); se usará para ese idioma. Para el inglés también existe **Acento: Nativo (estadounidense)** (no requiere entrenamiento; consulta la guía de uso). |
| **«Nativo (estadounidense)» aparece en gris para una voz sin entrenar.** | El conversor de voz zero-shot (Chatterbox) no está instalado. Cierra la aplicación y vuelve a ejecutar la instalación (añade unos 1,1 GB), o entrena la voz. |
| **La voz suena como un galimatías o en el idioma equivocado.** | Comprueba que el ajuste de idioma coincide con el texto. En un idioma en el que no grabaste, mantén *Similitud de voz* en un valor moderado: un índice RVC alto arrastra los sonidos hacia el idioma de tu grabación (en ese caso el motor ya lo limita a 0.3). |
| **Algunos fragmentos diminutos avisan de que el extractor de tono (rmvpe) ha recurrido a la CPU durante el entrenamiento.** | Es inofensivo. Unos pocos fragmentos muy cortos no pueden ejecutarse en la GPU y se procesan en la CPU. |
| **La exportación a MP3 suena mal o falla.** | RVC produce audio a 40 kHz, que MP3 no puede almacenar. La aplicación primero lo remuestrea a 44,1 kHz; si exportas por tu cuenta, haz lo mismo. |
| **El resultado no se parece lo suficiente a mí.** | Usa el preajuste **Estándar** o **Pro** (el preajuste Rápido es solo zero-shot), mantén la misma sala y el mismo micrófono en todas las partes y sube *Similitud de voz*. Consulta la [guía de grabación](../../docs/recording-guide.md). |

¿Otra cosa? Pregunta en [Discussions](https://github.com/tarpetos/mimvox/discussions) o en [Discord](https://discord.gg/Vkcd8dRpQe), o [abre un issue](https://github.com/tarpetos/mimvox/issues/new/choose) si es un error.

---

## Documentación

| Página | Qué cubre |
| --- | --- |
| [Guía de uso](../../docs/usage.md) | Cada pantalla paso a paso, Ajustes, la API local y MCP, solución de problemas |
| [Arquitectura](../../docs/architecture.md) | Aplicación, motor y worker de RVC, organización de los datos, resumen del protocolo |
| [Guía de grabación](../../docs/recording-guide.md) | Micrófono, sala, distancia, niveles, preajustes, cuántos datos necesitas |
| [Rendimiento](../../docs/performance.md) | Velocidad medida, tiempo de entrenamiento y puntuaciones de similitud |
| [Protocolo del motor](../../docs/protocol/README.md) | El protocolo aplicación <-> motor |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Consentimiento y responsabilidad |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | La licencia para trabajos remunerados |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licencias del software y de los modelos utilizados |
| [CHANGELOG.md](../../CHANGELOG.md) | Qué ha cambiado |

## Licencia

Copyright 2026 [tarpetos](https://github.com/tarpetos). Todos los derechos reservados, salvo los que concede la
licencia.

El código fuente está disponible bajo la [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): puedes usarlo,
modificarlo y compartirlo con cualquier fin **no comercial** (uso personal, estudio, investigación, proyectos por
afición y uso por parte de organizaciones benéficas, escuelas e instituciones públicas). **El trabajo remunerado con la
aplicación requiere la [licencia comercial](../../COMMERCIAL-LICENSE.md)**: 29 $ + IVA una sola vez, sin caducidad, [a
la venta aquí](https://hevlich.com/mimvox/commercial). No cubre el uso comercial del código fuente; para eso, pregunta
al autor. Las contribuciones se aceptan en los términos de [CONTRIBUTING.md](../../CONTRIBUTING.md).

Los componentes de terceros y los modelos que descarga la instalación conservan sus propias licencias: consulta
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Uso responsable: [DISCLAIMER.md](../../DISCLAIMER.md).
Preguntas e informes de errores: abre un issue en la página de GitHub del proyecto.
