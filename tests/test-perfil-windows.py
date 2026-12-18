"""Perfis no Windows: pasta em %APPDATA%\\AssisBrowser\\perfis, --sites e
--limpar-site (troca atômica com MoveFileEx).

    python tests/test-perfil-windows.py assisbrowser.exe
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def rodar(exe, env, *argumentos):
    r = subprocess.run([str(exe), *argumentos], capture_output=True, text=True, encoding='utf-8', timeout=120, env=env)
    print(r.stdout)
    return r


def main():
    exe = Path(sys.argv[1]).resolve()
    appdata = Path(tempfile.mkdtemp(prefix='appdata-'))
    env = dict(os.environ)
    env.pop('ASSISBROWSER_PERFIS', None)
    env['APPDATA'] = str(appdata)
    pasta = appdata / 'AssisBrowser' / 'perfis' / 'padrao'
    (pasta / 'armazenamento').mkdir(parents=True)
    (pasta / 'sites.tsv').write_bytes(
        b'assisbrowser-sites 1\n'
        b'https://exemplo.org\tnet https://api.exemplo.org\tpermitir\n'
        b'https://outro.org\tnet x\tnegar\n')
    nome = hashlib.sha256(b'https://exemplo.org').hexdigest()[:32] + '.dat'
    (pasta / 'armazenamento' / nome).write_bytes(b'assisbrowser-armazenamento 1\nhttps://exemplo.org\n1 2\nabc')
    r = rodar(exe, env, '--sites')
    assert r.returncode == 0, r.returncode
    assert 'perfil: padrao (' + str(pasta) + ')' in r.stdout, r.stdout
    assert 'https://exemplo.org  net https://api.exemplo.org  permitir' in r.stdout
    assert 'https://exemplo.org  1 chaves, 3 bytes' in r.stdout
    r = rodar(exe, env, '--limpar-site', 'exemplo.org')
    assert r.returncode == 0, r.returncode
    assert (pasta / 'sites.tsv').read_bytes() == b'assisbrowser-sites 1\nhttps://outro.org\tnet x\tnegar\n'
    assert not (pasta / 'armazenamento' / nome).exists()
    assert not (pasta / 'sites.tsv.novo').exists()
    # Navegar num perfil novo não cria nada.
    r = rodar(exe, env, '--perfil', 'novo', '--texto', str(Path(__file__).resolve().parent.parent / 'exemplos' / 'inicio.htdl'))
    assert not (appdata / 'AssisBrowser' / 'perfis' / 'novo').exists()
    shutil.rmtree(appdata, ignore_errors=True)
    print('perfis no Windows: OK')


if __name__ == '__main__':
    main()
