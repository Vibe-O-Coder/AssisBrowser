#!/usr/bin/env python3
"""Gera motor/fonte_dados.assis com as fontes TrueType de fontes/ embutidas.

Cada fonte vira uma função `borrow(static) slice<byte>` (literal b"..."), e a
tabela de avanços (unidades da fonte, u16 little-endian) dos pontos de código
0..0x24F vem pronta, para medir texto sem procurar no cmap.
"""
import struct, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FONTES = [('regular', 'AtkinsonHyperlegible-Regular.ttf'), ('negrito', 'AtkinsonHyperlegible-Bold.ttf')]
LIMITE = 0x250


def tabelas(d):
    n = struct.unpack('>H', d[4:6])[0]
    t = {}
    for i in range(n):
        tag, _, off, ln = struct.unpack('>4sIII', d[12 + 16 * i:28 + 16 * i])
        t[tag.decode('latin-1')] = (off, ln)
    return t


def glifo(d, t, cp):
    o = t['cmap'][0]
    for i in range(struct.unpack('>H', d[o + 2:o + 4])[0]):
        p, e, off = struct.unpack('>HHI', d[o + 4 + 8 * i:o + 12 + 8 * i])
        if p == 3 and e == 1:
            s = o + off
            seg = struct.unpack('>H', d[s + 6:s + 8])[0] // 2
            fim = s + 14
            ini = fim + 2 * seg + 2
            dlt = ini + 2 * seg
            rng = dlt + 2 * seg
            for k in range(seg):
                f = struct.unpack('>H', d[fim + 2 * k:fim + 2 * k + 2])[0]
                if cp > f:
                    continue
                c = struct.unpack('>H', d[ini + 2 * k:ini + 2 * k + 2])[0]
                if cp < c:
                    return 0
                de = struct.unpack('>h', d[dlt + 2 * k:dlt + 2 * k + 2])[0]
                ro = struct.unpack('>H', d[rng + 2 * k:rng + 2 * k + 2])[0]
                if ro == 0:
                    return (cp + de) & 0xffff
                g = struct.unpack('>H', d[rng + 2 * k + ro + 2 * (cp - c):rng + 2 * k + ro + 2 * (cp - c) + 2])[0]
                return (g + de) & 0xffff if g else 0
    return 0


def avanco(d, t, g):
    n = struct.unpack('>H', d[t['hhea'][0] + 34:t['hhea'][0] + 36])[0]
    o = t['hmtx'][0]
    return struct.unpack('>H', d[o + 4 * min(g, n - 1):o + 4 * min(g, n - 1) + 2])[0]


def literal(dados):
    linhas = []
    for i in range(0, len(dados), 96):
        linhas.append('        b"' + ''.join('\\x%02x' % b for b in dados[i:i + 96]) + '"')
    return '\n'.join(linhas)


def main():
    saida = ['namespace fonte_dados;',
             '// GERADO por tools/gerar-fonte-vetorial.py a partir de fontes/*.ttf. Não edite à mão.',
             '// Atkinson Hyperlegible, (c) 2020 Braille Institute of America, Inc., licença SIL OFL 1.1 (fontes/OFL.txt).',
             '']
    for nome, arquivo in FONTES:
        d = (RAIZ / 'fontes' / arquivo).read_bytes()
        t = tabelas(d)
        larguras = b''.join(struct.pack('<H', avanco(d, t, glifo(d, t, cp))) for cp in range(LIMITE))
        saida += ['/// %s: o arquivo TrueType inteiro.' % arquivo,
                  'public fn %s():borrow(static) slice<byte>{' % nome, '    return', literal(d) + ';', '}',
                  '/// Avanço (unidades da fonte) dos pontos de código 0..%d, u16 little-endian.' % (LIMITE - 1),
                  'public fn %s_avancos():borrow(static) slice<byte>{' % nome, '    return', literal(larguras) + ';', '}', '']
    saida.append('public const AVANCOS:int=%d;' % LIMITE)
    (RAIZ / 'motor' / 'fonte_dados.assis').write_text('\n'.join(saida) + '\n', encoding='utf-8')
    print('gerado motor/fonte_dados.assis')


if __name__ == '__main__':
    sys.exit(main())
