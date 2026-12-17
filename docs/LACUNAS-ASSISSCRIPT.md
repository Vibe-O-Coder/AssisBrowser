# Lacunas do AssisScript encontradas no AssisBrowser

**Situação: todas resolvidas.** As 9 lacunas entraram na linguagem pelos PRs
65, 66 e 71 do AssisScript (master `dbb5846`), e o navegador já não usa os
contornos (0.7.2). A tabela fica como registro do que mudou.

| # | Lacuna | Onde apareceu | Contorno que existia | Como ficou |
| --- | --- | --- | --- | --- |
| 1 | Empréstimos não se separavam por campo: `self.pagina.refresh(self.loja.active_document(), ...)` dava A400 | `motor/aba.assis` | mover campos para locais, usar, devolver | campos de `self` usados direto (`refazer`, `estilizar`, `Janela`, `Tela`) |
| 2 | Função não devolvia texto literal | mensagens de erro, fonte | mensagens no ponto de uso | `borrow(static)`; `motor/fonte_dados.assis` devolve a fonte TrueType assim |
| 3 | Literais não se juntavam em tempo de compilação | `motor/fonte.assis` (12 KB numa linha) | uma linha longa | literais adjacentes, 128 dígitos por linha (`tools/gerar-fonte.py`) |
| 4 | `utf8("\x89")` gravava U+0089 (2 bytes) | assinatura PNG | `push(byte(0x89))` | `b"\x89PNG\r\n\x1a\n"` |
| 5 | `val` não guardava `slice<byte>`; `pure fn` não recebia slices | vários | `borrow x:slice<byte>=...`, `safe fn` | aceito pela linguagem; o código antigo continua válido |
| 6 | Inteiro não virava texto num `Buffer` | cabeçalho PPM, medidor | `raster::decimal` à mão | `binary::Buffer.append_int` |
| 7 | Classe com `drop` não movia campos nos próprios métodos | `plataforma/janela.assis` | sem `drop`; `fechar()` manual | `Janela.drop` fecha a janela; `fechar()` continua para fechar antes |
| 8 | Sem endereço de buffer para struct C (`lpszClassName`) | `plataforma/janela.assis` | `lstrcpyW` devolvia o endereço | `address_of(buffer)` em `unsafe` |
| 9 | `own` não podia ser reatribuído | redimensionar a janela | `Tela.redimensionar` | permitido; `redimensionar` fica porque guarda o atlas e a cache de glifos |

Limites do motor (não da linguagem), registrados em `docs/ARQUITETURA.md`:
`pageframe` com 256 caixas, `flowpage` com 256 nós estilizados, sem
`paint.radius`, FluxStyle sem seletor por tipo.
