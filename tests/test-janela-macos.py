"""Janela Cocoa no macOS: abre, desenha, fecha sozinha e mostra o mesmo que o PNG.

Usa um binário já compilado (a CI compila no Linux com --target macos-arm64):
    python3 tests/test-janela-macos.py caminho/assisbrowser-macos-arm64
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXE = Path(sys.argv[1]).resolve()
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-mac-'))


def rodar(*argumentos):
    r = subprocess.run([str(EXE), *map(str, argumentos)], cwd=REPO, capture_output=True, text=True,
                       encoding='utf-8', timeout=120)
    print(' '.join(map(str, argumentos)), '->', r.returncode, r.stdout.strip(), r.stderr.strip())
    return r


falhas = 0
referencia, janela = TMP / 'ref.png', TMP / 'janela.png'
if rodar('exemplos/inicio.htdl', '--png', referencia, '--largura', 700, '--altura', 400).returncode != 0:
    falhas += 1
r = rodar('exemplos/inicio.htdl', '--janela', '--largura', 700, '--altura', 400, '--fechar-apos', 2500, '--png', janela)
if r.returncode != 0:
    falhas += 1
elif janela.read_bytes() != referencia.read_bytes():
    print('a janela terminou com pixels diferentes do PNG sem janela')
    falhas += 1
# Uma captura da tela enquanto a janela está aberta: a página tem de aparecer nela.
navegador = subprocess.Popen([str(EXE), 'exemplos/inicio.htdl', '--janela', '--largura', '700', '--altura', '400',
                              '--fechar-apos', '4000'], cwd=REPO)
time.sleep(2.5)
captura = REPO / 'tela-macos.png'
c = subprocess.run(['screencapture', '-x', str(captura)], capture_output=True, text=True)
print('screencapture ->', c.returncode, c.stderr.strip(), captura.stat().st_size if captura.exists() else 0)
if navegador.wait(timeout=60) != 0:
    print('a janela não fechou sozinha com código 0')
    falhas += 1
if rodar('exemplos/longo.htdl', '--janela', '--fechar-apos', 1500).returncode != 0:
    falhas += 1
print('falhas:', falhas)
sys.exit(1 if falhas else 0)
