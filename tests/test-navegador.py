"""Testes de ponta a ponta do esqueleto do AssisBrowser."""
import importlib.util
import os
import re
import shutil
import time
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



def contador_compilado():
    """Bytecode ASV3 do exemplo exemplos/assisweb/contador.assis."""
    destino = TMP / 'contador.asv3'
    if not destino.exists():
        r = harness.assis('build', REPO / 'exemplos' / 'assisweb' / 'contador.assis', '--target', 'page-asv2', '-o', destino)
        assert r.returncode == 0, r.stdout + r.stderr
    return destino

def auxiliar_de_scripts():
    """O auxiliar assisbrowser-scripts com a biblioteca e o compilador ao lado
    (numa pasta própria: ao lado do navegador de teste não há auxiliar)."""
    destino = TMP / 'scripts' / ('assisbrowser-scripts.exe' if sys.platform == 'win32' else 'assisbrowser-scripts')
    if not destino.exists():
        harness.construir_scripts(destino.parent)
    return destino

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
    def test_bibliotecas_de_componentes_htdl_06(self):
        # O head liga loja.htdc; o navegador lê o arquivo e o parser expande x-produto.
        r = rodar('exemplos/componentes-0.6/loja.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('# Café do cerrado', linhas)
        self.assertIn('Preço sob consulta', linhas)       # texto padrão do slot vem da biblioteca
        self.assertEqual(linhas.count('Envio grátis'), 2)  # x-selo, componente usado dentro de outro
        pagina = (REPO / 'exemplos' / 'componentes-0.6' / 'loja.htdl').read_text(encoding='utf-8')
        for src in ('nao-existe.htdc', 'https://exemplo.com/loja.htdc', '../inicio.htdl'):
            caminho = REPO / 'exemplos' / 'componentes-0.6' / ('teste-%d.htdl' % len(src))
            caminho.write_text(pagina.replace('src="loja.htdc"', 'src="%s"' % src), encoding='utf-8')
            try:
                r = rodar(caminho, '--texto')
            finally:
                caminho.unlink()
            self.assertNotEqual(r.returncode, 0, src)
            self.assertIn('código 208', r.stdout, src)    # H208 no components: a página não abre

    def test_cena_3d_desenhada(self):
        # HTDL 0.7 + FS 0.5: o compositor 3D desenha a scene; o conteúdo alternativo some.
        saida = TMP / 'cena-3d.png'
        r = rodar('exemplos/cena-3d.htdl', '--png', saida, '--largura', 900, '--altura', 640)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        canais = lambda c: ((c >> 16) & 255, (c >> 8) & 255, c & 255)
        self.assertEqual(pixel(30, 160), 0xdfe7ee)                 # fundo da scene (style scene)
        r_, g, b = canais(pixel(380, 280)); self.assertTrue(r_ > 150 and g < 120 and b < 100, hex(pixel(380, 280)))  # caixa, face iluminada
        r2, g2, b2 = canais(pixel(450, 290)); self.assertTrue(r2 > g2 and r2 < r_, hex(pixel(450, 290)))           # outra face, mais escura
        r_, g, b = canais(pixel(585, 410)); self.assertTrue(b > r_ + 60, hex(pixel(585, 410)))                     # esfera azul
        r_, g, b = canais(pixel(100, 560)); self.assertTrue(abs(r_ - b) < 30 and 150 < r_ < 220, hex(pixel(100, 560)))  # chão
        r = rodar('exemplos/cena-3d.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn('Seu navegador não mostra 3D', r.stdout)
        self.assertIn('Depois da cena.', r.stdout)
        r = rodar('exemplos/cena-3d.htdl', '--arvore')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('      grupo "Vitrine 3D do tênis"', linhas)
        # 0.13.0: só os model com alt viram nó (objeto 3D); camera, light e o conteúdo alternativo, não.
        self.assertEqual(linhas[-3:-1], ['        objeto 3D "Pedestal branco"', '        objeto 3D "Caixa"'], r.stdout)
        self.assertEqual(len(linhas), 13, r.stdout)

    def cena(self, nome, corpo, folha, movimento=None, largura=400, altura=300, versao='0.5'):
        pasta = TMP / ('cena-' + nome); pasta.mkdir(exist_ok=True)
        (pasta / 'p.htdl').write_text('<div type="document" version="0.7" lang="pt-BR"><div type="head"><div type="title">Cena</div></div>'
                                      '<div type="body"><div type="main"><div type="scene" id="cena" a11y-label="Cena" width="320" height="240">'
                                      + corpo + '</div></div></div></div>', encoding='utf-8')
        (pasta / 'p.fs').write_text('fluxstyle %s;\nstyle scene { background: #ffffff; }\n' % versao + folha, encoding='utf-8')
        if movimento:
            (pasta / 'p.sscr').write_text(movimento, encoding='utf-8')
        saida = pasta / 'p.png'
        r = rodar(pasta / 'p.htdl', '--png', saida, '--largura', largura, '--altura', altura, '--avancar', 400)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return ler_png(saida)[2]

    def test_cena_3d_profundidade_e_giro(self):
        # A cena começa em (16, 96) na janela de 400x300; o centro dela fica em (176, 216).
        cubo = '<div type="model" shape="box" id="perto" alt="perto"></div>'
        # O cubo azul vem depois no documento, mas está atrás: o z-buffer deixa o vermelho na frente.
        pixel = self.cena('profundidade', cubo + '<div type="model" shape="box" id="longe" alt="longe"></div>',
                          'style #perto { background: #ff0000; } style #longe { x: 0.3; z: -2; scaleX: 3; scaleY: 3; background: #0000ff; }')
        self.assertEqual((pixel(176, 216) >> 16) & 255 > 100 and pixel(176, 216) & 255 < 60, True, hex(pixel(176, 216)))
        self.assertGreater(pixel(290, 216) & 255, 100)            # o azul aparece em volta
        # De frente, um cubo sem giro mostra uma face só (mesma cor dos dois lados do centro).
        reto = self.cena('reto', cubo, 'style #perto { background: #808080; }')
        self.assertEqual(reto(160, 216), reto(192, 216))
        self.assertEqual(reto(30, 120), 0xffffff)
        # Girado 45 graus em Y, duas faces aparecem com tons diferentes.
        girado = self.cena('girado', cubo, 'style #perto { rotateY: 45deg; background: #808080; }')
        self.assertNotEqual(girado(150, 216), girado(202, 216))

    def test_cena_3d_aparencia_fs_06(self):
        # FS 0.6: material, luz, câmera e fundo. O centro da cena fica em (176, 216) na janela de 400x300.
        cubo = '<div type="model" shape="box" id="perto" alt="perto"></div>'
        canais = lambda c: ((c >> 16) & 255, (c >> 8) & 255, c & 255)
        fs6 = lambda nome, corpo, folha: self.cena(nome, corpo, folha, versao='0.6')
        # scene.background vence paint.background; material.color vence paint.background no model.
        pixel = fs6('material', cubo, 'style scene { scene.background: #102030; } style #perto { background: #0000ff; material.color: #ff0000; }')
        self.assertEqual(pixel(30, 120), 0x102030)
        r, g, b = canais(pixel(176, 216)); self.assertTrue(r > 100 and b < 40, hex(pixel(176, 216)))
        # Sem luz nenhuma iluminando (intensidade 0), só a emissão aparece.
        luz0 = '<div type="light" kind="ambient" id="a"></div>'
        pixel = fs6('emissao', luz0 + cubo, 'style #a { light.intensity: 0; } style #perto { material.color: #ffffff; material.emissive: #00c000; }')
        self.assertEqual(pixel(176, 216), 0x00c000)
        # Cor da luz: luz ambiente vermelha num cubo branco.
        pixel = fs6('cor-da-luz', luz0 + cubo, 'style #a { light.color: #ff0000; light.intensity: 1; } style #perto { material.color: #ffffff; }')
        self.assertEqual(pixel(176, 216), 0xff0000)
        # Brilho: de frente, com a luz vindo de quem olha, roughness 0 deixa a face mais clara que roughness 1.
        sol = '<div type="light" kind="directional" id="s"></div>'
        fosco = fs6('fosco', sol + cubo, 'style #s { light.intensity: 0.5; } style #perto { material.color: #404040; }')
        liso = fs6('liso', sol + cubo, 'style #s { light.intensity: 0.5; } style #perto { material.color: #404040; material.roughness: 0; }')
        self.assertGreater(liso(176, 216) & 255, (fosco(176, 216) & 255) + 30)
        # camera.fov menor aproxima: a borda do cubo passa do ponto (230, 216).
        largo = fs6('fov-largo', cubo, 'style #perto { material.color: #000000; }')
        estreito = fs6('fov-estreito', '<div type="camera" kind="perspective" id="c"></div>' + cubo,
                       'style #c { z: 4; camera.fov: 20deg; } style #perto { material.color: #000000; }')
        self.assertEqual(largo(230, 216), 0xffffff)
        self.assertEqual(estreito(230, 216), 0x000000)
        # camera.active escolhe a segunda câmera (a primeira olha para o lado e não veria o cubo).
        duas = '<div type="camera" kind="perspective" id="c1"></div><div type="camera" kind="perspective" id="c2"></div>'
        pixel = fs6('ativa', duas + cubo, 'style #c1 { z: 4; rotateY: 90deg; } style #c2 { z: 4; camera.active: true; } style #perto { material.color: #000000; }')
        self.assertEqual(pixel(176, 216), 0x000000)
        pixel = fs6('primeira', duas + cubo, 'style #c1 { z: 4; rotateY: 90deg; } style #c2 { z: 4; } style #perto { material.color: #000000; }')
        self.assertEqual(pixel(176, 216), 0xffffff)
        # camera.far corta o que fica longe.
        pixel = fs6('longe', '<div type="camera" kind="perspective" id="c"></div>' + cubo, 'style #c { z: 4; camera.far: 2; } style #perto { material.color: #000000; }')
        self.assertEqual(pixel(176, 216), 0xffffff)
        # Spot apontando para baixo num chão grande: claro embaixo dela, escuro longe; range apaga o resto.
        chao = '<div type="model" shape="plane" id="chao" alt=""></div>'
        spot = '<div type="light" kind="ambient" id="a"></div><div type="light" kind="spot" id="s"></div>'
        pixel = fs6('spot', spot + chao, 'style #a { light.intensity: 0; } style #s { x: -1; y: 1; rotateX: -90deg; light.angle: 40deg; light.range: 3; } '
                    'style #chao { y: -0.5; scaleX: 16; scaleZ: 16; material.color: #ffffff; }')
        claro = pixel(130, 250) & 255; escuro = pixel(300, 250) & 255
        self.assertGreater(claro, 80, hex(pixel(130, 250)))
        self.assertEqual(escuro, 0, hex(pixel(300, 250)))

    def test_cena_3d_chao_atras_da_camera(self):
        # Triângulos que passam atrás da câmera são recortados pelo plano perto (antes sumiam inteiros).
        chao = '<div type="model" shape="plane" id="chao" alt=""></div>'
        pixel = self.cena('chao-grande', chao, 'style #chao { y: -1; scaleX: 16; scaleZ: 16; material.color: #000000; }', versao='0.6')
        self.assertEqual(pixel(176, 275), 0x000000)       # chão bem perto, embaixo da câmera
        self.assertEqual(pixel(30, 120), 0xffffff)

    def test_cena_3d_modelo_glb(self):
        # Modelos .glb: o exemplo usa o mesmo arquivo duas vezes (uma tingida pelo FS).
        saida = TMP / 'casa.png'
        r = rodar('exemplos/cena-3d-modelo/casa.htdl', '--png', saida, '--largura', 700, '--altura', 520)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        canais = lambda c: ((c >> 16) & 255, (c >> 8) & 255, c & 255)
        r_, g, b = canais(pixel(260, 290)); self.assertTrue(r_ > 150 and g < 80 and b < 80, hex(pixel(260, 290)))   # telhado (cor do material)
        r_, g, b = canais(pixel(320, 380)); self.assertTrue(r_ > 200 and g > 180 and b > 140, hex(pixel(320, 380)))  # parede iluminada
        r_, g, b = canais(pixel(237, 415)); self.assertTrue(r_ < 70 and g < 50, hex(pixel(237, 415)))                 # porta (nó com matrix)
        r_, g, b = canais(pixel(440, 350)); self.assertTrue(b > r_ + 10, hex(pixel(440, 350)))                         # vizinha: material.color azulado
        self.assertEqual(pixel(100, 200), 0xbfe3f5)                                                                    # céu: scene.background
        # Arquivos ruins deixam só aquele model vazio; a página abre.
        spec = importlib.util.spec_from_file_location('gerar_glb', REPO / 'tools' / 'gerar-glb.py')
        gerar = importlib.util.module_from_spec(spec); spec.loader.exec_module(gerar)
        boa = gerar.casa()
        pasta = TMP / 'glb-ruins'; pasta.mkdir(exist_ok=True)
        import json as json_, struct as struct_
        def trocar_json(dados, mudar):
            n = struct_.unpack_from('<I', dados, 12)[0]
            doc = json_.loads(dados[20:20 + n]); mudar(doc)
            texto = json_.dumps(doc).encode(); texto += b' ' * (-len(texto) % 4)
            resto = dados[20 + n:]
            corpo = struct_.pack('<II', len(texto), 0x4E4F534A) + texto + resto
            return struct_.pack('<III', 0x46546C67, 2, 12 + len(corpo)) + corpo
        def indice_fora(doc):
            doc['accessors'][1]['count'] += 1000
        ruins = {'lixo.glb': b'nao sou um glb' * 10, 'draco.glb': trocar_json(boa, lambda d: d.update(extensionsRequired=['KHR_draco_mesh_compression'])),
                 'fora.glb': trocar_json(boa, indice_fora), 'cortado.glb': boa[:len(boa) // 2], 'boa.glb': boa}
        for nome, dados in ruins.items():
            (pasta / nome).write_bytes(dados)
        for nome in [*ruins, 'ausente.glb']:
            (pasta / 'p.htdl').write_text('<div type="document" version="0.7" lang="pt-BR"><div type="head"><div type="title">G</div></div>'
                                          '<div type="body"><div type="main"><div type="scene" id="cena" a11y-label="Cena" width="320" height="240">'
                                          '<div type="model" src="%s" alt="casa"></div></div></div></div></div>' % nome, encoding='utf-8')
            (pasta / 'p.fs').write_text('fluxstyle 0.6;\nstyle scene { scene.background: #ffffff; }\n', encoding='utf-8')
            r = rodar(pasta / 'p.htdl', '--png', pasta / 'p.png', '--largura', 400, '--altura', 300)
            self.assertEqual(r.returncode, 0, (nome, r.stdout + r.stderr))
            centro = ler_png(pasta / 'p.png')[2](176, 216)
            if nome == 'boa.glb':
                self.assertNotEqual(centro, 0xffffff)
            else:
                self.assertEqual(centro, 0xffffff, nome)

    def test_cena_3d_com_molas_do_sanscript_04(self):
        cubo = '<div type="model" shape="box" id="perto" alt="perto"></div>'
        folha = 'style #perto { rotateY: 45deg; background: #808080; }'
        sem = self.cena('sem-mola', cubo, folha)
        com = self.cena('com-mola', cubo, folha, 'ssc 0.4;\nmotion Giro { spring(target: fs.target.rotateY, preset: bouncy) -> presentation.rotateY; }\nbind #perto to Giro;\n')
        # A mola começa no destino: o desenho é o mesmo, e a página com SSC 0.4 abre sem erro.
        for xy in [(150, 216), (202, 216), (176, 150)]:
            self.assertEqual(sem(*xy), com(*xy), xy)

    def test_cena_3d_na_arvore_de_acessibilidade(self):
        # Os model com alt são "objeto 3D" dentro do grupo da scene; alt="" (decorativo) fica de fora.
        r = rodar(REPO / 'exemplos' / 'cena-3d-mundo.htdl', '--arvore')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = [l.strip() for l in r.stdout.splitlines()]
        grupo = linhas.index('grupo "Caixas e bolas que caíram e se empilharam sobre uma mesa"')
        self.assertEqual(linhas[grupo + 1:grupo + 6], ['objeto 3D "Caixa grande"', 'objeto 3D "Caixa vermelha"', 'objeto 3D "Bola amarela"',
                                                       'objeto 3D "Bola azul"', 'objeto 3D "Tijolo verde"'])
        self.assertNotIn('objeto 3D ""', linhas)

    def test_cena_3d_culling_e_meia_resolucao(self):
        # A cena 320x240 começa em (16, 96): o centro fica em (176, 216). Um cubo meio fora da borda direita ainda
        # aparece (o culling só tira o que está todo fora); um cubo todo fora ou atrás da câmera não muda nada.
        cubo = '<div type="model" shape="box" id="a" alt="a"></div>'
        borda = self.cena('culling-borda', cubo, 'style #a { x: 2.2; background: #ff0000; }')
        self.assertTrue(((borda(330, 216) >> 16) & 255) > 120, hex(borda(330, 216)))
        so = self.cena('culling-vazia', '', '')
        for nome, folha in [('fora', 'style #a { x: 9; background: #ff0000; }'), ('atras', 'style #a { z: 6; background: #ff0000; }'),
                            ('longe', 'style #a { z: -2000; background: #ff0000; }')]:
            fora = self.cena('culling-' + nome, cubo, folha)
            self.assertTrue(all(fora(x, y) == so(x, y) for x in range(16, 336, 8) for y in range(96, 300, 8)), nome)
        # --escala-3d 2: a cena sai em blocos de 2x2 pixels e o resto da página fica igual.
        pasta = TMP / 'cena-culling-borda'
        inteira, meia = pasta / 'e1.png', pasta / 'e2.png'
        for saida, e in [(inteira, '1'), (meia, '2')]:
            r = rodar(pasta / 'p.htdl', '--png', saida, '--largura', 400, '--altura', 300, '--escala-3d', e)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        a, b = ler_png(inteira)[2], ler_png(meia)[2]
        self.assertTrue(all(b(x, y) == b(x - x % 2, y - y % 2) for x in range(16, 336) for y in range(96, 300, 7)))
        self.assertTrue(all(a(x, y) == b(x, y) for x in range(0, 400, 5) for y in range(0, 96, 5)))
        r = rodar(pasta / 'p.htdl', '--escala-3d', '3')
        self.assertIn('--escala-3d 1 ou 2', r.stdout)

    def test_escala_da_tela_desenha_em_pixels_de_verdade(self):
        # --escala-tela 2 (tela Retina): o mesmo quadro, em pontos, com o dobro de pixels por lado.
        # Reduzido pela média de cada bloco 2x2, ele quase coincide com o de escala 1.
        pasta = TMP / 'escala-tela'
        pasta.mkdir(parents=True, exist_ok=True)
        um, dois = pasta / 'e1.png', pasta / 'e2.png'
        for saida, e in [(um, '1'), (dois, '2')]:
            r = rodar('exemplos/inicio.htdl', '--png', saida, '--largura', 500, '--altura', 300, '--escala-tela', e)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        l1, a1, p1 = ler_png(um)
        l2, a2, p2 = ler_png(dois)
        self.assertEqual((l2, a2), (2 * l1, 2 * a1))
        diferenca = 0
        amostras = 0
        for y in range(0, a1, 3):
            for x in range(0, l1, 3):
                c = p1(x, y)
                bloco = [p2(2 * x + dx, 2 * y + dy) for dx in (0, 1) for dy in (0, 1)]
                for k in (16, 8, 0):
                    media = sum((b >> k) & 255 for b in bloco) / 4
                    diferenca += abs(((c >> k) & 255) - media)
                    amostras += 1
        self.assertLess(diferenca / amostras, 6)
        r = rodar('exemplos/inicio.htdl', '--escala-tela', '4')
        self.assertIn('--escala-tela 1, 2 ou 3', r.stdout)

    def test_cena_3d_mundo_do_sanscript_05(self):
        # SSC 0.5: a bola começa em y = 1.2 e cai até o chão fixo em y = -1; a página abre com a cena assentada.
        corpo = ('<div type="model" shape="plane" id="chao" class="chao" alt="chão"></div>'
                 '<div type="model" shape="sphere" id="bola" class="bola" alt="bola"></div>')
        folha = 'style #chao { y: -1; scaleX: 6; scaleZ: 6; background: #00a000; } style #bola { y: 1.2; background: #ff0000; }'
        mundo = ('ssc 0.5;\nworld Mesa { space: scene; gravity: 0, -9.8, 0; bounds: 3, 3, 3; '
                 'body .bola { restitution: 0.2; draggable: true; } body .chao { fixed: true; } }\nbind #cena to Mesa;\n')
        vermelho = lambda c: ((c >> 16) & 255) > 120 and ((c >> 8) & 255) < 80
        parada = self.cena('sem-mundo', corpo, folha)
        caiu = self.cena('mundo-05', corpo, folha, mundo)
        # Sem o mundo a bola fica no alto (centro em y = 216 - 77); com o mundo ela repousa no chão (y = 216 + 32).
        self.assertTrue(vermelho(parada(176, 139)), hex(parada(176, 139)))
        self.assertFalse(vermelho(parada(176, 248)), hex(parada(176, 248)))
        self.assertFalse(vermelho(caiu(176, 139)), hex(caiu(176, 139)))
        self.assertTrue(vermelho(caiu(176, 248)), hex(caiu(176, 248)))
        # Uma mola nos canais de posição de um corpo é conflito (S301), como nos mundos de página.
        pasta = TMP / 'cena-mundo-05'
        (pasta / 'p.sscr').write_text(mundo + 'motion M { spring(target: fs.target.y, preset: gentle) -> presentation.y; }\nbind #bola to M;\n', encoding='utf-8')
        r = rodar(pasta / 'p.htdl', '--texto')
        self.assertIn('código 301', r.stdout + r.stderr)

    def test_script_assisweb_roda_o_main_e_avisa_sem_compilador(self):
        pagina = 'exemplos/assisweb/contador.htdl'
        r = rodar(pagina, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('sem script', r.stdout)                       # o texto original continua
        self.assertIn('assisbrowser-scripts) não está instalado', r.stdout)
        r = rodar(pagina, '--texto', '--script-compilado', contador_compilado())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('0', linhas)                                  # main trocou o texto do parágrafo
        self.assertNotIn('sem script', r.stdout)
        self.assertIn('console: log: contador pronto', linhas)
        r = rodar(pagina, '--texto', '--script-compilado', TMP / 'nao-existe.asv3')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('sem script', r.stdout)
        self.assertIn('script da página foi recusado', r.stdout)

    def test_scripts_compilados_pelo_auxiliar(self):
        # O navegador busca o src do script, compila no auxiliar (sandbox do
        # pagecompiler) e roda: .assis de página e .aw (AssisWeb).
        auxiliar = auxiliar_de_scripts()
        r = rodar('exemplos/assisweb/contador.htdl', '--texto', '--auxiliar-scripts', auxiliar)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('0', linhas)
        self.assertIn('console: log: contador pronto', linhas)
        self.assertNotIn('sem script', r.stdout)
        r = rodar('exemplos/assisweb/visitas.htdl', '--texto', '--privado', '--auxiliar-scripts', auxiliar)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('Visita número 1', linhas)
        self.assertIn('console: log: visitas pronto', linhas)
        pasta = REPO / 'exemplos' / 'assisweb'
        pagina = (pasta / 'visitas.htdl').read_text(encoding='utf-8')
        quebrado = pasta / 'teste-quebrado.aw'
        quebrado.write_text('function (\n', encoding='utf-8')
        casos = [('teste-quebrado.aw', 'não compilou'), ('nao-existe.aw', 'não foi encontrado'),
                 ('https://outro.example/a.aw', 'não foi encontrado')]
        try:
            for src, aviso in casos:
                caminho = pasta / 'teste-script.htdl'
                caminho.write_text(pagina.replace('./visitas.aw', src), encoding='utf-8')
                r = rodar(caminho, '--texto', '--privado', '--auxiliar-scripts', auxiliar)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(aviso, r.stdout, src)
                self.assertIn('sem script', r.stdout, src)      # a página abre sem o script
        finally:
            quebrado.unlink()
            (pasta / 'teste-script.htdl').unlink(missing_ok=True)
        # Estrutura: o main acrescenta um componente do head (append).
        r = rodar('exemplos/assisweb/tarefas.htdl', '--texto', '--privado', '--auxiliar-scripts', auxiliar)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Tarefa 1', r.stdout.splitlines())
        # Temporizador: timers.every(100) roda no relógio do --avancar.
        r = rodar('exemplos/assisweb/lampadas.htdl', '--texto', '--privado', '--avancar', 350, '--auxiliar-scripts', auxiliar)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Ticks: 3', r.stdout.splitlines())
        r = rodar('exemplos/assisweb/contador.htdl', '--texto', '--auxiliar-scripts', TMP / 'nao-existe')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('não está instalado', r.stdout)

    def test_arvore_acessivel(self):
        r = rodar('exemplos/formularios.htdl', '--arvore')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertEqual(linhas[0], 'janela "Formulário de teste — AssisBrowser"')
        self.assertIn('  aba "Formulário de teste" [selecionada]', linhas)
        self.assertIn('  campo de endereço "exemplos/formularios.htdl"', linhas)
        self.assertIn('  documento "Formulário de teste"', linhas)
        self.assertIn('      título "Cadastro" nível 1', linhas)
        self.assertIn('        campo de senha "Senha"', linhas)          # senha nunca é anunciada como texto comum
        self.assertIn('        botão de opção "Manhã" [marcado]', linhas)
        self.assertIn('        faixa "Nível" valor 25%', linhas)
        self.assertIn('        grupo "Desativado" [desabilitado]', linhas)  # nome do grupo vem da legenda
        self.assertIn('        botão "Enviar"', linhas)
        # O FluxStyle da página não muda papel: o div type="button" de inicio.htdl segue botão.
        r = rodar('exemplos/inicio.htdl', '--arvore')
        self.assertIn('    botão "Abrir um documento HTDL"', r.stdout.splitlines())
        self.assertIn('    título "Privado" nível 2', r.stdout.splitlines())
        # Só a árvore: sem --texto junto.
        self.assertNotIn('== ', r.stdout)

    def test_fonte_vetorial_antisserrilhada_e_bitmap_opcional(self):
        def png(*opcoes):
            saida = TMP / ('fonte-%s.png' % '-'.join(opcoes or ('padrao',)))
            r = rodar('exemplos/inicio.htdl', '--png', saida, '--largura', 800, '--altura', 400, *opcoes)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return ler_png(saida)[2]
        def cores(pixel):
            # Título "AssisBrowser" (azul 0x1f4fa0 sobre branco): tons intermediários = antisserrilhado.
            return {pixel(x, y) for x in range(40, 240) for y in range(125, 155)}
        padrao, vetorial, bitmap = png(), png('--fonte', 'vetorial'), png('--fonte', 'bitmap')
        self.assertEqual(cores(padrao), cores(vetorial))
        self.assertGreater(len(cores(vetorial)), 12)
        self.assertLess(len(cores(bitmap)), len(cores(vetorial)))
        self.assertNotEqual(cores(bitmap), cores(vetorial))
        r = rodar('exemplos/inicio.htdl', '--png', TMP / 'x.png', '--fonte', 'serifada')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--fonte vetorial ou bitmap', r.stdout)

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

    def test_htdl_02_como_texto(self):
        r = rodar('exemplos/html-parecido.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('Texto com ênfase forte, ênfase e htdl::load_catalog no meio.', linhas)  # inline coletado
        self.assertIn('Esta linha veio depois de um break. Veja o exemplo de tabela.', linhas)  # break
        self.assertIn('----', linhas)                                                         # separator
        self.assertIn('    print("olá");', linhas)                                            # pre preserva espaços
        self.assertIn('| Linguagem | Papel | Arquivo |', linhas)                               # tabela
        self.assertIn('| SansSCript, complemento de movimento do FluxStyle | .sscr |', linhas)
        self.assertIn('▾ Detalhes abertos', linhas)
        self.assertIn('Este texto aparece porque o details está aberto.', linhas)
        self.assertIn('▸ Detalhes fechados', linhas)
        self.assertNotIn('Este texto não aparece.', r.stdout)                                 # details fechado
        self.assertIn('[ Escuro ▾ ]', linhas)                                                 # option selected

    def test_htdl_02_desenho_e_folha_padrao(self):
        saida = TMP / 'html-parecido.png'
        r = rodar('exemplos/html-parecido.htdl', '--png', saida, '--largura', 800, '--altura', 1100)
        self.assertEqual(r.returncode, 0, r.stdout)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 800, 3) for y in range(80, 1100, 3)}
        self.assertIn(0xeef1f4, cores)   # header-cell
        self.assertIn(0xf3f5f7, cores)   # preformatted
        self.assertIn(0xc5ccd3, cores)   # bordas e separator
        # A folha padrão dá 30px ao heading de nível 1: o título ocupa mais de 24 linhas de pixels.
        linhas_com_tinta = [y for y in range(80, 160) if any(pixel(x, y) != 0xffffff for x in range(16, 300))]
        self.assertGreater(len(linhas_com_tinta), 24)

    def test_htdl_03_como_texto(self):
        r = rodar('exemplos/htdl-03.htdl', '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('# Aula número 3', linhas)                                     # small dentro do heading
        self.assertIn('[vídeo] Gravação da aula', linhas)                            # mídia mostra o nome acessível
        self.assertIn('[áudio] Só o áudio da aula', linhas)
        self.assertIn('Órbita', linhas)                                              # definitions/term/definition
        self.assertIn('Caminho de um corpo em volta de outro.', linhas)
        self.assertIn('[ Andamento do curso: 30% ]', linhas)                         # progress com label for
        self.assertIn('[ Carregando: … ]', linhas)                                   # progress indeterminado
        self.assertIn('[ Nota média da turma: 72% ]', linhas)                        # meter
        self.assertIn('[ voce@exemplo.com ]', linhas)                                # input email com placeholder
        self.assertIn('(•) Manhã', linhas)                                           # radio marcado
        self.assertIn('( ) Noite', linhas)
        self.assertIn('[ Nível de experiência: 25% ]', linhas)                       # range 1 entre 0 e 4
        self.assertNotIn('Inscrição recebida.', r.stdout)                            # dialog fechado
        self.assertTrue(any('Ctrl+Enter' in l for l in linhas))                      # keyboard em linha

    def test_htdl_03_desenho(self):
        saida = TMP / 'htdl-03.png'
        r = rodar('exemplos/htdl-03.htdl', '--png', saida, '--largura', 800, '--altura', 1100)
        self.assertEqual(r.returncode, 0, r.stdout)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 800, 2) for y in range(80, 1100, 2)}
        self.assertIn(0xfff1a8, cores)   # mark
        self.assertIn(0x1f2933, cores)   # área do vídeo
        self.assertIn(0xeef1f4, cores)   # faixa do áudio
        self.assertIn(0x006d77, cores)   # progress cheio, radio marcado e range
        self.assertIn(0x2a7f62, cores)   # meter
        self.assertIn(0x9fc9cd, cores)   # progress indeterminado
        self.assertIn(0xdfe5eb, cores)   # trilho dos medidores
        self.assertIn(0xc5ccd3, cores)   # moldura dos groups

    def test_htdl_03_dialog_aberto_e_group_desativado(self):
        origem = (REPO / 'exemplos' / 'htdl-03.htdl').read_text(encoding='utf-8')
        pagina = TMP / 'htdl-03-aberto.htdl'
        pagina.write_text(origem.replace('<div type="dialog" a11y-label', '<div type="dialog" open="true" a11y-label')
                          .replace('<div type="group">\n          <div type="legend">Turno', '<div type="group" disabled="true">\n          <div type="legend">Turno'),
                          encoding='utf-8')
        r = rodar(pagina, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Inscrição recebida.', r.stdout.splitlines())
        saida = TMP / 'htdl-03-aberto.png'
        self.assertEqual(rodar(pagina, '--png', saida, '--largura', 800, '--altura', 1300).returncode, 0)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 800, 2) for y in range(80, 1300, 2)}
        self.assertIn(0x8a9a98, cores)   # moldura do dialog aberto
        self.assertIn(0xaab4be, cores)   # radio marcado num group desativado

    def test_htdl_03_recusado_em_documento_02(self):
        pagina = TMP / 'mark-02.htdl'
        pagina.write_text('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                          '<div type="body"><div type="paragraph">a <div type="mark">b</div></div></div></div>', encoding='utf-8')
        r = rodar(pagina, '--texto')
        self.assertNotEqual(r.returncode, 0, r.stdout)                               # tipo 0.3 num documento 0.2: H203

    def test_campo_de_texto_aparece(self):
        # Campos editáveis viram caixa (antes eram confundidos com span/emphasis e sumiam).
        pagina = TMP / 'campo.htdl'
        pagina.write_text('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                          '<div type="body"><div type="form" a11y-label="f"><div type="label" for="n">Nome</div>'
                          '<div type="input" id="n" name="n" placeholder="seu nome"></div>'
                          '<div type="input" kind="number" name="q" a11y-label="Quantidade"></div></div></div></div>', encoding='utf-8')
        r = rodar(pagina, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('[ seu nome ]', linhas)
        self.assertIn('[ ____ ]', linhas)

    def test_formulario_como_texto(self):
        # Campo com value mostra o valor; senha mostra pontos.
        pagina = TMP / 'valores.htdl'
        pagina.write_text('<div type="document" version="0.3" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                          '<div type="body"><div type="form" a11y-label="f">'
                          '<div type="input" name="n" value="Bia" a11y-label="Nome"></div>'
                          '<div type="input" kind="password" name="s" value="xyz" a11y-label="Senha"></div></div></div></div>', encoding='utf-8')
        r = rodar(pagina, '--texto')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertIn('[ Bia ]', linhas)
        self.assertIn('[ ••• ]', linhas)
        self.assertNotIn('xyz', r.stdout)

    def test_componente_htdl_estilizado_pelo_nome(self):
        # FS 0.4: `x-produto` escolhe só o article que veio do componente, não o article comum.
        saida = TMP / 'componentes.png'
        r = rodar('exemplos/componentes.htdl', '--png', saida, '--largura', 600, '--altura', 400)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        fundo = [y for y in range(90, 400) if pixel(300, y) == 0xffe8a0]
        self.assertTrue(fundo, 'fundo do componente')
        texto = rodar('exemplos/componentes.htdl', '--texto')
        self.assertIn('# Café', texto.stdout.splitlines())
        self.assertIn('# Artigo comum', texto.stdout.splitlines())
        # O article comum fica abaixo do componente e sem o fundo.
        self.assertFalse([y for y in range(max(fundo) + 1, 400) if pixel(300, y) == 0xffe8a0])
        cores = {pixel(x, y) for x in range(16, 300) for y in fundo}
        self.assertIn(0xa03000, cores)  # x-produto > heading

    def test_folha_do_autor_substitui_a_padrao(self):
        pagina = TMP / 'autor.htdl'
        pagina.write_text('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                          '<div type="body"><div type="heading" level="1" id="t">Título</div></div></div>', encoding='utf-8')
        (TMP / 'autor.fs').write_text('flow T{12px -> text.size;} bind #t to T;', encoding='utf-8')
        com_autor = rodar(pagina, '--texto', '--largura', 240).stdout
        (TMP / 'autor.fs').write_text('', encoding='utf-8')
        so_padrao = rodar(pagina, '--texto', '--largura', 240).stdout
        self.assertIn('# Título', com_autor)
        saida_a, saida_p = TMP / 'autor-a.png', TMP / 'autor-p.png'
        (TMP / 'autor.fs').write_text('flow T{12px -> text.size;} bind #t to T;', encoding='utf-8')
        rodar(pagina, '--png', saida_a, '--largura', 300, '--altura', 200)
        (TMP / 'autor.fs').write_text('', encoding='utf-8')
        rodar(pagina, '--png', saida_p, '--largura', 300, '--altura', 200)
        def altura_tinta(caminho):
            _, _, pixel = ler_png(caminho)
            return len([y for y in range(80, 200) if any(pixel(x, y) != 0xffffff for x in range(16, 280))])
        self.assertLess(altura_tinta(saida_a), altura_tinta(saida_p))
        self.assertIn('# Título', so_padrao)

    def test_trechos_em_linha_com_estilo(self):
        saida = TMP / 'trechos.png'
        r = rodar('exemplos/html-parecido.htdl', '--png', saida, '--largura', 800, '--altura', 300)
        self.assertEqual(r.returncode, 0, r.stdout)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 800) for y in range(140, 200)}
        self.assertIn(0xe8ecf0, cores)   # fundo do code em linha
        self.assertIn(0x006d77, cores)   # link em linha: cor e sublinhado
        # strong desenha mais tinta que o mesmo texto comum; emphasis desloca os pixels (itálico).
        def tinta(trecho):
            pagina = TMP / 'peso.htdl'
            pagina.write_text('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                              '<div type="body"><div type="paragraph">' + trecho + '</div></div></div>', encoding='utf-8')
            png = TMP / 'peso.png'
            self.assertEqual(rodar(pagina, '--png', png, '--largura', 300, '--altura', 140).returncode, 0)
            _, _, px = ler_png(png)
            return [(x, y) for x in range(300) for y in range(80, 140) if px(x, y) < 0x808080]
        comum = tinta('mmmm HTDL')
        self.assertGreater(len(tinta('<div type="strong">mmmm HTDL</div>')), len(comum))
        self.assertNotEqual(tinta('<div type="emphasis">mmmm HTDL</div>'), comum)

    def test_trecho_em_linha_com_folha_do_autor(self):
        pagina = TMP / 'trecho.htdl'
        pagina.write_text('<div type="document" version="0.2" lang="pt-BR"><div type="head"><div type="title">t</div></div>'
                          '<div type="body"><div type="paragraph">Um <div type="strong" class="alerta">aviso</div> '
                          'e <div type="emphasis">fim</div>.</div></div></div>', encoding='utf-8')
        (TMP / 'trecho.fs').write_text('flow A{#c0392b -> paint.text;#fff3c4 -> paint.background;} bind .alerta to A;',
                                       encoding='utf-8')
        saida = TMP / 'trecho.png'
        r = rodar(pagina, '--png', saida, '--largura', 300, '--altura', 160)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        cores = {pixel(x, y) for x in range(0, 300) for y in range(80, 160)}
        self.assertIn(0xfff3c4, cores)
        self.assertIn(0xc0392b, cores)
        self.assertIn('Um aviso e fim.', rodar(pagina, '--texto').stdout)
        # Tamanho de texto num trecho em linha ainda pede layout próprio: recusado.
        (TMP / 'trecho.fs').write_text('flow A{30px -> text.size;} bind .alerta to A;', encoding='utf-8')
        self.assertNotEqual(rodar(pagina, '--texto').returncode, 0)

    def test_fluxstyle_02_layout_e_cantos(self):
        saida = TMP / 'layout-fs02.png'
        r = rodar('exemplos/layout-fs02.htdl', '--png', saida, '--largura', 600, '--altura', 420)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        self.assertEqual(pixel(180, 113), 0x1f4fa0)   # paint.borderWidth/borderColor
        self.assertEqual(pixel(33, 113), 0xffffff)    # paint.radius: canto fora do arredondado
        self.assertEqual(pixel(300, 182), 0xfde2c4)   # layout.grow: "Dois" ocupa a sobra da row
        self.assertEqual(pixel(100, 242), 0xe3f4ea)   # layout.wrap: D na segunda linha
        self.assertEqual(pixel(270, 242), 0xe3f4ea)   # justify spaceBetween: E no fim da linha
        self.assertEqual(pixel(150, 242), 0xffffff)
        self.assertEqual(pixel(45, 290), 0xffffff)    # layout.margin de 20px
        self.assertEqual(pixel(52, 290), 0xf0e0f0)
        self.assertEqual(pixel(60, 283), 0xffffff)    # text.lineHeight 2: caixa de 40px
        self.assertEqual(pixel(60, 284), 0xf0e0f0)

    def test_grade_de_tres_colunas(self):
        saida = TMP / 'grade.png'
        r = rodar('exemplos/grade/grade.htdl', '--png', saida)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        for x in (100, 500, 900):
            self.assertEqual(pixel(x, 150), 0xe3f4ea, x)   # três colunas na primeira linha
        self.assertEqual(pixel(345, 150), 0xffffff)         # gap de 10px entre colunas
        self.assertEqual(pixel(100, 255), 0xe3f4ea)         # "Quatro" na segunda linha, mais alto
        self.assertEqual(pixel(500, 205), 0xe3f4ea)         # "Cinco" ao lado dele
        self.assertEqual(pixel(500, 255), 0xffffff)
        self.assertEqual(pixel(900, 205), 0xffffff)         # terceira célula vazia
        self.assertEqual(pixel(100, 194), 0xffffff)         # gap entre as linhas

    def test_fluxstyle_03_escala_rotacao_opacidade(self):
        saida = TMP / 'apresentacao-fs03.png'
        r = rodar('exemplos/apresentacao-fs03.htdl', '--png', saida, '--largura', 600, '--altura', 300)
        if r.returncode != 0 and 'FluxStyle' in r.stdout + r.stderr:
            self.skipTest('FluxStyle 0.3 ainda não está no ASSIS_PATH')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        self.assertEqual(pixel(30, 140), 0xffffff)    # target.rotate: canto da caixa original ficou vazio
        self.assertEqual(pixel(170, 170), 0x1f4fa0)   # ... e a caixa girada passa abaixo dela
        self.assertEqual(pixel(205, 150), 0x1f7a4d)   # target.scale 1.5: além da caixa original
        self.assertEqual(pixel(395, 150), 0x1f7a4d)
        self.assertEqual(pixel(495, 150), 0xe6b0ab)   # target.opacity 0.4 sobre branco
        self.assertEqual(pixel(300, 234), 0xeef3f8)   # sem reflow: o parágrafo de baixo não se moveu

    def test_folha_padrao_gerada_esta_em_dia(self):
        antes = (REPO / 'motor' / 'padrao.assis').read_bytes()
        subprocess.run([sys.executable, str(REPO / 'tools' / 'gerar-padrao.py')], check=True, capture_output=True)
        self.assertEqual((REPO / 'motor' / 'padrao.assis').read_bytes(), antes)

    def test_zoom_reorganiza_linhas(self):
        normal = rodar('exemplos/inicio.htdl', '--texto').stdout.splitlines()
        grande = rodar('exemplos/inicio.htdl', '--texto', '--zoom', 200).stdout.splitlines()
        self.assertGreater(len(grande), len(normal))

    def test_rede_recusada_sem_conexao(self):
        saida = TMP / 'rede.png'
        # A rede abre só https (e http para este computador); outros esquemas não saem.
        r = rodar('ftp://example.com/', '--png', saida)
        self.assertEqual(r.returncode, 3)
        self.assertIn('esquema que o navegador não busca', r.stdout)
        self.assertIn('Nada foi enviado', r.stdout)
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

    def test_sansscript_invalido(self):
        pasta = TMP / 'ssc-ruim'
        pasta.mkdir(exist_ok=True)
        shutil.copy(REPO / 'exemplos' / 'inicio.htdl', pasta / 'pagina.htdl')
        (pasta / 'pagina.sscr').write_text('motion {', encoding='utf-8')
        r = rodar(pasta / 'pagina.htdl', '--texto')
        self.assertEqual(r.returncode, 3)
        self.assertIn('SansSCript (.sscr) inválido', r.stdout)

    def test_mundo_abre_em_repouso(self):
        saida = TMP / 'bancada.png'
        r = rodar(REPO / 'exemplos/movimento/bancada.htdl', '--png', saida,
                  '--largura', 700, '--altura', 400)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _, _, pixel = ler_png(saida)
        self.assertEqual(pixel(100, 259), 0xcfe0f5)   # os corpos caíram e se empilharam no fundo
        self.assertEqual(pixel(100, 215), 0xf3f5f7)   # topo da bancada vazio

    def test_corpo_com_mola_de_deslocamento_e_s301(self):
        pasta = TMP / 's301'
        pasta.mkdir(exist_ok=True)
        for ext in ('.htdl', '.fs'):
            shutil.copy(REPO / 'exemplos/movimento' / ('bancada' + ext), pasta / ('bancada' + ext))
        # O FluxStyle dá o destino offsetY, então só o conflito corpo + mola sobra.
        with open(pasta / 'bancada.fs', 'a', encoding='utf-8') as f:
            f.write('\nflow Lift { 0px -> target.offsetY; }\nbind .card to Lift;\n')
        (pasta / 'bancada.sscr').write_text(
            'ssc 0.3;\nworld W { gravity: 0px, 900px; body .card { draggable: true; } }\n'
            'motion M { spring(target: fs.target.offsetY, preset: snappy) -> presentation.offsetY; }\n'
            'bind #workbench to W;\nbind .card to M;\n', encoding='utf-8')
        r = rodar(pasta / 'bancada.htdl', '--texto')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('SansSCript', r.stdout + r.stderr)
        self.assertIn('código 301', r.stdout + r.stderr)

    def test_pagina_com_movimento_abre_sem_janela(self):
        r = rodar(REPO / 'exemplos' / 'movimento' / 'cartoes.htdl', '--texto', '--avancar', 500)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('Primeiro cartão', r.stdout)

    def test_temas_escuro_e_alto_contraste(self):
        def png(pagina, tema):
            saida = TMP / ('tema-%s-%s.png' % (Path(pagina).stem, tema))
            r = rodar(pagina, '--png', saida, '--largura', 800, '--altura', 500, '--tema', tema)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return ler_png(saida)[2]
        escuro = png('exemplos/sem-estilo.htdl', 'escuro')
        self.assertEqual(escuro(2, 2), 0x16191d)          # moldura escura
        self.assertEqual(escuro(400, 490), 0x1b1e23)      # página sem cores próprias fica escura
        self.assertIn(0xe4e8ed, {escuro(x, y) for x in range(16, 300) for y in range(148, 164)})   # texto claro
        autor = png('exemplos/inicio.htdl', 'escuro')
        self.assertEqual(autor(2, 2), 0x16191d)
        self.assertEqual(autor(400, 490), 0xffffff)       # a página escolhe cores: fica como o autor fez
        contraste = png('exemplos/sem-estilo.htdl', 'alto-contraste')
        self.assertEqual(contraste(2, 2), 0x000000)
        self.assertEqual(contraste(400, 490), 0x000000)
        self.assertIn(0xffff00, {contraste(x, y) for x in range(16, 130) for y in range(234, 252)})  # link amarelo
        self.assertIn(0xffffff, {contraste(x, y) for x in range(16, 300) for y in range(148, 164)})  # texto branco
        claro = png('exemplos/inicio.htdl', 'claro')
        self.assertEqual(claro(2, 2), 0xdde3ea)
        r = rodar('exemplos/inicio.htdl', '--texto', '--tema', 'roxo')
        self.assertNotEqual(r.returncode, 0)

    def test_opcao_invalida(self):
        self.assertEqual(rodar('exemplos/inicio.htdl', '--zoom', 9000).returncode, 2)
        self.assertEqual(rodar('exemplos/inicio.htdl', '--desconhecida', 'x').returncode, 2)


class Unidades(unittest.TestCase):
    def test_raster(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-raster.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_controle(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-controle.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = harness.assis('test', REPO / 'tests' / 'teste-navegacao.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_formularios(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-formularios.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_temas(self):
        r = harness.assis('test', REPO / 'tests' / 'teste-temas.assis')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


def _xvfb():
    """Sobe um Xvfb próprio; None se não houver (os testes de janela pulam)."""
    if not sys.platform.startswith('linux') or not shutil.which('Xvfb'):
        return None
    for numero in range(93, 120):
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
class JanelaX11(unittest.TestCase):
    """A janela de verdade, num servidor X virtual, com teclado falso (XTEST)."""

    @classmethod
    def setUpClass(cls):
        servidor = _xvfb()
        if servidor is None:
            raise unittest.SkipTest('Xvfb não subiu')
        cls.xvfb, cls.display = servidor
        cls.entrada = TMP / 'x11-entrada'
        r = harness.assis('build', REPO / 'tests' / 'ferramentas' / 'x11-entrada.assis', '-o', cls.entrada)
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def tearDownClass(cls):
        cls.xvfb.kill()
        cls.xvfb.wait()

    def janela(self, pagina, comandos, *opcoes, fechar=3000, extra=None):
        """Abre a janela, manda `comandos` e devolve (código, segundos, png final)."""
        saida = TMP / ('janela-%d.png' % time.monotonic_ns())
        ambiente = dict(os.environ, DISPLAY=self.display, **(extra or {}))
        inicio = time.monotonic()
        argumentos = [BIN, pagina, '--janela', '--largura', 700, '--altura', 400, '--fechar-apos', fechar, '--png', saida, *opcoes]
        navegador = subprocess.Popen([str(a) for a in argumentos],
                                     cwd=REPO, env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if comandos:
            time.sleep(0.8)
            r = subprocess.run([str(self.entrada), *comandos], env=ambiente, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.saida_entrada = r.stdout
        saida_texto, _ = navegador.communicate(timeout=60)
        return navegador.returncode, time.monotonic() - inicio, saida, saida_texto

    def png_sem_janela(self, pagina, *opcoes):
        saida = TMP / ('ref-%d.png' % time.monotonic_ns())
        r = rodar(pagina, '--png', saida, '--largura', 700, '--altura', 400, *opcoes)
        self.assertEqual(r.returncode, 0, r.stdout)
        return saida

    def test_janela_mostra_o_mesmo_que_o_png(self):
        codigo, _, final, texto = self.janela('exemplos/inicio.htdl', [], fechar=1200)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(final.read_bytes(), self.png_sem_janela('exemplos/inicio.htdl').read_bytes())

    # exemplos/formularios.htdl na janela 700x400: campo Nome em y=198, Senha em
    # y=286 e o checkbox "Quero receber avisos" em (27,331).
    FORMULARIO = 'exemplos/formularios.htdl'

    def test_formulario_clique_e_digitacao(self):
        codigo, segundos, final, texto = self.janela(self.FORMULARIO, [
            'esperar:200', 'clicar:200,198', 'esperar:100', 'digitar:ana', 'esperar:100',
            'tecla:ff09', 'esperar:100', 'digitar:abc', 'esperar:100', 'clicar:27,331', 'esperar:200',
            'tecla:ff1b', 'esperar:300'], fechar=3000)
        self.assertEqual(codigo, 0, texto)
        self.assertGreater(segundos, 2.5)   # Esc com foco só tira o foco, não fecha o navegador
        _, _, pixel = ler_png(final)
        _, _, antes = ler_png(self.png_sem_janela(self.FORMULARIO))
        self.assertIn(0x006d77, {pixel(x, y) for x in range(20, 35) for y in range(324, 339)})   # marcado
        def escuro(c):
            return (c >> 16) < 0x50 and ((c >> 8) & 255) < 0x50 and (c & 255) < 0x60
        self.assertTrue(any(escuro(pixel(x, y)) for x in range(24, 120) for y in range(188, 208)))   # "ana"
        self.assertFalse(any(escuro(antes(x, y)) for x in range(24, 120) for y in range(188, 208)))  # antes, só o placeholder
        self.assertNotEqual([pixel(x, y) for x in range(24, 80) for y in range(276, 296)],
                            [antes(x, y) for x in range(24, 80) for y in range(276, 296)])      # pontos da senha

    def test_formulario_tab_e_espaco(self):
        codigo, _, final, texto = self.janela(self.FORMULARIO, [
            'esperar:200', 'tecla:ff09', 'tecla:ff09', 'tecla:ff09', 'esperar:100', 'digitar: ', 'esperar:300'], fechar=2000)
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        self.assertIn(0x006d77, {pixel(x, y) for x in range(20, 35) for y in range(324, 339)})   # Espaço marcou
        self.assertIn(0x006d77, {pixel(x, 318) for x in range(10, 690)})                          # contorno do foco

    def test_f7_troca_o_tema(self):
        pagina = 'exemplos/sem-estilo.htdl'
        codigo, _, final, texto = self.janela(pagina, ['esperar:200', 'tecla:ffc4', 'esperar:400'], fechar=2000)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(final.read_bytes(), self.png_sem_janela(pagina, '--tema', 'escuro').read_bytes())
        codigo, _, final, texto = self.janela(pagina, ['esperar:200', 'tecla:ffc4', 'tecla:ffc4', 'tecla:ffc4', 'esperar:400'], fechar=2000)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(final.read_bytes(), self.png_sem_janela(pagina).read_bytes())   # três vezes volta ao claro

    def test_end_rola_ate_o_fim(self):
        pagina = REPO / 'exemplos' / 'longo.htdl'
        codigo, _, final, texto = self.janela(pagina, ['esperar:200', 'tecla:ff57', 'esperar:400'])
        self.assertEqual(codigo, 0, texto)
        inicio = self.png_sem_janela(pagina).read_bytes()
        self.assertNotEqual(final.read_bytes(), inicio)
        _, _, pixel = ler_png(final)
        # O último parágrafo do exemplo longo tem fundo verde-claro e aparece no fim.
        cores = {pixel(x, y) for x in range(0, 700, 5) for y in range(80, 400, 3)}
        self.assertIn(0xe3f4ea, cores)

    def test_ctrl_mais_aumenta_o_zoom(self):
        codigo, _, final, texto = self.janela('exemplos/inicio.htdl', ['esperar:200', 'ctrl:3d', 'esperar:400'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(final.read_bytes(), self.png_sem_janela('exemplos/inicio.htdl', '--zoom', 110).read_bytes())

    def test_link_interno_rola_ate_o_destino(self):
        pagina = REPO / 'exemplos' / 'longo.htdl'
        # O link "Ir para o fim" é a primeira linha da página: x=40, y=80+16+8.
        codigo, _, final, texto = self.janela(pagina, ['esperar:200', 'clicar:40,104', 'esperar:400'])
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        cores = {pixel(x, y) for x in range(0, 700, 5) for y in range(80, 400, 3)}
        self.assertIn(0xe3f4ea, cores)

    # Páginas com links entre si (exemplos/navegacao). Os links ficam nas linhas
    # y=155 (segunda.htdl), y=187 (segunda.htdl#fim) e y=219 (https://...).
    INICIO = 'exemplos/navegacao/inicio.htdl'
    SEGUNDA = 'exemplos/navegacao/segunda.htdl'

    def pagina(self, png):
        """Só a área da página (abaixo da moldura), que não depende do histórico."""
        largura, altura, pixel = ler_png(png)
        return [pixel(x, y) for y in range(81, altura, 2) for x in range(0, largura, 2)]

    def test_link_abre_outra_pagina_e_alt_esquerda_volta(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'clicar:60,155', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.SEGUNDA)))
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'clicar:60,155', 'esperar:500',
                                                            'alt:ff51', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.INICIO)))

    def test_botoes_voltar_e_avancar(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'clicar:60,155', 'esperar:500',
                                                            'clicar:18,58', 'esperar:400', 'clicar:42,58', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.SEGUNDA)))

    def test_link_com_fragmento_rola_na_pagina_nova(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'clicar:60,187', 'esperar:600'])
        self.assertEqual(codigo, 0, texto)
        topo = self.pagina(self.png_sem_janela(self.SEGUNDA))
        self.assertNotEqual(self.pagina(final), topo)
        self.assertNotEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.INICIO)))

    def test_link_de_rede_mostra_recusa(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'clicar:60,219', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        recusa = TMP / 'recusa.png'
        r = rodar('https://example.com/', '--png', recusa, '--largura', 700, '--altura', 400)
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertEqual(self.pagina(final), self.pagina(recusa))

    def test_ctrl_l_digita_o_endereco(self):
        apagar = ['tecla:ff08'] * len(self.INICIO)
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'ctrl:6c', *apagar,
                                                            'digitar:' + self.SEGUNDA, 'tecla:ff0d', 'esperar:600'],
                                              fechar=5000)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.SEGUNDA)))

    def test_ctrl_t_abre_aba_e_ctrl_w_fecha(self):
        comandos = ['esperar:200', 'ctrl:74', 'esperar:200', 'digitar:' + self.SEGUNDA, 'tecla:ff0d', 'esperar:600']
        codigo, _, final, texto = self.janela(self.INICIO, comandos, fechar=5000)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.SEGUNDA)))
        codigo, _, final, texto = self.janela(self.INICIO, comandos + ['ctrl:77', 'esperar:500'], fechar=5000)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.INICIO)))

    def test_botao_do_meio_abre_em_segundo_plano(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'meio:60,155', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.INICIO)))
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'meio:60,155', 'esperar:300',
                                                            'ctrl:ff09', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.SEGUNDA)))

    def test_clique_na_aba_troca(self):
        codigo, _, final, texto = self.janela(self.INICIO, ['esperar:200', 'ctrl:74', 'esperar:300',
                                                            'clicar:40,20', 'esperar:500'])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(final), self.pagina(self.png_sem_janela(self.INICIO)))

    def test_link_em_linha_rola_ate_o_destino(self):
        origem = (REPO / 'exemplos' / 'longo.htdl').read_text(encoding='utf-8')
        pagina = TMP / 'longo-em-linha.htdl'
        pagina.write_text(origem.replace('version="0.1"', 'version="0.2"').replace('<div type="link" href="#fim">Ir para o fim</div>',
                                         '<div type="paragraph">Veja <div type="link" href="#fim">o fim</div> da página.</div>'),
                          encoding='utf-8')
        shutil.copy(REPO / 'exemplos' / 'longo.fs', TMP / 'longo-em-linha.fs')
        _, _, pixel = ler_png(self.png_sem_janela(pagina))
        alvo = [(x, y) for y in range(80, 140) for x in range(0, 700) if pixel(x, y) == 0x006d77]
        self.assertTrue(alvo, 'link em linha não foi desenhado')
        x, y = alvo[len(alvo) // 2]
        codigo, _, final, texto = self.janela(pagina, ['esperar:200', 'clicar:%d,%d' % (x, y), 'esperar:400'])
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        cores = {pixel(x, y) for x in range(0, 700, 5) for y in range(80, 400, 3)}
        self.assertIn(0xe3f4ea, cores)

    # Cartões com hover (FluxStyle) e molas (SansSCript). O primeiro cartão fica em y≈222.
    CARTOES = REPO / 'exemplos' / 'movimento' / 'cartoes.htdl'

    def sem_movimento(self):
        """Cópia da página de cartões sem o .sscr: o FluxStyle aplica o destino direto."""
        pasta = TMP / 'sem-sscr'
        pasta.mkdir(exist_ok=True)
        for ext in ('.htdl', '.fs'):
            shutil.copy(self.CARTOES.with_suffix(ext), pasta / ('cartoes' + ext))
        return pasta / 'cartoes.htdl'

    def test_hover_muda_o_estilo(self):
        pagina = self.sem_movimento()
        codigo, _, final, texto = self.janela(pagina, ['esperar:100', 'mover:300,222', 'esperar:400'])
        self.assertEqual(codigo, 0, texto)
        self.assertNotEqual(self.pagina(final), self.pagina(self.png_sem_janela(pagina)))

    def test_molas_animam_e_reduzir_movimento_vai_direto(self):
        _, _, direto, _ = self.janela(self.sem_movimento(), ['esperar:100', 'mover:300,222', 'esperar:400'])
        codigo, _, reduzido, texto = self.janela(self.CARTOES, ['esperar:100', 'mover:300,222', 'esperar:400'],
                                                 '--reduzir-movimento')
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(reduzido), self.pagina(direto))
        codigo, _, meio, texto = self.janela(self.CARTOES, ['esperar:100', 'mover:300,222'], fechar=1000)
        self.assertEqual(codigo, 0, texto)
        self.assertNotEqual(self.pagina(meio), self.pagina(direto))
        self.assertNotEqual(self.pagina(meio), self.pagina(self.png_sem_janela(self.CARTOES)))

    BANCADA = REPO / 'exemplos' / 'movimento' / 'bancada.htdl'
    AZUL = 0xcfe0f5

    def test_mundo_arrastar_com_reduzir_movimento(self):
        # Sem animação: o cartão vai direto para o ponteiro e fica onde foi solto.
        passos = ['mover:%d,259' % x for x in range(120, 501, 40)]
        codigo, _, final, texto = self.janela(self.BANCADA, ['esperar:150', 'segurar:100,259', *passos, 'esperar:100', 'soltar',
                                                             'esperar:300'], '--reduzir-movimento')
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        self.assertEqual(pixel(500, 259), self.AZUL)
        self.assertNotEqual(pixel(40, 259), self.AZUL)

    def test_mundo_arremesso_cai_com_a_gravidade(self):
        # Uma pessoa arrasta ao longo de vários quadros: o mundo mede a velocidade do ponteiro.
        passos = [c for x in range(120, 501, 40) for c in ('mover:%d,240' % x, 'esperar:30')]
        # A fonte bitmap quebra o parágrafo em duas linhas: a bancada fica onde as coordenadas esperam.
        codigo, _, final, texto = self.janela(self.BANCADA, ['esperar:150', 'segurar:100,259', *passos, 'soltar'],
                                              '--fonte', 'bitmap', fechar=3000)
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        # Depois de solto, o cartão caiu até o fundo da bancada (y 325..369) em algum ponto à direita.
        fundo = [x for x in range(220, 684, 4) if pixel(x, 360) == self.AZUL]
        self.assertTrue(fundo, 'cartão azul não está no fundo à direita')
        self.assertNotEqual(pixel(40, 259), self.AZUL)

    def mesa_3d(self):
        """Cena com uma bola vermelha repousando num chão fixo (SSC 0.5); a bola fica em (176, 248) na janela."""
        pasta = TMP / 'janela-mesa-3d'; pasta.mkdir(exist_ok=True)
        (pasta / 'p.htdl').write_text('<div type="document" version="0.7" lang="pt-BR"><div type="head"><div type="title">Cena</div></div>'
                                      '<div type="body"><div type="main"><div type="scene" id="cena" a11y-label="Cena" width="320" height="240">'
                                      '<div type="model" shape="plane" id="chao" class="chao" alt="chão"></div>'
                                      '<div type="model" shape="sphere" id="bola" class="bola" alt="bola"></div>'
                                      '</div></div></div></div>', encoding='utf-8')
        (pasta / 'p.fs').write_text('fluxstyle 0.5;\nstyle scene { background: #ffffff; }\n'
                                    'style #chao { y: -1; scaleX: 6; scaleZ: 6; background: #00a000; } style #bola { background: #ff0000; }\n',
                                    encoding='utf-8')
        (pasta / 'p.sscr').write_text('ssc 0.5;\nworld Mesa { space: scene; gravity: 0, -9.8, 0; bounds: 3, 3, 3; '
                                      'body .bola { restitution: 0.2; draggable: true; } body .chao { fixed: true; } }\nbind #cena to Mesa;\n',
                                      encoding='utf-8')
        return pasta / 'p.htdl'

    def test_cena_3d_agarrar_com_o_ponteiro(self):
        # Etapa 5: o raio da câmera acha a bola; com movimento reduzido ela vai direto para o ponteiro e fica onde foi solta.
        vermelho = lambda c: ((c >> 16) & 255) > 120 and ((c >> 8) & 255) < 80
        passos = ['mover:%d,248' % x for x in range(186, 277, 10)]
        codigo, _, final, texto = self.janela(self.mesa_3d(), ['esperar:150', 'segurar:176,248', *passos, 'esperar:100', 'soltar',
                                                               'esperar:300'], '--reduzir-movimento')
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        self.assertTrue(vermelho(pixel(276, 248)), hex(pixel(276, 248)))
        self.assertFalse(vermelho(pixel(176, 248)), hex(pixel(176, 248)))
        # Apertar fora de qualquer model não agarra nada: a bola continua no lugar.
        codigo, _, final, texto = self.janela(self.mesa_3d(), ['esperar:150', 'segurar:60,120', *passos, 'soltar', 'esperar:300'],
                                              '--reduzir-movimento')
        _, _, pixel = ler_png(final)
        self.assertTrue(vermelho(pixel(176, 248)), hex(pixel(176, 248)))

    def test_cena_3d_arremesso(self):
        # Com animação: a bola arrastada para a direita e solta continua andando e cai de volta no chão.
        passos = [c for x in range(186, 277, 15) for c in ('mover:%d,200' % x, 'esperar:30')]
        codigo, _, final, texto = self.janela(self.mesa_3d(), ['esperar:150', 'segurar:176,248', *passos, 'soltar'], fechar=3000)
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        vermelhos = [x for x in range(16, 336, 2) for y in range(230, 270, 4) if ((pixel(x, y) >> 16) & 255) > 120 and ((pixel(x, y) >> 8) & 255) < 80]
        self.assertTrue(vermelhos, 'bola sumiu')
        self.assertGreater(min(vermelhos), 200)     # foi para a direita e repousa no chão (perto de y 248)

    def test_cena_3d_teclado(self):
        # Tab dá foco à scene, setas escolhem o model (chão, depois bola), Enter agarra, setas movem 0.25 e Enter solta.
        vermelho = lambda c: ((c >> 16) & 255) > 120 and ((c >> 8) & 255) < 80
        teclas = ['tecla:ff09', 'esperar:50', 'tecla:ff53', 'tecla:ff53', 'esperar:50', 'tecla:ff0d', 'esperar:50',
                  'tecla:ff53', 'tecla:ff53', 'tecla:ff53', 'tecla:ff53', 'esperar:50', 'tecla:ff0d', 'esperar:300']
        codigo, _, final, texto = self.janela(self.mesa_3d(), ['esperar:150', *teclas], '--reduzir-movimento')
        self.assertEqual(codigo, 0, texto)
        _, _, pixel = ler_png(final)
        # x = 1 fica 64 px à direita do centro da cena (176): a bola foi de 176 para 240.
        self.assertTrue(vermelho(pixel(240, 248)), hex(pixel(240, 248)))
        self.assertFalse(vermelho(pixel(176, 248)), hex(pixel(176, 248)))

    def test_preferencia_do_sistema_reduz_movimento(self):
        # GTK com animações desligadas: igual a --reduzir-movimento; --com-movimento anima mesmo assim.
        config = TMP / 'config-sem-animacao'
        (config / 'gtk-3.0').mkdir(parents=True, exist_ok=True)
        (config / 'gtk-3.0' / 'settings.ini').write_text('[Settings]\ngtk-enable-animations = false\n', encoding='utf-8')
        ambiente = {'XDG_CONFIG_HOME': str(config)}
        _, _, direto, _ = self.janela(self.sem_movimento(), ['esperar:100', 'mover:300,222', 'esperar:400'])
        codigo, _, sistema, texto = self.janela(self.CARTOES, ['esperar:100', 'mover:300,222', 'esperar:400'], extra=ambiente)
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.pagina(sistema), self.pagina(direto))
        codigo, _, meio, texto = self.janela(self.CARTOES, ['esperar:100', 'mover:300,222'], '--com-movimento',
                                             fechar=1000, extra=ambiente)
        self.assertEqual(codigo, 0, texto)
        self.assertNotEqual(self.pagina(meio), self.pagina(direto))

    def test_atspi_publica_a_arvore_e_o_foco(self):
        # Barramento de acessibilidade próprio (dbus-daemon) e gdbus como leitor de tela.
        if not shutil.which('dbus-daemon') or not shutil.which('gdbus'):
            self.skipTest('sem dbus-daemon/gdbus')
        daemon = subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--print-address=1'],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            endereco = daemon.stdout.readline().strip()
            ambiente = dict(os.environ, DISPLAY=self.display, AT_SPI_BUS_ADDRESS=endereco)
            argumentos = [BIN, 'exemplos/formularios.htdl', '--janela', '--largura', 700, '--altura', 400, '--fechar-apos', 6000]
            monitor = subprocess.Popen(['dbus-monitor', '--address', endereco, "type='signal',interface='org.a11y.atspi.Event.Object'"],
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) if shutil.which('dbus-monitor') else None
            navegador = subprocess.Popen([str(a) for a in argumentos], cwd=REPO, env=ambiente,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            time.sleep(1.0)
            def chamar(*args):
                r = subprocess.run(['gdbus', 'call', '--address', endereco, *args], capture_output=True, text=True, timeout=10,
                                   env=dict(os.environ, LC_ALL='C.UTF-8'))
                self.assertEqual(r.returncode, 0, r.stderr)
                return r.stdout.strip()
            nomes = chamar('--dest', 'org.freedesktop.DBus', '--object-path', '/org/freedesktop/DBus',
                           '--method', 'org.freedesktop.DBus.ListNames')
            nome = sorted(re.findall(r"':1\.(\d+)'", nomes), key=int)[0]
            alvo = ['--dest', ':1.' + nome]
            def objeto(caminho, metodo, *args):
                return chamar(*alvo, '--object-path', '/org/a11y/atspi/accessible/' + caminho, '--method', metodo, *args)
            self.assertEqual(objeto('root', 'org.a11y.atspi.Accessible.GetRole'), '(uint32 75,)')          # aplicação
            self.assertEqual(objeto('1', 'org.a11y.atspi.Accessible.GetRole'), '(uint32 23,)')             # janela
            self.assertIn('Formulário de teste', objeto('1', 'org.freedesktop.DBus.Properties.Get', 'org.a11y.atspi.Accessible', 'Name'))
            self.assertEqual(objeto('7', 'org.a11y.atspi.Accessible.GetRole'), '(uint32 95,)')             # documento
            self.assertEqual(objeto('9', 'org.a11y.atspi.Accessible.GetRole'), '(uint32 83,)')             # título
            self.assertIn("'level': '1'", objeto('9', 'org.a11y.atspi.Accessible.GetAttributes'))
            filhos = objeto('1', 'org.a11y.atspi.Accessible.GetChildren')
            self.assertEqual(filhos.count('/org/a11y/atspi/accessible/'), 6)                               # aba, 3 botões, endereço, documento
            # Tab leva o foco ao primeiro campo: o estado FOCUSED (bit 12) aparece nele.
            r = subprocess.run([str(self.entrada), 'tecla:ff09', 'esperar:300'], env=ambiente, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            focados = []
            for k in range(1, 200):
                r = subprocess.run(['gdbus', 'call', '--address', endereco, *alvo, '--object-path', '/org/a11y/atspi/accessible/%d' % k,
                                    '--method', 'org.a11y.atspi.Accessible.GetState'], capture_output=True, text=True, timeout=10)
                if 'UnknownObject' in r.stderr:
                    break
                estado = r.stdout
                bits = [int(v) for v in re.findall(r'(\d+)(?=[,\]])', estado.replace('uint32', ''))]
                if bits and bits[0] & (1 << 12):
                    focados.append(k)
            self.assertEqual(len(focados), 1, focados)
            self.assertIn('Nome', objeto(str(focados[0]), 'org.freedesktop.DBus.Properties.Get', 'org.a11y.atspi.Accessible', 'Name'))
            navegador.communicate(timeout=30)
            if monitor:
                monitor.terminate()
                eventos = monitor.communicate(timeout=10)[0]
                self.assertIn('StateChanged', eventos)
                self.assertIn('focused', eventos)
        finally:
            daemon.terminate()
            daemon.wait(timeout=10)
            daemon.stdout.close()

    def test_atspi_texto_acao_e_valor(self):
        # Interfaces Text, Action e Value pelo barramento, com gdbus no papel do leitor de tela.
        if not shutil.which('dbus-daemon') or not shutil.which('gdbus'):
            self.skipTest('sem dbus-daemon/gdbus')
        daemon = subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--print-address=1'],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            endereco = daemon.stdout.readline().strip()
            ambiente = dict(os.environ, DISPLAY=self.display, AT_SPI_BUS_ADDRESS=endereco)
            argumentos = [BIN, 'exemplos/formularios.htdl', '--janela', '--largura', 700, '--altura', 400, '--fechar-apos', 8000]
            monitor = subprocess.Popen(['dbus-monitor', '--address', endereco, "type='signal',interface='org.a11y.atspi.Event.Object'"],
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) if shutil.which('dbus-monitor') else None
            navegador = subprocess.Popen([str(a) for a in argumentos], cwd=REPO, env=ambiente,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            time.sleep(1.0)
            def chamar(*args):
                r = subprocess.run(['gdbus', 'call', '--address', endereco, *args], capture_output=True, text=True, timeout=10,
                                   env=dict(os.environ, LC_ALL='C.UTF-8'))
                self.assertEqual(r.returncode, 0, r.stderr)
                return r.stdout.strip()
            nomes = chamar('--dest', 'org.freedesktop.DBus', '--object-path', '/org/freedesktop/DBus',
                           '--method', 'org.freedesktop.DBus.ListNames')
            alvo = ['--dest', ':1.' + sorted(re.findall(r"':1\.(\d+)'", nomes), key=int)[0]]
            def objeto(caminho, metodo, *args):
                return chamar(*alvo, '--object-path', '/org/a11y/atspi/accessible/' + caminho, '--method', metodo,
                              *(['--', *args] if args else []))
            def propriedade(caminho, interface, nome):
                return objeto(caminho, 'org.freedesktop.DBus.Properties.Get', 'org.a11y.atspi.' + interface, nome)
            def estado(caminho):
                return int(re.findall(r'(\d+)(?=[,\]])', objeto(caminho, 'org.a11y.atspi.Accessible.GetState').replace('uint32', ''))[0])
            # Título "Cadastro" (nó 9): Text com o nome, em caracteres.
            self.assertIn('org.a11y.atspi.Text', objeto('9', 'org.a11y.atspi.Accessible.GetInterfaces'))
            self.assertNotIn('org.a11y.atspi.Action', objeto('9', 'org.a11y.atspi.Accessible.GetInterfaces'))
            self.assertEqual(objeto('9', 'org.a11y.atspi.Text.GetText', '0', '-1'), "('Cadastro',)")
            self.assertEqual(objeto('9', 'org.a11y.atspi.Text.GetText', '2', '5'), "('das',)")
            self.assertEqual(propriedade('9', 'Text', 'CharacterCount'), '(<8>,)')
            self.assertEqual(objeto('9', 'org.a11y.atspi.Text.GetStringAtOffset', '3', '1'), "('Cadastro', 0, 8)")
            self.assertEqual(objeto('9', 'org.a11y.atspi.Text.GetCharacterAtOffset', '0'), '(67,)')
            # Faixa "Nível" (nó 20): Value de 0 a 100, valor 1 de 0..4 = 25.
            self.assertIn('org.a11y.atspi.Value', objeto('20', 'org.a11y.atspi.Accessible.GetInterfaces'))
            self.assertEqual(propriedade('20', 'Value', 'CurrentValue'), '(<25.0>,)')
            self.assertEqual(propriedade('20', 'Value', 'MaximumValue'), '(<100.0>,)')
            self.assertEqual(propriedade('20', 'Value', 'MinimumValue'), '(<0.0>,)')
            # Caixa "Quero receber avisos" (nó 15): DoAction marca; a do grupo desativado (nó 23) recusa.
            self.assertEqual(objeto('15', 'org.a11y.atspi.Action.GetName', '0'), "('toggle',)")
            self.assertEqual(propriedade('15', 'Action', 'NActions'), '(<1>,)')
            self.assertFalse(estado('15') & (1 << 4))
            self.assertEqual(objeto('15', 'org.a11y.atspi.Action.DoAction', '0'), '(true,)')
            time.sleep(0.6)
            self.assertTrue(estado('15') & (1 << 4))
            self.assertEqual(objeto('23', 'org.a11y.atspi.Action.DoAction', '0'), '(false,)')
            # Campo "Nome" (nó 12): o texto é o valor digitado e o cursor anda com ele.
            r = subprocess.run([str(self.entrada), 'clicar:%d,%d' % self.centro(objeto('12', 'org.a11y.atspi.Component.GetExtents', '0')),
                                'esperar:200', 'digitar:ana', 'esperar:400'], env=ambiente, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(objeto('12', 'org.a11y.atspi.Text.GetText', '0', '-1'), "('ana',)")
            self.assertEqual(propriedade('12', 'Text', 'CaretOffset'), '(<3>,)')
            self.assertEqual(propriedade('14', 'Text', 'CharacterCount'), '(<0>,)')
            navegador.communicate(timeout=30)
            if monitor:
                monitor.terminate()
                self.assertIn('TextCaretMoved', monitor.communicate(timeout=10)[0])
        finally:
            daemon.terminate()
            daemon.wait(timeout=10)
            daemon.stdout.close()

    @staticmethod
    def centro(extents):
        x, y, w, h = [int(v) for v in re.findall(r'-?\d+', extents)[:4]]
        return x + w // 2, y + h // 2

    def test_script_assisweb_atende_cliques_e_teclado(self):
        pagina = 'exemplos/assisweb/contador.htdl'
        codigo, _, final, texto = self.janela(pagina, [
            'esperar:200', 'tecla:ff09', 'esperar:100', 'tecla:ff0d', 'esperar:100', 'tecla:ff0d', 'esperar:100',
            'digitar: ', 'esperar:100', 'tecla:ff09', 'esperar:100', 'tecla:ff0d', 'esperar:300'],
            '--script-compilado', contador_compilado(), fechar=2500)
        self.assertEqual(codigo, 0, texto)
        linhas = [l for l in texto.splitlines() if l.startswith('console: ')]
        self.assertEqual(linhas, ['console: log: contador pronto', 'console: log: 1', 'console: log: 2',
                                  'console: log: 3', 'console: log: zerado'], texto)

    def test_script_troca_classes_e_estado_do_fluxstyle(self):
        # exemplos/assisweb/lampadas: a classe "acesa" (toggleClass) e o state
        # "forno.quente" (scope: node) mudam as cores pela folha lampadas.fs.
        pagina = 'exemplos/assisweb/lampadas.htdl'
        _, _, antes = ler_png(self.png_sem_janela(pagina))
        cores_antes = {antes(x, y) for x in range(0, 700, 3) for y in range(0, 400, 3)}
        self.assertIn(0x303030, cores_antes)
        self.assertIn(0x2040a0, cores_antes)
        codigo, _, final, texto = self.janela(pagina, [
            'esperar:300', 'tecla:ff09', 'esperar:100', 'tecla:ff0d', 'esperar:200',
            'tecla:ff09', 'esperar:100', 'tecla:ff0d', 'esperar:400'],
            '--auxiliar-scripts', auxiliar_de_scripts(), '--privado', fechar=2500)
        self.assertEqual(codigo, 0, texto)
        self.assertIn('console: log: sala acesa', texto.splitlines(), texto)
        _, _, pixel = ler_png(final)
        cores = {pixel(x, y) for x in range(0, 700, 3) for y in range(0, 400, 3)}
        self.assertIn(0xffd400, cores)                  # .acesa
        self.assertIn(0xd02000, cores)                  # state("forno.quente") = 1
        self.assertNotIn(0x2040a0, cores)

    def test_script_acrescenta_e_remove_componentes(self):
        # exemplos/assisweb/tarefas: append("x-tarefa") e remove() viram documentos
        # novos; o foco fica no botão (pelo id) e Enter segue funcionando.
        pagina = 'exemplos/assisweb/tarefas.htdl'
        codigo, _, final, texto = self.janela(pagina, [
            'esperar:300', 'tecla:ff09', 'esperar:100', 'digitar:abc', 'esperar:100', 'tecla:ff09', 'esperar:100',
            'tecla:ff0d', 'esperar:200', 'tecla:ff0d', 'esperar:200', 'tecla:ff09', 'esperar:100', 'tecla:ff0d', 'esperar:300'],
            '--auxiliar-scripts', auxiliar_de_scripts(), '--privado', fechar=3000)
        self.assertEqual(codigo, 0, texto)
        linhas = [l for l in texto.splitlines() if l.startswith('console: ')]
        self.assertEqual(linhas, ['console: log: 0', 'console: log: 1', 'console: log: 2', 'console: log: lista limpa'], texto)

    def test_script_recebe_clique_no_model(self):
        # exemplos/assisweb/cena: clicar num model (pelo raio da câmera) roda o onClick dele; Enter no model escolhido
        # pelo teclado também. O script troca a classe e o FluxStyle pinta a peça de vermelho.
        vermelho = lambda c: ((c >> 16) & 255) > 150 and ((c >> 8) & 255) < 90
        pagina = 'exemplos/assisweb/cena.htdl'
        # Dois cliques: o script continua vivo depois do primeiro (a classe nova não pode
        # dar conflito no FluxStyle) e as duas peças ficam vermelhas; um terceiro solta a caixa.
        codigo, _, final, texto = self.janela(pagina, ['esperar:400', 'clicar:112,216', 'esperar:200', 'clicar:240,216',
                                                       'esperar:200', 'clicar:112,216', 'esperar:300'],
                                              '--auxiliar-scripts', auxiliar_de_scripts(), '--privado', fechar=2500)
        self.assertEqual(codigo, 0, texto)
        linhas = [l for l in texto.splitlines() if l.startswith('console: ')]
        self.assertEqual(linhas, ['console: log: cena pronta', 'console: log: escolhida', 'console: log: escolhida',
                                  'console: log: solta'], texto)
        self.assertNotIn('parou', texto)
        _, _, pixel = ler_png(final)
        self.assertFalse(vermelho(pixel(112, 216)), hex(pixel(112, 216)))
        self.assertTrue(vermelho(pixel(240, 216)), hex(pixel(240, 216)))
        # Teclado: Tab na scene, setas até a bola (segundo model) e Enter.
        codigo, _, final, texto = self.janela(pagina, ['esperar:400', 'tecla:ff09', 'esperar:50', 'tecla:ff53', 'tecla:ff53',
                                                       'esperar:50', 'tecla:ff0d', 'esperar:300'],
                                              '--auxiliar-scripts', auxiliar_de_scripts(), '--privado', fechar=2500)
        linhas = [l for l in texto.splitlines() if l.startswith('console: ')]
        self.assertEqual(linhas, ['console: log: cena pronta', 'console: log: escolhida'], texto)
        _, _, pixel = ler_png(final)
        self.assertTrue(vermelho(pixel(240, 216)), hex(pixel(240, 216)))

    def test_script_recebe_repouso_da_cena(self):
        # exemplos/assisweb/mesa: a página abre com o mundo assentado (sem evento); arrastar a bola e soltar
        # faz o mundo se mexer, e quando ele para o onRest da scene roda uma vez.
        passos = [c for x in range(186, 277, 15) for c in ('mover:%d,200' % x, 'esperar:30')]
        codigo, _, _, texto = self.janela('exemplos/assisweb/mesa.htdl', ['esperar:400', 'segurar:176,248', *passos, 'soltar'],
                                          '--auxiliar-scripts', auxiliar_de_scripts(), '--privado', fechar=4000)
        self.assertEqual(codigo, 0, texto)
        linhas = [l for l in texto.splitlines() if l.startswith('console: ')]
        self.assertEqual(linhas, ['console: log: mesa pronta', 'console: log: parou'], texto)
        self.assertNotIn('parou (código', texto)

    def test_arrastar_seleciona_e_ctrl_c_copia(self):
        comandos = ['esperar:150', 'segurar:42,188', 'mover:100,188', 'mover:156,188', 'esperar:100', 'soltar',
                    'ctrl:63', 'esperar:150', 'colar']
        codigo, _, final, texto = self.janela('exemplos/inicio.htdl', comandos)
        self.assertEqual(codigo, 0, texto)
        self.assertIn('colado:Um navegador\n', self.saida_entrada + '\n')
        _, _, pixel = ler_png(final)
        self.assertNotEqual(pixel(95, 182), 0xffffff)       # destaque da seleção atrás do texto
        self.assertEqual(pixel(200, 182), 0xffffff)         # fora da seleção

    def test_ctrl_a_seleciona_a_pagina(self):
        codigo, _, _, texto = self.janela('exemplos/inicio.htdl', ['esperar:150', 'ctrl:61', 'ctrl:63', 'esperar:150', 'colar'])
        self.assertEqual(codigo, 0, texto)
        colado = self.saida_entrada
        self.assertIn('colado:AssisBrowser\nUm navegador para HTDL, FluxStyle e SansSCript, escrito em AssisScript.\nPrivado\n', colado)
        self.assertIn('Sem telemetria. Só HTTPS, sem cookies nem Referer, e nada de outra origem.', colado)

    def test_esc_fecha(self):
        codigo, segundos, _, texto = self.janela('exemplos/inicio.htdl', ['esperar:200', 'tecla:ff1b'], fechar=20000)
        self.assertEqual(codigo, 0, texto)
        self.assertLess(segundos, 10)


if __name__ == '__main__':
    unittest.main(verbosity=2)
