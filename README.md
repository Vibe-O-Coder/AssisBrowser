# AssisBrowser

Navegador para a web do ecossistema AssisScript: documentos **HTDL**, estilo
**FluxStyle** (com o complemento de movimento **SansSCript**) e scripts de
página em **AssisWeb** (AssisScript com sintaxe parecida com JavaScript). É
escrito em AssisScript. Metas: privacidade por padrão, boa experiência de uso,
muita personalização e segurança.

> **Estado: 0.2.0.** Abre um documento HTDL local, aplica a folha FluxStyle e
> desenha a página dentro da moldura do navegador, numa janela nativa (Linux
> X11 e Windows, escritas em AssisScript puro sobre a ABI C do sistema) ou em
> PNG, PPM e texto. Scripts de página em AssisWeb desde a 0.8.5 e cenas 3D desde a 0.9.0.
> O plano está em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

![Página inicial no AssisBrowser](docs/imagens/inicio.png)

## Usar

Precisa do compilador [AssisScript](https://github.com/Vibe-O-Coder/AssisScript)
(`make -B bin/assis` no checkout).

```sh
python3 tools/construir.py                                # gera ./assisbrowser
python3 tools/construir.py --windows                      # gera assisbrowser.exe
./assisbrowser exemplos/inicio.htdl --janela              # janela nativa
./assisbrowser exemplos/inicio.htdl --png inicio.png      # janela desenhada num PNG
./assisbrowser exemplos/inicio.htdl --texto               # página como texto
./assisbrowser exemplos/inicio.htdl --arvore              # árvore acessível (o que um leitor de tela recebe)
./assisbrowser exemplos/inicio.htdl --zoom 150 --largura 800 --png zoom.png
./assisbrowser --ajuda
```

### Testar no Windows (pasta pronta)

Cada execução da CI publica o artefato **AssisBrowser-windows-testavel**: uma
pasta com `assisbrowser.exe`, os auxiliares de rede e de scripts, o
compilador `assis.exe`, a biblioteca do sandbox, as páginas de teste e os
exemplos. Baixe na página da execução (aba Actions, seção Artifacts),
extraia e dê dois cliques em `assisbrowser.exe`. O `LEIA-ME.txt` da pasta
explica o resto.

Sem argumentos, o navegador abre `paginas-de-teste/inicio.htdl` (se a pasta
estiver ao lado do executável), uma página com links para todos os
recursos que funciona sem internet. O link de rede dela baixa
`paginas-de-teste/rede/ola.htdl` deste repositório pelo GitHub, por HTTPS.
Quando a rede falha, a página de erro lembra das páginas de teste. Para
montar a pasta à mão: `python3 tools/empacotar-windows.py --help`.

### Buscar pela barra

Texto que não parece endereço (sem `/`, sem `.htdl`, sem esquema e que não é
um arquivo existente) vira busca; `?` no começo força a busca. O mecanismo
padrão é a [WebAssis](https://github.com/Vibe-O-Coder/WebAssis-Searchengine-),
que busca neste computador:

```sh
webassis indexar ~/paginas && webassis servir ~/paginas    # deixe rodando
./assisbrowser "pão de queijo" --webassis ~/paginas --janela
```

O navegador lê a porta e a chave em `~/paginas/.webassis/servico` e pede a
página de resultados a `127.0.0.1` (a única conexão que ele sabe abrir; o
endereço é fixo no código). A aba mostra `webassis:<consulta>`, que só existe
no histórico da memória. Os links dos resultados abrem as páginas do corpus,
e Enter na caixa de busca da página faz outra busca. Sem o serviço rodando,
a aba explica como ligá-lo.

`--busca google` ou `--busca duckduckgo` trocam o mecanismo de propósito; como
eles respondem HTML, que esta versão ainda não converte, a aba avisa e nada é
enviado. Não há troca silenciosa de um mecanismo pelo outro.

Na janela: roda do mouse, setas, Page Up/Down, Espaço, Home e End rolam;
Ctrl+roda, Ctrl++ e Ctrl+- mudam o zoom (degraus do Firefox), Ctrl+0 volta a
100%; F5, Ctrl+R ou ↻ recarregam. Clicar num link abre a página local na mesma
aba (ou rola até o `#id`); o botão do meio abre o link numa aba nova, em
segundo plano. Alt+← e Alt+→ (ou os botões ← →) andam no histórico. Ctrl+L ou
um clique no endereço editam a barra: Enter abre, Esc cancela. Ctrl+T abre uma
aba, Ctrl+W fecha a aba (a janela, na última), Ctrl+Tab e Ctrl+Shift+Tab
trocam de aba, Ctrl+1 a Ctrl+9 escolhem uma. Esc e Ctrl+Q fecham a janela.
F7 troca o tema (claro, escuro e alto contraste); `--tema` escolhe o inicial.
Arrastar o mouse sobre o texto seleciona; Ctrl+A seleciona a página inteira e
Ctrl+C copia para a área de transferência do sistema (CLIPBOARD e PRIMARY no
X11, texto Unicode no Windows).

O texto da página usa a fonte vetorial Atkinson Hyperlegible (feita pelo Braille
Institute para leitura fácil), com antisserrilhado e larguras proporcionais;
`--fonte bitmap` volta à fonte bitmap 8x16 antiga. A moldura do navegador
continua na fonte bitmap.

Se houver `pagina.sscr` ao lado do `.htdl`, as molas do SansSCript animam a
página (hover, foco e clique mudam o FluxStyle); `--reduzir-movimento` desliga
a animação e leva tudo direto ao destino. Isso já é o padrão quando o sistema
pede menos movimento (GTK `gtk-enable-animations=false`, KDE
`AnimationDurationFactor=0` ou "Mostrar animações" desligado no Windows);
`--com-movimento` anima mesmo assim. Só a aba da frente anima, e nada anima com
a janela minimizada. Com `world` (SansSCript 0.3), os
corpos caem, se empilham e podem ser arrastados e arremessados com o mouse
(veja `exemplos/movimento/bancada.htdl`).

A folha de estilo é `--estilo arquivo.fs` ou, se omitida, o `.fs` com o mesmo
nome ao lado do `.htdl`.

## Rede (0.8.0)

`assisbrowser https://exemplo.org/pagina.htdl` abre uma página HTDL pela rede.
A rede roda num processo à parte, `assisbrowser-rede`, que fica na mesma pasta
do navegador (`tools/construir.py` gera os dois) e usa a pilha do sistema: a
libcurl no Linux, o WinHTTP no Windows. Sem ele, só a rede falha.

- Só HTTPS, com os certificados do sistema. `http://` vira `https://`; HTTP
  puro só para este computador (`localhost`, `127.0.0.1`, `[::1]`). Outros
  esquemas são recusados sem conexão.
- Cada pedido leva GET, `User-Agent: AssisBrowser/0.9.1` (igual para todos),
  `Accept` de HTDL e `Sec-GPC: 1`. Nada de cookie, `Referer`, idioma, cache ou
  proxy implícito.
- Até 5 redirecionamentos, cada um conferido de novo; a barra mostra o
  endereço final.
- A folha `.fs` vizinha vem da mesma origem. Recursos de outra origem nunca
  são pedidos; o selo da barra mostra `https` e quantos foram bloqueados.
- Páginas HTML são convertidas para HTDL e FluxStyle (0.9.1, veja abaixo).
  Não há downloads.

### Perfis (0.8.3)

Cada perfil é uma pasta com as decisões de permissão por site (`sites.tsv`) e
o armazenamento das páginas separado por origem (cota de 5 MiB por site):
`~/.local/share/assisbrowser/perfis/<nome>` no Linux, `%APPDATA%\AssisBrowser\perfis\<nome>`
no Windows. Pastas 0700 e arquivos 0600; cada gravação é atômica. Nada é
criado até haver o que guardar.

```sh
assisbrowser pagina.htdl --perfil trabalho   # perfil "trabalho" (padrão: padrao)
assisbrowser pagina.htdl --privado           # só na memória, nada lido nem gravado
assisbrowser --perfil trabalho --sites       # decisões e sites com dados
assisbrowser --limpar-site exemplo.org       # apaga decisões e dados do site
```

`ASSISBROWSER_PERFIS` troca a pasta base (testes, instalação portátil).

### Cenas 3D (0.9.0)

A `scene` da HTDL 0.7 aparece em 3D: formas prontas (`model shape="box"`,
`sphere`, `plane`, `cylinder`, `cone`), posicionadas, giradas e escaladas pelo
FluxStyle 0.5 e animadas por molas do SansSCript 0.4, num compositor por
software próprio. Veja `exemplos/cena-3d.htdl` e a seção "Cenas 3D" de
[docs/ARQUITETURA.md](docs/ARQUITETURA.md).

### Luzes, materiais e modelos .glb (0.10.0)

Com o FluxStyle 0.6 a cena ganha aparência: `material.color`, `material.emissive`
e `material.roughness` nos `model`; `light.color`, `light.intensity`,
`light.range` e `light.angle` nas luzes; `camera.fov`, `camera.near`,
`camera.far` e `camera.active` nas câmeras; `scene.background` no fundo.
Um `model src="casa.glb"` desenha o arquivo glTF binário vizinho da página
(malhas de triângulos, nós, cor e dupla face do material). Triângulos que passam
atrás da câmera agora são recortados. Exemplos: `exemplos/cena-3d-luzes.htdl` e
`exemplos/cena-3d-modelo/casa.htdl`; detalhes em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

### FluxStyle 1.0 e SansSCript 1.0 (1.0.0)

O navegador lê `fluxstyle 1.0;` e `ssc 1.0;`, as versões estáveis das duas linguagens: cenas 3D desenhadas em tempo
real, com luz, material, câmera, `.glb`, física, picking, teclado e leitor de tela, culling, resolução dinâmica e
scripts AssisWeb sobre a cena. Nada muda para os arquivos 0.x. Especificações: [FS 1.0](https://github.com/Vibe-O-Coder/FluxStyle-FS-/blob/main/docs/FS-1.0.md)
e [SSC 1.0](https://github.com/Vibe-O-Coder/SansSCript-SSC-/blob/main/docs/SSC-1.0.md).

### Peças 3D clicáveis e mundo em repouso pelo script (1.0.0)

Um script AssisWeb pode pôr `onClick` num `model`
(`document.requireById("caixa").onClick(trocar)`). Clicar na peça (escolhida pelo
raio da câmera) ou dar Enter/Espaço nela pelo teclado roda o handler, com
`event.target()` no model. Como o FluxStyle não tem prioridade entre seletores,
a cor trocada pela classe vem de regras que não se sobrepõem
(`.peca:not(.escolhida)` e `.escolhida`). Exemplo: `exemplos/assisweb/cena.htdl`.

`scene.onRest(fn)` roda o handler cada vez que o mundo do SansSCript da scene
para depois de se mexer (a página abre com ele já assentado, sem evento).
Exemplo: `exemplos/assisweb/mesa.htdl` (arraste a bola e solte).

### Cenas 3D mais leves (0.14.0)

O compositor 3D pula os `model` que estão todos fora da vista (culling pela
caixa da forma contra a pirâmide visível e o `camera.far`). Na janela, a
resolução das cenas se ajusta sozinha: se pintar um quadro leva mais de 20 ms,
as cenas passam a ser desenhadas em metade da resolução e ampliadas; voltam à
inteira quando o custo estimado cai abaixo de 10 ms. `--escala-3d 1` (ou `2`)
fixa a resolução; fora da janela ela é sempre inteira.

### Cenas 3D acessíveis (0.13.0)

Cada `model` com `alt` aparece como "objeto 3D" dentro da scene na árvore de
acessibilidade (`--arvore` e AT-SPI), com a caixa da sua projeção na tela;
`alt=""` marca um model decorativo, que fica de fora. Pelo teclado, Tab dá foco
à scene, as setas escolhem o model (com contorno de foco em volta dele) e Enter
ou Espaço agarram um corpo arrastável do SansSCript 0.5. Com ele na mão, as
setas o movem 0.25 em x e y, PageUp/PageDown em z, e Enter, Espaço ou Esc soltam.

### Agarrar peças 3D com o ponteiro (0.12.0)

Apertar sobre uma `scene` escolhe o `model` sob o ponteiro pelo raio da câmera
(picking). Se ele for um corpo arrastável de um mundo do SansSCript 0.5, ele é
agarrado: segue o ponteiro num plano de frente para a câmera e, solto, é
arremessado com a velocidade do arrasto (com movimento reduzido, vai direto e
fica onde foi solto). Experimente em `exemplos/cena-3d-mundo.htdl --janela`.

### Mundos físicos nas cenas (0.11.0)

Com o SansSCript 0.5, um `world { space: scene; }` ligado a uma `scene` faz os
`model` que casam com um `body` cair, quicar, empilhar e repousar: esferas,
caixas e planos fixos, com a página abrindo já assentada. As posições do
FluxStyle são onde as peças começam. Exemplo: `exemplos/cena-3d-mundo.htdl`
(com `.fs` e `.sscr` vizinhos).

### Páginas HTML (0.9.1)

Uma resposta `text/html` passa pelo conversor do AssisScript
(`htmlstatic::Page`): HTML vira HTDL 0.3 e CSS vira FluxStyle 0.3. Entram o
`<style>` da página e até 4 folhas `<link rel=stylesheet>` da mesma origem;
as de outra origem contam como bloqueadas. Imagens viram o texto alternativo
("Imagem: ..."), o JavaScript da página não roda, e uma página maior que o
motor (cerca de 240 blocos) mostra o começo e avisa quantas partes ficaram de
fora. O selo da barra mostra `html`, e `--texto` diz "convertida de HTML".
Proposta: [páginas HTML pela rede](https://claude.ai/artifact/YNmrGejBQLAJPCdjJnCPDy).
Ameaças, controles e riscos abertos da rede: [docs/AMEACAS-REDE.md](docs/AMEACAS-REDE.md).

### Scripts de página (0.8.5)

`<div type="script" src="app.aw" format="source">` roda um script AssisWeb
(`.aw`) ou AssisScript de página (`.assis`). O navegador compila a fonte num
processo à parte, `assisbrowser-scripts`, que fica na mesma pasta com o
compilador `assis` e a biblioteca do sandbox (`tools/construir.py` põe os
três lá). Sem eles, a página abre sem o script e o terminal avisa. A fonte
vem do arquivo vizinho (página local) ou da mesma origem (página da rede);
`src` de outra origem nunca é pedido. Veja `exemplos/assisweb/`.

O motor de página (`std/page*`, `frame*`, `viewer`, `reader`, `window`)
mora em `std/` deste repositório. HTDL, FluxStyle e SansSCript vêm dos
repositórios próprios. `tools/construir.py` monta o `ASSIS_PATH` sozinho
(este repositório primeiro, depois os irmãos). Para chamar `assis` direto:

```sh
export ASSIS_PATH=$PWD:../Hypertext-Div-Language-HTDL-:../FluxStyle-FS-:../SansSCript-SSC-
assis build assisbrowser.assis -o assisbrowser
```

Páginas HTDL 0.2 (`version="0.2"`) abrem com tabelas, citação, código
pré-formatado, figura, detalhes, seleção e área de texto. A folha padrão do
navegador fica em `motor/padrao.fs` (FluxStyle 0.2); depois de editá-la, rode
`python3 tools/gerar-padrao.py`. A folha do autor vence a padrão propriedade
por propriedade, sem cascata.

## Testes

```sh
python3 tests/test-navegador.py          # ponta a ponta, janela no Xvfb, unidades
python3 tests/test-busca.py              # busca pela barra com um serviço WebAssis falso
assis test tests/teste-raster.assis      # unidades do rasterizador
assis test tests/teste-controle.assis    # unidades de teclado, roda e zoom
python3 tests/test-paginas-de-teste.py  # páginas de teste e abrir sem argumentos
python tests/test-janela-windows.py assisbrowser.exe   # janela Win32 (no Windows)
python tests/test-pacote-windows.py AssisBrowser-windows   # pasta de teste (no Windows)
```

`tests/harness.py` acha o AssisScript (`ASSISSCRIPT_ROOT`, `.assisscript` ou
`../AssisScript`) e os repositórios irmãos (`HTDL_ROOT`, `FLUXSTYLE_ROOT`,
`SANSCRIPT_ROOT`, pastas `.htdl`/`.fluxstyle`/`.sanscript` ou irmãs). Os
testes de janela precisam de `Xvfb` e `libXtst` e são pulados sem eles; o
teclado e o mouse falsos vêm de `tests/ferramentas/x11-entrada.assis`.

## Organização

| Caminho | O quê |
| --- | --- |
| `assisbrowser.assis` | programa: opções, abrir, desenhar, gravar |
| `motor/aba.assis` | uma aba: carrega HTDL + FluxStyle, diagrama |
| `motor/pintor.assis` | pinta o quadro diagramado; métrica de texto do layout |
| `motor/interface.assis` | moldura do navegador (abas, endereço, selo de privacidade) |
| `motor/busca.assis` | texto da barra -> busca; WebAssis local, Google e DuckDuckGo |
| `plataforma/local.assis` | conexão só para 127.0.0.1 (WebAssis e processo de rede) |
| `motor/politica.assis` | política de rede: esquemas, HTTPS, origem, recursos (testável sem rede) |
| `motor/rede.assis` | páginas da rede: redirecionamentos, folha vizinha, bloqueios |
| `plataforma/processo.assis` | abre os auxiliares (rede, scripts) com canos (posix_spawn, CreateProcessW) |
| `assisbrowser-rede.assis`, `rede/` | o processo de rede (std/http) e a conversa com ele |
| `assisbrowser-scripts.assis`, `compilacao/`, `motor/compilador.assis` | auxiliar que compila os scripts das páginas (pagecompiler) e a conversa com ele |
| `motor/navegacao.assis` | endereços relativos, histórico, edição da barra (testável sem tela) |
| `motor/controle.assis` | o que teclas, roda e cliques fazem (testável sem tela) |
| `plataforma/janela.assis` | janela nativa: Xlib (Linux) e user32/gdi32 (Windows) |
| `motor/raster.assis` | rasterizador por software, PNG e PPM |
| `motor/fonte.assis` | fonte bitmap 8x16 gerada por `tools/gerar-fonte.py` |
| `motor/bibliotecas.assis` | bibliotecas de componentes `.htdc` ligadas no head (HTDL 0.6) |
| `motor/scripts.assis` | script AssisWeb da página: carrega o bytecode, eventos, mudanças para o layout |
| `motor/acessibilidade.assis` | árvore acessível da página (papel, nome, estados) e o espelho da janela |
| `plataforma/dbus.assis` | cliente D-Bus mínimo (mensagens, socket Unix, autenticação) |
| `plataforma/atspi.assis` | AT-SPI: publica a árvore, o foco, o texto, as ações e os valores para leitores de tela do Linux |
| `plataforma/msaa.assis` | MSAA: a mesma árvore como objetos IAccessible para NVDA e Narrador no Windows |
| `motor/vetorial.assis` | leitor TrueType (cmap, glyf, hmtx) e rasterizador de contornos com cache |
| `motor/fonte_dados.assis` | Atkinson Hyperlegible embutida, gerada por `tools/gerar-fonte-vetorial.py` de `fontes/` |
| `motor/padrao.fs` | folha padrão do navegador (gera `motor/padrao.assis`) |
| `std/` | motor de página trazido do AssisScript (layout, FluxStyle, leitura) |
| `tools/` | construir, gerar fonte e folha padrão |
| `exemplos/` | páginas de exemplo |
| `paginas-de-teste/` | página inicial de testes (abre sem argumentos) e páginas para baixar pela rede |
| `docs/` | arquitetura, lacunas encontradas no AssisScript |

Licença: CC BY-NC-SA 4.0 (ver `LICENSE`). Fonte de terceiros: ver
`THIRD_PARTY_NOTICES.md`.
