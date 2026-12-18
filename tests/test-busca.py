"""Busca pela barra de endereço: o navegador fala com o serviço local da WebAssis.

O serviço falso de tests/servico_falso.py faz o papel de `webassis servir`.

    python3 tests/test-busca.py
"""
import importlib.util
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib
from pathlib import Path

_spec = importlib.util.spec_from_file_location('assisbrowser_harness', Path(__file__).with_name('harness.py'))
harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harness)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import servico_falso  # noqa: E402

REPO = harness.REPO
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-busca-'))
BIN = TMP / ('assisbrowser.exe' if sys.platform == 'win32' else 'assisbrowser')

def pagina(png):
    """Pixels da área da página (abaixo da moldura), decodificando o PNG RGB do navegador."""
    dados = Path(png).read_bytes()
    pos, idat, largura, altura = 8, b'', 0, 0
    while pos < len(dados):
        n, = struct.unpack('>I', dados[pos:pos + 4])
        tipo, corpo = dados[pos + 4:pos + 8], dados[pos + 8:pos + 8 + n]
        if tipo == b'IHDR':
            largura, altura = struct.unpack('>II', corpo[:8])
        elif tipo == b'IDAT':
            idat += corpo
        pos += 12 + n
    cru = zlib.decompress(idat)
    linha = largura * 3 + 1
    return [cru[y * linha + 1:(y + 1) * linha] for y in range(81, altura)]


def setUpModule():
    harness.construir(BIN)


def rodar(*argumentos):
    return subprocess.run([str(BIN), *map(str, argumentos)], cwd=REPO, capture_output=True,
                          text=True, encoding='utf-8', timeout=120)


class Busca(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        servico_falso.montar_servico(cls, TMP / 'corpus')

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def setUp(self):
        servico_falso.ServicoFalso.pedidos.clear()
        servico_falso.ServicoFalso.modo = 'normal'

    def test_texto_vira_busca_na_webassis(self):
        r = rodar('pão de queijo', '--webassis', self.corpus, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('== pão de queijo — WebAssis ==', r.stdout)
        self.assertIn('[ pão de queijo ]', r.stdout)
        self.assertIn('Pão de queijo mineiro (link)', r.stdout)
        caminhos = [p for p, _ in servico_falso.ServicoFalso.pedidos]
        self.assertEqual(caminhos, ['/v1/busca?q=p%C3%A3o+de+queijo', '/v1/folha.fs'])
        cabecalhos = servico_falso.ServicoFalso.pedidos[0][1]
        self.assertEqual(cabecalhos['X-WebAssis-Key'], self.servidor.chave)
        self.assertNotIn('Cookie', cabecalhos)
        self.assertNotIn('Referer', cabecalhos)
        self.assertNotIn('User-Agent', cabecalhos)

    def test_interrogacao_forca_busca(self):
        r = rodar('?exemplos/inicio.htdl', '--webassis', self.corpus, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(servico_falso.ServicoFalso.pedidos[0][0], '/v1/busca?q=exemplos%2Finicio.htdl')

    def test_arquivo_continua_arquivo(self):
        r = rodar('exemplos/inicio.htdl', '--webassis', self.corpus, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(servico_falso.ServicoFalso.pedidos, [])

    def test_png_da_busca(self):
        saida = TMP / 'busca.png'
        r = rodar('navegador', '--webassis', self.corpus, '--png', saida)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(saida.read_bytes().startswith(b'\x89PNG'))

    def test_servico_recusa(self):
        r = rodar('?-pao', '--webassis', self.corpus, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('recusou a busca, status HTTP 400', r.stdout)

    def test_resposta_que_nao_e_http(self):
        servico_falso.ServicoFalso.modo = 'lixo'
        r = rodar('pao', '--webassis', self.corpus, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('resposta inesperada', r.stdout)

    def test_arquivo_do_servico_com_crlf(self):
        outro = TMP / 'crlf'
        (outro / '.webassis').mkdir(parents=True)
        (outro / '.webassis' / 'servico').write_bytes(
            b'webassis-servico 1\r\n%d\r\n%s\r\n' % (self.servidor.server_port, self.servidor.chave.encode()))
        r = rodar('pao', '--webassis', outro, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_chave_errada_e_recusada(self):
        outro = TMP / 'outro'
        (outro / '.webassis').mkdir(parents=True)
        (outro / '.webassis' / 'servico').write_text(
            'webassis-servico 1\n%d\n%s\n' % (self.servidor.server_port, '0' * 64))
        r = rodar('pao', '--webassis', outro, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('status HTTP 403', r.stdout)


class SemServico(unittest.TestCase):
    def test_sem_pasta(self):
        r = rodar('pão de queijo', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('--webassis <pasta>', r.stdout)

    def test_servico_desligado(self):
        corpus = TMP / 'desligado'
        (corpus / '.webassis').mkdir(parents=True)
        self.assertIn('não está rodando', rodar('pão', '--webassis', corpus, '--texto').stdout)
        # Porta onde ninguém escuta: o arquivo ficou de um serviço que parou.
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        porta = s.getsockname()[1]
        s.close()
        (corpus / '.webassis' / 'servico').write_text('webassis-servico 1\n%d\n%s\n' % (porta, 'a' * 64))
        r = rodar('pão', '--webassis', corpus, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('não está rodando', r.stdout)

    def test_google_e_duckduckgo_nao_enviam_nada(self):
        r = rodar('pão de queijo', '--busca', 'google', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('busca no Google ainda não está ligada', r.stdout)
        self.assertIn('Nada foi enviado', r.stdout)
        r = rodar('pão de queijo', '--busca', 'duckduckgo', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('busca no DuckDuckGo ainda não está ligada', r.stdout)

    def test_mecanismo_desconhecido(self):
        r = rodar('pão', '--busca', 'bing')
        self.assertEqual(r.returncode, 2)
        self.assertIn('webassis, google ou duckduckgo', r.stdout)

    def test_ajuda_fala_da_busca(self):
        r = rodar('--ajuda')
        self.assertIn('--webassis <pasta>', r.stdout)
        self.assertIn('--busca <mecanismo>', r.stdout)

    def test_unidade(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-busca.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


def _xvfb():
    if not sys.platform.startswith('linux') or not shutil.which('Xvfb'):
        return None
    for numero in range(140, 170):
        if Path('/tmp/.X11-unix/X%d' % numero).exists():
            continue
        processo = subprocess.Popen(['Xvfb', ':%d' % numero, '-screen', '0', '1280x800x24', '-nolisten', 'tcp'],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            if Path('/tmp/.X11-unix/X%d' % numero).exists():
                return processo, ':%d' % numero
            time.sleep(0.1)
        processo.kill()
    return None


@unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('Xvfb'), 'precisa de Xvfb')
class BarraNaJanela(unittest.TestCase):
    """Digitar na barra (Ctrl+L), Enter, clicar no resultado e buscar de novo pela caixa da página."""

    @classmethod
    def setUpClass(cls):
        servico_falso.montar_servico(cls, TMP / 'corpus-janela')
        servidor = _xvfb()
        if servidor is None:
            raise unittest.SkipTest('Xvfb não subiu')
        cls.xvfb, cls.display = servidor
        cls.entrada = TMP / 'x11-entrada'
        r = harness.assis('build', REPO / 'tests' / 'ferramentas' / 'x11-entrada.assis', '-o', cls.entrada)
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.xvfb.kill()
        cls.xvfb.wait()

    def setUp(self):
        servico_falso.ServicoFalso.pedidos.clear()
        servico_falso.ServicoFalso.modo = 'normal'

    def janela(self, comandos, fechar=5000):
        saida = TMP / ('janela-%d.png' % time.monotonic_ns())
        ambiente = dict(os.environ, DISPLAY=self.display)
        argumentos = [BIN, 'exemplos/inicio.htdl', '--janela', '--largura', 700, '--altura', 400,
                      '--fechar-apos', fechar, '--png', saida, '--webassis', self.corpus]
        navegador = subprocess.Popen([str(a) for a in argumentos], cwd=REPO, env=ambiente,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(0.8)
        r = subprocess.run([str(self.entrada), *comandos], env=ambiente, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        texto, _ = navegador.communicate(timeout=60)
        self.assertEqual(navegador.returncode, 0, texto)
        return saida

    def barra(self, texto):
        apagar = ['tecla:ff08'] * len('exemplos/inicio.htdl')
        return ['esperar:200', 'ctrl:6c', *apagar, 'digitar:' + texto, 'tecla:ff0d', 'esperar:700']

    def test_enter_na_barra_busca_e_mostra_resultados(self):
        final = self.janela(self.barra('queijo mineiro'))
        self.assertEqual([p for p, _ in servico_falso.ServicoFalso.pedidos], ['/v1/busca?q=queijo+mineiro', '/v1/folha.fs'])
        ref = TMP / 'ref-busca.png'
        r = rodar('queijo mineiro', '--webassis', self.corpus, '--png', ref, '--largura', 700, '--altura', 400)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(pagina(final), pagina(ref))

    def test_resultado_abre_a_pagina_do_corpus(self):
        # O link é a segunda linha do conteúdo (depois da caixa de busca e do resumo).
        ref = TMP / 'ref-pao.png'
        r = rodar(self.corpus / 'receitas' / 'pao.htdl', '--png', ref, '--largura', 700, '--altura', 400)
        self.assertEqual(r.returncode, 0, r.stdout)
        cliques = []
        for y in range(150, 330, 12):
            cliques += ['clicar:60,%d' % y, 'esperar:150']
        final = self.janela(self.barra('pao') + cliques, fechar=8000)
        self.assertEqual(pagina(final), pagina(ref))

    def test_enter_na_caixa_da_pagina_busca_de_novo(self):
        comandos = self.barra('pao') + ['tecla:ff09', 'esperar:100', 'digitar: doce', 'tecla:ff0d', 'esperar:700']
        self.janela(comandos)
        buscas = [p for p, _ in servico_falso.ServicoFalso.pedidos if p.startswith('/v1/busca')]
        self.assertEqual(buscas, ['/v1/busca?q=pao', '/v1/busca?q=pao+doce'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
