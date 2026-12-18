"""Compila o AssisBrowser com o motor deste repositório.

O ASSIS_PATH põe este repositório na frente (std/ daqui é o motor oficial) e,
se houver checkouts irmãos, HTDL, FluxStyle e SansSCript mais novos que as
cópias do compilador.

    python3 tools/construir.py                       # ./assisbrowser e ./assisbrowser-rede
    python3 tools/construir.py --windows             # assisbrowser.exe e assisbrowser-rede.exe

O processo de rede (assisbrowser-rede) fica sempre na mesma pasta do navegador.
    python3 tools/construir.py --assis caminho/assis --saida bin/assisbrowser
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--assis', help='compilador (padrão: assis no PATH ou ../AssisScript/bin/assis)')
    p.add_argument('--saida', help='executável gerado')
    p.add_argument('--windows', action='store_true', help='gera .exe para Windows x64')
    a = p.parse_args()
    assis = a.assis or shutil.which('assis') or str(RAIZ.parent / 'AssisScript' / 'bin' / 'assis')
    caminhos = [str(RAIZ)]
    for variavel, irmao in [('HTDL_ROOT', 'Hypertext-Div-Language-HTDL-'), ('FLUXSTYLE_ROOT', 'FluxStyle-FS-'),
                            ('SANSCRIPT_ROOT', 'SansSCript-SSC-')]:
        raiz = os.environ.get(variavel) or str(RAIZ.parent / irmao)
        if Path(raiz, 'std').is_dir():
            caminhos.append(raiz)
    ambiente = dict(os.environ, ASSIS_PATH=os.pathsep.join(caminhos + [os.environ.get('ASSIS_PATH', '')]).rstrip(os.pathsep))
    saida = a.saida or ('assisbrowser.exe' if a.windows or os.name == 'nt' else 'assisbrowser')
    pasta = Path(saida).parent
    rede = str(pasta / ('assisbrowser-rede.exe' if saida.endswith('.exe') else 'assisbrowser-rede'))
    for fonte, destino in [('assisbrowser.assis', saida), ('assisbrowser-rede.assis', rede)]:
        comando = [assis, 'build', str(RAIZ / fonte), '-o', destino]
        if a.windows:
            comando[2:2] = ['--target', 'windows-x64']
        r = subprocess.run(comando, env=ambiente).returncode
        if r != 0:
            return r
    return 0


if __name__ == '__main__':
    sys.exit(main())
