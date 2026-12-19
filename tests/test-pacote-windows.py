"""Pasta de teste do Windows (tools/empacotar-windows.py): abre com dois cliques.

Confere, na pasta já montada, o que quem baixa a pasta vai fazer:
- sem argumentos, o navegador abre a janela nas páginas de teste, mesmo com
  outra pasta de trabalho (como no atalho ou no Explorer);
- as páginas de teste e os exemplos abrem do disco;
- um script AssisWeb compila com o assis.exe e a DLL do sandbox da pasta;
- sem conexão, o erro lembra das páginas de teste.

    python tests/test-pacote-windows.py AssisBrowser-windows
"""
import ctypes
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

PASTA = Path(sys.argv[1]).resolve()
EXE = PASTA / 'assisbrowser.exe'
falhas = 0


def rodar(*argumentos, cwd=PASTA):
    r = subprocess.run([str(EXE), *map(str, argumentos)], cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=180)
    saida = (r.stdout + r.stderr).strip()
    print(' '.join(map(str, argumentos)) or '(sem argumentos)', '->', r.returncode)
    print('   ', saida.replace('\n', '\n    '))
    return r.returncode, saida


def confere(condicao, mensagem):
    global falhas
    if not condicao:
        print('FALHOU:', mensagem)
        falhas += 1


def janelas_do_processo(pid):
    user32 = ctypes.windll.user32
    achadas = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visitar(hwnd, _):
        dono = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(dono))
        if dono.value == pid and user32.IsWindowVisible(hwnd):
            titulo = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, titulo, 256)
            achadas.append(titulo.value)
        return True

    user32.EnumWindows(visitar, 0)
    return achadas


for nome in ['assisbrowser.exe', 'assisbrowser-rede.exe', 'assisbrowser-scripts.exe', 'assis.exe',
             'assis_worker_v1.dll', 'LEIA-ME.txt', 'paginas-de-teste/inicio.htdl', 'exemplos/inicio.htdl']:
    confere((PASTA / nome).is_file(), f'falta {nome} na pasta')

codigo, saida = rodar('paginas-de-teste/inicio.htdl', '--texto')
confere(codigo == 0 and 'Páginas de teste' in saida, 'a página inicial de testes não abriu')
codigo, saida = rodar('paginas-de-teste/rede/ola.htdl', '--texto')
confere(codigo == 0 and 'Olá!' in saida, 'a página de rede não abriu do disco')
codigo, saida = rodar('exemplos/assisweb/lampadas.htdl', '--texto')
confere(codigo == 0 and 'lampadas pronto' in saida, 'o script AssisWeb não compilou com o assis.exe e a DLL da pasta')
codigo, saida = rodar('https://pagina.invalid/ola.htdl', '--texto')
confere('Sem internet?' in saida, 'a rede fora não lembrou das páginas de teste')

# Dois cliques: sem argumentos e com a pasta de trabalho em outro lugar.
fora = tempfile.mkdtemp(prefix='assisbrowser-fora-')
p = subprocess.Popen([str(EXE)], cwd=fora, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                     encoding='utf-8', errors='replace')
titulos = []
prazo = time.monotonic() + 20
while time.monotonic() < prazo and p.poll() is None:
    titulos = janelas_do_processo(p.pid)
    if any('Páginas de teste' in t or 'AssisBrowser' in t for t in titulos):
        break
    time.sleep(0.5)
vivo = p.poll() is None
p.kill()
saida = p.communicate(timeout=20)[0]
print('(sem argumentos) janelas:', titulos)
print('   ', saida.strip().replace('\n', '\n    '))
confere(vivo, 'o navegador fechou sozinho ao abrir sem argumentos')
confere(len(titulos) > 0, 'nenhuma janela apareceu ao abrir sem argumentos')

print('falhas:', falhas)
sys.exit(1 if falhas else 0)
