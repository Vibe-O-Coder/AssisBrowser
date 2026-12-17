# AssisBrowser

Navegador para a web do ecossistema AssisScript: documentos **HTDL**, estilo
**FluxStyle** (com o complemento de movimento **SansSCript**) e scripts de
página em **AssisWeb** (AssisScript com sintaxe parecida com JavaScript). É
escrito em AssisScript. Metas: privacidade por padrão, boa experiência de uso,
muita personalização e segurança.

> **Estado: 0.2.0.** Abre um documento HTDL local, aplica a folha FluxStyle e
> desenha a página dentro da moldura do navegador, numa janela nativa (Linux
> X11 e Windows, escritas em AssisScript puro sobre a ABI C do sistema) ou em
> PNG, PPM e texto. Ainda sem rede, abas múltiplas ou scripts de página.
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
a rede ainda está desligada, a aba diz que essa busca precisa de rede e nada é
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
nome ao lado do `.htdl`. Endereços de rede (`https://...`) são recusados nesta
versão, sem nenhuma conexão; `file://`, caminhos locais e a busca da WebAssis
em `127.0.0.1` abrem.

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
python tests/test-janela-windows.py assisbrowser.exe   # janela Win32 (no Windows)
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
| `motor/aba.assis` | uma aba: carrega HTDL + FluxStyle, diagrama, recusa rede |
| `motor/pintor.assis` | pinta o quadro diagramado; métrica de texto do layout |
| `motor/interface.assis` | moldura do navegador (abas, endereço, selo de privacidade) |
| `motor/busca.assis` | texto da barra -> busca; WebAssis local, Google e DuckDuckGo |
| `plataforma/local.assis` | conexão só para 127.0.0.1 (o serviço da WebAssis) |
| `motor/navegacao.assis` | endereços relativos, histórico, edição da barra (testável sem tela) |
| `motor/controle.assis` | o que teclas, roda e cliques fazem (testável sem tela) |
| `plataforma/janela.assis` | janela nativa: Xlib (Linux) e user32/gdi32 (Windows) |
| `motor/raster.assis` | rasterizador por software, PNG e PPM |
| `motor/fonte.assis` | fonte bitmap 8x16 gerada por `tools/gerar-fonte.py` |
| `motor/bibliotecas.assis` | bibliotecas de componentes `.htdc` ligadas no head (HTDL 0.6) |
| `motor/acessibilidade.assis` | árvore acessível da página (papel, nome, estados) e o espelho da janela |
| `plataforma/dbus.assis` | cliente D-Bus mínimo (mensagens, socket Unix, autenticação) |
| `plataforma/atspi.assis` | AT-SPI: publica a árvore e o foco para leitores de tela do Linux |
| `motor/vetorial.assis` | leitor TrueType (cmap, glyf, hmtx) e rasterizador de contornos com cache |
| `motor/fonte_dados.assis` | Atkinson Hyperlegible embutida, gerada por `tools/gerar-fonte-vetorial.py` de `fontes/` |
| `motor/padrao.fs` | folha padrão do navegador (gera `motor/padrao.assis`) |
| `std/` | motor de página trazido do AssisScript (layout, FluxStyle, leitura) |
| `tools/` | construir, gerar fonte e folha padrão |
| `exemplos/` | páginas de exemplo |
| `docs/` | arquitetura, lacunas encontradas no AssisScript |

Licença: CC BY-NC-SA 4.0 (ver `LICENSE`). Fonte de terceiros: ver
`THIRD_PARTY_NOTICES.md`.
