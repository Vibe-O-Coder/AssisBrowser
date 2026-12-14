"""Gera motor/padrao.assis a partir de motor/padrao.fs (folha padrão do navegador).

O AssisScript ainda não lê um literal de outro arquivo nem junta literais, então
a folha entra como um único texto numa função. Rode depois de editar padrao.fs.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
fonte = (RAIZ / 'motor' / 'padrao.fs').read_text(encoding='utf-8')
linhas = []
for linha in fonte.splitlines():
    linha = linha.split('//', 1)[0].strip()
    if linha:
        linhas.append(linha)
texto = ' '.join(linhas).replace('\\', '\\\\').replace('"', '\\"')
saida = '\n'.join([
    'namespace padrao;',
    'import "std/flowpage.assis";',
    '// GERADO por tools/gerar-padrao.py a partir de motor/padrao.fs. Não edite à mão.',
    '',
    '/// Instala a folha padrão do navegador numa página FluxStyle.',
    'public safe fn aplicar(borrow mut pagina:flowpage::Page):int{',
    '    return pagina.use_defaults(utf8("%s"));' % texto,
    '}',
    '',
])
(RAIZ / 'motor' / 'padrao.assis').write_text(saida, encoding='utf-8')
print('gerado motor/padrao.assis,', len(texto), 'bytes de folha')
