"""Variação da taxa de cancelamento de cada célula num ano e no ano seguinte (recorte idade x vínculo), para a figura
da reversão. Mesma conta da seção 3 de auditoria_v4.py, gravando as células. Só lê; nada é treinado.

Uso: python -I reversao_v5.py CUBO.parquet
"""
import sys

import pandas as pd

sys.path.insert(0, 'E:/projeto_integrador/piloto_fluxos')
import seis_cenarios as S  # noqa: E402

d = pd.read_parquet(sys.argv[1])
M, info, meses = S.matrizes(d, 'saude', S.CORTES['idade x vinculo'])
c = S.Cenario(M, info, 'cancelados')
rev = []
for t in S.ORIGENS:
    for g in S.GRUPOS:
        q = M[g]['ativos']
        ok = c.valido(g, t) & c.treina & (q[t - 12] >= S.MIN_ATIVOS) & (q[t] >= S.MIN_ATIVOS)
        r0 = c.base(g, t - 12) / q[t - 24].clip(100)
        r1 = c.base(g, t) / q[t - 12].clip(100)
        r2 = c.real(g, t) / q[t].clip(100)
        rev.append(pd.DataFrame({'origem': meses[t], 'grupo': g, 'uf': info.uf[ok], 'nivel': info.nivel[ok],
                                 'ativos': q[t][ok], 'antes': (r1 - r0)[ok] * 100, 'depois': (r2 - r1)[ok] * 100}))
R = pd.concat(rev)
R.to_csv('E:/projeto_integrador/artigo/versao5/dados/reversao_celulas_detalhe.csv', index=False, encoding='utf-8-sig')
print(len(R), R.groupby('grupo')[['antes', 'depois']].corr(method='spearman').round(3))
