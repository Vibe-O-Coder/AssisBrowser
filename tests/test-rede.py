"""Rede do AssisBrowser: política, processo de rede e páginas HTDL por HTTP(S).

Um servidor de teste em 127.0.0.1 guarda os cabeçalhos de cada pedido. HTTP
puro só vale para este computador, então os testes de política usam
http://127.0.0.1. O teste de HTTPS com certificado confiável precisa de uma
autoridade de teste instalada no sistema: defina ASSISBROWSER_TESTE_TLS com a
pasta que tem servidor.pem e servidor.key (a CI gera e instala). Sem ela, só
o HTTPS com certificado não confiável (que tem de ser recusado) roda.

    python3 tests/test-rede.py
"""
import http.server
import shutil
import importlib.util
import os
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zlib
from pathlib import Path

_spec = importlib.util.spec_from_file_location('assisbrowser_harness', Path(__file__).with_name('harness.py'))
harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harness)

REPO = harness.REPO
TMP = Path(tempfile.mkdtemp(prefix='assisbrowser-rede-'))
EXE = '.exe' if sys.platform == 'win32' else ''
BIN = TMP / ('assisbrowser' + EXE)
REDE = TMP / ('assisbrowser-rede' + EXE)

PAGINA = '''<div type="document" version="0.3" lang="pt-BR">
  <div type="head"><div type="title">Página da rede</div></div>
  <div type="body">
    <div type="heading" level="1" class="titulo">Olá da rede</div>
    <div type="paragraph">Texto servido por HTTP.</div>
    <div type="audio" src="https://rastreador.example/pixel.ogg" a11y-label="rastreador"></div>
    <div type="audio" src="https://cdn.example/x.ogg" a11y-label="cdn"></div>
    <div type="audio" src="local.ogg" a11y-label="mesma origem"></div>
    <div type="link" href="outra.htdl">Outra página</div>
  </div>
</div>
'''
OUTRA = '<div type="document" version="0.2"><div type="head"><div type="title">Outra</div></div><div type="body"><div type="paragraph">Chegou pelo link.</div></div></div>'
FOLHA = 'flow Grande{40px -> text.size;}\nbind .titulo to Grande;\n'

SCRIPT = '''import "std/web.assis";
fn main() {
    net::get("dados.txt", chegou);
    net::get("https://outro.example/rastrear", negado);
    net::get("/sumiu", sumiu);
}
fn chegou(event: Event) {
    console::log_number(event.status());
    let t = make_text();
    event.body_to(t);
    document::require_by_id("saida").set_text_from(t);
}
fn negado(event: Event) { console::log_number(event.status()); }
fn sumiu(event: Event) { console::log_number(event.status()); }
'''
COM_SCRIPT = '''<div type="document" version="0.1" lang="pt-BR">
  <div type="head"><div type="title">Com script</div><div type="script" src="./s.assis" format="source"></div></div>
  <div type="body"><div type="paragraph" id="saida">esperando</div></div>
</div>
'''

VISITAS = '''import "std/web.assis";
fn main() {
    let n = storage::get_int("visitas") + 1;
    storage::set_int("visitas", n);
    console::log_number(n);
}
'''

APP_AW = '''// Script AssisWeb servido pela mesma origem; o navegador compila sozinho.
net.get("dados.txt", chegou);
console.log("app pronto");
function chegou(event) {
    const t = makeText();
    event.bodyTo(t);
    document.requireById("saida").setTextFrom(t);
}
'''
COM_AW = '''<div type="document" version="0.1" lang="pt-BR">
  <div type="head"><div type="title">Com AssisWeb</div><div type="script" src="app.aw" format="source"></div></div>
  <div type="body"><div type="paragraph" id="saida">esperando</div></div>
</div>
'''
ESC_AW = 'console.log("antes\\x1b]0;titulo\\x07\\nassisbrowser: falso\u009b2J");\n'
FORA_AW = COM_AW.replace('src="app.aw"', 'src="https://outro.example/app.aw"')

LOJA = ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Loja Exemplo</title>'
        '<link rel="stylesheet" href="/estilo.css"><LINK REL=stylesheet HREF="https://cdn.example/x.css">'
        '<style>.aviso{background:#ffffee;padding:8px}</style>'
        '<script src="https://rastreador.example/t.js"></script></head>'
        '<body><nav><a href="/">Início</a> <a href="sobre.html">Sobre</a></nav>'
        '<main><h1>Bem-vindo</h1><p class="aviso">Promoção <strong>hoje</strong>.</p>'
        '<img src="https://cdn.example/a.png" alt="foto da vitrine"><img src="/b.png">'
        '<ul><li>Um</li><li>Dois</li></ul></main><footer><p>Rodapé</p></footer>'
        '<script>document.title = "trocado"</script></body></html>')
ESTILO = 'h1 { color: #00aa55; font-size: 32px; }'
LONGA = '<html><head><title>Longa</title></head><body>' + ''.join('<p>Parte %d</p>' % k for k in range(400)) + '</body></html>'
PEDIDOS = []


class Servidor(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def responder(self, status, tipo, corpo, extra=()):
        dados = corpo.encode('utf-8')
        self.send_response(status)
        if tipo:
            self.send_header('Content-Type', tipo)
        for k, v in extra:
            self.send_header(k, v)
        self.send_header('Set-Cookie', 'rastreio=1; Path=/')
        self.send_header('Content-Length', str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        PEDIDOS.append((self.path, dict(self.headers.items())))
        rotas = {
            '/p.htdl': (200, 'text/htdl; charset=utf-8', PAGINA, ()),
            '/p.fs': (200, 'text/fluxstyle', FOLHA, ()),
            '/outra.htdl': (200, 'text/htdl', OUTRA, ()),
            '/s/pagina.htdl': (200, 'text/htdl', COM_SCRIPT, ()),
            '/v/pagina.htdl': (200, 'text/htdl', COM_SCRIPT, ()),
            '/s/dados.txt': (200, 'text/plain; charset=utf-8', 'dados da mesma origem', ()),
            '/w/pagina.htdl': (200, 'text/htdl', COM_AW, ()),
            '/w/fora.htdl': (200, 'text/htdl', FORA_AW, ()),
            '/e/pagina.htdl': (200, 'text/htdl', COM_AW, ()),
            '/e/app.aw': (200, 'text/plain; charset=utf-8', ESC_AW, ()),
            '/w/app.aw': (200, 'text/plain; charset=utf-8', APP_AW, ()),
            '/w/dados.txt': (200, 'text/plain; charset=utf-8', 'dados para o AssisWeb', ()),
            '/sem-tipo.htdl': (200, 'application/octet-stream', PAGINA, ()),
            '/html': (200, 'text/html; charset=utf-8', '<html><body>oi</body></html>', ()),
            '/loja/index.html': (200, 'text/html; charset=utf-8', LOJA, ()),
            '/estilo.css': (200, 'text/css', ESTILO, ()),
            '/longa.html': (200, 'text/html', LONGA, ()),
            '/binario': (200, 'application/octet-stream', 'xx', ()),
            '/vai': (302, None, '', (('Location', '/d/../p.htdl'),)),
            '/loop': (302, None, '', (('Location', '/loop'),)),
            '/para-ftp': (302, None, '', (('Location', 'ftp://127.0.0.1/x'),)),
        }
        if self.path in rotas:
            self.responder(*rotas[self.path])
        else:
            self.responder(404, 'text/plain', 'nada')


def servir(contexto=None):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
    if contexto is not None:
        s.socket = contexto.wrap_socket(s.socket, server_side=True)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def setUpModule():
    harness.construir(BIN)
    harness.construir_rede(REDE)
    if sys.platform != 'win32':
        harness.construir_scripts(TMP)      # auxiliar de scripts ao lado do navegador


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


def rodar(*argumentos):
    return subprocess.run([str(BIN), *map(str, argumentos)], cwd=REPO, capture_output=True,
                          text=True, encoding='utf-8', timeout=120)


def processos_de_rede():
    if not Path('/proc').is_dir():
        return []
    vivos = []
    for p in Path('/proc').iterdir():
        try:
            if p.name.isdigit() and os.readlink(p / 'exe') == str(REDE):
                vivos.append(p.name)
        except OSError:
            pass
    return vivos


class Rede(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = servir()
        cls.base = 'http://127.0.0.1:%d' % cls.servidor.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def setUp(self):
        PEDIDOS.clear()

    def test_script_da_pagina_so_busca_na_mesma_origem(self):
        fonte = TMP / 's.assis'
        fonte.write_text(SCRIPT, encoding='utf-8')
        compilado = TMP / 's.asv3'
        c = harness.assis('build', fonte, '--target', 'page-asv2', '-o', compilado)
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        r = rodar(self.base + '/s/pagina.htdl', '--texto', '--script-compilado', compilado)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('dados da mesma origem', r.stdout)
        self.assertNotIn('esperando', r.stdout)
        console = [l for l in r.stdout.splitlines() if l.startswith('console: ')]
        self.assertEqual(sorted(console), sorted(['console: log: 200', 'console: log: -1', 'console: log: 404']), r.stdout)
        caminhos = [c for c, _ in PEDIDOS]
        self.assertIn('/s/dados.txt', caminhos)
        self.assertIn('/sumiu', caminhos)
        self.assertEqual(len(caminhos), 4, caminhos)        # página, folha vizinha, dados e /sumiu; nada para outro.example

    @unittest.skipIf(sys.platform == 'win32', 'auxiliar de scripts montado só no Linux')
    def test_script_assisweb_da_mesma_origem_e_compilado(self):
        r = rodar(self.base + '/w/pagina.htdl', '--texto', '--privado')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('dados para o AssisWeb', r.stdout)
        self.assertIn('console: log: app pronto', r.stdout.splitlines())
        caminhos = [c for c, _ in PEDIDOS]
        self.assertEqual(caminhos, ['/w/pagina.htdl', '/w/pagina.fs', '/w/app.aw', '/w/dados.txt'])
        PEDIDOS.clear()
        r = rodar(self.base + '/w/fora.htdl', '--texto', '--privado')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('esperando', r.stdout)                 # script de outra origem não roda
        self.assertIn('não foi encontrado (ou é de outra origem)', r.stdout)
        self.assertEqual([c for c, _ in PEDIDOS], ['/w/fora.htdl', '/w/fora.fs'])

    def test_console_da_pagina_nao_mexe_no_terminal(self):
        r = subprocess.run([str(BIN), self.base + '/e/pagina.htdl', '--texto', '--privado'], capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout)
        linhas = [l for l in r.stdout.split(b'\n') if l.startswith(b'console: ')]
        self.assertEqual(len(linhas), 1, r.stdout)
        self.assertNotIn(b'\x1b', r.stdout)
        self.assertNotIn(b'\x07', r.stdout)
        self.assertNotIn(b'\xc2\x9b', r.stdout)
        self.assertIn(b'antes?]0;titulo??assisbrowser: falso?2J', linhas[0])

    def test_storage_do_script_fica_no_perfil(self):
        fonte = TMP / 'v.assis'
        fonte.write_text(VISITAS, encoding='utf-8')
        compilado = TMP / 'v.asv3'
        c = harness.assis('build', fonte, '--target', 'page-asv2', '-o', compilado)
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        casa = Path(tempfile.mkdtemp(prefix='assisbrowser-casa-'))
        ambiente = dict(os.environ, HOME=str(casa), APPDATA=str(casa), XDG_DATA_HOME=str(casa / 'dados'))
        def visitar(*extra):
            r = subprocess.run([str(BIN), self.base + '/v/pagina.htdl', '--texto', '--script-compilado', str(compilado), *extra],
                               cwd=REPO, capture_output=True, text=True, encoding='utf-8', timeout=120, env=ambiente)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return [l for l in r.stdout.splitlines() if l.startswith('console: ')]
        self.assertEqual(visitar(), ['console: log: 1'])
        self.assertEqual(visitar(), ['console: log: 2'])            # o perfil guardou o storage do site
        self.assertEqual(visitar('--perfil', 'outro'), ['console: log: 1'])
        self.assertEqual(visitar('--privado'), ['console: log: 1'])  # privado começa vazio e não grava nada
        self.assertEqual(visitar(), ['console: log: 3'])
        r = subprocess.run([str(BIN), '--sites'], cwd=REPO, capture_output=True, text=True, encoding='utf-8', timeout=60, env=ambiente)
        self.assertIn('127.0.0.1', r.stdout + r.stderr)

    def test_pagina_htdl_com_folha_e_bloqueios(self):
        r = rodar(self.base + '/p.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Olá da rede', r.stdout)
        self.assertIn('HTTP local', r.stdout)
        self.assertIn('recursos de outra origem bloqueados: 2', r.stdout)
        caminhos = [c for c, _ in PEDIDOS]
        self.assertEqual(caminhos, ['/p.htdl', '/p.fs'], 'só a página e a folha vizinha; nada de outra origem')

    def test_pedido_sem_rastros(self):
        rodar(self.base + '/p.htdl', '--texto')
        rodar(self.base + '/p.htdl', '--texto')
        self.assertGreaterEqual(len(PEDIDOS), 4)
        for _, cab in PEDIDOS:
            nomes = {k.lower(): v for k, v in cab.items()}
            self.assertEqual(nomes.get('user-agent'), 'AssisBrowser/0.9.1')
            self.assertEqual(nomes.get('sec-gpc'), '1')
            self.assertTrue(nomes.get('accept', '').startswith('text/htdl'))
            for proibido in ('cookie', 'referer', 'accept-language', 'authorization', 'origin'):
                self.assertNotIn(proibido, nomes, 'o pedido não pode levar ' + proibido)

    def test_folha_da_rede_e_aplicada(self):
        png = TMP / 'p.png'
        r = rodar(self.base + '/p.htdl', '--png', png)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(png.is_file())

    def test_redirecionamento_seguido_e_endereco_final(self):
        r = rodar(self.base + '/vai', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('-- ' + self.base + '/p.htdl', r.stdout)
        self.assertEqual([c for c, _ in PEDIDOS][:2], ['/vai', '/p.htdl'])

    def test_redirecionamentos_demais(self):
        r = rodar(self.base + '/loop', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('redirecionamentos demais', r.stdout)
        self.assertEqual(len(PEDIDOS), 6, 'o primeiro pedido e mais 5 saltos')

    def test_redirecionamento_para_outro_esquema_recusado(self):
        r = rodar(self.base + '/para-ftp', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('política de rede', r.stdout)

    def test_binario_recusado(self):
        r = rodar(self.base + '/binario', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('não é página HTDL', r.stdout)

    def test_html_convertido(self):
        PEDIDOS.clear()
        r = rodar(self.base + '/loja/index.html', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Bem-vindo', r.stdout)
        self.assertIn('Promoção hoje.', r.stdout)
        self.assertIn('Imagem: foto da vitrine', r.stdout)
        self.assertIn('Rodapé', r.stdout)
        self.assertNotIn('trocado', r.stdout)            # o JavaScript não roda
        # Rastreador, CSS e imagem do CDN ficam de fora; a folha da mesma origem vem.
        self.assertIn('recursos de outra origem bloqueados: 3 · convertida de HTML', r.stdout)
        self.assertEqual([c for c, _ in PEDIDOS], ['/loja/index.html', '/estilo.css'])

    def test_html_convertido_com_folha_e_selo(self):
        saida = TMP / 'loja.png'
        r = rodar(self.base + '/loja/index.html', '--png', saida, '--largura', 900, '--altura', 500)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        largura, altura, pixel = ler_png(saida)
        # O título vem com a cor da folha externa da mesma origem.
        verdes = sum(1 for x in range(0, largura, 2) for y in range(80, altura, 2) if pixel(x, y) == 0x00aa55)
        self.assertGreater(verdes, 20)

    def test_html_longo_cortado(self):
        r = rodar(self.base + '/longa.html', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Parte 0', r.stdout)
        self.assertNotIn('Parte 399', r.stdout)
        self.assertIn('Página cortada:', r.stdout)
        self.assertIn('partes cortadas:', r.stdout)

    def test_tipo_generico_vale_para_caminho_htdl(self):
        r = rodar(self.base + '/sem-tipo.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Olá da rede', r.stdout)

    def test_status_de_erro(self):
        r = rodar(self.base + '/nao-existe.htdl', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('status HTTP 404', r.stdout)

    def test_esquemas_recusados_sem_pedido(self):
        for endereco in ('ftp://127.0.0.1/x', 'gopher://127.0.0.1/x', 'https://user:senha@127.0.0.1/x'):
            r = rodar(endereco, '--texto')
            self.assertEqual(r.returncode, 3, endereco)
            self.assertIn('Nada foi enviado', r.stdout, endereco)
        self.assertEqual(PEDIDOS, [])

    def test_processo_de_rede_ausente(self):
        r = rodar(self.base + '/p.htdl', '--texto', '--processo-rede', TMP / 'nao-existe')
        self.assertEqual(r.returncode, 3)
        self.assertIn('assisbrowser-rede', r.stdout)
        self.assertEqual(PEDIDOS, [])

    def test_pagina_local_nao_abre_processo_de_rede(self):
        antes = set(processos_de_rede())
        r = rodar(REPO / 'exemplos' / 'inicio.htdl', '--texto')
        self.assertEqual(r.returncode, 0)
        self.assertEqual(set(processos_de_rede()), antes)

    def test_processo_de_rede_termina_com_o_navegador(self):
        rodar(self.base + '/p.htdl', '--texto')
        fim = time.time() + 3
        while processos_de_rede() and time.time() < fim:
            time.sleep(0.1)
        self.assertEqual(processos_de_rede(), [])

    def test_processo_de_rede_recusa_quem_nao_tem_a_chave(self):
        import socket
        p = subprocess.Popen([str(REDE)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            chave = 'a' * 64
            p.stdin.write((chave + '\n').encode())
            p.stdin.flush()
            porta = int(p.stdout.readline())

            def conversa(texto):
                s = socket.create_connection(('127.0.0.1', porta), timeout=10)
                s.sendall(texto.encode())
                dados = b''
                while True:
                    c = s.recv(65536)
                    if not c:
                        break
                    dados += c
                return dados

            alvo = self.base + '/p.htdl'
            self.assertEqual(conversa('assisbrowser-rede 1\n' + 'b' * 64 + '\n' + alvo + '\n'), b'')
            self.assertEqual(conversa('GET /p.htdl HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n'), b'')
            self.assertEqual(PEDIDOS, [])
            ok = conversa('assisbrowser-rede 1\n' + chave + '\n' + alvo + '\n')
            self.assertTrue(ok.startswith(b'assisbrowser-rede 1\n0\n200\n'), ok[:80])
            # Mesmo com a chave, http:// para fora deste computador é recusado.
            fora = conversa('assisbrowser-rede 1\n' + chave + '\nhttp://exemplo.invalid/\n')
            self.assertTrue(fora.startswith(b'assisbrowser-rede 1\n1\n'), fora[:80])
        finally:
            p.stdin.close()
            self.assertEqual(p.wait(timeout=5), 0)


class Politica(unittest.TestCase):
    def test_unidade(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-politica.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class HTTPS(unittest.TestCase):
    def test_certificado_nao_confiavel_recusado(self):
        pasta = TMP / 'tls-falso'
        pasta.mkdir(exist_ok=True)
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                        '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost',
                        '-keyout', pasta / 'k.pem', '-out', pasta / 'c.pem'], check=True, capture_output=True)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(pasta / 'c.pem', pasta / 'k.pem')
        s = servir(ctx)
        try:
            PEDIDOS.clear()
            r = rodar('https://localhost:%d/p.htdl' % s.server_address[1], '--texto')
            self.assertEqual(r.returncode, 3)
            self.assertIn('certificado', r.stdout)
            self.assertEqual(PEDIDOS, [], 'nenhum pedido HTTP passa de um TLS recusado')
        finally:
            s.shutdown()

    @unittest.skipUnless(os.environ.get('ASSISBROWSER_TESTE_TLS'), 'sem autoridade de teste instalada')
    def test_pagina_por_https(self):
        pasta = Path(os.environ['ASSISBROWSER_TESTE_TLS'])
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(pasta / 'servidor.pem', pasta / 'servidor.key')
        s = servir(ctx)
        try:
            PEDIDOS.clear()
            base = 'https://localhost:%d' % s.server_address[1]
            r = rodar(base + '/p.htdl', '--texto')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('Olá da rede', r.stdout)
            self.assertIn(' · HTTPS · recursos de outra origem bloqueados: 2', r.stdout)
            self.assertEqual([c for c, _ in PEDIDOS], ['/p.htdl', '/p.fs'])
            # http:// para localhost continua HTTP; o servidor TLS não entende e o pedido falha.
            png = TMP / 'https.png'
            r = rodar(base + '/p.htdl', '--png', png)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        finally:
            s.shutdown()


def _xvfb():
    if not sys.platform.startswith('linux') or not shutil.which('Xvfb'):
        return None
    for numero in range(170, 200):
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
class Janela(unittest.TestCase):
    """Na janela, um link relativo de uma página da rede resolve pela URL dela."""

    @classmethod
    def setUpClass(cls):
        servidor = _xvfb()
        if servidor is None:
            raise unittest.SkipTest('Xvfb não subiu')
        cls.xvfb, cls.display = servidor
        cls.entrada = TMP / 'x11-entrada'
        r = harness.assis('build', REPO / 'tests' / 'ferramentas' / 'x11-entrada.assis', '-o', cls.entrada)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.servidor = servir()
        cls.base = 'http://127.0.0.1:%d' % cls.servidor.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.xvfb.kill()
        cls.xvfb.wait()

    def test_link_relativo_segue_na_rede(self):
        PEDIDOS.clear()
        saida = TMP / 'janela-rede.png'
        ambiente = dict(os.environ, DISPLAY=self.display)
        argumentos = [BIN, self.base + '/p.htdl', '--janela', '--fechar-apos', 4000, '--png', saida]
        navegador = subprocess.Popen([str(a) for a in argumentos], cwd=REPO, env=ambiente,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(1.0)
        cliques = []
        for y in range(330, 360, 6):
            cliques += ['clicar:40,%d' % y, 'esperar:200']
        r = subprocess.run([str(self.entrada), *cliques], env=ambiente, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        texto, _ = navegador.communicate(timeout=60)
        self.assertEqual(navegador.returncode, 0, texto)
        self.assertIn('/outra.htdl', [c for c, _ in PEDIDOS])
        self.assertTrue(saida.is_file())


if __name__ == '__main__':
    unittest.main(verbosity=2)
