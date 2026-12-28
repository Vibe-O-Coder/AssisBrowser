"""Teclado no macOS: o texto passa pelo campo do IME (NSTextView do sistema).

Digita "abc" e um acento morto (Option+e, e = "é") num campo da página com
eventos do Quartz e compara o PNG final da janela com o da mesma página já
preenchida com "abcé". Precisa que o processo possa postar eventos (a CI do
GitHub permite).

    python3 tests/test-teclado-macos.py pasta/assisbrowser
"""
import ctypes
import ctypes.util
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXE = Path(sys.argv[1]).resolve()
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-teclado-'))

q = ctypes.cdll.LoadLibrary(ctypes.util.find_library('ApplicationServices'))
q.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p
q.CGEventCreateKeyboardEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_bool]
q.CGEventSetFlags.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
q.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library('CoreFoundation'))
cf.CFRelease.argtypes = [ctypes.c_void_p]


def tecla(codigo, opcao=False):
    for desce in (True, False):
        ev = q.CGEventCreateKeyboardEvent(None, codigo, desce)
        q.CGEventSetFlags(ev, 0x80000 if opcao else 0)
        q.CGEventPost(0, ev)
        cf.CFRelease(ev)
        time.sleep(0.08)


def pagina(valor):
    v = f' value="{valor}"' if valor else ''
    return ('<div type="document" version="0.3" lang="pt-BR"><div type="head"><div type="title">T</div></div>'
            '<div type="body"><div type="main"><div type="form" a11y-label="F">'
            f'<div type="label" for="nome">Nome</div><div type="input" id="nome" name="nome"{v}></div>'
            '</div></div></div></div>')


vazia, cheia, sem = TMP / 'vazia.htdl', TMP / 'cheia.htdl', TMP / 'sem.htdl'
vazia.write_text(pagina(''), encoding='utf-8')
cheia.write_text(pagina('abcé'), encoding='utf-8')
sem.write_text(pagina('abce'), encoding='utf-8')
janela, ref, nada, quase = TMP / 'janela.png', TMP / 'ref.png', TMP / 'nada.png', TMP / 'quase.png'
for p, saida in [(cheia, ref), (vazia, nada), (sem, quase)]:
    r = subprocess.run([str(EXE), str(p), '--png', str(saida), '--largura', '600', '--altura', '300'], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
nav = subprocess.Popen([str(EXE), str(vazia), '--janela', '--largura', '600', '--altura', '300',
                        '--fechar-apos', '6000', '--png', str(janela)])
time.sleep(2.5)
tecla(48)                              # Tab: foco no campo
for c in (0, 11, 8):                   # a b c
    tecla(c)
tecla(14, opcao=True)                  # Option+e: acento agudo morto (composição)
tecla(14)                              # e -> é
assert nav.wait(timeout=60) == 0


def pixels(caminho):
    import zlib, struct
    d = caminho.read_bytes(); pos = 8; idat = b''; w = h = 0
    while pos < len(d):
        n, = struct.unpack('>I', d[pos:pos + 4]); t = d[pos + 4:pos + 8]; c = d[pos + 8:pos + 8 + n]
        if t == b'IHDR': w, h = struct.unpack('>II', c[:8])
        if t == b'IDAT': idat += c
        pos += 12 + n
    return w, h, zlib.decompress(idat)


w, h, a = pixels(janela)
_, _, b = pixels(ref)
_, _, z = pixels(nada)
_, _, y = pixels(quase)
linha = w * 3 + 1
# Só as linhas da página (abaixo da moldura); o contorno do foco muda pouco perto do texto.
def diferenca(x, y):
    return sum(abs(x[i] - y[i]) for i in range(90 * linha, len(x))) / (len(x) - 90 * linha)
d_cheia, d_vazia, d_sem = diferenca(a, b), diferenca(a, z), diferenca(a, y)
print('diferença para "abcé":', round(d_cheia, 4), ' "abce":', round(d_sem, 4), ' vazio:', round(d_vazia, 4))
assert d_cheia < d_vazia, 'o texto digitado não chegou ao campo'
assert d_cheia < d_sem, 'o acento morto não compôs "é"'
print('teclado no macOS: OK')
