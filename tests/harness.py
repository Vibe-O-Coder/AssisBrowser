"""Liga os testes do AssisBrowser ao compilador AssisScript e aos repositórios irmãos.

O compilador vem de um checkout do AssisScript (ASSISSCRIPT_ROOT, ou as pastas
``.assisscript`` e ``../AssisScript``). HTDL, FluxStyle e SansSCript entram pelo
ASSIS_PATH quando há um checkout (HTDL_ROOT, FLUXSTYLE_ROOT, SANSCRIPT_ROOT,
``.htdl``/``.fluxstyle``/``.sanscript`` ou a pasta irmã); sem eles vale a cópia
distribuída com o compilador.
"""
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _primeiro(candidatos, marcador):
    for c in candidatos:
        if c and (Path(c) / marcador).is_file():
            return Path(c).resolve()
    return None


ASSISSCRIPT = _primeiro([os.environ.get('ASSISSCRIPT_ROOT'), REPO / '.assisscript', REPO.parent / 'AssisScript'],
                        'Makefile')
if ASSISSCRIPT is None:
    raise SystemExit('AssisScript não encontrado: defina ASSISSCRIPT_ROOT com um checkout do repositório')
ASSIS = Path(os.environ.get('ASSIS_BIN') or ASSISSCRIPT / 'bin' / ('assis.exe' if os.name == 'nt' else 'assis'))

IRMAOS = []
for variavel, pasta, irmao, marcador in [
        ('HTDL_ROOT', '.htdl', 'Hypertext-Div-Language-HTDL-', 'std/htdl.assis'),
        ('FLUXSTYLE_ROOT', '.fluxstyle', 'FluxStyle-FS-', 'std/fluxstyle.assis'),
        ('SANSCRIPT_ROOT', '.sanscript', 'SansSCript-SSC-', 'std/sanscript.assis')]:
    raiz = _primeiro([os.environ.get(variavel), REPO / pasta, REPO.parent / irmao], marcador)
    if raiz is not None:
        IRMAOS.append(raiz)

AMBIENTE = dict(os.environ)
# Este repositório primeiro: std/ daqui é a fonte oficial do motor de página.
AMBIENTE['ASSIS_PATH'] = os.pathsep.join([str(REPO)] + [str(p) for p in IRMAOS] +
                                         [p for p in os.environ.get('ASSIS_PATH', '').split(os.pathsep) if p])


def assis(*argumentos, timeout=300):
    return subprocess.run([str(ASSIS), *map(str, argumentos)], cwd=REPO, env=AMBIENTE,
                          capture_output=True, text=True, timeout=timeout)


def construir(destino):
    r = assis('build', REPO / 'assisbrowser.assis', '-o', destino)
    if r.returncode != 0:
        raise AssertionError('falha ao compilar o navegador:\n' + r.stdout + r.stderr)
    return Path(destino)


def construir_rede(destino, alvo=None):
    """Compila o processo de rede (assisbrowser-rede) em `destino`."""
    extra = ['--target', alvo] if alvo else []
    r = assis('build', *extra, REPO / 'assisbrowser-rede.assis', '-o', destino)
    if r.returncode != 0:
        raise AssertionError('falha ao compilar o processo de rede:\n' + r.stdout + r.stderr)
    return Path(destino)
