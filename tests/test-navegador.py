"""Testes de ponta a ponta do esqueleto do AssisBrowser."""
import importlib.util
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

_spec = importlib.util.spec_from_file_location('assisbrowser_harness', Path(__file__).with_name('harness.py'))
harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harness)

REPO = harness.REPO
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-'))
BIN = TMP / ('assisbrowser.exe' if sys.platform == 'win32' else 'assisbrowser')


def setUpModule():
    harness.construir(BIN)


def rodar(*argumentos):
    return subprocess.run([str(BIN), *map(str, argumentos)], cwd=REPO, capture_output=True,
                          text=True, encoding='utf-8', timeout=120)


def ler_png(caminho):
    """Decodifica o PNG RGB 8 bits que o navegador grava (filtro 0)."""
    dados = Path(caminho).read_bytes()
    assert dados[:8] == b'\x89PNG\r\n\x1a\n', 'assinatura PNG'
    pos, idat, largura, altura = 8, b'', 0, 0
    while pos < len(dados):
        n, = struct.unpack('>I', dados[pos:pos + 4])
        tipo, corpo = dados[pos + 4:pos + 8], dados[pos + 8:pos + 8 + n]
        crc, = struct.unpack('>I', dados[pos + 8 + n:pos + 12 + n])
        assert crc == zlib.crc32(tipo + corpo) & 0xffffffff, 'CRC do bloco ' + tipo.decode()
        if tipo == b'IHDR':
            largura, altura, profundidade, cor = struct.unpack('>IIBB', corpo[:10])
            assert (profundidade, cor) == (8, 2)
        elif tipo == b'IDAT':
            idat += corpo
        pos += 12 + n
    cru = zlib.decompress(idat)
    linha = largura * 3 + 1
    assert len(cru) == linha * altura

    def pixel(x, y):
        p = y * linha + 1 + x * 3
        return (cru[p] << 16) | (cru[p + 1] << 8) | cru[p + 2]
    return largura, altura, pixel


class Navegador(unittest.TestCase):
    def test_ajuda(self):
        r = rodar('--ajuda')
        self.assertEqual(r.returncode, 0)
        self.assertIn('Uso: assisbrowser', r.stdout)

    def test_texto_da_pagina_inicial(self):
        r = rodar('exemplos/inicio.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertEqual(linhas[0], '== Início — AssisBrowser ==')
        self.assertIn('# AssisBrowser', linhas)
        self.assertIn('[ Abrir um documento HTDL ]', linhas)

    def test_png_com_moldura_e_estilo(self):
        saida = TMP / 'inicio.png'
        r = rodar('exemplos/inicio.htdl', '--png', saida, '--largura', 800, '--altura', 500)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        largura, altura, pixel = ler_png(saida)
        self.assertEqual((largura, altura), (800, 500))
        self.assertEqual(pixel(2, 2), 0xdde3ea)        # faixa de abas
        self.assertEqual(pixel(2, 79), 0xc5ccd3)       # linha que separa moldura e página
        self.assertEqual(pixel(400, 490), 0xffffff)    # fundo da página
        # inicio.fs pinta os cartões de #eef3f8 e o botão de #1f4fa0.
        cores = {pixel(x, y) for x in range(0, 800, 4) for y in range(80, 500, 4)}
        self.assertIn(0xeef3f8, cores)
        self.assertIn(0x1f4fa0, cores)

    def test_ppm(self):
        saida = TMP / 'inicio.ppm'
        r = rodar('exemplos/inicio.htdl', '--ppm', saida, '--largura', 300, '--altura', 200)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        dados = saida.read_bytes()
        self.assertTrue(dados.startswith(b'P6\n300 200\n255\n'))
        self.assertEqual(len(dados), len(b'P6\n300 200\n255\n') + 300 * 200 * 3)

    def test_sem_folha_usa_padrao_do_motor(self):
        r = rodar('exemplos/sem-estilo.htdl', '--texto', '--largura', 400)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('# Documento sem folha', r.stdout)
        self.assertIn('• primeiro item', r.stdout)

    def test_zoom_reorganiza_linhas(self):
        normal = rodar('exemplos/inicio.htdl', '--texto').stdout.splitlines()
        grande = rodar('exemplos/inicio.htdl', '--texto', '--zoom', 200).stdout.splitlines()
        self.assertGreater(len(grande), len(normal))

    def test_rede_recusada_sem_conexao(self):
        saida = TMP / 'rede.png'
        r = rodar('https://example.com/', '--png', saida)
        self.assertEqual(r.returncode, 3)
        self.assertIn('endereço de rede recusado', r.stdout)
        self.assertIn('nada foi enviado', r.stdout)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 1024, 3) for y in range(80, 200, 2)}
        self.assertIn(0xb42318, cores)  # título da página de erro

    def test_file_url_local(self):
        r = rodar('file://exemplos/inicio.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_arquivo_ausente(self):
        r = rodar('exemplos/nao-existe.htdl', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('não consegui ler o arquivo', r.stdout)

    def test_htdl_invalido(self):
        ruim = TMP / 'quebrado.htdl'
        ruim.write_text('<div type="document"><div>', encoding='utf-8')
        r = rodar(ruim, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('documento HTDL inválido', r.stdout)

    def test_folha_invalida(self):
        ruim = TMP / 'ruim.fs'
        ruim.write_text('flow {', encoding='utf-8')
        r = rodar('exemplos/inicio.htdl', '--estilo', ruim, '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('folha FluxStyle inválida', r.stdout)

    def test_opcao_invalida(self):
        self.assertEqual(rodar('exemplos/inicio.htdl', '--zoom', 9000).returncode, 2)
        self.assertEqual(rodar('exemplos/inicio.htdl', '--desconhecida', 'x').returncode, 2)


class Raster(unittest.TestCase):
    def test_unidades_assis(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-raster.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
