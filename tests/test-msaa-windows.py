"""MSAA no Windows: o navegador publica a árvore como objetos IAccessible.

O teste faz o papel do leitor de tela: AccessibleObjectFromWindow na janela
aberta e chamadas IAccessible por ctypes (sem pywin32 nem comtypes).

    python tests/test-msaa-windows.py caminho/assisbrowser.exe
"""
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXE = Path(sys.argv[1]).resolve()

ole32 = ctypes.windll.ole32
oleacc = ctypes.windll.oleacc
oleaut32 = ctypes.windll.oleaut32
user32 = ctypes.windll.user32
user32.FindWindowW.restype = wintypes.HWND
oleaut32.SysFreeString.argtypes = [ctypes.c_void_p]
ole32.CoInitialize(None)


class GUID(ctypes.Structure):
    _fields_ = [('a', ctypes.c_uint32), ('b', ctypes.c_uint16), ('c', ctypes.c_uint16), ('d', ctypes.c_ubyte * 8)]


IID_IAccessible = GUID(0x618736e0, 0x3c3d, 0x11cf, (ctypes.c_ubyte * 8)(0x81, 0x0c, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71))


class VARIANT(ctypes.Structure):
    _fields_ = [('vt', ctypes.c_uint16), ('r1', ctypes.c_uint16), ('r2', ctypes.c_uint16), ('r3', ctypes.c_uint16),
                ('valor', ctypes.c_int64), ('extra', ctypes.c_int64)]


EU = VARIANT(3, 0, 0, 0, 0, 0)   # CHILDID_SELF


def metodo(objeto, indice, *tipos):
    tabela = ctypes.cast(ctypes.cast(objeto, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *tipos)(tabela[indice])


def texto(objeto, indice):
    b = ctypes.c_void_p()
    hr = metodo(objeto, indice, ctypes.POINTER(VARIANT), ctypes.POINTER(ctypes.c_void_p))(objeto, ctypes.byref(EU), ctypes.byref(b))
    if hr < 0 or not b.value:
        return ''
    s = ctypes.wstring_at(b.value)
    oleaut32.SysFreeString(b)
    return s


def nome(o): return texto(o, 10)
def valor(o): return texto(o, 11)
def acao(o): return texto(o, 20)


def variante(objeto, indice):
    v = VARIANT()
    hr = metodo(objeto, indice, ctypes.POINTER(VARIANT), ctypes.POINTER(VARIANT))(objeto, ctypes.byref(EU), ctypes.byref(v))
    assert hr >= 0, hex(hr & 0xffffffff)
    return v.valor


def papel(o): return variante(o, 13)
def estado(o): return variante(o, 14)


def filhos(objeto):
    n = ctypes.c_long()
    assert metodo(objeto, 8, ctypes.POINTER(ctypes.c_long))(objeto, ctypes.byref(n)) >= 0
    return n.value


def acessivel(despacho):
    # get_accChild e accHitTest entregam IDispatch: pede a interface IAccessible.
    p = ctypes.c_void_p()
    hr = metodo(despacho, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(despacho, ctypes.byref(IID_IAccessible), ctypes.byref(p))
    assert hr >= 0 and p.value, hex(hr & 0xffffffff)
    return p.value


def filho_global(raiz, ident):
    p = ctypes.c_void_p()
    v = VARIANT(3, 0, 0, 0, ident, 0)
    hr = metodo(raiz, 9, ctypes.POINTER(VARIANT), ctypes.POINTER(ctypes.c_void_p))(raiz, ctypes.byref(v), ctypes.byref(p))
    assert hr >= 0 and p.value, hex(hr & 0xffffffff)
    return acessivel(p.value)


def procurar(raiz, papel_msaa, nome_procurado):
    for ident in range(1, 200):
        p = ctypes.c_void_p()
        v = VARIANT(3, 0, 0, 0, ident, 0)
        hr = metodo(raiz, 9, ctypes.POINTER(VARIANT), ctypes.POINTER(ctypes.c_void_p))(raiz, ctypes.byref(v), ctypes.byref(p))
        if hr < 0:
            break
        o = acessivel(p.value)
        if papel(o) == papel_msaa and nome(o) == nome_procurado:
            return o
    raise AssertionError('não achei %s %r' % (hex(papel_msaa), nome_procurado))


falhas = 0


def conferir(condicao, mensagem):
    global falhas
    print(('ok   ' if condicao else 'FALHA') + ' ' + mensagem)
    if not condicao:
        falhas += 1


navegador = subprocess.Popen([str(EXE), 'exemplos/formularios.htdl', '--janela', '--largura', '700', '--altura', '400',
                              '--fechar-apos', '12000'], cwd=REPO)
try:
    hwnd = None
    for _ in range(100):
        hwnd = user32.FindWindowW('AssisBrowserJanela', None)
        if hwnd:
            break
        time.sleep(0.1)
    conferir(bool(hwnd), 'janela aberta')
    time.sleep(1.5)
    raiz = ctypes.c_void_p()
    hr = oleacc.AccessibleObjectFromWindow(hwnd, ctypes.c_uint32(0xfffffffc), ctypes.byref(IID_IAccessible), ctypes.byref(raiz))
    conferir(hr == 0 and bool(raiz.value), 'AccessibleObjectFromWindow (hr=%s)' % hex(hr & 0xffffffff))
    if raiz.value:
        r = raiz.value
        conferir(papel(r) == 0x0a, 'raiz é ROLE_SYSTEM_CLIENT')
        conferir('Formulário de teste' in nome(r), 'nome da raiz: %r' % nome(r))
        conferir(filhos(r) == 6, 'raiz tem 6 filhos (aba, 3 botões, endereço, documento): %d' % filhos(r))
        documento = filho_global(r, 7)
        conferir(papel(documento) == 0x0f, 'nó 7 é o documento')
        titulo = procurar(r, 0x29, 'Cadastro')
        conferir(estado(titulo) & 0x40 != 0, 'título só leitura')
        caixa = procurar(r, 0x2c, 'Quero receber avisos')
        conferir(acao(caixa) == 'Marcar', 'ação padrão da caixa: %r' % acao(caixa))
        conferir(estado(caixa) & 0x10 == 0, 'caixa começa desmarcada')
        hr = metodo(caixa, 25, ctypes.POINTER(VARIANT))(caixa, ctypes.byref(EU))
        conferir(hr == 0, 'accDoDefaultAction na caixa')
        time.sleep(1.0)
        conferir(estado(caixa) & 0x10 != 0, 'caixa marcada depois da ação')
        faixa = procurar(r, 0x33, 'Nível')
        conferir(valor(faixa) == '25%', 'valor da faixa: %r' % valor(faixa))
        x, y, l, a = ctypes.c_long(), ctypes.c_long(), ctypes.c_long(), ctypes.c_long()
        hr = metodo(caixa, 22, *([ctypes.POINTER(ctypes.c_long)] * 4), ctypes.POINTER(VARIANT))(
            caixa, ctypes.byref(x), ctypes.byref(y), ctypes.byref(l), ctypes.byref(a), ctypes.byref(EU))
        conferir(hr == 0 and l.value > 0 and a.value > 0, 'accLocation da caixa: %d,%d %dx%d' % (x.value, y.value, l.value, a.value))
        v = VARIANT()
        hr = metodo(r, 24, ctypes.c_long, ctypes.c_long, ctypes.POINTER(VARIANT))(
            r, x.value + l.value // 2, y.value + a.value // 2, ctypes.byref(v))
        conferir(hr == 0 and v.vt == 9 and nome(acessivel(v.valor)) == 'Quero receber avisos', 'accHitTest acha a caixa')
finally:
    navegador.wait(timeout=60)
print('falhas:', falhas)
sys.exit(1 if falhas else 0)
