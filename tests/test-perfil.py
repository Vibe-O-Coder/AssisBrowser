"""Perfis do AssisBrowser: decisões por site, armazenamento e --privado.

Roda os testes de unidade (tests/teste-perfil.assis) e usa o navegador
compilado com --perfil, --privado, --sites e --limpar-site. Cada teste usa
uma pasta de perfis vazia em ASSISBROWSER_PERFIS.

    python3 tests/test-perfil.py
"""
import importlib.util
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location('assisbrowser_harness', Path(__file__).with_name('harness.py'))
harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harness)

REPO = harness.REPO
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-perfil-'))
BIN = TMP / ('assisbrowser' + ('.exe' if sys.platform == 'win32' else ''))


def setUpModule():
    harness.construir(BIN)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Perfis(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='perfis-', dir=TMP))

    def rodar(self, *argumentos, ambiente=None):
        env = dict(os.environ)
        env['ASSISBROWSER_PERFIS'] = str(self.base)
        env.update(ambiente or {})
        return subprocess.run([str(BIN), *map(str, argumentos)], cwd=REPO, env=env,
                              capture_output=True, text=True, encoding='utf-8', timeout=120)

    def test_unidade(self):
        env = dict(harness.AMBIENTE)
        env['ASSISBROWSER_PERFIS'] = str(self.base)
        r = subprocess.run([str(harness.ASSIS), 'test', REPO / 'tests' / 'teste-perfil.assis'], cwd=REPO, env=env,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('passaram', r.stdout + r.stderr)
        if os.name != 'nt':
            # Só o dono lê o que o perfil grava.
            pasta = self.base / 'teste'
            self.assertEqual(stat.S_IMODE(pasta.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE((pasta / 'sites.tsv').stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE((pasta / 'armazenamento').stat().st_mode), 0o700)

    def test_navegar_nao_cria_nada(self):
        r = self.rodar(REPO / 'exemplos' / 'inicio.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.rodar(REPO / 'exemplos' / 'inicio.htdl', '--texto', '--perfil', 'trabalho')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_sites_e_limpar_site(self):
        pasta = self.base / 'trabalho'
        (pasta / 'armazenamento').mkdir(parents=True)
        (pasta / 'sites.tsv').write_bytes(
            b'assisbrowser-sites 1\n'
            b'https://exemplo.org\tnet https://api.exemplo.org\tpermitir\n'
            b'https://outro.org\tnet https://cdn.org\tnegar\n')
        dados = pasta / 'armazenamento' / 'qualquer.dat'
        dados.write_bytes(b'assisbrowser-armazenamento 1\nhttps://exemplo.org\n4 1\ntema1')
        r = self.rodar('--perfil', 'trabalho', '--sites')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('perfil: trabalho', r.stdout)
        self.assertIn('https://exemplo.org  net https://api.exemplo.org  permitir', r.stdout)
        self.assertIn('https://outro.org  net https://cdn.org  negar', r.stdout)
        self.assertIn('https://exemplo.org  1 chaves, 5 bytes', r.stdout)
        # Aceita endereço completo ou só o host; apaga só o que é do site.
        r = self.rodar('--perfil', 'trabalho', '--limpar-site', 'https://Exemplo.org/qualquer/coisa')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('https://exemplo.org', r.stdout)
        texto = (pasta / 'sites.tsv').read_bytes()
        self.assertNotIn(b'exemplo.org', texto)
        self.assertIn(b'https://outro.org\tnet https://cdn.org\tnegar\n', texto)
        r = self.rodar('--perfil', 'trabalho', '--limpar-site', 'outro.org')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((pasta / 'sites.tsv').read_bytes(), b'assisbrowser-sites 1\n')

    def test_armazenamento_apagado_pelo_limpar_site(self):
        # O arquivo do site tem nome pelo SHA-256 da origem; o teste de unidade
        # grava um de verdade e --limpar-site precisa achá-lo.
        env = dict(harness.AMBIENTE)
        env['ASSISBROWSER_PERFIS'] = str(self.base)
        pasta = self.base / 'teste'
        (pasta / 'armazenamento').mkdir(parents=True)
        import hashlib
        nome = hashlib.sha256(b'https://exemplo.org').hexdigest()[:32] + '.dat'
        (pasta / 'armazenamento' / nome).write_bytes(b'assisbrowser-armazenamento 1\nhttps://exemplo.org\n1 1\nab')
        r = self.rodar('--perfil', 'teste', '--sites')
        self.assertIn('https://exemplo.org  1 chaves, 2 bytes', r.stdout)
        r = self.rodar('--perfil', 'teste', '--limpar-site', 'exemplo.org')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((pasta / 'armazenamento' / nome).exists())
        r = self.rodar('--perfil', 'teste', '--sites')
        self.assertIn('armazenamento: nenhum', r.stdout)

    def test_sites_ilegivel_e_ignorado(self):
        pasta = self.base / 'x'
        pasta.mkdir()
        (pasta / 'sites.tsv').write_bytes(b'assisbrowser-sites 1\nlixo sem tabs\n')
        r = self.rodar('--perfil', 'x', '--sites')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('sites.tsv ilegível', r.stdout)
        self.assertIn('decisões: nenhuma', r.stdout)

    def test_privado_nao_le_o_disco(self):
        pasta = self.base / 'padrao'
        pasta.mkdir()
        (pasta / 'sites.tsv').write_bytes(b'assisbrowser-sites 1\nhttps://exemplo.org\tnet x\tpermitir\n')
        r = self.rodar('--privado', '--sites')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('perfil: privado (só na memória)', r.stdout)
        self.assertIn('decisões: nenhuma', r.stdout)
        r = self.rodar('--sites')
        self.assertIn('https://exemplo.org  net x  permitir', r.stdout)

    def test_opcoes_invalidas(self):
        for argumentos, esperado in [
            (['--perfil', '../fora', '--sites'], '--perfil com 1 a 32'),
            (['--perfil', 'Maiusculo', '--sites'], '--perfil com 1 a 32'),
            (['--perfil', 'a', '--privado', '--sites'], 'não os dois'),
            (['--limpar-site', 'ftp://exemplo.org'], 'precisa de uma origem'),
        ]:
            r = self.rodar(*argumentos)
            self.assertEqual(r.returncode, 2, argumentos)
            self.assertIn(esperado, r.stdout)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_sem_pasta_base(self):
        env = {'ASSISBROWSER_PERFIS': '', 'HOME': '', 'XDG_DATA_HOME': '', 'APPDATA': ''}
        r = self.rodar('--sites', ambiente=env)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn('sem pasta para o perfil', r.stdout)
        r = self.rodar('--privado', '--sites', ambiente=env)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == '__main__':
    unittest.main()
