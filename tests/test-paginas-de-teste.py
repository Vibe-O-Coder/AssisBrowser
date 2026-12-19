"""Páginas de teste (paginas-de-teste/): abrem, os links locais existem, a
página da rede vem por HTTP local com a folha vizinha, a rede fora lembra
delas e o navegador sem argumentos abre a janela nelas.

    python3 tests/test-paginas-de-teste.py
"""
import http.server
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402

REPO = harness.REPO
PAGINAS = REPO / 'paginas-de-teste'
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-paginas-'))
NAVEGADOR = TMP / 'assisbrowser'


def setUpModule():
    harness.construir(NAVEGADOR)
    harness.construir_rede(TMP / 'assisbrowser-rede')


def rodar(*argumentos, cwd=REPO, timeout=120):
    r = subprocess.run([str(NAVEGADOR), *map(str, argumentos)], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


class Paginas(unittest.TestCase):
    def test_todas_abrem(self):
        for pagina in sorted(PAGINAS.rglob('*.htdl')):
            codigo, saida = rodar(pagina, '--texto')
            self.assertEqual(codigo, 0, f'{pagina}: {saida}')

    def test_links_locais_existem(self):
        for pagina in sorted(PAGINAS.rglob('*.htdl')):
            for href in re.findall(r'href="([^"#]+)', pagina.read_text(encoding='utf-8')):
                if '://' in href:
                    self.assertTrue(href.startswith('https://raw.githubusercontent.com/Vibe-O-Coder/AssisBrowser/main/paginas-de-teste/'), href)
                    local = PAGINAS / href.split('/paginas-de-teste/', 1)[1]
                else:
                    local = (pagina.parent / href).resolve()
                self.assertTrue(local.is_file(), f'{pagina.name}: {href} não existe')

    def test_rede_fora_lembra_das_paginas(self):
        # .invalid nunca resolve (RFC 6761): mesmo erro de quem está sem internet.
        codigo, saida = rodar('https://pagina.invalid/ola.htdl', '--texto')
        self.assertNotEqual(codigo, 0)
        self.assertIn('Sem internet?', saida)
        self.assertIn('paginas-de-teste/inicio.htdl', saida)


class Servidor(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(PAGINAS), **k)

    def log_message(self, *a):
        pass


class PaginaPelaRede(unittest.TestCase):
    def test_pagina_baixada_com_folha(self):
        if not Path('/usr/lib/x86_64-linux-gnu/libcurl.so.4').exists() and shutil.which('curl-config') is None:
            self.skipTest('sem libcurl')
        servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        try:
            url = f'http://127.0.0.1:{servidor.server_address[1]}/rede/ola.htdl'
            codigo, saida = rodar(url, '--texto')
            self.assertEqual(codigo, 0, saida)
            self.assertIn('Olá!', saida)
            png = TMP / 'ola.png'
            codigo, saida = rodar(url, '--png', png)
            self.assertEqual(codigo, 0, saida)
        finally:
            servidor.shutdown()
            servidor.server_close()


class SemArgumentos(unittest.TestCase):
    def test_abre_a_janela_nas_paginas_de_teste(self):
        if shutil.which('Xvfb') is None:
            self.skipTest('sem Xvfb')
        pasta = TMP / 'pacote'
        pasta.mkdir(exist_ok=True)
        shutil.copy2(NAVEGADOR, pasta / 'assisbrowser')
        if not (pasta / 'paginas-de-teste').exists():
            shutil.copytree(PAGINAS, pasta / 'paginas-de-teste')
        tela = ':97'
        xvfb = subprocess.Popen(['Xvfb', tela, '-screen', '0', '1280x1024x24', '-nolisten', 'tcp'],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(1)
            ambiente = dict(os.environ, DISPLAY=tela)
            # Outra pasta de trabalho: as páginas são achadas ao lado do executável.
            p = subprocess.Popen([str(pasta / 'assisbrowser')], cwd=TMP, env=ambiente,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            time.sleep(4)
            self.assertIsNone(p.poll(), 'o navegador fechou sozinho')
            p.terminate()
            saida = p.communicate(timeout=10)[0]
            self.assertIn('abrindo as páginas de teste', saida)
            self.assertIn(str(pasta / 'paginas-de-teste' / 'inicio.htdl'), saida)
        finally:
            xvfb.terminate()
            xvfb.wait()

    def test_sem_paginas_ao_lado_mostra_a_ajuda(self):
        codigo, saida = rodar(cwd=TMP)
        self.assertEqual(codigo, 0)
        self.assertIn('Uso: assisbrowser', saida)


if __name__ == '__main__':
    unittest.main(verbosity=2)
