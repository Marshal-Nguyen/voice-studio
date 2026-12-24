<div align="center">
  <img src="../../tools/release/icons/icon_256x256.png" alt="Mimvox" width="160" height="160">
  <h1>Mimvox</h1>
  <p><sub><a href="../../README.md">🇺🇸 English</a> · <a href="README_UK.md">🇺🇦 Українська</a> · <a href="README_RU.md">🇷🇺 Русский</a> · <a href="README_DE.md">🇩🇪 Deutsch</a> · <a href="README_FR.md">🇫🇷 Français</a> · <a href="README_ES.md">🇪🇸 Español</a> · <a href="README_IT.md">🇮🇹 Italiano</a> · <a href="README_JA.md">🇯🇵 日本語</a><br><a href="README_CN.md">🇨🇳 简体中文</a> · <strong>🇧🇷 Português</strong> · <a href="README_KO.md">🇰🇷 한국어</a> · <a href="README_HI.md">🇮🇳 हिन्दी</a> · <a href="README_TR.md">🇹🇷 Türkçe</a> · <a href="README_PL.md">🇵🇱 Polski</a> · <a href="README_ID.md">🇮🇩 Bahasa Indonesia</a> · <a href="README_CS.md">🇨🇿 Čeština</a></sub></p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="https://tarpetos.github.io/mimvox/badges/release-pt.svg?label=vers%C3%A3o" alt="Última versão"></a>
    <a href="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml"><img src="https://github.com/tarpetos/mimvox/actions/workflows/merged.yml/badge.svg?branch=master" alt="CI do último pull request mesclado"></a>
    <a href="https://github.com/tarpetos/mimvox/releases"><img src="https://tarpetos.github.io/mimvox/badges/downloads-pt.svg?label=downloads" alt="Downloads"></a>
    <a href="https://github.com/sponsors/tarpetos"><img src="https://tarpetos.github.io/mimvox/badges/sponsor-pt.svg?label=sponsor" alt="Sponsor"></a>
    <a href="https://hevlich.com/mimvox/"><img src="../badges/website-pt.svg" alt="site: hevlich.com/mimvox"></a>
    <a href="https://discord.gg/Vkcd8dRpQe"><img src="../badges/discord.svg" alt="Converse no Discord"></a>
  </p>
  <p>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/windows-pt-br.svg" alt="Baixar para Windows" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/macos-pt-br.svg" alt="Baixar para macOS" height="48"></a>
    <a href="https://github.com/tarpetos/mimvox/releases/latest"><img src="../../docs/badges/linux-pt-br.svg" alt="Baixar para Linux" height="48"></a>
  </p>
  <p><strong>Clone a sua própria voz no seu próprio computador; depois digite um texto em qualquer um dos 70 idiomas e ouça-o na sua voz.</strong></p>
</div>

O Mimvox é um aplicativo para desktop. Você arrasta gravações que já tem ou lê um pequeno texto guiado no microfone; a
partir disso o aplicativo pode treinar um modelo de voz e, dali em diante, você digita qualquer texto em um dos 70
idiomas e o ouve falado na sua própria voz. Tudo roda no seu computador: suas gravações, seus modelos de voz e a fala
gerada nunca são enviados para lugar nenhum.

<p align="center">
  <img src="../../docs/media/demo.gif" alt="Mimvox: instalação, uma voz a partir das suas gravações ou de uma leitura, treinamento, fala, um audiolivro e dublagem na sua própria voz" width="880">
</p>

<table>
  <tr>
    <td width="50%"><a href="https://www.youtube.com/watch?v=0MXfSNpmuOc"><img src="../../docs/media/tutorial.jpg" alt="Tutorial do Mimvox no YouTube" width="100%"></a></td>
    <td width="50%"><a href="https://www.youtube.com/watch?v=xR_IM0XNotM"><img src="../../docs/media/licence-video.jpg" alt="Vídeo sobre a licença comercial do Mimvox no YouTube" width="100%"></a></td>
  </tr>
  <tr>
    <td valign="top">Neste vídeo, vamos passar pelo aplicativo inteiro: instalação, gravação de voz, treinamento, fala, audiolivros, dublagem e criação de vozes novas.</td>
    <td valign="top">Este vídeo é sobre ganhar dinheiro com o Mimvox: algumas ideias e o que a licença comercial faz por você.</td>
  </tr>
</table>

## Apoie o Mimvox

O Mimvox é gratuito para uso pessoal: sem anúncios, sem conta, sem telemetria. Desenvolvo-o sozinho, em tempo integral,
e procuro emprego há seis meses. Se o Mimvox lhe é útil, uma doação ajuda-me a continuar a trabalhar nele.

<a href="https://github.com/sponsors/tarpetos"><img src="../badges/github-sponsors.svg" alt="GitHub Sponsors" height="28"></a>
<a href="https://patreon.com/tarpetos"><img src="../badges/patreon.svg" alt="Patreon" height="28"></a>
<a href="https://ko-fi.com/tarpetos"><img src="../badges/ko-fi.svg" alt="Ko-fi" height="28"></a>

Também estou aberto a propostas de trabalho: Rust, Python e ML de fala. Se a sua equipa está a contratar, escreva-me no
[X](https://x.com/hevlichtaras).

## Plataformas e hardware

Onde o Mimvox roda e em que ele faz os cálculos. A fala, o treinamento e Editar rodam na GPU quando há uma
compatível; sem ela, rodam no processador, o que funciona, mas é várias vezes mais lento (treinar uma voz leva muitas
horas).

| Sistema | GPU NVIDIA | GPU AMD (RX 6000 e posteriores) | GPU Intel (Arc, Core Ultra; não testado no Linux) | CPU |
| --- | --- | --- | --- | --- |
| **Windows** x64 | **Sim** (CUDA) | **Sim** (ROCm) | **Sim** (XPU) | Sim, lento |
| **Linux** x64 | **Sim** (CUDA) | **Sim** (ROCm) | **Sim** (XPU) | Sim, lento |

| Sistema | Apple Silicon (M1 e posteriores) | Intel |
| --- | --- | --- |
| **macOS** | **Sim** (MPS) | Não |

Placas AMD no Windows e GPUs Intel são novidade na 0.11.0. Os gráficos Intel foram testados no Windows com uma Arc 140V (fala e treinamento de voz), mas ainda não no Linux: se você tem um no Linux, conte como foi em [#233](https://github.com/tarpetos/mimvox/issues/233). Gráficos Intel mais antigos (Iris Xe, UHD) usam o processador.

Macs com Intel não são suportados: os builds oficiais do PyTorch para eles pararam na 2.2, e o motor de fala precisa
da 2.11 ou mais recente. Windows e Linux em ARM64 (notebooks com Snapdragon, placas ARM) não têm build: as GPUs deles
não são suportadas pelo PyTorch, então tudo rodaria no processador, e ninguém testou.

- **Instaladores:** `setup.exe` para Windows, `.AppImage` e `.deb` para Linux (todos x64) e um `.dmg` para macOS com
  Apple Silicon; toda [versão](https://github.com/tarpetos/mimvox/releases/latest) traz todos eles.
- **Memória de vídeo:** recomenda-se 8 GB ou mais; com 12 GB todos os modelos rodam.
- **Quanto cada modelo ocupa:** o pico de um modelo em funcionamento, medido em uma RTX 4070 (Linux) com um texto de
  145 palavras ou uma gravação de 60 s; entradas mais longas ocupam um pouco mais, e o Windows reserva parte da placa
  para a área de trabalho. Esses números servem só de referência: o Mimvox não verifica nada com base neles. Cada
  modelo tenta primeiro a placa de vídeo e depois o processador; o que não cabe no que está livre naquele momento é
  descarregado, e o aplicativo informa qual modelo não pôde rodar e o que faltou. Quando a RAM fica curta é o sistema
  operacional que decide (Linux: a pressão de memória; Windows: a remoção de memória em uso e o limite de
  confirmação), então o mesmo vale para qualquer hardware.

  | Modelo | Memória de vídeo | RAM |
  | --- | --- | --- |
  | OmniVoice | 4,5 GB (5,7 GB com o sotaque nativo) | 3,1 GB; 6,4-7,5 GB no processador |
  | VoxCPM2 | 6,1 GB | 10,9 GB durante o carregamento, mesmo com placa |
  | Chatterbox | 3,2 GB | 5,1 GB |
  | ZONOS3-Mini | 3,0 GB | 3,1 GB |
  | dots.tts | 7,2 GB | 6,4 GB |
  | Qwen3-TTS | 6,4 GB | 6,0 GB |
  | HolosTTS (ucraniano) | 1,2 GB (1,9 GB em uma GTX 1650) | 2,1 GB |
  | Whisper (Editar, verificações de voz) | 2,4 GB | 2,2 GB; 5,1 GB no processador |
  | Tradução (Editar) | 5,6 GB; 1,8 GB com o modelo menor | 5,2 GB; 2,0 GB no processador |
  | Remoção de música | 2,0 GB | 1,6 GB; 2,5 GB no processador |
  | Treinamento de voz | 5,8 GB (lotes menores quando a placa tem menos) | 2,6 GB |
  | Ajuste de voz (RVC) | 1,9 GB | 2,1 GB |
  | Vozes de personagens (Gemma 4 12B) | 7,3 GB | 6,9 GB |

  Assim, um notebook com uma placa de 4 GB e 8 GB de RAM fala com o Chatterbox (e com o HolosTTS em ucraniano); o
  OmniVoice não cabe ali (o Windows dá a um programa cerca de 3,1 GB de uma placa assim).
- **O que foi testado:** Windows 11 com uma NVIDIA RTX 4070 (no dia a dia), Windows 11 e Arch Linux com uma AMD RX 9070
  XT, macOS em um MacBook Pro com M5 Pro. Todo o resto tem build, mas foi menos testado: relatos são bem-vindos.

## Consentimento e questões legais: leia isto primeiro

> **Clone apenas a sua própria voz ou uma voz cujo dono tenha dado a você permissão explícita.** A clonagem de voz
> pode ser usada para enganar pessoas. Este projeto existe para que você possa ter uma cópia sintética da *sua própria*
> voz. Ele nunca deve ser usado para imitar outra pessoa sem a permissão dela.

- **Sua própria voz ou permissão explícita.** Grave apenas a si mesmo ou uma pessoa que tenha concordado claramente
  (de preferência por escrito) em ser clonada e com a forma como você vai usar o resultado. Nunca use uma gravação
  tirada de uma ligação, um vídeo, um podcast ou qualquer outra fonte da voz de outra pessoa.
- **Nada de falsificação de identidade, fraude ou engano.** Não use a fala gerada para se passar por outra pessoa,
  para enganar pessoas (golpes por telefone, mensagens de voz falsas, recomendações falsas), para assediar, difamar ou
  induzir alguém ao erro, para burlar a identificação por voz ou para produzir conteúdo ilegal onde você ou quem ouve
  vive. Se publicar fala gerada, informe que ela é sintética quando a lei ou o bom senso exigirem.
- **Uso não comercial, a menos que você tenha uma licença.** O Mimvox é gratuito para uso pessoal e não comercial. Para
  trabalho pago existe uma [licença comercial](https://hevlich.com/mimvox/commercial). Ela cobre o que você cria no modo
  comercial, que deixa de fora o modelo de voz OmniVoice ([CC BY-NC
  4.0](../../THIRD_PARTY_NOTICES.md#omnivoice-code-apache-20-model-weights-cc-by-nc-40), por causa dos dados de
  treinamento), as vozes inventadas com ele em “Design” e o acento tônico ucraniano exato. Por isso, nele você precisa
  de outro modelo de voz, por exemplo o ZONOS3-Mini (2,7 GB).
- **Siga a lei do seu país.** As regras sobre dados biométricos, direitos sobre a voz, deepfakes e mídia sintética
  variam de país para país e de estado para estado. Só você decide como usa o aplicativo e é responsável por
  cumpri-las.
- **Isto não é aconselhamento jurídico.** O texto completo está em [DISCLAIMER.md](../../DISCLAIMER.md). As licenças de
  terceiros estão listadas em [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Ouça

Amostras sem treinamento: uma gravação curta de uma pessoa e, em seguida, um texto que ela nunca disse, no mesmo
idioma. Geradas pelo Mimvox em uma única RTX 4070. A sua própria voz fica ainda mais parecida depois do treinamento
(RVC).

| | Clipe | Texto |
| --- | --- | --- |
| Inglês: Referência | [reference.mp3](../../docs/samples/reference.mp3) | Cinco frases curtas do CMU ARCTIC unidas em um único clipe: cerca de 13 segundos de fala, o resto são pausas |
| Inglês | [sample_en.mp3](../../docs/samples/sample_en.mp3) | "Hello! This voice was cloned from about twelve seconds of speech, and everything you hear was generated on one home computer, with no cloud at all." |
| Ucraniano: Referência | [reference_uk.mp3](../../docs/samples/reference_uk.mp3) | "Допоміжні мови — це штучні або створені мови для сприяння комунікації між народами, які в іншому випадку мали б труднощі у спілкуванні." |
| Ucraniano | [sample_uk.mp3](../../docs/samples/sample_uk.mp3) | "Привіт! Цей голос клоновано з кількох секунд мовлення. Усе, що ви чуєте, згенеровано на звичайному домашньому комп'ютері, без жодної хмари." |
| Alemão: Referência | [reference_de.mp3](../../docs/samples/reference_de.mp3) | "Sportler können der Meinung sein, ein Produkt zu bevorzugen, auch wenn es keine wirklichen Vorteile bietet." |
| Alemão | [sample_de.mp3](../../docs/samples/sample_de.mp3) | "Hallo! Diese Stimme wurde aus wenigen Sekunden Sprache geklont, und alles, was Sie hören, wurde auf einem ganz normalen Computer erzeugt." |

A referência em inglês é do [CMU ARCTIC](http://festvox.org/cmu_arctic/); as de ucraniano e alemão são do
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0), só com o volume alterado.
As gravações do CMU ARCTIC têm Copyright (c) 2003 Carnegie Mellon University; a licença delas está em
[docs/samples/CMU_ARCTIC_COPYING.txt](../../docs/samples/CMU_ARCTIC_COPYING.txt). O clipe de referência foi
modificado (cinco gravações unidas com pausas curtas).

## Recursos

| Recurso | Descrição |
| --- | --- |
| **Uma voz a partir de gravações que você já tem** | Arraste para **Voz** > **Gravar** áudio ou vídeo de uma única pessoa (uma mensagem de voz, um podcast, um vídeo): sem leitura e sem predefinição. O aplicativo pergunta de quem é a voz (uma voz nova ou mais gravações da voz selecionada), limpa e une os arquivos, e a voz já fala na hora; com três minutos ou mais, ela também pode ser treinada. |
| **Predefinições de gravação guiada** | Ou leia o texto na tela: **Rápido** (cerca de 1 minuto, pode ser usado na hora, sem treinamento), **Padrão** (cerca de 6-7 minutos, treina um modelo de timbre, a configuração validada) ou **Pro** (cerca de 15-20 minutos, a maior semelhança), com textos de leitura escritos para cada um dos 70 idiomas que os modelos de fala falam. Uma parte por vez, com letras grandes, uma única tecla para começar e parar, salvamento automático e avanço automático. |
| **Seu próprio texto** | Prefere ler outra coisa? Cole o seu texto e o aplicativo o analisa: contagem de palavras, tempo estimado de leitura, **cobertura de fonemas** (quais sons do idioma o seu texto cobre e quais faltam) e um veredito (curto demais, zero-shot, treinável, ótimo). Depois, ele divide o texto em partes de cerca de 60-90 segundos. |
| **Verificação da qualidade da gravação** | Cada take é verificado na hora: duração, nível de pico, clipping, volume percebido, ruído de fundo, relação sinal-ruído e silêncio. Você recebe um veredito simples (ok, atenção, ruim) com dicas como “Baixo demais: fale mais perto do microfone”, para regravar antes do treinamento, e não depois. |
| **Remoção do ruído de fundo** | Um ventilador, um zumbido, a rua ou pessoas conversando por perto são removidos enquanto você grava (DPDFNet2, no processador, sem precisar de placa de vídeo). Cada take tem um seletor **Original \| Sem ruído**, para você escolher qual deles treina a voz e vira o clipe de referência. O componente opcional **Remoção de ruído melhor** (Inworld Voice Isolator) gera cópias mais limpas. |
| **Treinamento com um clique** | Clique em **Iniciar treinamento** em **Voz** > **Treinar**. O aplicativo prepara o conjunto de dados, extrai as características, treina o modelo de timbre, constrói o índice dele, mostra o progresso e um tempo estimado, e pode ser cancelado. O número de épocas é escolhido de acordo com a duração da sua gravação. |
| **Geração rápida em streaming** | Digite um texto em inglês, ucraniano ou outro idioma suportado e clique em **Falar**. Textos longos são divididos em segmentos, e cada segmento toca assim que fica pronto, enquanto o restante ainda está sendo gerado. Os modelos ficam carregados enquanto você trabalha, então a segunda frase sai muito mais rápido que a primeira. |
| **Marcas de fala** | Escreva `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ou `[hmm]` para um som, `[whisper]`, `[shout]`, `[sad]`, `[happy]` ou `[angry]` para o estilo do resto de uma frase, e `[slow]` ou `[fast]` para a velocidade. O botão **Marcas** em Falar as insere, as destaca e diz quais o modelo escolhido usa. As mesmas marcas funcionam em Livro, Editar, na API e no MCP. |
| **O aplicativo no seu idioma** | Todas as telas, as mensagens do motor de fala e as notas da versão estão em inglês, ucraniano, russo, alemão, francês, espanhol, italiano, japonês, chinês simplificado, português do Brasil, coreano, hindi, turco, polonês, indonésio e tcheco. A bandeira na barra superior troca o idioma; na primeira vez que é aberto, o aplicativo usa o do sistema. |
| **Leve quando ocioso, seguro quando a memória acaba** | Os modelos são carregados quando necessário e liberam a memória após 10 minutos ociosos: o Mimvox ocioso ocupa cerca de 0,3 GB de RAM e nada na placa de vídeo. Cada processo de modelo fica limitado à memória livre, então uma geração que não cabe para com uma mensagem simples; ela não consegue esgotar a memória do computador. |
| **Audiolivros** | Abra um livro (EPUB, DOCX, ODT, FB2, PDF com texto, TXT em qualquer codificação, Markdown, HTML, RTF, legendas) e o modo **Livro** o lê na sua voz, um arquivo por capítulo (WAV, MP3, ...; opcionalmente um único M4B com marcadores de capítulo). Os capítulos são identificados pela estrutura do livro e podem ser marcados, renomeados, divididos ou unidos. Frases inteiras, pausas que seguem a pontuação e todos os capítulos nivelados no mesmo volume. Pause e retome quando quiser, mesmo depois de fechar o aplicativo; o progresso mostra o capítulo, o tempo restante e a velocidade. Arquivos de texto curtos abrem direto em Falar. **Uma, duas ou três vozes:** um modelo de linguagem local (Gemma 4, opcional) descobre quem diz cada fala, e o narrador, os homens e as mulheres leem com as próprias vozes, a sua ou vozes geradas para o livro. |
| **Sotaque nativo em inglês** | Uma voz gravada em ucraniano (ou em qualquer outro idioma) falaria inglês com o seu sotaque. **Nativo (americano)**, o padrão quando o clipe de referência não está em inglês, faz um falante nativo dos EUA do corpus público CMU ARCTIC dizer o texto e depois aplica o seu timbre: sem nenhum treinamento, a partir do seu clipe de referência (conversão de voz zero-shot do Chatterbox, que a instalação adiciona), ou, depois que a voz for treinada, com o seu próprio modelo de voz no seu tom, o que fica mais parecido com você. Também em Traduzir e dublar e em Falar de novo em inglês, em Editar. |
| **Dublagem de vídeo com a música preservada** | Arraste um vídeo para **Editar** e o aplicativo o traduz e dubla (ou fala de novo, ou converte a voz) na sua voz e depois grava uma cópia do vídeo com a nova voz: a música e os efeitos sonoros originais são separados da voz antiga e mantidos por baixo da sua, no equilíbrio original, e a imagem é copiada sem recodificação. Ou salve só o áudio. |
| **Histórico e exportação** | Cada resultado é salvo como um arquivo no formato que você escolher (WAV por padrão, ou MP3, FLAC, OGG, Opus, M4A, AIFF). Ouça de novo ou exporte para outro formato. |
| **Várias vozes** | Tenha mais de uma voz (por exemplo, “Estúdio” e “Casual”), renomeie ou exclua vozes e veja quantos dados cada uma tem. |
| **Importe um modelo RVC** | Já tem um modelo RVC ou do Applio (`.pth`, `.index` opcional) da sua própria voz, ou de alguém que concordou? **Importar modelo de voz…** transforma esse modelo e um clipe curto e limpo em uma voz treinada, sem treinamento. |
| **Dois controles deslizantes** | **Expressividade** e **Semelhança de voz**. Os padrões validados já vêm configurados; você não precisa mexer em mais nada. |
| **API local e MCP** | Ative em **Configurações** > **API** e outros programas passam a usar o Mimvox por HTTP: endpoints de fala e transcrição compatíveis com a OpenAI, todos os métodos do motor, progresso ao vivo e uma referência interativa em `/docs`. O `mimvox-mcp` permite que o Claude e outros assistentes de IA falem na sua voz e leiam livros. O `mimvox-server` roda tudo isso sem a janela. Veja [API local e MCP](#api-local-e-mcp). |
| **Privado por padrão** | Sem conta, sem nuvem, sem telemetria. A instalação baixa os modelos uma única vez; depois disso, o aplicativo funciona offline. A única requisição que ele faz por conta própria é verificar se há uma versão nova ao abrir (dá para desativar). Uma exceção: com uma licença comercial, o aplicativo consulta o servidor de licenças quando o modo comercial é ativado, quando uma licença é carregada ou transferida e quando ele abre nesse modo. Ele envia o arquivo da licença (com seu nome e o número da licença), um identificador aleatório do computador, a versão do aplicativo e se você quer transferir a licença. |
| **Marcado como feito por IA** | Toda voz que o Mimvox gera leva uma marca no som, e os arquivos dela, uma etiqueta “AI-generated with Mimvox”, para que a fala feita com ele possa ser diferenciada de uma gravação real. **Configurações** > **Verificar um arquivo** procura essa marca em um arquivo de áudio ou vídeo. |
| **Acento tônico exato em ucraniano** | Um componente opcional (1,9 GB) lê o ucraniano a partir de fonemas com a sílaba tônica marcada: um dicionário e a gramática da frase decidem cada palavra, e é isso que é falado (HolosTTS). Sem ele, o ucraniano é falado pelo OmniVoice, como antes. |
| **Mais modelos de clonagem de voz** | Cinco componentes opcionais acrescentam outros modelos para escolher em Falar e em Livro: VoxCPM2 (6,6 GB, 30 idiomas, o que fica mais próximo da sua voz em outro idioma), Chatterbox (4 GB, 23 idiomas, muito próximo da sua voz em inglês), ZONOS3-Mini (2,7 GB, 43 idiomas, consegue sussurrar, gritar e soar triste, alegre ou zangado), dots.tts (5,9 GB, 53 idiomas) e Qwen3-TTS (8,9 GB, 10 idiomas, também cria novas vozes a partir de uma descrição). O VoxCPM2 é cerca de 7 vezes mais lento que o OmniVoice, o Chatterbox e o Qwen3-TTS cerca de 3 vezes e o dots.tts cerca de 2 vezes; o ZONOS3-Mini é mais rápido que o OmniVoice. |
| **Atualizações dentro do aplicativo** | Uma versão nova mostra um aviso: **Atualizar** baixa a versão, verifica a assinatura e a instala quando você fecha o aplicativo ou clica em **Reiniciar agora** (Windows, macOS, AppImage; um `.deb` recebe um link para a página de download). A versão no cabeçalho abre a janela **Atualizações**: cada versão com as suas notas, **Verificar atualizações** e qualquer versão para instalar, inclusive as mais antigas. |

---

## Como funciona

```
 sua gravação ──► clipe de referência (15-30 s) ──┐
                                                  ▼
 texto digitado ──► OmniVoice (TTS zero-shot, 70 idiomas, fala como você a partir do clipe de referência)
                                                  │  fala em 24 kHz
                                                  ▼
                      modelo de timbre RVC treinado com a sua gravação (Applio)
                                                  │  40 kHz, reamostrado para 44,1 kHz
                                                  ▼
                                           fala na sua voz
```

1. **OmniVoice** ([k2-fsa](https://github.com/k2-fsa/OmniVoice)) é um modelo de conversão de texto em fala zero-shot.
   A partir de um clipe de referência curto seu, ele fala qualquer texto, em 70 idiomas, com uma voz
   parecida. Só isso já é a predefinição *Rápido*: sem nenhum treinamento. Ele substituiu o IndexTTS-2.5 (só inglês e
   mais quatro idiomas): com o mesmo texto em inglês e a mesma voz, era igualmente claro, mais próximo do falante e
   cerca de quatro vezes mais rápido, com menos da metade da memória.
2. **RVC** (Retrieval-based Voice Conversion, treinado com o [Applio](https://github.com/IAHispano/Applio)) é treinado
   depois com a sua gravação mais longa. Ele converte a fala zero-shot para que o timbre fique mais próximo do seu.
   Medido com uma pontuação de semelhança de falante (ECAPA), o RVC eleva um parágrafo em inglês de cerca de 0,81 para
   cerca de 0,94, sendo 0,93 a pontuação das suas próprias gravações reais comparadas entre si. Em idiomas diferentes
   daquele em que você gravou, o índice RVC é aplicado com menos intensidade para que as palavras continuem claras.
   Detalhes: [docs/performance.md](../../docs/performance.md).
3. **Um motor persistente.** O aplicativo inicia um motor em Python uma única vez (um processo filho). O motor carrega
   o OmniVoice, e o worker do RVC para uma voz treinada, na primeira vez em que são necessários e os mantém na memória
   da GPU enquanto você trabalha, então o primeiro som de uma frase chega em cerca de 1-3 s; após 10 minutos ociosos,
   eles liberam a memória e a frase seguinte os carrega de novo (cerca de 10 s). O aplicativo e o motor se comunicam
   por linhas JSON via stdin/stdout: [docs/protocol](../../docs/protocol/README.md).
4. **O aplicativo** é escrito em Rust sobre o [Rune](https://github.com/anomalyco/rune), com captura do microfone e
   reprodução via `cpal` e `hound`. A interface nunca trava e nunca faz polling: as mensagens do motor e o áudio
   chegam como eventos.

Mais: [docs/architecture.md](../../docs/architecture.md).

---

## Requisitos

| | |
| --- | --- |
| **GPU** | **Recomenda-se uma GPU NVIDIA com 8 GB de VRAM ou mais** (Windows e Linux). Foi desenvolvido e medido em uma RTX 4070 com 12 GB. Quanto cada modelo ocupa está em [Plataformas e hardware](#plataformas-e-hardware). |
| **GPU AMD** | **Menos testado que NVIDIA; novo no Windows.** Uma placa Radeon suportada pelos builds ROCm do PyTorch (RX 6000 ou mais recente), com 8 GB de VRAM ou mais. A instalação detecta a placa e instala os builds ROCm do PyTorch; não é preciso instalar o ROCm separadamente. No Linux, o seu usuário precisa de acesso a `/dev/kfd` (os grupos `render` e `video`); testado em uma RX 9070 XT. No Windows, mantenha o driver da AMD atualizado. |
| **GPU Intel** | **Testado no Windows, ainda não no Linux.** Uma placa Intel Arc (série A ou B) ou um processador Core Ultra com gráficos Arc, no Windows ou no Linux. A instalação detecta a GPU e instala os builds XPU do PyTorch. Mantenha o driver gráfico da Intel atualizado; no Linux, a instalação indica o pacote Level Zero a instalar quando ele falta. O RVC (treinamento de voz e vozes treinadas) também roda na GPU, e qualquer parte que não consiga usar a placa Intel passa para o processador e o app avisa. |
| **macOS** | Apple Silicon via MPS, validado em um MacBook Pro com M5 Pro. Macs com Intel não são suportados. |
| **Só processador** | Funciona, mas devagar: uma frase curta leva cerca de 1-4 minutos. Cerca de 12 GB de RAM para o OmniVoice e 16 GB para o VoxCPM2 (como referência, veja a tabela); com 8 GB, o Chatterbox fala; o ZONOS3-Mini é o mais rápido aqui, com cerca de 0,6 s de cálculo por segundo de fala em um processador de desktop (veja [Plataformas e hardware](#plataformas-e-hardware)). |
| **Espaço em disco** | **De 13 a 70 GB** (com uma placa AMD no Linux, de 22 a 88 GB), conforme o que você instala: cerca de 13 GB para o motor de fala e um modelo de voz, 70 GB com tudo, mais ~0,1 GB por voz. A tela de instalação mostra cada parte com o seu tamanho. A instalação pergunta onde instalar (padrão: a pasta local de dados de aplicativos) e precisa desse espaço mais 4 GB livres (`--force` pula a verificação); `setup --move-to <dir>` move uma instalação existente. O `runtime/index-tts` de uma instalação antiga (IndexTTS, ~19 GB) não é mais usado: a instalação oferece apagá-lo (`--remove-indextts`). |
| **Microfone** | Qualquer microfone razoável; um headset ou um microfone de mesa a 15-20 cm da boca funciona. Veja o [guia de gravação](../../docs/recording-guide.md). |
| **Rede** | Necessária uma vez, durante a instalação, para baixar as ferramentas de compilação, o ambiente de execução e os modelos (vários GB do Hugging Face). |
| **Idioma** | Fala em 70 idiomas (o idioma do texto é uma configuração). Você pode gravar em inglês; para o sotaque mais natural em outro idioma, ajuda ter um clipe de referência curto nesse idioma. |

---

## Início rápido

1. Baixe o instalador para o seu sistema na
   [versão mais recente](https://github.com/tarpetos/mimvox/releases/latest): Windows (`setup.exe`), macOS
   (`.dmg`, Apple Silicon), Linux (`.AppImage`, ou `.deb` para Debian e Ubuntu); Windows e Linux em x64.
2. Abra o Mimvox, escolha o que instalar e clique em **Iniciar instalação**. O aplicativo instala sozinho o motor de
   fala e os modelos, com uma lista de progresso na própria janela: cerca de 13 GB para a fala com um modelo de
   clonagem de voz, cerca de 33 GB incluindo também o treinamento de voz, a tradução, o sotaque nativo e a remoção de
   música. Um componente deixado de fora pode ser instalado depois com um clique, na tela que precisa dele.
3. Arraste para **Voz** > **Gravar** gravações que você já tem, ou escolha uma predefinição (ou cole o seu próprio
   texto) e leia. Comece a digitar; **Voz** > **Treinar** dá uma cópia mais fiel da voz.

O [guia de uso](../../docs/usage.md#1-install-and-first-start) traz os detalhes (os avisos na primeira execução de
instaladores não assinados, o local de instalação, as atualizações).

### A partir do código-fonte

Para trabalhar no próprio Mimvox:

```bash
git clone https://github.com/tarpetos/mimvox.git
cd mimvox
./setup.sh          # Linux and macOS (.\setup.cmd on Windows)
cd crates/desktop && cargo run --release
```

O script de instalação também instala as ferramentas com que o aplicativo é compilado (Rust, um compilador C/C++),
cria os dois ambientes Python (o motor de fala e o Applio), baixa os modelos e grava o `runtime.toml`. Ele pode ser
executado de novo a qualquer momento; o que já foi feito é pulado.

## Uso

O [guia de uso](../../docs/usage.md) percorre o aplicativo inteiro passo a passo: a instalação e a pasta de dados, a
gravação (predefinições, seu próprio texto, microfone, importação de arquivos), vozes e clipes de referência, o
treinamento com pausa e retomada, a fala em outros idiomas, Editar (traduzir e dublar um vídeo, converter, falar
de novo), dicas de qualidade e solução de problemas.

## API local e MCP

Outros programas e assistentes de IA também podem usar o Mimvox, neste computador ou na sua rede local. Os dois ficam
desativados até você ativá-los, e tudo continua rodando no seu computador.

- **API HTTP local:** endpoints de fala e transcrição compatíveis com a OpenAI (`POST /v1/audio/speech`,
  `POST /v1/audio/transcriptions`), todos os métodos do motor via `POST /rpc` (vozes, fala, audiolivros, Editar,
  treinamento), progresso ao vivo via `GET /events` (Server-Sent Events) e upload e download de arquivos via `/files`.
- **Servidor MCP:** o `mimvox-mcp` permite que o Claude Desktop, o Claude Code e outros clientes do Model Context
  Protocol listem as suas vozes, falem um texto e devolvam o áudio, leiam um documento como audiolivro, pausem e
  retomem a leitura, acompanhem tarefas longas, transfiram arquivos de e para a API e chamem qualquer método do motor.

**Ative.** Clique no botão de status no canto superior direito (*Pronto*) para abrir **Configurações**, expanda **API**
e clique em **Ativar API**: o aplicativo a disponibiliza em `http://127.0.0.1:8765` enquanto estiver aberto. Sem a
janela, rode o `mimvox-server` (instalado junto com o aplicativo: `mimvox-server.exe` na pasta de instalação no
Windows, `/usr/bin/mimvox-server` pelo `.deb`, `Mimvox.app/Contents/MacOS/mimvox-server` no macOS, ou
`./Mimvox.AppImage serve`). Só roda um motor por pasta de dados, então feche o aplicativo antes.

**Docker.** `ghcr.io/tarpetos/mimvox` executa a API e o servidor MCP sem janela; veja o [guia de
uso](../../docs/usage.md#in-docker).

**Token e rede.** Programas neste computador não precisam de token, a menos que **Exigir token** esteja ativado;
páginas da web em um navegador nunca entram sem ele. **Rede local** torna a API acessível a partir de outros
computadores e sempre exige o token, enviado como `Authorization: Bearer <token>`. As Configurações mostram e copiam o
token; `mimvox-server token show` o exibe.

**Documentação.** [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) é uma referência interativa de todos os
endpoints e métodos do motor, onde você pode testá-los; `/openapi.json` traz o mesmo conteúdo como arquivo OpenAPI 3.1.

```bash
curl http://127.0.0.1:8765/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "mimvox", "voice": "My voice", "input": "Olá! Esta é a minha própria voz."}' \
  -o hello.mp3
```

As bibliotecas cliente da OpenAI funcionam com a URL base `http://127.0.0.1:8765/v1` e o token como chave de API
(qualquer chave enquanto o token não for exigido). `voice` é o nome ou o id de uma voz; `response_format` pode ser
`mp3`, `wav`, `flac`, `opus`, `aac` ou `pcm`.

**MCP.** Com a API ativada, adicione o `mimvox-mcp` ao seu assistente. Claude Desktop (Settings, Developer,
**Edit Config**):

```json
{
  "mcpServers": {
    "mimvox": { "command": "C:\\Users\\<you>\\AppData\\Local\\Programs\\Mimvox\\mimvox-mcp.exe" }
  }
}
```

No macOS o comando é `/Applications/Mimvox.app/Contents/MacOS/mimvox-mcp`, pelo `.deb` é `/usr/bin/mimvox-mcp` e,
com o AppImage, o próprio caminho dele com `"args": ["mcp"]`. Claude Code: `claude mcp add mimvox -- <that path>`.
Neste computador, o `mimvox-mcp` encontra o token sozinho; para outro computador, passe `--url http://<address>:8765`
e o token em `MIMVOX_API_TOKEN`. Depois peça, por exemplo, “Leia este parágrafo na minha voz e salve como MP3”.

O [guia de uso](../../docs/usage.md#settings-the-local-api) traz os detalhes: cada configuração, configs para cada
sistema, o servidor sem interface e as ferramentas MCP. As mesmas regras de consentimento e de licença valem para tudo o
que for feito por meio deles.

## Compilação

Os instaladores do aplicativo para desktop são gerados pelos scripts em `scripts/build/`, um por sistema operacional
(os arquivos se chamam `build-*.sh` e `build-*.ps1`); o resultado vai para `dist/`. Leia o cabeçalho de cada script
para ver as opções. A configuração de empacotamento é `crates/desktop/Packager.toml`, e os ícones estão em
`tools/release/icons/`.

Os modelos são grandes e têm as próprias licenças, por isso são baixados pela instalação no computador de cada
usuário em vez de virem junto; veja [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

---

## Estrutura do projeto

```
crates/desktop/        aplicativo desktop em Rust, o binário mimvox (interface Rune, microfone e reprodução)
  src/audio/           captura e reprodução (cpal, hound)
  src/ui/              telas: boas-vindas, gravar, treinar, vozes, falar (com o modo Livro, book.rs), dublagem
crates/engine-client/  cliente do processo do motor e tipos do protocolo (compartilhados pelo aplicativo e pelo servidor)
crates/api/            API HTTP local sobre o protocolo do motor (o aplicativo a serve a partir de Configurações, ou mimvox-server)
crates/server/         mimvox-server: a API HTTP sem a janela
crates/mcp/            mimvox-mcp: um servidor MCP para assistentes de IA, cliente da API HTTP
engine/                motor em Python (mimvox_engine), roda no virtualenv do motor
  src/mimvox_engine/
    server.py          servidor de linhas JSON
    tts.py, rvc.py     pipeline de geração e cliente RVC (rvc_worker.py roda no venv do Applio)
    textimport.py      de documentos para texto limpo e capítulos (EPUB, DOCX, ODT, FB2, PDF, TXT, ...)
    book.py, narration.py  audiolivros: a tarefa de livro retomável; segmentação, pausas e níveis para a narração
    backends/          modelo de fala: worker do OmniVoice, normalização de texto (números, abreviações)
    dataset/           verificações de gravação, análise de texto, gerenciamento do conjunto de dados
    training/          controlador do treinamento RVC
presets/<lang>/        os textos de leitura guiada (Rápido, Padrão, Pro) por idioma: en uk de fr es pl ro
tools/setup/           setup.py (executado pelo aplicativo na primeira inicialização, e por setup.sh / setup.cmd para desenvolvedores)
tools/release/         ícones e utilitários de lançamento
scripts/build/         builds de instaladores por sistema operacional
docs/                  arquitetura, guia de gravação, desempenho, capturas de tela
```

Onde ficam os seus dados (vozes, conjuntos de dados, modelos treinados, áudio gerado) está descrito em
[docs/architecture.md](../../docs/architecture.md#data-layout).

---

## Capturas de tela

<!-- As capturas de tela são geradas a partir do aplicativo real pelo build da interface; veja docs/screenshots/. -->

| Voz > Gravar | Voz > Treinar |
| --- | --- |
| ![Gravando uma parte da predefinição Padrão](../../docs/screenshots/record.png) | ![Progresso do treinamento](../../docs/screenshots/train.png) |

| Falar | Vozes |
| --- | --- |
| ![Digitando um texto e ouvindo-o na sua voz](../../docs/screenshots/speak.png) | ![Suas vozes](../../docs/screenshots/voices.png) |

| Livro | Livro em três vozes |
| --- | --- |
| ![Transformando um livro em audiolivro, capítulo por capítulo](../../docs/screenshots/book.png) | ![Uma voz para o narrador, outra para os homens e outra para as mulheres; os falantes identificados por um modelo local](../../docs/screenshots/book-voices.png) |

| Editar | Vídeo com legendas |
| --- | --- |
| ![Um vídeo dublado em inglês na sua voz](../../docs/screenshots/redub.png) | ![Legendas sobre as suas fotos, cada uma começando no seu próprio tempo](../../docs/screenshots/redub-subtitles.png) |

| Design | Takes do Design |
| --- | --- |
| ![Criando uma voz nova a partir de gênero, idade, tom e sotaque](../../docs/screenshots/design.png) | ![Takes de vozes novas, um deles sendo guardado como voz](../../docs/screenshots/design-takes.png) |

| Exportar como vídeo | Configurações |
| --- | --- |
| ![Exportar como: um vídeo com legendas sobre fotos](../../docs/screenshots/usage-export-video.png) | ![Configurações: os componentes opcionais do motor de fala](../../docs/screenshots/settings.png) |

| API | |
| --- | --- |
| ![Configurações: a API local para scripts e assistentes de IA](../../docs/screenshots/usage-settings-api.png) | |

---

## Solução de problemas

| Problema | O que fazer |
| --- | --- |
| **O download de um modelo para com um timeout ou um erro de conexão com o Hugging Face.** Os arquivos dos modelos são grandes (vários GB). | Rode a instalação de novo: os downloads são retomados e os arquivos já concluídos são pulados. Se a sua conexão com huggingface.co for lenta ou filtrada, defina `HF_ENDPOINT` para um mirror, ou `HF_HUB_DOWNLOAD_TIMEOUT=120` para um timeout maior, e tente de novo. |
| **“Memória de GPU livre insuficiente” ou “memória livre (RAM) insuficiente”.** O Mimvox dá a cada modelo apenas a memória que está livre e interrompe uma tarefa que não cabe, em vez de deixar o computador ficar sem memória. | Feche outros programas que usam a placa de vídeo ou muita memória (jogos, vídeo, navegadores com aceleração de hardware, outros modelos) e tente de novo. 8 GB de memória de vídeo é o mínimo na prática; 12 GB é confortável. Não treine enquanto estiver gerando. |
| **“... não pode rodar agora: não há RAM livre suficiente / a placa de vídeo não tem memória livre suficiente”.** Um modelo não coube no que estava livre naquele momento (por outros programas ou por ser grande demais para este computador); ele foi descarregado e nada mais parou. A mensagem informa o modelo e quanto havia livre. | Feche programas que usam a placa de vídeo ou muita memória e tente de novo, ou escolha outro modelo no menu Modelo (o Chatterbox roda com uma placa de 4 GB ou 8 GB de RAM). |
| **A primeira frase demora muito.** | A primeira frase carrega os modelos (só o RVC leva cerca de 16 s a frio, contra 1,7 s já carregado). As frases seguintes são muito mais rápidas. Após 10 minutos sem uso, os modelos liberam a memória, então a primeira frase depois de uma pausa os carrega de novo (cerca de 10 s). |
| **Minha gravação está “baixa demais”.** | Coloque o microfone a 15-20 cm da boca, aumente o nível de entrada nas configurações de som do sistema e grave de novo. Evite microfones de notebook longe de você. |
| **Minha gravação está “clipando” ou “alta demais”.** | Afaste o microfone, diminua o nível de entrada e não fale diretamente nele (posicione-o um pouco de lado para evitar plosivas). Regrave essa parte. |
| **A voz tem sotaque estrangeiro em outro idioma.** | O OmniVoice leva o sotaque do clipe de referência para o idioma de destino: uma referência em inglês resulta em um ucraniano com um leve toque inglês. Coloque na pasta da voz um clipe de 7-12 s em que você fala esse idioma, como `reference_<lang>.wav` (por exemplo, `reference_uk.wav`); ele será usado para esse idioma. Para o inglês, também há **Sotaque: Nativo (americano)** (sem precisar de treinamento; veja o guia de uso). |
| **“Nativo (americano)” aparece desativado para uma voz não treinada.** | O conversor de voz zero-shot (Chatterbox) não está instalado. Feche o aplicativo e rode a instalação de novo (ela acrescenta cerca de 1,1 GB), ou treine a voz. |
| **A voz soa como algo sem sentido ou no idioma errado.** | Verifique se a configuração de idioma corresponde ao texto. Em um idioma em que você não gravou, mantenha *Semelhança de voz* moderada: um índice RVC alto puxa os sons para o idioma da sua gravação (nesse caso, o motor já o limita a 0.3). |
| **Alguns trechos minúsculos avisam que o extrator de tom (rmvpe) recorreu à CPU durante o treinamento.** | É inofensivo. Alguns trechos muito curtos não podem rodar na GPU e são processados na CPU. |
| **A exportação para MP3 soa errada ou falha.** | O RVC produz áudio em 40 kHz, que o MP3 não consegue armazenar. O aplicativo primeiro reamostra para 44,1 kHz; se você mesmo exportar, faça o mesmo. |
| **O resultado não soa parecido o suficiente comigo.** | Use a predefinição **Padrão** ou **Pro** (a predefinição Rápido é só zero-shot), mantenha o mesmo ambiente e o mesmo microfone em todas as partes e aumente a *Semelhança de voz*. Veja o [guia de gravação](../../docs/recording-guide.md). |

Outra coisa? Pergunte em [Discussions](https://github.com/tarpetos/mimvox/discussions) ou no [Discord](https://discord.gg/Vkcd8dRpQe), ou [abra uma issue](https://github.com/tarpetos/mimvox/issues/new/choose) para um bug.

---

## Documentação

| Página | O que aborda |
| --- | --- |
| [Guia de uso](../../docs/usage.md) | Cada tela passo a passo, Configurações, a API local e MCP, solução de problemas |
| [Arquitetura](../../docs/architecture.md) | Aplicativo, motor e worker do RVC, organização dos dados, resumo do protocolo |
| [Guia de gravação](../../docs/recording-guide.md) | Microfone, ambiente, distância, níveis, predefinições, quantos dados você precisa |
| [Desempenho](../../docs/performance.md) | Velocidade medida, tempo de treinamento e pontuações de semelhança |
| [Protocolo do motor](../../docs/protocol/README.md) | O protocolo aplicativo <-> motor |
| [DISCLAIMER.md](../../DISCLAIMER.md) | Consentimento e responsabilidade |
| [COMMERCIAL-LICENSE.md](../../COMMERCIAL-LICENSE.md) | A licença para trabalho pago |
| [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) | Licenças do software e dos modelos usados |
| [CHANGELOG.md](../../CHANGELOG.md) | O que mudou |

## Licença

Copyright 2026 [tarpetos](https://github.com/tarpetos). Todos os direitos reservados, exceto os concedidos pela
licença.

O código-fonte está disponível sob a [PolyForm Noncommercial License 1.0.0](../../LICENSE.md): você pode usá-lo,
alterá-lo e compartilhá-lo para qualquer fim **não comercial** (uso pessoal, estudo, pesquisa, projetos de hobby e uso
por instituições de caridade, escolas e instituições públicas). **Trabalho pago com o aplicativo exige a [licença
comercial](../../COMMERCIAL-LICENSE.md)**: US$ 29 + IVA uma única vez, sem prazo de validade, [à venda
aqui](https://hevlich.com/mimvox/commercial). Ela não cobre o uso comercial do código-fonte; para isso, fale com o
autor. Contribuições são aceitas nos termos do [CONTRIBUTING.md](../../CONTRIBUTING.md).

Componentes de terceiros e os modelos que a instalação baixa mantêm as próprias licenças: veja
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). Uso responsável: [DISCLAIMER.md](../../DISCLAIMER.md).
Dúvidas e relatos de bugs: abra uma issue na página do projeto no GitHub.
