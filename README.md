# AssisBrowser

Navegador para a web do ecossistema AssisScript: documentos **HTDL**, estilo
**FluxStyle** (com o complemento de movimento **SansSCript**) e scripts de
página em **AssisWeb** (AssisScript com sintaxe parecida com JavaScript). É
escrito em AssisScript. Metas: privacidade por padrão, boa experiência de uso,
muita personalização e segurança.

> **Estado: esqueleto (0.1.0).** Abre um documento HTDL local, aplica a folha
> FluxStyle e desenha a página dentro da moldura do navegador, gerando PNG, PPM
> ou texto. Ainda sem janela nativa, rede, abas múltiplas ou scripts de página.
> O plano está em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

![Página inicial no AssisBrowser](docs/imagens/inicio.png)

## Usar

Precisa do compilador [AssisScript](https://github.com/Vibe-O-Coder/AssisScript)
(`make -B bin/assis` no checkout).

```sh
assis build assisbrowser.assis -o assisbrowser
./assisbrowser exemplos/inicio.htdl --png inicio.png      # janela desenhada num PNG
./assisbrowser exemplos/inicio.htdl --texto               # página como texto
./assisbrowser exemplos/inicio.htdl --zoom 150 --largura 800 --png zoom.png
./assisbrowser --ajuda
```

A folha de estilo é `--estilo arquivo.fs` ou, se omitida, o `.fs` com o mesmo
nome ao lado do `.htdl`. Endereços de rede (`https://...`) são recusados nesta
versão, sem nenhuma conexão; `file://` e caminhos locais abrem.

Para usar as versões mais novas de HTDL, FluxStyle e SansSCript em vez das
cópias distribuídas com o compilador, ponha as raízes dos repositórios no
`ASSIS_PATH`:

```sh
export ASSIS_PATH=../Hypertext-Div-Language-HTDL-:../FluxStyle-FS-:../SansSCript-SSC-
```

## Testes

```sh
python3 tests/test-navegador.py          # ponta a ponta + unidades do rasterizador
assis test tests/teste-raster.assis      # só as unidades
```

`tests/harness.py` acha o AssisScript (`ASSISSCRIPT_ROOT`, `.assisscript` ou
`../AssisScript`) e os repositórios irmãos (`HTDL_ROOT`, `FLUXSTYLE_ROOT`,
`SANSCRIPT_ROOT`, pastas `.htdl`/`.fluxstyle`/`.sanscript` ou irmãs).

## Organização

| Caminho | O quê |
| --- | --- |
| `assisbrowser.assis` | programa: opções, abrir, desenhar, gravar |
| `motor/aba.assis` | uma aba: carrega HTDL + FluxStyle, diagrama, recusa rede |
| `motor/pintor.assis` | pinta o quadro diagramado; métrica de texto do layout |
| `motor/interface.assis` | moldura do navegador (abas, endereço, selo de privacidade) |
| `motor/raster.assis` | rasterizador por software, PNG e PPM |
| `motor/fonte.assis` | fonte bitmap 8x16 gerada por `tools/gerar-fonte.py` |
| `exemplos/` | páginas de exemplo |
| `docs/` | arquitetura, lacunas encontradas no AssisScript |

Licença: CC BY-NC-SA 4.0 (ver `LICENSE`). Fonte de terceiros: ver
`THIRD_PARTY_NOTICES.md`.
