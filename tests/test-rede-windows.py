"""Rede no Windows: o navegador abre assisbrowser-rede.exe (CreateProcessW com
canos) e a página chega pelo WinHTTP. HTTP puro só para este computador, então
o servidor de teste fica em 127.0.0.1.

    python tests/test-rede-windows.py assisbrowser.exe
(assisbrowser-rede.exe na mesma pasta)
"""
import http.server
import subprocess
import sys
import threading
import time
from pathlib import Path

PAGINA = ('<div type="document" version="0.3" lang="pt-BR"><div type="head"><div type="title">Rede</div></div>'
          '<div type="body"><div type="paragraph">Olá pelo WinHTTP.</div>'
          '<div type="audio" src="https://rastreador.example/a.ogg" a11y-label="fora"></div></div></div>')
PEDIDOS = []


class Servidor(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def do_GET(self):
        PEDIDOS.append((self.path, {k.lower(): v for k, v in self.headers.items()}))
        if self.path == '/p.htdl':
            dados, status, tipo = PAGINA.encode('utf-8'), 200, 'text/htdl'
        elif self.path == '/h.html':
            dados, status, tipo = '<html><head><title>H</title></head><body><h1>Convertida no Windows</h1><img src="x.png" alt="foto"></body></html>'.encode('utf-8'), 200, 'text/html'
        elif self.path == '/vai':
            dados, status, tipo = b'', 302, None
        else:
            dados, status, tipo = b'nada', 404, 'text/plain'
        self.send_response(status)
        if tipo:
            self.send_header('Content-Type', tipo)
        if self.path == '/vai':
            self.send_header('Location', '/p.htdl')
        self.send_header('Content-Length', str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)


def rodar(exe, *argumentos):
    r = subprocess.run([str(exe), *argumentos], capture_output=True, text=True, encoding='utf-8', timeout=120)
    print(r.stdout)
    return r


def main():
    exe = Path(sys.argv[1]).resolve()
    assert (exe.parent / 'assisbrowser-rede.exe').is_file(), 'assisbrowser-rede.exe precisa estar ao lado do navegador'
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % s.server_address[1]
    r = rodar(exe, base + '/vai', '--texto')
    assert r.returncode == 0, r.returncode
    assert 'Olá pelo WinHTTP.' in r.stdout
    assert 'HTTP local · recursos de outra origem bloqueados: 1' in r.stdout
    assert [c for c, _ in PEDIDOS] == ['/vai', '/p.htdl', '/p.fs'], PEDIDOS
    for _, cab in PEDIDOS:
        assert cab.get('user-agent') == 'AssisBrowser/0.9.1', cab
        assert cab.get('sec-gpc') == '1', cab
        for proibido in ('cookie', 'referer', 'accept-language'):
            assert proibido not in cab, (proibido, cab)
    r = rodar(exe, base + '/h.html', '--texto')
    assert r.returncode == 0, r.returncode
    assert 'Convertida no Windows' in r.stdout and 'Imagem: foto' in r.stdout, r.stdout
    assert 'convertida de HTML' in r.stdout, r.stdout
    r = rodar(exe, base + '/nada.htdl', '--texto')
    assert r.returncode == 3 and 'status HTTP 404' in r.stdout, r.stdout
    # O processo de rede termina quando o navegador fecha (fim do cano).
    time.sleep(2)
    lista = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq assisbrowser-rede.exe'], capture_output=True, text=True)
    assert 'assisbrowser-rede.exe' not in lista.stdout, lista.stdout
    s.shutdown()
    print('rede no Windows: OK')


if __name__ == '__main__':
    main()
