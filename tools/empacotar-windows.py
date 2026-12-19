"""Monta a pasta do AssisBrowser para testar no Windows.

Junta numa pasta só o que o navegador precisa para abrir com dois cliques:
os três .exe (navegador, rede e scripts), o compilador `assis.exe` e a
biblioteca do sandbox `assis_worker_v1.dll` (sem os dois, as páginas abrem
sem script), as páginas de teste e os exemplos. Aberto sem argumentos, o
navegador mostra `paginas-de-teste/inicio.htdl`, que funciona sem internet.

    python3 tools/empacotar-windows.py --exes . --assis ../AssisScript/bin/assis.exe \\
        --dll build/assis_worker_v1.dll --saida AssisBrowser-windows

A CI compila os .exe no Linux (--target windows-x64) e a DLL com o MinGW.
"""
import argparse
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EXES = ['assisbrowser.exe', 'assisbrowser-rede.exe', 'assisbrowser-scripts.exe']

LEIA_ME = """AssisBrowser para Windows (versão de teste)
==========================================

Como abrir
----------
Dê dois cliques em assisbrowser.exe. A janela abre nas páginas de teste,
que estão na pasta paginas-de-teste e funcionam sem internet. Uma janela
de terminal abre junto: ela mostra os avisos do navegador e o console dos
scripts das páginas. Fechar o terminal fecha o navegador.

O Windows pode avisar que o programa não é reconhecido (SmartScreen),
porque os .exe não são assinados. Para seguir, clique em "Mais
informações" e depois em "Executar assim mesmo".

O que vem na pasta
------------------
assisbrowser.exe           o navegador
assisbrowser-rede.exe      processo de rede (HTTPS pelo WinHTTP do Windows)
assisbrowser-scripts.exe   compila os scripts AssisWeb das páginas
assis.exe                  compilador AssisScript usado pelo processo acima
assis_worker_v1.dll        sandbox da compilação dos scripts
paginas-de-teste\\          página inicial de testes e páginas da rede
exemplos\\                  exemplos do repositório (HTDL, FluxStyle,
                           SansSCript, AssisWeb e cenas 3D)

Sem internet
------------
Tudo em paginas-de-teste e exemplos abre do disco. Se um link da rede
falhar, a aba mostra o erro e lembra destas páginas; Alt e a seta para a
esquerda voltam. A página "Baixar a página de teste pela rede" busca a
mesma página do repositório no GitHub, para testar a rede quando houver
conexão.

Pelo terminal
-------------
assisbrowser.exe exemplos\\inicio.htdl --janela
assisbrowser.exe https://raw.githubusercontent.com/Vibe-O-Coder/AssisBrowser/main/paginas-de-teste/rede/ola.htdl --janela
assisbrowser.exe --ajuda

Os perfis ficam em %APPDATA%\\AssisBrowser\\perfis. Para não gravar nada,
use --privado.

Versão: {versao}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--exes', default='.', help='pasta com os três .exe do AssisBrowser')
    p.add_argument('--assis', required=True, help='assis.exe (compilador para Windows)')
    p.add_argument('--dll', required=True, help='assis_worker_v1.dll (sandbox dos scripts)')
    p.add_argument('--saida', default='AssisBrowser-windows', help='pasta a criar')
    p.add_argument('--versao', default='desenvolvimento', help='texto de versão do LEIA-ME (ex.: commit)')
    a = p.parse_args()
    saida = Path(a.saida)
    if saida.exists():
        shutil.rmtree(saida)
    saida.mkdir(parents=True)
    for nome in EXES:
        origem = Path(a.exes, nome)
        if not origem.is_file():
            print(f'empacotar-windows: falta {origem}', file=sys.stderr)
            return 1
        shutil.copy2(origem, saida / nome)
    for origem, nome in [(a.assis, 'assis.exe'), (a.dll, 'assis_worker_v1.dll')]:
        if not Path(origem).is_file():
            print(f'empacotar-windows: falta {origem}', file=sys.stderr)
            return 1
        shutil.copy2(origem, saida / nome)
    for pasta in ['paginas-de-teste', 'exemplos']:
        shutil.copytree(RAIZ / pasta, saida / pasta)
    for arquivo in ['LICENSE', 'THIRD_PARTY_NOTICES.md']:
        shutil.copy2(RAIZ / arquivo, saida / arquivo)
    # CRLF para o Bloco de Notas antigo mostrar as linhas.
    texto = LEIA_ME.format(versao=a.versao).replace('\n', '\r\n')
    (saida / 'LEIA-ME.txt').write_bytes(texto.encode('utf-8-sig'))
    print(f'empacotar-windows: {saida} pronta')
    return 0


if __name__ == '__main__':
    sys.exit(main())
