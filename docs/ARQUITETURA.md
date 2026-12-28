# Arquitetura do AssisBrowser

Estado em 14/12/2026: 0.2.0 (esqueleto + janela nativa). Este documento diz como o navegador se
organiza, o que já existe e a ordem das próximas etapas.

## Linguagens que o navegador executa

| Papel na web | No AssisBrowser | Repositório |
| --- | --- | --- |
| HTML | **HTDL** (`<div type="...">`), 0.1, 0.2 e 0.3 | [Hypertext-Div-Language-HTDL-](https://github.com/Vibe-O-Coder/Hypertext-Div-Language-HTDL-) |
| CSS | **FluxStyle** (`.fs`): fluxos, `bind`, layout e pintura | [FluxStyle-FS-](https://github.com/Vibe-O-Coder/FluxStyle-FS-) |
| animação/transições do CSS | **SansSCript** (`.sscr`), complemento do FluxStyle: movimento, molas, física | [SansSCript-SSC-](https://github.com/Vibe-O-Coder/SansSCript-SSC-) |
| JavaScript | **AssisWeb**: o AssisScript com sintaxe parecida com JS, rodando isolado por página | (a criar, etapa 5) |

O navegador em si é AssisScript nativo. O HTML/CSS/JS da web aberta entra
depois por adaptadores que convertem para HTDL/FluxStyle/AssisWeb (etapa 5); o
motor visual só conhece HTDL.

## Camadas

```text
 assisbrowser.assis   opções, ciclo de vida, saída (PNG/PPM/texto; janela depois)
        |
 motor/interface      moldura: abas, endereço, selo de privacidade, páginas de erro
 motor/aba            uma aba: endereço -> política -> documento -> estilo -> quadro
        |                          (arquivo local, ou página da rede via motor/rede)
        |
 motor do AssisScript (std/):  documents + htdl  ->  flowpage (FluxStyle)
                               -> pageframe (layout, quebra de linha, foco, hit test)
        |
 motor/pintor         quadro diagramado -> comandos de desenho na tela
 motor/raster         rasterizador por software + fonte bitmap + PNG/PPM
        |
 plataforma/janela    Linux: Xlib (XPutImage, eventos, XTEST nos testes)
                      Windows: user32/gdi32 (SetDIBitsToDevice, fila de mensagens)
                      macOS: a fazer (Cocoa) sobre a mesma tela
```

Decisões:

- **Desenho por software primeiro.** O rasterizador próprio roda igual em
  todo sistema e permite testar a renderização pixel a pixel na CI. A janela
  nativa só recebe os pixels prontos, então portar para Linux e macOS é trocar
  a "apresentação", não o motor.
- **A métrica de texto é uma só.** `pintor::medir` é a mesma conta que
  `raster::Tela.texto` usa ao desenhar, então o que o layout quebra é o que
  aparece.
- **A página nunca toca a moldura.** A interface é desenhada pelo navegador,
  com recorte próprio; o conteúdo só pinta dentro da área da página.
- **Privacidade como padrão de código, não opção.** Sem telemetria. Nenhuma
  conexão sem a camada de rede com permissões por origem. Endereços de rede
  hoje são recusados com mensagem clara, e o teste verifica que nada sai.

## De onde vem cada parte do motor

O motor de página (documentos, FluxStyle, layout, leitura, edição, worker) foi
construído dentro do AssisScript e agora mora em `std/` deste repositório
(22 módulos). O AssisScript guarda uma cópia sincronizada por
`tools/sync-ecosystem.py` (raiz `ASSISBROWSER_ROOT`), porque os testes e
exemplos de lá ainda os usam; a fonte oficial é aqui. HTDL, FluxStyle e
SansSCript vêm dos repositórios próprios pelo `ASSIS_PATH`, com este
repositório na frente para que `import "std/pageframe.assis"` ache a versão
daqui.

## Limites conhecidos do esqueleto

- Layout do `pageframe`: até 256 caixas e 256 nós estilizados por página.
  Desenha as 29 propriedades do FluxStyle 0.3: cantos (`paint.radius`),
  borda (entra no padding, como `box-sizing: border-box`), limites mín./máx.,
  margem, `grow` (row sem wrap: os irmãos precisam de largura explícita;
  coluna: só com altura fixa), `text.lineHeight`, `justify`, `wrap` em row e
  os destinos de apresentação `target.scale`, `target.rotate` e
  `target.opacity`. Esses três não mudam o layout: a subárvore vai para uma
  camada desenhada sobre preto e sobre branco (dá cor e alfa sem canal alfa),
  composta com escala e rotação em torno do centro da caixa; escala presa em
  0..16 e opacidade em 0..1. O clique continua usando a caixa do layout, e o
  conteúdo dos filhos não é recortado pelos cantos arredondados.
- Trechos em linha (`emphasis`, `strong`, `code`, `span` e links dentro de
  parágrafo) têm estilo próprio, mas só aceitam `paint.background`,
  `paint.text` e `text.weight` na folha; tamanho de texto, margens ou
  layout num trecho são recusados (203). Links em linha respondem ao clique,
  mas ainda não entram na ordem de foco do Tab.
- HTDL 0.3: `video` e `audio` não tocam (sem decodificador nem rede); a caixa
  mostra o nome acessível e um símbolo de tocar, e `poster` e `track` não são
  baixados. `progress`, `meter` e `input kind="range"` são desenhados com o
  valor do documento. `dialog` só aparece com `open="true"`.
  `small`, `subscript` e `superscript` usam o tamanho do texto da caixa (um
  pedaço de linha ainda não muda a métrica): `small` sai em cor mais fraca, e
  sub/sobrescrito sem deslocamento.
- Formulários: checkbox, radio (pelo grupo de mesmo `name` no mesmo `form`),
  label, range e campos de texto respondem a clique e teclado, e os valores
  ficam na aba enquanto ela está aberta (sobrevivem a rolagem e zoom, não a
  recarregar). Ainda não há envio de formulário (`button action="submit"` não
  faz nada), validação visível, `select` e `textarea` editáveis, seleção com o
  mouse arrastando, copiar e colar, IME, nem caracteres fora do Latin-1 pelo
  teclado no X11. O texto do campo ainda não tem limite de largura além da
  caixa: com foco, ele corre para o cursor ficar à vista.
- Tabela simples: colunas de largura igual (com `columns` para juntar
  células), sem largura pelo conteúdo.
- Fonte vetorial só com Latin (até U+024F nas larguras pré-calculadas; o
  resto passa pelo cmap) e sem hinting nem kerning; negrito usa a variante
  Bold e itálico é inclinado (não há arquivo itálico). A moldura ainda usa a
  fonte bitmap.
- A árvore acessível chega ao Linux por AT-SPI: papel, nome, estados,
  caixas, foco e, desde a 0.12.1, as interfaces Text (texto e cursor em
  caracteres; o campo de senha vira "•"), Action (DoAction vira um clique no
  centro da caixa) e Value (0 a 100). Ainda faltam: coordenadas de tela
  (vale a origem da janela), caixa de cada caractere, mudar o cursor ou o
  valor pelo leitor de tela, EditableText e acionar um link em linha (o
  clique vai ao centro do parágrafo dele). No Windows, a mesma árvore vira
  objetos IAccessible (MSAA, plataforma/msaa.assis, 0.12.2): papel, nome,
  valor, estados, posição na tela, foco, accHitTest e accDoDefaultAction.
  Faltam UI Automation e IAccessible2 (texto por caractere).
  NSAccessibility (macOS) vem com a janela Cocoa. Também faltam IME e cursor de mão em links.

## Próximas etapas

A. **Janela nativa** (feito em 0.2.0 para Linux X11 e Windows, sem DLL em C:
   o AssisScript chama Xlib e user32/gdi32 direto pela ABI C). A janela
   apresenta a tela inteira como bitmap; o Windows lê tudo da fila de
   mensagens (o único callback é o WM_GETOBJECT do MSAA). macOS (0.14.1):
   Cocoa por objc_msgSend, sem Objective-C compilado. NSWindow sem estrutura
   por valor (setContentSize: com dois doubles), NSPoint/NSRect lidos por
   NSInvocation, laço com nextEventMatchingMask (como o PeekMessage), pixels
   num CGImage BGRX posto na camada da contentView; Command vale como Ctrl.
   Rede (1.0.1): processo de rede por posix_spawn e
   libcurl, conexão local (WebAssis) pela libSystem. Retina (1.0.3):
   raster::Tela tem escala (pixels por ponto); quem desenha fala em pontos e a
   tela multiplica áreas, texto (a fonte vetorial no tamanho x escala) e
   camadas; a janela lê backingScaleFactor a cada volta e põe contentsScale
   na camada. Cenas 3D ainda saem em pontos (cada ponto vira um bloco) e a
   moldura usa a fonte bitmap ampliada. --escala-tela N faz o mesmo no
   --png/--ppm. IME (1.0.4): um NSTextView do
   sistema é o primeiro respondedor e compõe (acento morto, chinês, japonês,
   coreano); fica com tamanho 0 e aparece no lugar do cursor
   (Janela.lugar_do_texto) só enquanto há texto marcado; o texto confirmado
   vira eventos TEXTO, e as teclas durante a composição são do IME. Falta no
   macOS: NSAccessibility. Scripts (1.0.2): o auxiliar acha a
   libassis_worker_v1.so por DYLD_LIBRARY_PATH e o compilador entra em
   sandbox_init (pure-computation) antes de ler a fonte. Faltam também
   Wayland e cursores. Foco por Tab (feito em 0.3.0): Tab e
   Shift+Tab passam por links em bloco, botões e inputs; o foco ganha
   contorno, a página rola até ele e Esc tira o foco antes de fechar.
B. **Motor no repositório próprio** (feito em 0.2.0): `std/` com 22 módulos;
   `providers/` (MSAA, IME do Windows) continua no AssisScript por enquanto.
C. **HTDL 0.2 no layout** (feito em 0.2.0 para blocos): citação, código
   pré-formatado, tabela, figura, detalhes, seleção, área de texto,
   separador e quebra de linha. Trechos em linha com estilo: o `pageframe`
   guarda cada trecho (`TextSpan`) e divide as linhas em pedaços de estilo
   único (`Piece`, com posição relativa à linha); o pintor desenha negrito,
   itálico sintético, fundo do `code` e link sublinhado, e `hit` acha links
   em linha. HTDL 0.3 (feito): mídia como área com o nome acessível,
   `definitions`, `dialog`, `group` com `legend` (e `disabled` passa para os
   campos), `progress`, `meter`, inputs `radio` e `range` e os trechos
   `mark`, `small`, `abbreviation` (sublinhado pontilhado), `time`,
   `subscript`, `superscript` e `keyboard`. Campos de texto agora entram no
   quadro com contorno e placeholder (antes o tipo interno 24/25 deles
   coincidia com `span`/`emphasis` e eles sumiam).
D. **Folha padrão do navegador** (feito em 0.2.0): `motor/padrao.fs` em
   FluxStyle 0.2, avaliada como programa separado; o valor do autor vence
   quando ele define a propriedade (doc 14 §3). Temas (feito): claro, escuro
   e alto contraste (`motor/tema.assis`), escolhidos com `--tema` ou trocados
   com F7. O quadro marca quais cores de fundo, texto e borda vieram da folha
   do autor. No escuro, a moldura e as páginas sem cores próprias escurecem; a
   página que escolhe qualquer cor fica como o autor fez, para não haver texto
   claro em fundo claro. No alto contraste, como o modo de contraste do Windows,
   o navegador decide todas as cores (fundo preto, texto branco, links e foco
   amarelos, desativados em verde, `mark` em realce). Falta: guardar o tema
   entre sessões e entregar `env.colorScheme`/`env.contrast` do FluxStyle à
   página (a biblioteca não lista as entradas por origem ainda).
E. **Abas, histórico, favoritos e configurações.** Feito em 0.3.0: links entre
   páginas locais, histórico por aba (50 entradas, como o Firefox descarta o que
   estava à frente), barra de endereço editável e até 8 abas. Cada aba guarda
   o próprio motor carregado; trocar de aba não relê o arquivo. Falta:
   favoritos, configurações e personalização da moldura em FluxStyle, perfil
   local, limpeza de dados por site.
F. **Rede com permissões** (entrega 1 feita em 0.8.0, perfis em 0.8.3, veja
   "Rede" abaixo): HTTP(S) do AssisScript (`std/http`) num processo à parte,
   por trás de uma política por origem; perfis com decisões por site e
   armazenamento particionado; páginas HTML convertidas e auditoria
   (`docs/AMEACAS-REDE.md`) em 0.9.1. Falta: a barra de permissão.
G. **SansSCript na tela** (molas em 0.4.0, mundos físicos em 0.5.0): a página pode ter um
   `pagina.sscr` ao lado. O FluxStyle recebe do navegador `self.hovered`,
   `self.focused`, `self.pressed` e `env.reducedMotion` por nó
   (`flowpage.refresh_host`, que pergunta ao programa a origem de cada input),
   e as molas da SSC 0.2 levam `offsetX/Y`, escala, rotação e opacidade até o
   destino, um quadro a cada ~16 ms só enquanto algo se move. `--reduzir-movimento`
   faz as molas irem direto ao destino. Mundos da SSC 0.3: depois do layout,
   `pageframe.bind_worlds` acha as regiões (`program.region`) e oferece as
   caixas dos descendentes como corpos; o mundo abre em repouso (`settle`) e só
   é refeito quando as caixas relativas à região mudam (rolar não reinicia).
   O compositor soma `offset()` do corpo ao deslocamento; o ponteiro agarra,
   arrasta e arremessa corpos `draggable`, o foco protege o corpo, e um corpo
   com mola em `offsetX/Y` é `S301`. Abas de fundo e janela minimizada não
   animam (o tempo não conta), e a preferência de movimento do sistema (GTK, KDE,
   Windows) liga o modo reduzido, lida em `plataforma/preferencias.assis`.
J. **Seleção e cópia** (feito em 0.6.0): posições são bytes do conteúdo do
   quadro, estáveis entre layouts do mesmo documento; `motor/selecao.assis`
   mapeia ponto -> posição (pela mesma métrica do layout), pinta o destaque e monta o
   texto (espaço entre linhas quebradas pelo layout, nova linha entre caixas).
   `Janela.copiar` vira dona do CLIPBOARD/PRIMARY no X11 e responde aos
   SelectionRequest; no Windows usa CF_UNICODETEXT.
H. **AssisWeb**: scripts de página isolados (worker do AssisScript), API
   limitada concedida pelo navegador.
I. **Busca**: WebAssis como padrão, Google e DuckDuckGo como opções explícitas,
   sem fallback silencioso para outro provedor.

## Bibliotecas de componentes (0.7.4, HTDL 0.6)

Antes do parse, `htdl::library_links` lista os `src` dos `components` do
`head`, na ordem da página. Ele só faz a sintaxe e descarta o candidato, então
funciona mesmo quando a página usa componentes que só existem nas bibliotecas.
Em `motor/bibliotecas.assis`, cada
`src` é resolvido como um link local, a partir da pasta da página
(`navegacao::resolver`), e o arquivo de até 256 KB vai para `htdl::Libraries`.
O que não abre vira `add_missing`: arquivo ausente, `https://` (rede
desligada), fragmento ou página que chegou pela memória. Depois a aba chama
`htdl::load_catalog_with`, e o parser confere tudo. Biblioteca ausente ou
inválida dá H208 no `components` e a página não abre. O quadro ignora
o elemento `components` (tipo 68), como ignora `title` e `meta`.

## Acessibilidade (0.7.3)

`motor/acessibilidade.assis` monta a árvore acessível do quadro: cada caixa
com papel vira um nó (papel, índice da caixa, profundidade, estados, valor Q16,
nível de título, caixa na tela), e os links em linha viram filhos da caixa do
texto. Caixas só de arranjo (`body`, `container`) não entram, e os filhos sobem
um nível. Regras:

- o papel vem do tipo HTDL e do controle (`input` vira caixa de marcar, opção,
  faixa, campo ou campo de senha); o FluxStyle não muda papel nem nome;
- o nome é o de `Frame.name` (`a11y-label`, `label for`, texto, `alt`); um
  grupo sem nome usa a legenda;
- estados: foco, desabilitado, marcado, obrigatório, fora da tela;
- a árvore não guarda ponteiros do documento, só índices do quadro que a
  montou, e a página nunca a lê.

`--arvore` imprime a moldura (janela, aba, botões, endereço) e a árvore da
página, um nó por linha. O MSAA não precisou de `export fn`: a tabela de
métodos IAccessible é feita de `c_callback` (síncronos na thread principal,
dentro do laço de mensagens). A proposta com as fases seguintes (AT-SPI por D-Bus em
AssisScript, MSAA, NSAccessibility com a
janela macOS) está em https://claude.ai/artifact/W1zyNmJyr5wPW4EQERWgfy.

## Scripts AssisWeb na aba (0.8.2)

O `script` do head (`format="source"`) roda no `webpage::Page` do AssisScript,
como bytecode ASV3, isolado da janela: a página só lê e muda o que a API
AssisWeb deixa (texto, oculto, desabilitado, marcado, estado, console).

- `motor/scripts.assis` (`Script`): carrega o bytecode com o documento, roda o
  `main` (evento Load) e os eventos da fila com limite de trabalho, e entrega
  os cliques. O índice dos nós do webpage é a ordem de `htdl::query`, a mesma
  que ele usa no `load`.
- As mudanças nunca tocam o documento HTDL. Depois de cada evento a aba põe
  no `flowpage::Page` o que mudou (`script_set`: `SCRIPT_TEXT`,
  `SCRIPT_HIDDEN`, `SCRIPT_DISABLED`, `SCRIPT_CHECKED`), e o `pageframe` lê isso
  no próximo layout: o texto do nó troca o dos filhos, e oculto/desabilitado
  valem no lugar dos atributos. Foco, campos digitados e marcas seguem iguais,
  porque os nós não mudam.
- Clique do mouse, Enter ou Espaço num `button` com `on:click` viram o evento
  do script. O `pageframe` passa a aceitar `script` e `on:click`; os outros
  eventos (chaves 26..30) continuam recusados.
- O console vai para o terminal, uma linha `console: nível: texto` por
  entrada. Script recusado ou parado não impede a página de abrir; o
  terminal diz o código.

### Compilar os scripts (0.8.5)

O navegador compila o script da página sozinho, num processo auxiliar
(opção E da proposta https://claude.ai/artifact/Bq6iVztcEuH5TFqroAxfB3):

- `assisbrowser-scripts` fica ao lado do navegador, com o compilador `assis`
  e a biblioteca do sandbox (`libassis_worker_v1.so` /
  `assis_worker_v1.dll`). Só ele importa `std/pagecompiler`, então o
  navegador continua abrindo sem esses arquivos: falta qualquer um e a
  página abre sem o script, com o aviso no terminal.
- Abre na primeira página com script, como o processo de rede
  (`plataforma/processo.assis`, chave nova na entrada, porta na saída,
  conversa por 127.0.0.1 com `compilacao/protocolo.assis`). No Linux o
  ambiente do auxiliar tem só `LD_LIBRARY_PATH=<pasta dele>`, para achar a
  biblioteca; no Windows a DLL ao lado do .exe já é achada.
- A compilação roda no sandbox do `pagecompiler` (128 MiB, 3 s de CPU, 10 s
  de prazo, sem rede). O ASV3 volta e o `webpage::Page` confere de novo no
  `load`.
- A fonte é o `src` do `script` (`format="source"`): `.aw` é AssisWeb, o
  resto AssisScript de página. Página local: arquivo relativo a ela, até
  64 KiB. Página da rede: só da **mesma origem**, pelo processo de rede, sem
  redirecionamento. `src` de outra origem nem é pedido. `format="wasm"`
  ainda não roda.

`--auxiliar-scripts <executável>` troca o auxiliar (testes) e
`--script-compilado <arquivo.asv3>` ainda roda um bytecode pronto. Exemplos
em `exemplos/assisweb/` (`contador.htdl`, AssisScript; `visitas.htdl`,
AssisWeb `.aw` com storage).

`net`: a cada volta do laço a aba entrega os pedidos do script. Só GET de uma
página da rede para a **mesma origem** sai, pelo mesmo processo de rede das
páginas (sem seguir redirecionamento; o status volta para o script). Outra
origem, POST ou página local recebem -1 sem nada sair da máquina; falha de
rede vira -2.

`storage` (0.8.4): o script de uma página da rede começa com o storage da
origem guardado no perfil (`Perfil.ler_site`), e o que ele grava ou tira vai
para o perfil depois de cada evento (`Perfil.gravar_site`, cota de 5 MiB por
site; um valor que estoura fica de fora). Por isso o script só começa depois
que a página abre (`Aba.iniciar_script`), quando o endereço final é
conhecido. `--privado` começa vazio e não grava nada; páginas locais não têm
origem e não gravam.

### Classes, estado por nó e temporizadores (0.9.2)

A fase 6a da API web (`toggleClass`/`addClass`, `node.setState`,
`timers.after`/`every`) chega ao estilo:

- Depois de cada evento, `Script.aplicar` lê `classes_changed`/`class_*` e
  `node_state_changed`/`node_state` do `webpage::Page` e chama
  `clean_changes()`. Um nó que o script já mexeu fica marcado até a página
  sair.
- As classes vão para `flowpage.script_classes`, que usa
  `Program.override_classes` (FluxStyle): os seletores `.classe` da folha do
  autor e da padrão veem a lista do script no lugar do atributo `class`.
- O estado vai para `flowpage.script_state`. Em `refresh_host`, cada entrada
  `state("chave", padrão, scope: node)` recebe o valor do nó (bool, ou número
  inteiro). `state` de página ainda usa o padrão.
- Depois disso a aba reavalia o FluxStyle e refaz o layout. Se a folha não
  fecha com as mudanças (por exemplo 302, duas regras no mesmo nó), o script
  para e a página volta ao estilo sem elas.
- Temporizadores: o relógio do script começa em 0 quando ele carrega. Só a
  aba da frente avança (`Aba.avancar_script`): a janela acorda a cada ~16 ms
  enquanto há temporizador, e as abas de fundo ficam paradas. Sem janela,
  `--avancar <ms>` passa o mesmo relógio.

Exemplo em `exemplos/assisweb/lampadas.{htdl,aw,fs}`.

### Acrescentar e remover nós (0.11.1)

A fase 6b da API web deixa o script acrescentar uma cópia de um componente
do head (`node.append("x-nome")`, HTDL 0.4) e remover nós (`node.remove()`).
O documento HTDL não muda no lugar: cada mudança vira um documento novo.

- Depois de cada evento, `Aba.estrutura_do_script` pega `change_patch` do
  `webpage::Page` (o HTDL com a mudança), valida com `load_catalog` (ou
  `load_catalog_with`, com as bibliotecas `.htdc` da página, que a aba
  guarda) numa instância nova da loja e chama `change_applied`. Um HTDL que
  não valida vai para `change_rejected`, e o script recebe a falha. Se
  documento e script não conferem, o script para.
- Os índices do script são posições no documento, então todos os nós passam
  de novo ao flowpage depois de uma mudança.
- O texto digitado nos campos passa para o documento novo pelo `id` do
  campo, ou pela posição quando não há `id`. O foco segue a mesma regra;
  ponteiro e seleção recomeçam.
- Limite conhecido: o texto que o script põe num nó só aparece se o nó
  desenha texto (parágrafo, título...). Num `article`, os filhos continuam
  com o texto deles.

Exemplo em `exemplos/assisweb/tarefas.{htdl,aw}`.

## Cenas 3D (0.9.0)

A `scene` da HTDL 0.7 é desenhada por um compositor 3D próprio, por software,
em `motor/cena3d.assis` (etapa 2 do plano "FluxStyle e SansSCript 1.0: 3D em
tempo real"). Tudo é inteiro e igual em toda máquina, então a CI confere pixels.

- **Layout:** a `scene` vira uma caixa de `width` x `height` (padrão 300x150,
  limitada à largura disponível; `layout.width`/`height` do FS mandam). Fundo
  padrão `#e9eef2`, ou o `paint.background` da folha. Os filhos dela não viram
  caixa: `model`, `camera` e `light` vão para a lista de itens de cena do
  `pageframe` (`scene_item_count`, `scene_item_at`), e o conteúdo alternativo
  some enquanto a cena é desenhada.
- **Itens:** cada um guarda pai, papel, forma, cor (`paint.background`, padrão
  `#7c9cbf`) e as nove propriedades do FS 0.5 (`target.x/y/z`,
  `rotateX/Y/Z`, `scaleX/Y/Z`; `target.scale` multiplica as três). No
  `compose`, as molas do SSC 0.4 (canais 6..14) substituem os destinos, como no 2D.
- **Desenho:** matrizes do `fluxspace` (FS 0.5), compostas de pai para filho.
  Formas prontas de tamanho 1 (`box`, `sphere`, `plane`, `cylinder`, `cone`).
  Sombreamento por face com luz ambiente, direcional (o eixo +z da luz aponta
  para ela) e pontual/spot (pela posição); sem `light`, ambiente 0.35 e uma
  direcional de cima, da esquerda e da frente. A primeira `camera` é a ativa
  (posição e giro dela; sem escala); sem câmera, fica em z = 4 olhando para −z,
  campo de visão de 50 graus. Z-buffer por pixel, cobertura com subpixel de 1/16.
- **Limites:** 256 itens por página, 65536 triângulos por cena, 2048x2048 px por cena.

Exemplo em `exemplos/cena-3d.htdl` (com `cena-3d.fs`).

## Luzes, materiais e modelos .glb (0.10.0)

Etapa 3 do plano 3D: o compositor lê a aparência do FluxStyle 0.6 e desenha
arquivos glTF binários.

- **Itens:** o `pageframe` guarda mais dez valores por item (`SceneLook`, por
  `scene_item_look`): `material.emissive/roughness`, `light.color/intensity/
  range/angle`, `camera.fov/near/far/active`. `material.color` vence
  `paint.background` na cor do item; `scene.background` vence o fundo da caixa.
  O alfa dessas cores ainda não conta (desenho opaco).
- **Luz:** por canal (R, G, B), Lambert mais brilho Blinn-Phong (`roughness` 1 =
  fosco; expoente até 64). A luz é calculada nos três vértices de cada face com a
  normal da face e a cor é interpolada: a face continua plana, mas spot,
  alcance (`range`, queda suave até zero) e luz pontual variam sobre ela. O
  `plane` virou uma grade 16x16 para a luz ter onde variar. `directional` e
  `spot` iluminam para o −z local. Padrões: ambiente 0.35 e as outras 1; com luzes
  mas sem ambiente, ambiente branca 0.15.
- **Câmera:** a primeira com `camera.active` verdadeiro, senão a primeira.
  `fov` vertical, `near` (padrão 0.05) e `far` (padrão 1000; um triângulo todo
  além de `far` some).
- **Recorte:** cada triângulo é cortado no espaço da câmera pelo plano perto e
  pelas quatro bordas da área visível antes da projeção (polígono de até 8
  vértices, em leque). A ponta de fora da aresta é sempre a origem da
  interpolação, para dois triângulos vizinhos darem o mesmo ponto. O z-buffer
  guarda 2^44 / profundidade, que é linear na tela e por isso correto em
  perspectiva.
- **.glb (`motor/glb.assis`):** a aba lê o `src` de cada `model` (só arquivo
  vizinho de página local por enquanto; da rede, depois) até 16 MiB e entrega a
  `glb::Modelos`, que guarda vértices já no espaço do model e triângulos com a cor
  do material. Lê: cabeçalho e blocos JSON/BIN, cena padrão (ou os nós sem pai),
  nós com `matrix` ou `translation/rotation/scale` (quatérnio para matriz em
  Q24), malhas `mode` 4 com `POSITION` float32 e índices u8/u16/u32 (ou sem
  índices), `baseColorFactor` e `doubleSided`. Números do JSON viram ponto fixo
  direto do texto e os float32 são decodificados bit a bit: nada de ponto
  flutuante. Recusa o arquivo inteiro com `extensionsRequired`, `sparse`, buffer
  com `uri`, dado fora do BIN, ciclo de nós ou limites (64 modelos, 196608
  vértices, 65536 triângulos por página): o model fica vazio e a página abre.
  `tools/gerar-glb.py` gera o exemplo `exemplos/cena-3d-modelo/casa.glb`.
- **Falta:** texturas, normais e cores por vértice do glTF, animação e skin;
  `.glb` pela rede; `controls`, clique e hover em `model`, mundos 3D do SSC 0.5,
  os `model` na árvore acessível, voltar ao conteúdo alternativo com o 3D
  desligado e contar os triângulos por página (hoje é por cena).

## AT-SPI no Linux (0.7.5)

Leitores de tela do Linux (Orca) leem a árvore pelo barramento de
acessibilidade, um D-Bus próprio. Tudo é AssisScript, sem libdbus nem
libatspi:

- `plataforma/dbus.assis`: cliente D-Bus mínimo. Escreve e lê mensagens
  little-endian (tipos básicos, arrays, structs, variantes), conecta por
  socket Unix (`unix:path=` e `unix:abstract=`), autentica com `EXTERNAL`
  e chama `Hello`. Leitura sem bloquear (`MSG_DONTWAIT`), então o laço da
  janela nunca espera o leitor de tela.
- `plataforma/atspi.assis`: a `Ponte`. Pega o endereço do barramento em
  `AT_SPI_BUS_ADDRESS` ou em `org.a11y.Bus.GetAddress` (barramento de
  sessão), registra a aplicação com `Socket.Embed` e responde às
  interfaces `Accessible`, `Component`, `Application`, `Properties`, `Peer`
  e `Introspectable`. Sem barramento, a ponte fica desligada e o navegador
  segue igual.
- `acessibilidade::Espelho`: cópia plana da árvore da janela (moldura +
  página), com as caixas já em coordenadas da janela. A ponte responde só a
  partir do espelho, nunca do documento, então uma pergunta do leitor de
  tela não toca a página.

A cada quadro apresentado o navegador remonta o espelho; a ponte manda
`Document.LoadComplete` quando o documento muda (outra aba ou outro endereço)
e `StateChanged focused` + `Focus` quando o foco muda. A aplicação é
`/org/a11y/atspi/accessible/root` e o nó `i` do espelho é
`/org/a11y/atspi/accessible/<i+1>`. O teste `test_atspi_publica_a_arvore_e_o_foco`
sobe um `dbus-daemon` próprio e confere a árvore e o foco com `gdbus`.

## Fonte vetorial (0.7.1)

`motor/vetorial.assis` lê a fonte TrueType embutida (tabelas `cmap` formato 4,
`loca`, `glyf` com glifos simples e compostos, `hmtx`) e rasteriza os
contornos acumulando área com sinal por pixel (curvas quadráticas viram
segmentos), o que dá cobertura 0..255 e antisserrilhado sem hinting. Cada
glifo rasterizado fica numa `Cache` de 1024 entradas (chave: glifo, tamanho em
px e variante) com um bloco de 4 MB; cheia, a cache recomeça.

A fonte é a Atkinson Hyperlegible (Regular e Bold, SIL OFL 1.1, em `fontes/`),
escolhida pela legibilidade (letras que não se confundem, como I/l/1 e O/0).
`tools/gerar-fonte-vetorial.py` grava os arquivos em `motor/fonte_dados.assis`
como literais de bytes `b"..."` (`borrow(static)`) e uma tabela de avanços
para U+0000..U+024F, que a métrica do layout (`pintor::medir_vetorial`) usa sem
abrir a fonte. A aba escolhe a métrica (`Aba.metrica()`), e a mesma função
serve ao layout, ao cursor dos campos e à seleção, então clicar e arrastar
caem no caractere certo com larguras proporcionais. `Tela.usar_vetorial` liga
a fonte só enquanto a página é desenhada (inclusive nas camadas de
`target.rotate/scale/opacity`); `--fonte bitmap` volta ao comportamento antigo.

## Busca pela barra (0.7.0)

`motor/busca.assis` decide se o texto da barra é endereço ou busca e monta o
destino: `webassis:<consulta>` (padrão), `https://www.google.com/search?q=` ou
`https://duckduckgo.com/?q=` (só com `--busca`). O endereço `webassis:` é
interceptado antes da aba ler arquivo: `busca::abrir` lê
`<pasta>/.webassis/servico` (porta e chave de 64 hex gravadas por
`webassis servir`), faz `GET /v1/busca?q=...` e `GET /v1/folha.fs` em
`127.0.0.1` com `Host` exato e `X-WebAssis-Key`, confere status e
`Content-Length` e entrega HTDL e folha a `Aba.abrir_fonte` (o mesmo
`montar` de `Aba.abrir`, sem arquivo e sem SansSCript vizinho). Links da
página de resultados são resolvidos a partir de `<pasta>/.webassis/busca.htdl`,
então os `../caminho` da WebAssis caem nas páginas do corpus.

`plataforma/local.assis` é a única conexão do navegador: um socket TCP
bloqueante com prazo (libc no Linux, Winsock no Windows; macOS ainda não),
sempre para 127.0.0.1. Não usa o `std/http` (libcurl), que viraria dependência
de inicialização no Linux e permitiria qualquer host. A camada de rede com
permissões por origem continua sendo a etapa própria do roadmap; quando ela
chegar, Google e DuckDuckGo passam por ela, nunca por aqui.

## Rede (0.8.0)

Proposta e decisões: [AssisBrowser: rede, permissões e perfis](https://claude.ai/artifact/456HyzaAirHBHzTjR6fGLw).

```text
 barra -> motor/politica (esquema, https, origem) -> motor/rede (saltos, folha vizinha)
       -> plataforma/local (127.0.0.1 + chave) -> assisbrowser-rede (std/http: libcurl | WinHTTP)
```

- **Processo à parte.** `plataforma/processo.assis` abre `assisbrowser-rede`
  (mesma pasta do navegador) na primeira página da rede, com dois canos: a
  chave de 64 hex vai pela entrada dele, a porta volta pela saída. Nada na
  linha de comando nem em arquivo. No Linux o ambiente vai vazio (sem
  variáveis de proxy). O navegador segura a entrada aberta; quando ela fecha,
  o processo de rede termina. A libcurl só é carregada nesse processo: sem
  ela, o navegador abre e só a rede falha.
- **Conversa** (`rede/protocolo.assis`): não é HTTP, para um pedido de página
  web ou de outro programa morrer na primeira linha. O processo de rede
  confere a chave sem sair cedo e aplica a política de novo.
- **Política** (`motor/politica.assis`): só https; http só para localhost,
  127.0.0.1 e [::1]; sem credenciais na URL; até 5 redirecionamentos,
  cada um normalizado de novo. Tipo `text/htdl` (ou `.htdl` com tipo genérico)
  ou `text/html` (convertida, veja abaixo).
- **Recursos**: a folha vizinha (`p.htdl` -> `p.fs`) é pedida só se continuar
  na mesma origem depois dos saltos. O HTDL só aceita `src` relativo ou
  `https://`; os de outra origem são contados e nunca pedidos.
- **Pedido mínimo**: GET, User-Agent fixo, Accept, `Sec-GPC: 1`. A libcurl
  não guarda cookies sem pedir; o WinHTTP é aberto sem proxy automático.
- **Testes**: `tests/test-rede.py` (servidor em 127.0.0.1 que guarda os
  cabeçalhos; HTTPS confiável com uma autoridade de teste instalada no sistema
  pela CI; TLS não confiável recusado; link relativo na janela) e
  `tests/test-rede-windows.py` (CreateProcessW e WinHTTP).
- **Perfis** (`motor/perfil.assis`, `plataforma/pastas.assis`, 0.8.3): uma
  pasta por perfil com `sites.tsv` (origem, permissão, `permitir`/`negar`) e
  `armazenamento/<32 hex do SHA-256 da origem>.dat` (cabeçalho, origem, depois
  entradas `"<nc> <nv>\n"` + bytes, sem escape). `perfil::Armazenamento` é o
  `storage` de uma origem: `por` recusa o que passaria de 5 MiB sem mudar
  nada. `Perfil.ler_site`/`gravar_site` são o que a aba chama antes do
  `storage_put` e depois de `storage_clean`; `decisao`/`decidir` guardam a
  resposta da barra de permissão. `--privado` guarda tudo na memória.
  Testes: `tests/teste-perfil.assis`, `tests/test-perfil.py`,
  `tests/test-perfil-windows.py`.
- **HTML pela rede** (`motor/conversao.assis`, 0.9.1): `politica::folhas_html`
  acha os `<link rel=stylesheet>`; até 4 da mesma origem são buscados pela
  mesma rede (1 MB no total). `htmlstatic::Page` converte (links com `/`
  ficam absolutos na origem https). `conversao::Pagina.ajustar` lê a forma
  que o htmlstatic escreve e adapta ao perfil do motor: `image` vira
  parágrafo "Imagem: alt" (ou some), e depois de 240 elementos no corpo o
  resto é cortado com um aviso (o motor e o FluxStyle diagramam até 256
  caixas). O AssisWeb que o conversor gera do JavaScript é ignorado. A aba
  guarda `convertida` (selo `html`, linha do `--texto`). Proposta:
  https://claude.ai/artifact/YNmrGejBQLAJPCdjJnCPDy.
- **Falta**: macOS (processo e conexão local), a barra de permissão, imagens,
  subir o limite de 256 caixas, rodar o JavaScript convertido.

## Mundos físicos nas cenas (0.11.0)

Etapa 4 do plano 3D: o SansSCript 0.5 (`sanscript::Space`) move os itens da cena.

- **Ligação:** `pageframe.bind_worlds` trata uma `scene` ligada a um mundo com
  `motion.world_space(index) == 3` à parte: `motionpage.space_open` abre o
  `Space` e cada `model` filho direto da cena vira candidato a corpo
  (`space_body`). O collider vem do `shape` (esfera, plano = laje fixa, o resto
  caixa alinhada aos eixos) com meias-larguras 0.5 · scaleX/Y/Z · scale. Os
  valores iniciais dos itens entram na assinatura: enquanto não mudam, o mundo
  continua rodando; quando mudam, ele recomeça e é assentado (`settle`) de novo.
- **Composição:** `compose` troca x/y/z do item pela posição do corpo
  (`space_position`), depois das molas do SSC 0.4. Uma mola em x/y/z de um corpo
  é conflito (código 301), como nos mundos de página.
- **Relógio:** `worlds_advance`, `worlds_moving` e `worlds_settle` cobrem os
  `Space` também; movimento reduzido e aba escondida valem igual.
- **Falta:** colliders girados e modelos dentro de grupos.

## Picking e arrasto 3D (0.12.0)

Primeiro passo da etapa 5 (FS/SSC 1.0).

- **Raio:** `cena3d::vista` refaz a câmera do desenho (mesmas matrizes, câmera
  ativa, `fov`) para a área da scene; `raio` dá a direção do pixel no mundo por
  unidade de profundidade.
- **Escolha:** `cena3d::escolher` testa o raio contra a caixa envolvente de cada
  `model` (os 8 cantos da forma de tamanho 1 pela matriz do desenho; o plano
  ganha 0.02 de espessura) e devolve o mais perto, com a profundidade e o ponto
  atingido. `pageframe.scene_at` acha a scene sob o ponteiro.
- **Arrasto:** `Aba.agarrar_na_cena` chama `motionpage.grab_space` com o ponto
  atingido; cada movimento do ponteiro vira `cena3d::no_plano` na mesma
  profundidade (plano de frente para a câmera) e `drag_space`. Soltar usa o
  `release` de sempre, que solta também o corpo de cena.
- **Falta:** AssisWeb na cena.

## Cenas 3D acessíveis (0.13.0)

- **Nomes:** `pageframe` guarda o `alt` de cada model no conteúdo do quadro
  (item p+28/p+29; `scene_item_name`, `scene_item_named`). Uma scene com algum
  model com nome é elegível para o Tab (`eligible`, `scene_named`).
- **Árvore:** `acessibilidade.Arvore.montar` põe, depois do grupo da scene, um
  nó `OBJETO_3D` por model com nome (AT-SPI: papel imagem, focável), com a caixa
  de `cena3d::retangulo` (os 8 cantos projetados pela câmera do desenho).
- **Teclado:** `Aba.tecla_na_cena` (setas escolhem; Enter/Espaço agarram com
  `grab_space` no centro do corpo; setas e PageUp/PageDown movem 0.25 por
  `drag_space`; Enter/Espaço/Esc soltam). A escolha vive na aba (`modelo_foco`)
  e é copiada para cada quadro novo (`set_scene_focus`); o pintor desenha o
  contorno de foco em volta da projeção. Tab ou Esc soltam e limpam a escolha.

## Culling e resolução dinâmica (0.14.0)

- **Culling:** `cena3d::fora_da_vista` leva os 8 cantos da forma (tamanho 1;
  o plano fino em y) ao espaço da câmera; o model sai do desenho quando todos
  ficam fora de um mesmo plano da pirâmide (perto e as quatro bordas, o mesmo
  `Quadro.lado` do recorte) ou todos além de `far`. Modelos `.glb` ainda não
  passam pelo culling (falta a caixa do arquivo).
- **Metade da resolução:** com `Frame.scene_scale() == 2`, `cena3d::desenhar`
  cria uma tela de metade do tamanho da área visível da scene, copia uma
  amostra do fundo, desenha nela com o alvo pela metade e amplia cada pixel
  para 2x2 na tela.
- **Ajuste:** o laço da janela mede `desenhar` com `monotonic_ms` e chama
  `Aba.medir_quadro`: acima de 20 ms a escala vai a 2; em 2, volta a 1 quando 4
  vezes o tempo medido fica abaixo de 10 ms. A aba copia a escala para cada
  quadro novo. `--escala-3d` fixa a escala (e desliga o ajuste); `--png` e
  `--texto` usam 1.

## Model clicável e onRest pelo AssisWeb (1.0.0)

- **Ponteiro:** `Aba.clicar` tenta antes `clique_na_cena`: `pageframe.scene_at`
  acha a scene, `cena3d::escolher` o model sob o raio, e `clique_no_modelo` roda
  `Script.clicar(no)` seguido de `depois_do_script` (o mesmo caminho do clique
  num elemento). O atributo `on:click` continua recusado no model (203); o
  handler vem só da API `node.onClick`.
- **Teclado:** em `Aba.tecla_na_cena`, Enter/Espaço num model escolhido que não
  é corpo de um mundo vira o mesmo clique.
- **Console:** `Script.parar` não zera mais o cursor do console; antes, um
  script parado pelo FluxStyle (por exemplo F302) mostrava de novo as linhas já
  lidas.
- **onRest:** `motionpage.space_open` recebe a scene do mundo; `take_rest()`
  devolve uma vez cada scene cujo `Space` voltou a dormir depois de acordar
  (fora da mão). No fim de cada `Aba.refazer`, `avisar_repouso` chama
  `Script.repousar(cena)` (`webpage.Page.rest`, EventKind Rest, imports 89/90 no
  AssisScript; `pagevm.web_import_count` 59) e refaz o quadro uma vez.
