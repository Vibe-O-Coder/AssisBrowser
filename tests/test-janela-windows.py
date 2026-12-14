"""Janela Win32 no Windows: abre, desenha, fecha sozinha e mostra o mesmo que o PNG.

Usa um assisbrowser.exe já compilado (a CI compila no Linux com
--target windows-x64): python tests/test-janela-windows.py caminho/assisbrowser.exe
"""
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXE = Path(sys.argv[1]).resolve()
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-win-'))


def rodar(*argumentos):
    r = subprocess.run([str(EXE), *map(str, argumentos)], cwd=REPO, capture_output=True, text=True,
                       encoding='utf-8', timeout=120)
    print(' '.join(map(str, argumentos)), '->', r.returncode, r.stdout.strip())
    return r


falhas = 0
referencia, janela = TMP / 'ref.png', TMP / 'janela.png'
if rodar('exemplos/inicio.htdl', '--png', referencia, '--largura', 700, '--altura', 400).returncode != 0:
    falhas += 1
r = rodar('exemplos/inicio.htdl', '--janela', '--largura', 700, '--altura', 400, '--fechar-apos', 2000, '--png', janela)
if r.returncode != 0:
    falhas += 1
elif janela.read_bytes() != referencia.read_bytes():
    print('a janela terminou com pixels diferentes do PNG sem janela')
    falhas += 1
if rodar('exemplos/longo.htdl', '--janela', '--fechar-apos', 1500).returncode != 0:
    falhas += 1
print('falhas:', falhas)
sys.exit(1 if falhas else 0)
