"""Serviço falso da WebAssis para os testes da busca (o papel de `webassis servir`).

Grava <corpus>/.webassis/servico (porta e chave), confere Host e X-WebAssis-Key
e devolve uma página HTDL de resultados com link para uma página do corpus.
"""
import http.server
import secrets
import threading
import urllib.parse

FOLHA = 'fluxstyle 0.2;\nstyle .titulo { fontSize: 20px; color: #1a0dab; }\n'


def resultados(consulta):
    return ('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">'
            f'{consulta} — WebAssis</div></div><div type="body">'
            '<div type="form" id="busca"><div type="input" kind="text" name="q" a11y-label="Buscar" '
            f'value="{consulta}"></div></div>'
            '<div type="main"><div type="paragraph">1 resultado · busca feita neste computador</div>'
            '<div type="link" class="titulo" href="../receitas/pao.htdl">Pão de queijo mineiro</div>'
            '</div></div></div>\n')


PAO = ('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">Pão</div></div>'
       '<div type="body"><div type="main"><div type="paragraph">Receita de pão de queijo.</div></div></div></div>\n')


class ServicoFalso(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    pedidos = []
    modo = 'normal'

    def log_message(self, *args):
        pass

    def responder(self, status, tipo, corpo):
        dados = corpo.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(dados)))
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        ServicoFalso.pedidos.append((self.path, dict(self.headers)))
        servidor = self.server
        if self.headers.get('Host') != '127.0.0.1:%d' % servidor.server_port:
            return self.responder(400, 'text/plain', 'host')
        if self.headers.get('X-WebAssis-Key') != servidor.chave:
            return self.responder(403, 'text/plain', 'chave')
        if ServicoFalso.modo == 'lixo':
            self.wfile.write(b'nada de http aqui\r\n\r\n')
            return
        caminho, _, consulta = self.path.partition('?')
        if caminho == '/v1/folha.fs':
            return self.responder(200, 'text/fluxstyle; charset=utf-8', FOLHA)
        if caminho == '/v1/busca':
            q = urllib.parse.parse_qs(consulta).get('q', [''])[0]
            if ServicoFalso.modo == 'recusa' or q.startswith('-'):
                return self.responder(400, 'text/plain', 'consulta invalida')
            return self.responder(200, 'text/htdl; charset=utf-8', resultados(q))
        return self.responder(404, 'text/plain', 'rota')


def montar_servico(alvo, corpus):
    """Cria o corpus e sobe o serviço; guarda `corpus` e `servidor` em `alvo`."""
    alvo.corpus = corpus
    (corpus / 'receitas').mkdir(parents=True)
    (corpus / 'receitas' / 'pao.htdl').write_text(PAO, encoding='utf-8')
    (corpus / '.webassis').mkdir()
    alvo.servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), ServicoFalso)
    alvo.servidor.chave = secrets.token_hex(32)
    threading.Thread(target=alvo.servidor.serve_forever, daemon=True).start()
    (corpus / '.webassis' / 'servico').write_text(
        'webassis-servico 1\n%d\n%s\n' % (alvo.servidor.server_port, alvo.servidor.chave))
