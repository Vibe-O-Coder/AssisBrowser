# Lacunas do AssisScript encontradas no AssisBrowser

Cada item atrapalhou o código do navegador e vira proposta de recurso da
linguagem, tratada em PR separado no repositório do AssisScript. A coluna
"contorno" diz o que o navegador faz até lá.

| # | Lacuna | Onde apareceu | Contorno atual | Proposta |
| --- | --- | --- | --- | --- |
| 1 | Empréstimos não se separam por campo: `self.pagina.refresh(self.loja.active_document(), ...)` dá A400 | `motor/aba.assis` | mover campos para locais, usar, devolver | empréstimos disjuntos por campo em `self` |
| 2 | Função não devolve texto literal (`fn nome():slice<byte>{return utf8("...");}` exige origem borrow) | mensagens de erro, fonte | mensagens escritas direto no ponto de uso | origem estática para literais (`borrow(static)`) |
| 3 | Literais de texto não se juntam em tempo de compilação | `motor/fonte.assis` (12 KB numa linha) | uma linha longa | concatenação de literais adjacentes ou texto multilinha |
| 4 | `utf8("\x89")` grava o ponto de código U+0089 (2 bytes), não o byte 0x89 | assinatura PNG | `push(byte(0x89))` | literal de bytes (`b"\x89PNG"`) |
| 5 | `val` não guarda `slice<byte>` e `pure fn` não recebe slices | vários | `borrow x:slice<byte>=...`, `safe fn` | aceitar slices emprestados em `val` e em `pure fn` sem efeitos |
| 6 | `utf8(...)` só aceita literal; inteiro vira texto só com `str()`, que não vira `slice<byte>` | cabeçalho PPM | `raster::decimal` escrito à mão | `fmt` de inteiro direto para `binary::Buffer`/`slice` |

Limites do motor (não da linguagem), registrados em `docs/ARQUITETURA.md`:
`pageframe` com 256 caixas, `flowpage` com 256 nós estilizados, sem
`paint.radius`, FluxStyle sem seletor por tipo.
