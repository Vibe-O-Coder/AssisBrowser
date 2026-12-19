"""Gera modelos .glb (glTF 2.0 binário) pequenos, para o exemplo e para os testes do leitor.

    python3 tools/gerar-glb.py                 # exemplos/cena-3d-modelo/casa.glb
    python3 tools/gerar-glb.py --saida x.glb   # o mesmo modelo em outro lugar

O modelo usa o que o navegador lê: nós com translation/rotation/scale e com matrix, malhas com
índices u8 e u16 e sem índices, cor de material (baseColorFactor) e doubleSided.
"""
import argparse
import json
import math
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.gltf = {'asset': {'version': '2.0', 'generator': 'AssisBrowser tools/gerar-glb.py'},
                     'buffers': [{'byteLength': 0}], 'bufferViews': [], 'accessors': [], 'meshes': [],
                     'materials': [], 'nodes': [], 'scenes': [{'nodes': []}], 'scene': 0}

    def _view(self, dados, alvo=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        view = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(dados)}
        if alvo:
            view['target'] = alvo
        self.bin += dados
        self.gltf['bufferViews'].append(view)
        return len(self.gltf['bufferViews']) - 1

    def posicoes(self, pontos):
        dados = b''.join(struct.pack('<3f', *p) for p in pontos)
        lo = [min(p[k] for p in pontos) for k in range(3)]
        hi = [max(p[k] for p in pontos) for k in range(3)]
        self.gltf['accessors'].append({'bufferView': self._view(dados, 34962), 'componentType': 5126, 'count': len(pontos),
                                       'type': 'VEC3', 'min': lo, 'max': hi})
        return len(self.gltf['accessors']) - 1

    def indices(self, lista, tipo=5123):
        formato = {5121: 'B', 5123: 'H', 5125: 'I'}[tipo]
        dados = struct.pack('<%d%s' % (len(lista), formato), *lista)
        self.gltf['accessors'].append({'bufferView': self._view(dados, 34963), 'componentType': tipo, 'count': len(lista), 'type': 'SCALAR'})
        return len(self.gltf['accessors']) - 1

    def material(self, cor, dupla=False):
        m = {'pbrMetallicRoughness': {'baseColorFactor': list(cor), 'metallicFactor': 0.0}}
        if dupla:
            m['doubleSided'] = True
        self.gltf['materials'].append(m)
        return len(self.gltf['materials']) - 1

    def malha(self, primitivas):
        self.gltf['meshes'].append({'primitives': primitivas})
        return len(self.gltf['meshes']) - 1

    def no(self, **campos):
        self.gltf['nodes'].append(campos)
        return len(self.gltf['nodes']) - 1

    def bytes(self):
        self.gltf['buffers'][0]['byteLength'] = len(self.bin)
        texto = json.dumps(self.gltf, separators=(',', ':')).encode()
        texto += b' ' * (-len(texto) % 4)
        binario = bytes(self.bin) + b'\0' * (-len(self.bin) % 4)
        corpo = struct.pack('<II', len(texto), 0x4E4F534A) + texto + struct.pack('<II', len(binario), 0x004E4942) + binario
        return struct.pack('<III', 0x46546C67, 2, 12 + len(corpo)) + corpo


def caixa(meio=0.5):
    p = [(x, y, z) for z in (-meio, meio) for y in (-meio, meio) for x in (-meio, meio)]
    # Faces no sentido anti-horário vistas de fora (glTF).
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tri = []
    for a, b, c, d in f:
        tri += [a, b, c, a, c, d]
    return p, tri


def para_fora(pontos, tri):
    """Vira cada triângulo de uma forma convexa para fora (anti-horário visto de fora)."""
    centro = [sum(p[k] for p in pontos) / len(pontos) for k in range(3)]
    saida = []
    for i in range(0, len(tri), 3):
        a, b, c = (pontos[j] for j in tri[i:i + 3])
        u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        m = [(a[k] + b[k] + c[k]) / 3 - centro[k] for k in range(3)]
        if sum(n[k] * m[k] for k in range(3)) < 0:
            saida += [tri[i], tri[i + 2], tri[i + 1]]
        else:
            saida += tri[i:i + 3]
    return saida


def casa():
    g = Glb()
    parede = g.material((0.93, 0.86, 0.72, 1.0))
    telhado = g.material((0.75, 0.2, 0.15, 1.0))
    porta = g.material((0.25, 0.16, 0.1, 1.0), dupla=True)
    # Corpo: caixa 1x1x1 com índices u16.
    p, tri = caixa()
    corpo = g.malha([{'attributes': {'POSITION': g.posicoes(p)}, 'indices': g.indices(tri), 'material': parede}])
    # Telhado: pirâmide com índices u8.
    topo = [(-0.6, 0, -0.6), (0.6, 0, -0.6), (0.6, 0, 0.6), (-0.6, 0, 0.6), (0, 0.5, 0)]
    tri = para_fora(topo, [0, 1, 4, 1, 2, 4, 2, 3, 4, 3, 0, 4, 0, 3, 2, 0, 2, 1])
    piramide = g.malha([{'attributes': {'POSITION': g.posicoes(topo)}, 'indices': g.indices(tri, 5121), 'material': telhado}])
    # Porta: retângulo sem índices, dupla face.
    q = [(-0.12, -0.5, 0), (0.12, -0.5, 0), (0.12, -0.1, 0), (-0.12, -0.5, 0), (0.12, -0.1, 0), (-0.12, -0.1, 0)]
    entrada = g.malha([{'attributes': {'POSITION': g.posicoes(q)}, 'material': porta}])
    filhos = [g.no(name='corpo', mesh=corpo),
              g.no(name='telhado', mesh=piramide, translation=[0, 0.5, 0]),
              # matrix por colunas: translação para a frente da parede.
              g.no(name='porta', mesh=entrada, matrix=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0.501, 1])]
    meio = math.radians(-25) / 2
    raiz = g.no(name='casa', children=filhos, rotation=[0, math.sin(meio), 0, math.cos(meio)], scale=[1.2, 1.2, 1.2])
    g.gltf['scenes'][0]['nodes'].append(raiz)
    return g.bytes()


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument('--saida', type=Path, default=RAIZ / 'exemplos' / 'cena-3d-modelo' / 'casa.glb')
    saida = args.parse_args().saida
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_bytes(casa())
    print(saida)


if __name__ == '__main__':
    main()
