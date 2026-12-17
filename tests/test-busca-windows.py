"""Busca da barra no Windows: o cliente Winsock do navegador fala com o serviço local.

    python tests/test-busca-windows.py assisbrowser.exe
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import servico_falso  # noqa: E402


class Alvo:
    pass


def main():
    exe = Path(sys.argv[1]).resolve()
    alvo = Alvo()
    servico_falso.montar_servico(alvo, Path(tempfile.mkdtemp(prefix='busca-')) / 'corpus')
    r = subprocess.run([str(exe), 'pão de queijo', '--webassis', str(alvo.corpus), '--texto'],
                       capture_output=True, text=True, encoding='utf-8', timeout=120)
    print(r.stdout)
    assert r.returncode == 0, r.returncode
    assert 'Pão de queijo mineiro (link)' in r.stdout
    caminhos = [p for p, _ in servico_falso.ServicoFalso.pedidos]
    assert caminhos == ['/v1/busca?q=p%C3%A3o+de+queijo', '/v1/folha.fs'], caminhos
    (alvo.corpus / '.webassis' / 'servico').unlink()
    r = subprocess.run([str(exe), 'pão', '--webassis', str(alvo.corpus), '--texto'],
                       capture_output=True, text=True, encoding='utf-8', timeout=120)
    assert r.returncode == 3 and 'não está rodando' in r.stdout, r.stdout
    alvo.servidor.shutdown()
    print('busca no Windows: OK')


if __name__ == '__main__':
    main()
