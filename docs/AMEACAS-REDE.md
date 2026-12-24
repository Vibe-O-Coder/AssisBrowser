# Ameaças da rede, dos perfis e das páginas convertidas

Data: 18/12/2026, AssisBrowser 0.9.1. Entrega 4 da rede com permissões
([proposta](https://claude.ai/artifact/456HyzaAirHBHzTjR6fGLw)). Continua o
modelo do perfil local do AssisScript
(`docs/ecossistema/AMEACAS-PAGINA-LOCAL-V1.md`), que cobre a VM de página;
aqui entram o que chega pela rede, o processo de rede, os perfis em disco e a
conversão de HTML. Não é aprovação de sandbox.

Quem ataca: um site (página HTDL, HTML, CSS, script AssisWeb), quem está no
caminho da rede, outro programa ou usuário na mesma máquina e um arquivo de
perfil adulterado.

## Fronteiras, entradas hostis e controles

| Ativo / fronteira | Entrada hostil | Controle e onde é testado |
| --- | --- | --- |
| Rede da máquina | Endereço com esquema estranho (`ftp:`, `data:`, `javascript:`), usuário e senha na URL, bytes de controle | `politica::normalizar` recusa sem abrir conexão; o processo de rede confere de novo (`teste-politica.assis`, `test-rede.py`) |
| Confidencialidade em trânsito | `http://` para fora, redirecionamento para HTTP | Tudo vira HTTPS com os certificados do sistema; HTTP puro só para `localhost`, `127.0.0.1` e `[::1]`; cada salto passa pela política (`test_http_vira_https_fora_do_computador`, `test_redirecionamento_para_outro_esquema_recusado`, `test_certificado_nao_confiavel_recusado`) |
| Serviços locais (CUPS, painéis em localhost) | Site de fora redireciona para `http://127.0.0.1:porta/...` | `politica::salto_permitido`: redirecionamento que começou fora não leva a este computador (0.9.1, `test_site_de_fora_nao_redireciona_para_este_computador`) |
| Rastreamento | Cookies, `Referer`, idioma, cache, recursos de terceiros | Sem cookie, `Referer`, `Accept-Language` nem cache; User-Agent igual para todos; `Sec-GPC: 1`; nada de outra origem é pedido, só contado no selo (`test_pedido_sem_rastros`, `test_html_convertido`) |
| Processo de rede (`assisbrowser-rede`) | Outro programa da máquina fala com a porta local; pedido HTTP de uma página web para a porta | Chave nova de 64 hex por abertura, entregue pela entrada padrão (nunca em argv, arquivo ou ambiente); comparação sem atalho de tempo; conversa própria que não é HTTP; o processo termina quando o navegador fecha (`test-rede.py`, classe Rede) |
| Disponibilidade | Corpo enorme, redirecionamento em laço, servidor lento | Corpo até 16 MiB, HTML até 4 MiB, CSS até 1 MB, 5 saltos, prazo de 25 s por pedido (`test_redirecionamentos_demais`) |
| Terminal de quem usa `--texto` | Título, texto ou `console.log` com ESC, BEL, OSC, C1 (`U+009B`) ou quebra de linha para forjar mensagens do navegador | Parser HTDL recusa controle; o conversor troca controle por U+FFFD; o console do script troca controle e C1 por `?` e prefixa cada linha com `console:` (0.9.1, `test_console_da_pagina_nao_mexe_no_terminal`) |
| Perfis em disco | Nome de perfil com `../`; origem que vira caminho; `sites.tsv` ou `.dat` adulterados | Nome só `[a-z0-9_-]{1,32}`; arquivo do site pelo SHA-256 da origem e origem conferida dentro dele; leitura com limites, arquivo ilegível é ignorado com aviso; pastas 0700, arquivos 0600, gravação atômica (`teste-perfil.assis`, `test-perfil.py`) |
| Armazenamento de um site | Encher o disco; ler dados de outro site | Cota de 5 MiB por origem, recusada sem mudar nada; partição por origem; `--privado` não lê nem grava o disco; `--limpar-site` apaga decisões e dados |
| Página HTML convertida | HTML/CSS hostil para o conversor; JavaScript | `htmlstatic::Page` com limites de entrada e saída; o ajuste lê só a forma que o conversor escreve; imagens viram texto; o AssisWeb gerado do JavaScript não roda (`test_html_convertido`, `test_html_longo_cortado`) |
| Scripts de página | Script de outra origem; rede para outra origem | `src` só da mesma origem; `net` do script só GET da mesma origem, pelo mesmo processo de rede; o resto recebe -1 sem sair da máquina (`test_script_*`) |
| Interface | Página imitando a barra ou o selo | A página desenha só na área de conteúdo; barra, selo `https`/`html` e contagem de bloqueados são do navegador |

## Hipóteses

O sistema operacional, o repositório de certificados e o resolvedor de nomes
são confiáveis. A libcurl (Linux) e o WinHTTP (Windows) fazem TLS corretamente.
Quem tem a conta do usuário na máquina já pode ler o perfil; 0700/0600
protegem só de outros usuários.

## Riscos que continuam abertos

- **Rede privada**: um site de fora ainda pode levar a um endereço da rede
  local que não seja este computador (`https://192.168.0.1/`), por link ou
  redirecionamento. Só HTTPS, então o roteador precisaria de certificado
  válido, mas falta uma regra de rede privada como a do Chrome.
- **Clique para localhost**: link de uma página da internet para
  `http://127.0.0.1` funciona quando a pessoa clica (navegação de topo, só GET,
  sem cookies).
- **DNS**: os nomes vão para o resolvedor do sistema, sem DNS cifrado.
- **Conversor no processo do navegador**: o HTML hostil é lido pelo
  `htmlstatic` dentro do navegador, sem sandbox. Um erro de memória no
  conversor atinge o navegador inteiro. O próximo passo é levar a conversão
  para um processo à parte, como o compilador de scripts.
- **macOS** (1.0.1): o processo de rede abre por posix_spawn com
  POSIX_SPAWN_CLOEXEC_DEFAULT (só as pontas 0 e 1 passam) e ambiente vazio, e
  usa a libcurl do sistema; a conexão local é TCP em 127.0.0.1 pela libSystem.
  Scripts (1.0.2): o compilador roda preso por `sandbox_init` com o perfil
  pure-computation, e a memória é conferida pela biblioteca do sandbox.
- **Impressão digital**: User-Agent, fontes e tamanho de janela são iguais
  entre pessoas, mas o tempo de resposta e o endereço IP continuam visíveis
  para o site.
- **Barra de permissão**: as decisões por site existem no perfil, mas a barra
  que pergunta à pessoa ainda não; sem ela, nada além da mesma origem é
  permitido.
