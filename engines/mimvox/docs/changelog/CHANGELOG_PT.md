# Registro de alterações

## Unreleased

* **Chega de falso “não há RAM livre suficiente” no Linux:** um modelo era parado ao carregar quando outro programa
  esperava por memória, mesmo com bastante memória livre. Agora o Mimvox para um modelo só quando o próprio Mimvox
  espera por memória.
* **Qwen3-TTS, mais um modelo de voz:** ele clona sua voz em dez idiomas (alemão, inglês, espanhol, francês, italiano,
  japonês, coreano, português, russo e chinês) e, em Design, cria novas vozes com suas próprias palavras. Com o
  dots.tts também instalado, essas vozes falam todos os 70 idiomas. Funciona no modo comercial. Instale em
  **Configurações** > **Módulos**.
* **Estilo mostra só o que funciona:** Expressividade e Qualidade não aparecem mais para um modelo de voz que não os
  usa.
* **Design lê até 30 segundos:** em um texto mais longo a voz mudava e os modelos acrescentavam sons próprios. Agora o
  Design pede um texto mais curto; Falar lê textos longos com a voz que você guardar.
* **Design com dots.tts lê até 12 segundos:** em um texto mais longo o dots.tts muitas vezes parava antes do fim. Onde o
  dots.tts lê o idioma, o Design agora pede um texto de até 12 segundos de fala.
* **RX 6700, 6600 e 6500 no Linux:** essas placas agora rodam os modelos na placa de vídeo; a versão do PyTorch para
  Linux só traz código para o chip das RX 6800 e 6900, que as outras RX 6000 também executam. Ainda não testado em uma
  dessas placas.

## 0.13.3

* **As marcas de acento tônico em russo chegam ao Chatterbox:** o Chatterbox lê todas as letras em minúscula, e uma
  marca de acento (um + antes da vogal tônica ou um acento agudo) chegava a ele como maiúscula, por isso se perdia.
  Agora ela chega ao Chatterbox como acento agudo depois da vogal.
* **Uma letra junto a um número:** em ucraniano, russo e bielorrusso, uma maiúscula escrita junto a um número (turma 5А,
  casa 12А, Ту-154А) se fundia com o número e era lida como vogal tônica. Agora ela é lida separadamente: п'ять А.
* **As marcas de acento tônico funcionam em mais lugares:** um acento escrito como maiúscula (замОк) agora também chega
  ao HolosTTS e ao Chatterbox, uma marca em uma palavra toda em maiúsculas (ЗАМ+ОК) não se perde mais, e uma palavra
  marcada junto a um número mantém a gramática: 5 тр+авня.
* **Os fonemas do OmniVoice são lidos corretamente:** os dígitos de acento em [B EY1 S] eram lidos como palavras.
* **Turco com o Chatterbox:** o ı não vira mais i.
* **Livros em persa e em línguas da Índia:** os caracteres de junção invisíveis, que fazem parte da ortografia, não são
  mais removidos na importação.
* **Menos etiquetas no modo comercial:** um modelo ou módulo só para uso pessoal fica cinza e diz por quê ao passar o
  ponteiro; a etiqueta “Somente para uso pessoal” ao lado sumiu.
* **Instalar um módulo não para mais o app:** o motor de voz continua rodando enquanto um módulo é instalado, então dá
  para apagar gravações e gerar fala; ele reinicia quando a instalação e o trabalho em andamento terminam.
* **Sem segunda oferta de instalação:** depois de instalar um módulo, as telas não oferecem mais por alguns segundos
  instalá-lo de novo.
* **Progresso do download correto:** o download de um modelo conta só os próprios arquivos, então o que outros programas
  gravam no disco não o infla mais, e a barra não para mais em 97%.

## 0.13.2

* **Texto de licença da versão da Mac App Store:** agora nomeia Vadym Hevlich, que publica o Mimvox na App Store, como
  quem concede a licença lá. Nada mais muda, e nada muda nas outras versões.

## 0.13.1

* **Crie vozes com o VoxCPM2 em muito mais idiomas:** com o dots.tts também instalado, uma voz que você descreve ao
  VoxCPM2 fala também idiomas como ucraniano, tcheco e romeno, com a pronúncia de um falante nativo. Funciona no modo
  comercial.
* **A lista de idiomas em Design diz mais:** ela mostra a clareza de cada idioma e se ele precisa do dots.tts. Ao
  escolher um idioma que precisa dele ou um modelo que não está instalado, o app oferece a instalação.
* **O dots.tts cria bem menos áudios mudos:** de vez em quando ele devolvia alguns segundos de silêncio em vez de uma
  frase.
* **O aviso da API corresponde ao modo:** ao ativar a API no modo comercial, ele não diz mais que o uso comercial não é
  permitido.
* **Uma voz em um só arquivo:** **Salvar em um arquivo…** em uma voz a salva, com os clipes de referência e o modelo
  treinado, em um arquivo `.mimvoice`. Em outro computador, abra com **Importar modelo de voz…** > **Abrir um arquivo de
  voz…**.

## 0.13.0

* **Dica de acento tônico para o russo:** com o russo escolhido em **Estilo** > **Idioma**, Falar e Livro mostram como
  marcar o acento de uma palavra: um + antes da vogal tônica, como em м+ука.
* **Uma marca própria do Mimvox no som:** a fala gerada agora leva mudanças muito pequenas de volume em vez da marca
  d'água Perth da Resemble AI, para que o Mimvox possa reconhecer a própria fala. A fala do Chatterbox continua levando
  também a Perth.
* **Verificar um arquivo:** **Configurações** > **Verificar um arquivo** procura essa marca no som de um arquivo de
  áudio ou vídeo e diz onde ela foi ouvida. Funciona sem internet. Arquivos feitos com a versão 0.12.3 ou anterior não
  têm uma marca que possa ser lida.
* **Uma licença para uso comercial:** o novo seletor **Pessoal** / **Comercial**, no alto da janela, permite vender o
  que você cria, com uma licença comprada uma única vez: [licença comercial](https://hevlich.com/mimvox/commercial). O
  modo comercial esmaece o OmniVoice, as vozes inventadas com ele em “Design” e o acento tônico ucraniano exato, e
  coloca o número da sua licença na fala que você cria nesse modo. O modo pessoal continua gratuito. O modo comercial
  precisa de um modelo de voz que permita o uso comercial, por exemplo o ZONOS3-Mini (2,7 GB): instale um antes se você
  só tem o OmniVoice.
* **A licença comercial com o `mimvox-server`:** `mimvox-server licence` carrega uma licença, escolhe o modo e mostra o
  estado. Com o modo comercial escolhido, o servidor não inicia sem uma licença válida.
* **Um pequeno cartão sobre a licença:** sem licença, o aplicativo o mostra no canto no máximo uma vez por dia, de 5 a
  10 minutos após o início e nunca enquanto trabalha. **Não mostrar novamente** o oculta de vez.

### Mudanças importantes

* **Versões anteriores:** a janela de atualizações não oferece mais versões anteriores a esta. Elas não conhecem os
  modos Pessoal e Comercial nem a licença. Continuam na [página de versões](https://github.com/tarpetos/mimvox/releases).

## 0.12.3

* **O ZONOS3-Mini fala com clareza no Mac:** no Apple Silicon ele dizia quase só coisas sem sentido e levava minutos
  para isso. Agora ele roda ali no processador, que para este modelo é várias vezes mais rápido que a GPU do Mac.
* **Números, datas e horas são lidos corretamente:** na maioria dos idiomas, um número antes de uma nova frase era
  cortado em dois ("2026. Depois" soava como "duzentos e dois, 6"), assim como datas do tipo `28. října` e `28.
  Oktober`. Datas (`28.10.2026`), horas (`17:45`), números grandes (`1.250.000`) e intervalos (`10–20`) agora são lidos
  como as pessoas falam, nos 39 idiomas em que o Mimvox transforma números em palavras.
* **Unidades e abreviações tchecas são lidas por inteiro:** `799 Kč`, `15 %`, `130 km/h`, `např.`, `atd.` e `ul.` eram
  soletradas ou soavam como ruído. Agora são lidas como palavras na forma certa, assim como `2 knihy` ("dvě knihy"),
  `do 5 km` e `Karel IV.`.
* **O aplicativo em tcheco:** todas as telas, as mensagens do mecanismo de fala, as notas de versão e o README. Em um
  sistema em tcheco, ele é escolhido na primeira inicialização; a bandeira na barra superior muda para ele.
* **O treinamento de voz usa uma GPU Intel também sem git:** a instalação só conseguia prepará-lo para GPUs Intel em um
  computador com git; nos outros, ele rodava no processador. Em um computador com GPU Intel, um Mimvox já instalado pede
  para executar a instalação de novo. Quando a GPU não consegue fazer uma etapa do treinamento, o processador continua.
  O treinamento em uma GPU Intel também ficou mais rápido e ocupa menos memória.

## 0.12.2

* **Sem erros falsos enquanto um módulo é instalado:** todas as abas diziam que o mecanismo não estava em execução e
  pediam para pressionar **Tentar novamente**, embora esse botão não estivesse na tela. Agora o aplicativo diz que a
  instalação está em andamento e que o mecanismo reinicia sozinho.
* **O ZONOS3-Mini diz frases curtas uma só vez:** uma frase de 3 a 5 palavras era muitas vezes repetida ou terminava em
  balbucio, principalmente com o sotaque americano nativo.
* **As marcas de estilo do ZONOS3-Mini funcionam em inglês:** o conversor de sotaque apagava `[whisper]`, `[shout]`,
  `[sad]`, `[happy]` e `[angry]`. O ZONOS3-Mini tira da amostra só o timbre da voz, então agora fala sem esse conversor,
  e a opção **Sotaque** não aparece para ele.
* **Converter voz funciona com uma voz não treinada:** um arquivo é convertido a partir da amostra curta dela, com o
  conversor do módulo **Sotaque nativo**. Uma voz treinada continua usando o próprio modelo e fica mais parecida; por
  isso, o modo recomenda treinar e tem um botão para isso.
* **As configurações da API estão totalmente traduzidas:** o botão ao lado da porta (**Aplicar**) e as mensagens sobre
  por que a API não pode iniciar continuavam em inglês em todos os idiomas.
* **O ZONOS3-Mini não pula nada e grita de verdade:** com algumas vozes, às vezes saía silêncio no lugar de uma frase, e
  uma fala de uma ou duas palavras muitas vezes terminava em balbucios. Cada marca de estilo agora tem um som próprio:
  `[whisper]` é um sussurro de verdade, `[sad]` é mais grave, lento e baixo, `[happy]` e `[angry]` não gritam mais, e
  `[shout]` grita.
* **As mensagens sobre uma parte que falta dizem o que fazer no aplicativo:** para a tradução, a remoção de música e o
  sotaque nativo, elas citavam a instalação ou os scripts dela. Agora apontam para **Configurações** > **Módulos**.
* **O sotaque nativo ocupa metade do espaço:** o módulo agora tem 1,1 GB em vez de 2 GB. Ele usa o conversor de voz do
  Chatterbox no lugar do Seed-VC e compartilha o arquivo com o módulo **Chatterbox**. Depois da atualização, o
  aplicativo pede para rodar a instalação uma vez; ela então apaga o conversor antigo.
* **O ffmpeg é instalado de forma confiável:** a instalação no Windows e no Linux podia falhar com "HTTP Error 404"
  enquanto a compilação mais recente do ffmpeg era substituída no servidor. Agora ela usa uma compilação fixa, ffmpeg
  9.1, e verifica o arquivo antes de usá-lo.

## 0.12.1

* **A instalação de um modelo não parece mais travada:** na 0.12.0 o progresso parava em 1,3 GB enquanto o download
  continuava. Agora a instalação pergunta o tamanho real aos servidores antes de baixar, e o aplicativo mostra qual
  modelo está sendo instalado. Depois de **Cancelar**, a próxima tentativa conta só o que falta.
* **Tamanhos reais dos módulos:** o tamanho ao lado de cada módulo agora é o que o computador ainda precisa baixar,
  perguntado aos servidores, ou o espaço que a remoção do módulo libera. Antes o aplicativo mostrava números fixos.

## 0.12.0

* **Mais dois modelos de clonagem de voz:** o ZONOS3-Mini (3,7 GB, 43 idiomas) é mais rápido que o OmniVoice e segue
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` e `[angry]`. O dots.tts (6,6 GB, 52 idiomas) é cerca de 2 vezes mais lento.
  Os dois rodam na placa de vídeo e no processador. Instale-os em **Configurações** > **Módulos**.
* **Mimvox no Docker:** a imagem `ghcr.io/tarpetos/mimvox` executa a API local e o servidor MCP sem janela, em uma placa
  NVIDIA ou no processador, com os modelos em um volume.
* **Configurar um servidor sem tela:** o pacote para Linux agora pode ser configurado pelo terminal, como explica [On a
  server](https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server); antes, a configuração parava porque
  não encontrava o uv. Iniciado sem tela, o `mimvox` avisa em vez de travar, e `mimvox --version` mostra a versão.
* **Atualizações para o .deb:** uma instalação `.deb` agora se atualiza como as outras. **Atualizar** no aplicativo
  instala a nova versão sem senha, e `apt upgrade` também a traz. Para isso, o pacote adiciona seu próprio repositório
  assinado; a versão atual precisa de uma última instalação manual.
* **As abas trocam na hora:** passar entre Voz, Falar, Editar e Design não usa mais um esmaecimento, que era lento e
  travado em uma tela 4K.
* **Apagar sem salto:** depois de apagar uma voz ou uma versão em Design, o resto da lista desliza para o lugar, e a
  próxima voz da lista passa a ser a ativa. Os botões de reprodução das versões têm um contorno.
* **MP3, MP4 e outros formatos abrem no Mac:** o Mimvox não encontrava o ffmpeg ali, nem mesmo o do Homebrew, e recusava
  tudo, exceto WAV, FLAC, OGG e AIFF. A instalação agora inclui uma cópia própria, e um aplicativo sem ela pede para
  executar a instalação de novo. Quando um arquivo é recusado, a mensagem cita os formatos que funcionam no seu
  computador ([#360](https://github.com/tarpetos/mimvox/issues/360)).
* **Tradução melhor no Editar:** Traduzir e dublar agora usa o Hy-MT3 (Apache-2.0) no lugar do NLLB-200. Ele quase nunca
  pula uma frase e é mais preciso na maioria dos idiomas. A próxima atualização o baixa (1,4 GB, mais 5,1 GB com a
  tradução melhor) e apaga os modelos antigos. O bósnio é traduzido como croata.
* **Três idiomas novos:** o Mimvox fala guzerate, oriá e macedônio, com o OmniVoice ou o dots.tts, e tem textos de
  leitura para gravar uma voz nesses idiomas.
* **Todos os idiomas sem o OmniVoice:** VoxCPM2, Chatterbox, ZONOS3-Mini e dots.tts falam juntos todos os 70 idiomas.
  [Com que clareza cada modelo fala cada idioma](https://github.com/tarpetos/mimvox/blob/master/docs/voice-benchmark.md).
* **Transcrições corretas em mais 19 idiomas:** o módulo opcional Omnilingual ASR (3,9 GB) transcreve bem georgiano,
  birmanês, khmer, laosiano, hebraico, bengali, malaiala e outros 12 idiomas em que o Whisper erra: as palavras da
  amostra de uma voz, da qual a voz é copiada, e as transcrições do **Editar**. O app o oferece onde um desses idiomas é
  escolhido, e ele está em **Configurações** > **Módulos**.
* **A API e os assistentes de IA fazem mais:** as ferramentas MCP aceitam as opções de fala do app (qualidade,
  expressividade, fidelidade da voz, sotaque americano nativo, acento tônico exato do ucraniano) e o modelo e o tradutor
  em `dub_video`, que agora também dubla arquivos de áudio. Novas ferramentas dão a uma voz uma amostra por idioma
  (`voice_sample`) e adicionam capítulos a um livro, os leem de novo ou mudam suas configurações (`manage_book`);
  `voice_recordings` tira o ruído de uma gravação. A API compatível com a OpenAI lista só os modelos instalados, aceita
  as mesmas opções e transcreve fala em `/v1/audio/transcriptions`.
* **O Chatterbox termina as frases:** ele cortava frases longas em chinês, japonês e coreano.
* **O sotaque nativo não fica mais alto que a sua gravação:** ele saía até 6 dB mais alto, e os sons mais fortes eram
  cortados.
* **Remoção de música mais limpa:** o Editar e as referências de voz agora separam voz e música com o Mel-Band RoFormer
  no lugar do Hybrid Demucs. Tanto a voz quanto o fundo saem mais limpos. É mais lento: 10 minutos de som levam cerca de
  20 segundos em uma RTX 4070 e mais de 20 minutos sem placa de vídeo. A próxima atualização baixa o novo modelo (0,9
  GB) e apaga o antigo.
* **Auto escolhe o modelo mais claro:** em Falar, Livro e Editar, **Auto** usa o modelo instalado que fala o idioma com
  mais clareza segundo nossas medições, e não mais o primeiro da lista. Escolha um modelo pelo nome para usar sempre
  esse.
* **Linhas centralizadas em Livro:** a linha sobre dividir capítulos longos e a da lista de espera agora ficam no meio
  entre os separadores.
* **Lista de livros mais clara:** um livro parado antes de ler qualquer coisa agora mostra “ainda não lido” em vez de “0
  s”, e a linha não quebra mais entre um número e sua unidade.
* **Qualidade e velocidade de cada modelo:** o menu Modelo mostra com que clareza cada modelo fala o idioma escolhido
  (**Boa**, **Regular** ou **Fraca**) e a velocidade dele, e a lista de idiomas em Falar e Editar mostra a clareza de
  cada idioma. Deixe o ponteiro sobre uma marca para ver o que ela significa. Tudo vem das nossas medições.

## 0.11.1

* **Instalação no openSUSE e em outros sistemas Linux que guardam os certificados em um lugar diferente do Ubuntu:** o
  AppImage baixa os modelos; antes, cada download falhava com `FileNotFoundError`.
* **API local e MCP em dia com o aplicativo:** os erros informam seu `reason` (como `loading` ou `path.denied`), a
  descrição da API em `/docs` inclui as placas de vídeo AMD e Intel, todos os componentes e as configurações com que um
  livro continua sendo lido, e os assistentes de IA conhecem todos os métodos do motor.

## 0.11.0

* **A remoção de ruído melhor roda só na placa de vídeo:** uma gravação limpa enquanto uma voz treinava, ou quando a
  placa não tinha espaço, ia para o Inworld Voice Isolator no processador, que levava mais tempo do que o motor espera
  (dezenas de minutos por minuto de fala com o build da AMD) e falhava. Agora essa cópia é feita pela remoção de ruído
  integrada, em segundos, e um computador sem placa de vídeo não instala mais este módulo.
* **GPUs AMD no Windows:** as placas Radeon RX 6000 e mais recentes rodam o Mimvox na GPU no Windows, com a versão ROCm
  do PyTorch da AMD. Uma instalação configurada no processador passa para a placa na próxima atualização.
* **GPUs Intel, novo e ainda não testado em hardware real:** as placas Intel Arc e os processadores Core Ultra com
  gráficos Arc rodam o Mimvox na GPU no Windows e no Linux. Se você tiver uma, conte como foi em
  [#233](https://github.com/tarpetos/mimvox/issues/233).
* **A configuração aceita `--backend cuda|rocm|xpu|cpu`** para uma placa que ela não encontra sozinha.
* **Um módulo que parou no meio se instala na próxima tentativa:** quando adicionar Treinamento de voz ou Sotaque nativo
  parava enquanto seus arquivos eram descompactados (Cancelar, o app fechado, um travamento), cada nova tentativa
  falhava em um segundo e o app mostrava apenas "algo deu errado durante a instalação". Agora a configuração termina o
  módulo por cima do que ficou.
* **Os módulos se instalam mesmo com outro git primeiro no PATH:** no Windows, adicionar Treinamento de voz ou Sotaque
  nativo falhava na hora quando o git de outro programa (como o do devkitPro) vinha antes do Git for Windows no `PATH` e
  não conseguia verificar o certificado do GitHub. Agora, se o git não consegue baixar o código-fonte do módulo, a
  configuração o baixa como arquivo compactado.
* **A instalação guarda um registro:** tudo o que a instalação escreve ao instalar, atualizar ou mover a pasta de dados
  agora é gravado em `logs/setup.log` na pasta de dados (na pasta de configurações do Mimvox quando a pasta de dados não
  pode ser usada), e uma instalação ou um módulo que falha mostra o botão Abrir o registro, para que o motivo possa ser
  lido.
* **A desinstalação remove uma pasta de dados com nome não inglês ou caminho longo:** no Windows, remover o mecanismo de
  fala e seus modelos, ou tudo, deixava a pasta de dados intacta quando o caminho tinha letras como as cirílicas
  (`D:\Мої голоси\дані`) ou passava de 260 caracteres, e dezenas de gigabytes ficavam no disco.
* **Atualizações numa pasta de dados com `:` no caminho:** no Linux e no macOS o app não conseguia atualizar uma
  instalação cuja pasta de dados tem um `:` no caminho (como `~/old:install`): a configuração parava na hora e o app
  mostrava apenas uma falha genérica. Agora o app atualiza essa instalação do mesmo jeito que o `setup.sh`.
* **O sistema verifica os caminhos:** um arquivo, uma pasta ou um nome de arquivo que não podem ser usados (uma pasta
  onde se espera um arquivo, um nome que o Windows mudaria, como um terminado em ponto, um caminho longo demais para o
  Windows, uma pasta que não existe) agora são recusados com uma frase clara, em vez de um erro técnico, um travamento
  ou um arquivo salvo em outra pasta.
* **`MIMVOX_FFMPEG` e `MIMVOX_UV` são estritas:** quando uma está definida e não indica nenhum ffmpeg ou uv, o Mimvox
  avisa e não abre, em vez de usar outra cópia sem dizer nada; as outras configurações de pastas e arquivos `MIMVOX_*`
  são verificadas da mesma forma.
* **Uma anotação danificada do local de instalação abre a tela inicial:** quando o `location.toml`, que anota onde o
  Mimvox está instalado, não pode ser lido ou indica uma pasta que não pode ser usada, o app abre a tela inicial com um
  aviso para escolher de novo o local de instalação, e a instalação para, em vez de ambos usarem a pasta padrão.
* **Os caminhos chegam intactos a outros programas:** ffmpeg, uv, o motor e o gerenciador de arquivos recebem um caminho
  que leem como o mesmo arquivo; suas próprias entradas de `PATH` e `PYTHONPATH` ficam inalteradas; mover os dados,
  remover o ambiente e desinstalar funcionam em pastas com mais de 260 caracteres de profundidade. Uma pasta cujo nome
  tem `;` (Windows) ou `:` (Linux, macOS) é recusada com uma frase ao ser escolhida, porque os programas nela não seriam
  encontrados. Uma pasta de dados acessada por um link (symlink) agora é movida como qualquer outra, e uma movimentação
  que falha deixa o Mimvox usando a pasta antiga.
* **Disco cheio, arquivo em uso ou pasta de dados perdida são ditos com clareza:** quando o disco enche, outro programa
  está com um arquivo aberto, uma pasta é somente leitura ou a unidade da pasta de dados some enquanto o Mimvox
  trabalha, ele diz isso em uma frase clara em vez de "Algo deu errado", e um resultado, uma exportação ou legendas
  cortadas não ficam para trás como se estivessem prontos. Exportar como WAV em um disco cheio mantém o arquivo que já
  estava lá, e configurações que não podem ser salvas (disco cheio, unidade somente leitura) são avisadas, enquanto as
  configurações anteriores ficam como estavam.
* **Uma mudança de dados interrompida pode ser executada de novo:** uma mudança da pasta de dados que para, por disco
  cheio ou porque foi interrompida, termina quando você a executa de novo, sem deixar nenhum arquivo do ambiente
  cortado; remover uma parte em uma unidade somente leitura termina com uma mensagem em vez de um erro técnico.
* **Uma voz cuja exclusão parou continua na lista:** quando outro programa está com um arquivo de uma voz que você
  exclui, a voz continua na lista e o app diz por quê, até que possa ser excluída.
* **Os arquivos que o motor indica também são verificados:** um resultado ou outro arquivo de uma resposta do motor é
  verificado pelo sistema antes de o app usá-lo, e um que não pode ser usado é recusado com uma frase.

## 0.10.5

* **uv 0.13.13:** os instaladores e `setup.sh` / `setup.cmd` agora trazem o uv 0.13.13 em vez do 0.12.18, a última de
  uma série anterior que ainda cortava caminhos com espaços em alguns argumentos.
* **Local de instalação no Windows:** uma pasta de dados com caminho longo demais para o Windows (mais de 80 caracteres,
  com caminhos longos desativados) é recusada na hora com uma frase clara, em vez de a instalação falhar no meio; aspas
  em volta de um local colado são removidas, e o app inicia o motor também a partir de uma pasta com `;` no caminho.
* **Livros longos não esgotam mais a memória:** a marca d'água inaudível guardava cerca de 20 MB de memória para cada
  trecho de fala marcado, então um livro longo podia encher toda a memória do computador em poucas horas; no Windows, a
  área de trabalho podia parar de responder. Agora a marca d'água fica abaixo de 1 GB, não importa o tamanho do livro.
* **A proteção de memória no Windows conta só o arquivo de paginação que o Windows realmente pode aumentar:** ela
  supunha que um arquivo de paginação gerenciado pelo Windows podia chegar a três vezes a RAM, mas o Windows o limita a
  um oitavo do disco, então a proteção podia deixar o Mimvox usar mais memória do que o computador tinha.

## 0.10.4

* **A instalação volta a funcionar no Windows:** na 0.10.2 e na 0.10.3 o app instalado não conseguia instalar o
  mecanismo de fala nem os modelos de voz no Windows ("invalid value ... for '--constraints'"). O app passava sua pasta
  para a instalação na forma longa do Windows `\\?\D:\...`, que a instalação transformava em um endereço de arquivo
  errado. Linux e macOS não foram afetados.
* **O aviso da lista de espera aparece desde o início em um livro longo:** Livro mostrava o aviso sobre a leitura mais
  rápida na nuvem só quando o tempo para gerar já era conhecido, então no Mac, e com modelos sem estimativa de
  velocidade, ele aparecia só depois do primeiro capítulo. Enquanto a velocidade não é conhecida, agora ele aparece
  quando o livro é longo para qualquer velocidade que o computador consiga atingir: mais de meia hora de áudio no Mac ou
  no processador, mais de cinco horas em uma placa de vídeo. O tempo para gerar continua aparecendo só quando é
  conhecido.

## 0.10.3

* **O tempo para gerar um livro voltou a ser correto:** a 0.10.2 guardava uma única velocidade medida para todas as
  formas de leitura, então, depois de um livro em ucraniano lido pelo HolosTTS, cerca de 50 vezes mais rápido que o
  tempo real, um livro em inglês lido pelo OmniVoice mostrava minutos em vez de horas. Agora uma velocidade medida só
  vale para o mesmo modelo, qualidade, voz, idioma e número de vozes; com outras configurações, Livro mostra a
  estimativa com base na placa de vídeo até que um capítulo seja lido. Sem nenhum capítulo escolhido, não mostra tempo.
* **Reinício depois de uma atualização:** a entrada do AppImage no menu aponta para a nova versão assim que ela é
  instalada, também quando a atualização é instalada ao fechar, e o aplicativo reiniciado espera o antigo fechar em vez
  de, às vezes, não abrir.

## 0.10.2

* **A instalação funciona em pastas com espaços:** instalar o motor de fala e os modelos de voz falhava com
  "File not found" quando o Mimvox ou a pasta de dados dele ficava em um caminho com espaço, como `D:\Program Files`.
  Corrigido no Windows, no macOS e no Linux.
* **Outros caminhos com caracteres incomuns:** fotos com `%` no nome ou na pasta agora aparecem e entram nos vídeos;
  no Windows, **Mostrar na pasta** seleciona o arquivo mesmo quando o caminho tem espaços ou vírgulas; o desinstalador
  encontra uma pasta de dados com letras fora do ASCII, como `D:\Тарас\mimvox`; as vozes de personagens também iniciam
  a partir dessas pastas; a entrada do AppImage no menu do Linux abre o aplicativo mesmo quando a pasta pessoal tem um
  `%` no nome.
* **O ffmpeg no Linux vem do GitHub:** quando o ffmpeg não está instalado, a instalação baixa uma versão portátil. O
  site de onde ela vinha muitas vezes não respondia a tempo, e essa etapa falhava; agora a instalação usa as mesmas
  versões que no Windows.
* **Quanto tempo um trabalho leva, antes de começar:** Livro mostra o tempo para gerar os capítulos escolhidos,
  primeiro com base na placa de vídeo ou no processador e, depois que um capítulo é lido, com base na velocidade real
  deste computador. Falar mostra o tempo ao lado da contagem de palavras quando a fala passa de um minuto, Treinar diz
  quanto tempo um treinamento levou neste computador, e Editar informa o tempo antes de uma dublagem com base em
  resultados anteriores.
* **Uma lista de espera para uma licença de pagamento único planejada:** Livro (para trabalhos de mais de 30 minutos),
  Treinar e o aviso "Nenhuma GPU encontrada" têm uma linha com **Entrar na lista de espera**, que abre uma página da
  web; o próprio aplicativo não envia nada. **Não mostrar novamente** esconde a linha de vez. O Mimvox continua
  gratuito.
* **O OmniVoice fala mais seis idiomas:** hebraico, malaio, tagalo, khmer, laosiano e birmanês, que agora funcionam
  sem o VoxCPM2 ou o Chatterbox. Com o VoxCPM2 instalado, o Auto e o Design continuam escolhendo o VoxCPM2 para
  hebraico, khmer, laosiano e birmanês, idiomas em que ele fala com mais clareza.
* **As notas da versão também acompanham a troca de idioma:** até reiniciar, a janela Atualizações mostrava as notas
  no idioma em que o aplicativo tinha sido aberto. Os títulos do player, as observações de gravação, as mensagens da
  instalação e do treinamento e o erro da porta da API agora também mudam na hora.

## 0.10.1

* **Remover o ruído de fundo de um take gravado:** um take salvo tem um seletor **Original | Sem ruído** ao lado de
  **Ouvir**. **Sem ruído** usa uma cópia sem o ruído de fundo no treinamento, no clipe de referência e em Falar;
  **Original** traz de volta a gravação sem alterações. O ruído é removido enquanto você grava (DPDFNet2, da Ceva,
  baseado no DeepFilterNet, um modelo de 10 MB que roda no processador), então a cópia já está pronta quando você para,
  mesmo em um computador sem placa de vídeo. Trocar enquanto o take toca continua do mesmo ponto, o que facilita
  comparar os dois. O componente opcional **Remoção de ruído melhor**, em Configurações > Módulos, gera cópias mais
  limpas (Inworld Voice Isolator), feitas na primeira vez que você clica em **Sem ruído**. Esta versão precisa de uma
  atualização da instalação.
  No macOS 13 só funciona a **Remoção de ruído melhor**, pois o DPDFNet2 precisa do macOS 14.
* **A fala gerada é marcada como feita por IA:** toda voz que Falar, Livro, Editar e Design geram (também pela API e
  pelo MCP) leva uma marca d'água inaudível (o Perth, da Resemble AI), e os arquivos dela, uma etiqueta "AI-generated
  with Mimvox", mantida nas exportações e nos vídeos.
* **O treinamento não é mais parado por falta de memória quando há memória de sobra:** no Linux, uma pausa curta, como a
  de um treinamento salvando o progresso, contava como falta de memória mesmo com a maior parte da RAM livre. Agora o
  Mimvox só para um modelo quando o computador também precisa ler memória de volta do disco.
* **O OmniVoice consegue usar uma voz nova em placas como a GTX 1650:** a verificação de um novo clipe de referência
  falhava nelas, porque os pesos de meia precisão do Whisper dão resultados inválidos nessas placas. Agora o Whisper
  roda de novo em precisão total e continua assim pelo resto da sessão.
* **O MCP lista os modelos:** a nova ferramenta `list_models` informa cada modelo de clonagem de voz instalado, com os
  idiomas dele e as marcas de fala que ele usa. As ferramentas de livro e de Falar de novo dizem que as marcas funcionam
  ali também, e agora as ferramentas chamam o Redub de Editar (Edit), como o aplicativo.
* **Trocar o idioma do aplicativo muda todos os textos de uma vez:** os cards de gravação são carregados de novo no novo
  idioma, as linhas de erro antigas somem, e as etapas da instalação mostram os nomes no novo idioma.
* **Auto voltou à lista de modelos de Falar em ucraniano:** com o HolosTTS instalado, a lista mostrava o HolosTTS, mas
  não o Auto.
* **Os textos ficam longe das bordas:** uma parte da gravação com título de duas linhas tem espaço acima e abaixo, e o
  botão de exportação no card Resultados de Falar fica dentro do card em todos os idiomas.

## 0.10.0

* **O aplicativo em 15 idiomas:** um botão com uma bandeira na barra superior escolhe o idioma: inglês, ucraniano,
  russo, alemão, francês, espanhol, italiano, japonês, chinês simplificado, português do Brasil, coreano, hindi, turco,
  polonês e indonésio. Na primeira vez que é aberto, o aplicativo usa o idioma do sistema. Todas as telas seguem esse
  idioma: a instalação, Voz, Falar, Livro, Editar, Design, Configurações, o player, as atualizações, as caixas de
  diálogo de arquivos, as mensagens de erro e as próprias mensagens do motor de fala (erros, etapas da instalação,
  observações de gravação, níveis de leitura e predefinições). As descrições do Design para o VoxCPM2 continuam em
  inglês, porque é o modelo que as lê. Clientes da API e do MCP continuam em inglês, a menos que peçam outro idioma com
  `engine.language`.
* **Notas da versão no seu idioma:** a janela Atualizações e o aviso de atualização mostram as notas de cada versão no
  idioma do aplicativo.
* **Entrada do menu e pedido do microfone traduzidos:** a entrada do aplicativo no menu do Linux e a pergunta do macOS
  sobre o acesso ao microfone seguem o idioma do sistema nos mesmos 15 idiomas.
* **O README em 15 idiomas,** cada um com os próprios botões de download; uma barra de idiomas abaixo do título alterna
  entre eles.
* **Todo texto cabe na menor janela:** nos 15 idiomas, em 1040×620, os títulos dos modos de Editar quebram em duas
  linhas em vez de invadir o card seguinte, o Livro mantém os botões Ler o livro e Pausar à vista (a parte das vozes
  rola), o menu de idiomas rola em vez de sair da janela, o menu de exportação mostra todos os controles de foto, e
  textos que eram cortados com "…" agora quebram a linha. Um teste verifica cada tela em cada idioma nesse tamanho.
* **Marcas de fala para todos os modelos:** escreva `[laugh]`, `[sigh]`, `[oh]`, `[ah]` ou `[hmm]` para um som,
  `[whisper]`, `[shout]`, `[sad]`, `[happy]` ou `[angry]` para ler o resto da frase nesse estilo, e `[slow]` ou
  `[fast]` para a velocidade. O botão **Marcas** em Falar as insere e diz quais grupos o modelo escolhido não usa e
  qual modelo usa; elas ficam destacadas no texto, e uma linha abaixo dele lista as marcas que o modelo ignora. As
  mesmas marcas funcionam em Livro, Editar, na API e no MCP ([#213](https://github.com/tarpetos/mimvox/issues/213)).
* **Um guia em Falar:** **Como as marcas funcionam**, na lista de Marcas, explica as marcas, o acento das palavras
  (`+` antes da vogal tônica) e os fonemas do OmniVoice, com um exemplo de cada; a seta dele volta para a lista. A
  contagem de palavras e a duração da fala foram para a linha abaixo da caixa de texto, e **Abrir arquivo de texto**
  virou um ícone, então a linha acima do texto cabe em todos os idiomas.
* **Falar percebe texto em outro idioma:** quando o texto parece estar em um idioma diferente do escolhido, uma linha
  abaixo de **Idioma** avisa, e **Trocar** escolhe o idioma do texto.
* **Quatro abas:** Voz (Gravar e Treinar atrás de um seletor "1 Gravar | 2 Treinar", com o progresso do treinamento na
  aba), Falar, Editar (antes Redub), Design; as abas têm a largura dos próprios nomes em todos os idiomas.
* **Um vídeo toca na barra do player:** a imagem dele aparece em miniatura ao lado do título em todas as telas. Um
  clique a mostra grande, e ali um clique pausa ou retoma; Esc, um clique fora dela ou outra aba a devolvem ao lugar.
  Um clique duplo (ou o botão de tela cheia) mostra só a imagem na tela inteira; Esc sai da tela cheia.
* **Volume na barra do player:** um controle deslizante e um botão de silenciar; o nível fica salvo para a próxima vez
  que o aplicativo for aberto.
* **As mensagens não cobrem mais os botões:** agora uma mensagem aparece abaixo da barra superior; antes ela cobria por
  alguns segundos o Gerar e os outros botões na parte de baixo de uma tela.
* **Editar sem voz:** a linha que pede para você adicionar uma voz quebra em vez de ficar por baixo do botão principal.
* **O modo Livro continua rápido com livros longos:** só os capítulos perto da parte visível da lista são montados, e
  o hash dos capítulos de um livro lido não é mais recalculado a cada redesenho. Com um livro de 46 capítulos,
  redesenhar Falar leva 0,85 ms em vez de 1,3 a 2,1 ms, e mover o ponteiro sobre ele, 0,35 ms por quadro em vez de
  0,5. As builds de desenvolvimento compilam as dependências otimizadas, o que as deixa cerca de três vezes mais
  rápidas.
* **Um Mac ocupado roda os modelos em vez de pará-los:** com muitos programas abertos, o macOS move a memória ociosa
  deles para o swap enquanto um modelo carrega, e o Mimvox parava o OmniVoice por causa disso com 30% da RAM
  disponível, então nada conseguia falar. Agora um modelo só é parado quando o Mac lê de volta a memória do swap, que é
  quando ele fica lento. Em um Mac de 24 GB com Chrome, Telegram e Cursor abertos, o OmniVoice volta a falar; ao lado
  de um programa que mantém 13 GB ocupados, ele ainda é parado em menos de um segundo.
