"""Gera motor/fonte.assis: fonte bitmap 8x16 com 4 níveis de cinza.

Cobre U+0020..U+007E, U+00A0..U+00FF (Latin-1, acentos do português) e
alguns símbolos comuns (lista EXTRAS).
Os glifos são rasterizados a partir da DejaVu Sans Mono (licença em
THIRD_PARTY_NOTICES.md). Rode de novo só para trocar a fonte de origem:

    python3 tools/gerar-fonte.py [caminho/da/fonte.ttf]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ORIGEM = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
SAIDA = Path(__file__).resolve().parent.parent / 'motor' / 'fonte.assis'
LARGURA, ALTURA = 8, 16
# Fora do Latin-1, só o que aparece muito em texto e na interface:
# travessões, aspas curvas, marcador, reticências, euro, setas, recarregar, ok, fechar,
# triângulos de abrir/fechar (details, select).
EXTRAS = [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x20AC,
          0x2190, 0x2192, 0x21BB, 0x2713, 0x2715, 0x25B8, 0x25BE]
CODIGOS = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + EXTRAS

fonte = ImageFont.truetype(ORIGEM, 13)
niveis = []
for codigo in CODIGOS:
    imagem = Image.new('L', (LARGURA, ALTURA), 0)
    ImageDraw.Draw(imagem).text((0, 0), chr(codigo), font=fonte, fill=255)
    for y in range(ALTURA):
        for x in range(LARGURA):
            niveis.append(min(3, (imagem.getpixel((x, y)) + 42) // 85))

# 2 bits por pixel, 4 pixels por byte, em hexadecimal.
hexa = []
for i in range(0, len(niveis), 4):
    b = niveis[i] | niveis[i + 1] << 2 | niveis[i + 2] << 4 | niveis[i + 3] << 6
    hexa.append('%02x' % b)
dados = ''.join(hexa)

texto = ['namespace fonte;',
         '// GERADO por tools/gerar-fonte.py. Não edite à mão.',
         '// Glifos 8x16 derivados da DejaVu Sans Mono (ver THIRD_PARTY_NOTICES.md).',
         '',
         'public const LARGURA:int=%d;' % LARGURA,
         'public const ALTURA:int=%d;' % ALTURA,
         '',
         '/// Índice do glifo para um ponto de código, ou o de "?" fora da cobertura.',
         'public pure fn indice(codigo:int):int{',
         '    if(codigo>=0x20 && codigo<0x7f){return codigo-0x20;}',
         '    if(codigo>=0xa0 && codigo<0x100){return codigo-0xa0+95;}',
         ] + ['    if(codigo==0x%x){return %d;}' % (c, 191 + i) for i, c in enumerate(EXTRAS)] + [
         '    return 0x3f-0x20;',
         '}',
         '',
         'public const GLIFOS:int=%d;' % len(CODIGOS),
         '',
         'pure fn hexa(c:int):int{if(c>=97){return c-87;}if(c>=65){return c-55;}return c-48;}',
         '',
         '/// Preenche `destino` (GLIFOS*LARGURA*ALTURA bytes) com um nível 0..3 por pixel.',
         'public safe fn preencher(borrow mut destino:*byte):bool{',
         '    if(len(destino)<GLIFOS*LARGURA*ALTURA){return false;}',
         '    decodificar(utf8(']
# Literais adjacentes se juntam em tempo de compilação: 128 dígitos por linha.
texto += ['        "%s"' % dados[i:i + 128] for i in range(0, len(dados), 128)]
texto += ['    ),destino);',
          '    return true;',
          '}',
          '',
          '// Cada byte hexadecimal guarda 4 pixels de 2 bits.',
          'safe fn decodificar(borrow dados:slice<byte>,borrow mut destino:*byte):void{',
          '    for(let i:int=0;i+1<len(dados);i+=2){',
          '        val b:int=hexa(int(dados[i]))*16+hexa(int(dados[i+1]));val p:int=i*2;',
          '        destino[p]=byte(b&3);destino[p+1]=byte((b>>2)&3);destino[p+2]=byte((b>>4)&3);destino[p+3]=byte((b>>6)&3);',
          '    }',
          '}', '']
SAIDA.write_text('\n'.join(texto), encoding='utf-8')
print('gerado', SAIDA, len(CODIGOS), 'glifos')
