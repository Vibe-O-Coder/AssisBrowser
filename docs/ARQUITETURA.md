# Arquitetura do AssisBrowser

Estado em 14/12/2026: 0.2.0 (esqueleto + janela nativa). Este documento diz como o navegador se
organiza, o que já existe e a ordem das próximas etapas.

## Linguagens que o navegador executa

| Papel na web | No AssisBrowser | Repositório |
| --- | --- | --- |
| HTML | **HTDL** (`<div type="...">`), 0.1 e 0.2 | [Hypertext-Div-Language-HTDL-](https://github.com/Vibe-O-Coder/Hypertext-Div-Language-HTDL-) |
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
        |                          (recusa rede; só arquivos locais nesta versão)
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
construído dentro do AssisScript (`stdlib/page*`, `frame*`, `viewer`,
`reader`, `window`, `providers/`). Nesta etapa o AssisBrowser o **usa** pelo
`import "std/..."`; HTDL, FluxStyle e SansSCript vêm dos repositórios próprios
pelo `ASSIS_PATH`. A mudança desses módulos para cá é a etapa B abaixo, feita
com cuidado porque os testes e exemplos do AssisScript ainda dependem deles.

## Limites conhecidos do esqueleto

- Layout herdado do `pageframe`: até 256 caixas e 256 nós estilizados por
  página, sem `paint.radius`, sem os elementos novos do HTDL 0.2 (abrem com
  "Página não suportada").
- Sem folha padrão do navegador: o FluxStyle só seleciona por `#id` e
  `.classe`, então não dá para dizer "todo heading de nível 1 tem 32px". Pedido
  feito ao FluxStyle (seletor por tipo).
- Fonte bitmap 8x16 ampliada por amostragem: legível, mas serrilhada em
  tamanhos grandes. Precisa de atlas em vários tamanhos ou rasterização de
  contornos.
- Janela sem acessibilidade (MSAA/AT-SPI), IME, seleção de texto, cursor de
  mão em links, abas múltiplas ou histórico. O provider Windows do AssisScript
  tem MSAA e IME prontos; trazê-los é parte da etapa B.

## Próximas etapas

A. **Janela nativa** (feito em 0.2.0 para Linux X11 e Windows, sem DLL em C:
   o AssisScript chama Xlib e user32/gdi32 direto pela ABI C). A janela
   apresenta a tela inteira como bitmap; o Windows usa o procedimento padrão
   e lê tudo da fila de mensagens, sem callback de C para AssisScript.
   Falta: macOS, Wayland, cursores, foco por Tab, Ctrl+L/T e Alt+setas.
B. **Motor no repositório próprio.** Mover `page*`, `frame*`, `viewer`,
   `reader`, `window` e `providers/` do AssisScript para cá, mantendo cópia
   sincronizada lá até os testes de lá migrarem (mesmo modelo de HTDL/FS/SSC).
C. **HTDL 0.2 no layout**: ênfase, código, citação, tabela, figura, detalhes,
   seleção e área de texto, junto com o repositório do HTDL.
D. **Folha padrão do navegador** em FluxStyle, quando houver seletor por tipo,
   com temas claro/escuro/alto contraste escolhidos pelo usuário.
E. **Abas, histórico, favoritos e configurações** (personalização da moldura em
   FluxStyle), perfil local, limpeza de dados por site.
F. **Rede com permissões**: HTTP(S) do AssisScript (`std/http`) por trás de uma
   política por origem, sem envio antecipado, armazenamento particionado.
G. **SansSCript na tela**: animações e transições via `motionpage`, respeitando
   "reduzir movimento" e orçamento de simulação.
H. **AssisWeb**: scripts de página isolados (worker do AssisScript), API
   limitada concedida pelo navegador.
I. **Busca**: WebAssis como padrão, Google e DuckDuckGo como opções explícitas,
   sem fallback silencioso para outro provedor.
