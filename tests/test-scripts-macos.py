"""Scripts AssisWeb no macOS: o navegador abre assisbrowser-scripts, que
compila a fonte com o `assis` da pasta dentro do sandbox do macOS
(libassis_worker_v1.so + sandbox_init pure-computation) e roda o ASV3.

    python3 tests/test-scripts-macos.py pasta/assisbrowser
(assisbrowser-scripts, libassis_worker_v1.so e assis na mesma pasta)
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def rodar(exe, *args):
    return subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True,
                          encoding='utf-8', timeout=120, cwd=REPO)


def main():
    exe = Path(sys.argv[1]).resolve()
    for nome in ['assisbrowser-scripts', 'libassis_worker_v1.so', 'assis']:
        assert (exe.parent / nome).is_file(), nome + ' precisa estar ao lado do navegador'
    # Diagnóstico: o auxiliar sozinho, com o ambiente que o navegador dá a ele.
    try:
        d = subprocess.run([str(exe.parent / 'assisbrowser-scripts')], input='chave-de-teste\n', capture_output=True,
                           text=True, timeout=5, env={'DYLD_LIBRARY_PATH': str(exe.parent) + '/'})
        print('auxiliar sozinho:', d.returncode, repr(d.stdout[:200]), repr(d.stderr[:600]))
    except subprocess.TimeoutExpired as e:
        print('auxiliar sozinho: vivo após 5 s, saída', repr(e.stdout))
    r = rodar(exe, 'exemplos/assisweb/contador.htdl', '--texto')
    print(r.stdout, r.stderr)
    linhas = r.stdout.splitlines()
    assert r.returncode == 0, r.returncode
    assert 'console: log: contador pronto' in linhas and '0' in linhas, r.stdout
    assert 'sem script' not in r.stdout, r.stdout
    r = rodar(exe, 'exemplos/assisweb/visitas.htdl', '--texto', '--privado')
    linhas = r.stdout.splitlines()
    assert r.returncode == 0 and 'Visita número 1' in linhas and 'console: log: visitas pronto' in linhas, r.stdout
    # Fonte quebrada: o compilador preso recusa, a página abre sem o script.
    pasta = REPO / 'exemplos' / 'assisweb'
    pagina = (pasta / 'visitas.htdl').read_text(encoding='utf-8')
    quebrado = pasta / 'teste-quebrado.aw'
    caminho = pasta / 'teste-script.htdl'
    quebrado.write_text('function (\n', encoding='utf-8')
    try:
        caminho.write_text(pagina.replace('./visitas.aw', 'teste-quebrado.aw'), encoding='utf-8')
        r = rodar(exe, caminho, '--texto', '--privado')
        assert r.returncode == 0 and 'não compilou' in r.stdout and 'sem script' in r.stdout, r.stdout
    finally:
        quebrado.unlink()
        caminho.unlink(missing_ok=True)
    lista = subprocess.run(['pgrep', '-x', 'assisbrowser-scripts'], capture_output=True, text=True)
    assert lista.stdout.strip() == '', lista.stdout
    print('scripts no macOS: OK')


if __name__ == '__main__':
    main()
