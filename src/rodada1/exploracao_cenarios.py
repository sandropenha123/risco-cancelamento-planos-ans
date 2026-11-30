"""Exploração e decomposição dos seis cenários (descritivo; não escolhe nada do teste do doc 24).

Uso: python -I exploracao_cenarios.py CUBO.parquet
"""
import sys
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL

warnings.simplefilter('ignore')
sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 200)

d = pd.read_parquet(sys.argv[1])
d = d[d.cobertura.isin(['saude', 'odonto']) & d.uf.ne('XX')]
F = ['ativos', 'aderidos', 'cancelados', 'aderidos_org', 'cancelados_org']
meses = sorted(d.mes.unique())
SET = [m for m in meses if m.endswith('-09')][1:]


def janela(s, fim, k=12):
    i = meses.index(fim)
    return s.loc[meses[i - k + 1]:fim].sum()


def por100(g):
    """Entram, saem e saldo em 12 meses até cada setembro, por 100 beneficiários do início."""
    g = g.groupby('mes')[F].sum()
    linhas = {}
    for fim in SET:
        q0 = g.ativos[meses[meses.index(fim) - 12]]
        e, s = janela(g.aderidos_org, fim) / q0 * 100, janela(g.cancelados_org, fim) / q0 * 100
        linhas[fim] = f'{e:.1f} / {s:.1f} / {e - s:+.1f}'
    return pd.Series(linhas)


print('## 1. Entram / saem / saldo por 100 em 12 meses (sem transferência de carteira)')
t = d.groupby(['cobertura', 'grupo']).apply(por100)
print(t.to_string())
for corte in ('contratacao', 'faixa', 'vinculo'):
    x = d[~d[corte].isin(['outros', 'nao informada', 'nao informado'])]
    print(f'\n## 1{corte[0]}. o mesmo por {corte}')
    print(x.groupby(['cobertura', corte, 'grupo']).apply(por100)[SET[-2:]].to_string())

print('\n## 2. Transferência de carteira retirada (mil) e % dos fluxos brutos, por ano até setembro')
for (c, g), x in d.groupby(['cobertura', 'grupo']):
    x = x.groupby('mes')[F].sum()
    r = {fim: f'{(janela(x.aderidos, fim) - janela(x.aderidos_org, fim)) / 1e3:.0f} mil '
              f'({(1 - janela(x.aderidos_org, fim) / janela(x.aderidos, fim)) * 100:.1f}% ad, '
              f'{(1 - janela(x.cancelados_org, fim) / janela(x.cancelados, fim)) * 100:.1f}% ca)' for fim in SET}
    print(c, g, r)

print('\n## 3. Decomposição STL das taxas mensais (por 100): força da tendência e do calendário, mês de pico')
for (c, g), x in d.groupby(['cobertura', 'grupo']):
    x = x.groupby('mes')[F].sum()
    for v in ('aderidos_org', 'cancelados_org'):
        y = (x[v] / x.ativos.shift(1) * 100).iloc[1:]
        r = STL(y.values, period=12, robust=True).fit()
        ft = max(0, 1 - np.var(r.resid) / np.var(r.trend + r.resid))
        fs = max(0, 1 - np.var(r.resid) / np.var(r.seasonal + r.resid))
        saz = pd.Series(r.seasonal, index=[m[5:] for m in y.index]).groupby(level=0).mean()
        print(f'{c:7s} {g:8s} {v:15s} tendência {ft:.2f} calendário {fs:.2f} pico mês {saz.idxmax()} '
              f'(+{saz.max():.2f}) vale mês {saz.idxmin()} ({saz.min():.2f}) | taxa média {y.mean():.2f} '
              f'| tendência 09/2024 {r.trend[y.index.get_loc("2024-09")]:.2f} -> 09/2026 {r.trend[-1]:.2f}')

print('\n## 4. De onde vem a mudança do saldo da Hapvida (09/2025 -> 09/2026 contra o ano anterior), por 100')
ini, fim = SET[-2], SET[-1]
for c in ('saude', 'odonto'):
    for corte in ('contratacao', 'faixa', 'vinculo', 'uf'):
        x = d[d.cobertura.eq(c) & ~d[corte].isin(['outros', 'nao informada', 'nao informado'])]
        linhas = []
        for g in ('Hapvida', 'Demais'):
            y = x[x.grupo.eq(g)].groupby(['mes', corte])[F].sum()
            q = y.ativos.unstack()
            Q0, Q1 = q.loc[meses[meses.index(ini) - 12]].sum(), q.loc[meses[meses.index(fim) - 12]].sum()
            for v in ('aderidos_org', 'cancelados_org'):
                a0 = y[v].unstack().loc[meses[meses.index(ini) - 11]:ini].sum()
                a1 = y[v].unstack().loc[meses[meses.index(fim) - 11]:fim].sum()
                linhas.append(pd.DataFrame({'grupo': g, 'fluxo': v[:3], 'antes': a0 / Q0 * 100, 'depois': a1 / Q1 * 100,
                                            'contribuição': (a1 / Q1 - a0 / Q0) * 100, 'mil depois': a1 / 1e3}))
        r = pd.concat(linhas).reset_index().rename(columns={'index': corte})
        r = r.pivot_table(index=corte, columns=['grupo', 'fluxo'], values='contribuição', aggfunc='sum')
        if corte == 'uf':
            r = r.reindex(r[('Hapvida', 'can')].abs().sort_values(ascending=False).index[:12])
        print(f'\n{c} por {corte}: mudança da taxa (por 100 do total do grupo; soma = mudança total)')
        print(r.round(2).to_string())

print('\n## 5. RDT: dependentes por 100 titulares (ativos, aderidos e cancelados em 12 meses)')
v = d[d.vinculo.isin(['titular', 'dependente'])]
for c in ('saude', 'odonto'):
    for corte in (None, 'contratacao'):
        k = ['grupo'] + ([corte] if corte else [])
        x = v[v.cobertura.eq(c) & (~v[corte].isin(['outros']) if corte else True)]
        y = x.groupby(['mes', 'vinculo'] + k)[F].sum()
        linhas = []
        for fim in SET:
            a = y.xs(fim, level='mes').ativos.unstack('vinculo')
            r = {'mes': fim}
            for nome, s in (('ativos', a), ('aderidos', y.aderidos_org.unstack('mes').loc[:, meses[meses.index(fim) - 11]:fim].sum(1).unstack('vinculo')),
                            ('cancelados', y.cancelados_org.unstack('mes').loc[:, meses[meses.index(fim) - 11]:fim].sum(1).unstack('vinculo'))):
                for idx, row in (s.dependente / s.titular * 100).items():
                    r[f'{nome} {idx if isinstance(idx, str) else " ".join(idx)}'] = round(row)
            linhas.append(r)
        print(f'\n{c} {corte or "total"}')
        print(pd.DataFrame(linhas).set_index('mes').T.to_string())
print('\n% de dependentes por idade, 09/2026, ativos')
a = v[v.mes.eq(meses[-1])].groupby(['cobertura', 'grupo', 'faixa', 'vinculo']).ativos.sum().unstack('vinculo')
print((a.dependente / a.sum(1) * 100).unstack(['cobertura', 'grupo']).round(0).to_string())

print('\n## 6. Fortaleza, resto do Ceará e Brasil: entram / saem / saldo por 100')
ce = d[d.uf.eq('CE')]
for c in ('saude', 'odonto'):
    for nome, x in (('Fortaleza', ce[ce.local.eq('Fortaleza')]), ('resto do CE', ce[ce.local.eq('resto')]),
                    ('Brasil', d)):
        x = x[x.cobertura.eq(c)]
        for g in ('Hapvida', 'Demais'):
            q = x[x.grupo.eq(g)].groupby('mes').ativos.sum()
            print(f'{c:7s} {nome:12s} {g:8s} ativos 09/2026 {q.iloc[-1] / 1e3:8.0f} mil | variação 12m '
                  f'{(q.iloc[-1] / q.iloc[-13] - 1) * 100:+5.1f}% |', por100(x[x.grupo.eq(g)])[SET[-2:]].to_dict())

print('\n## 7. Cruzamentos contratação x idade x vínculo: mudança da entrada e da saída por 100 (09/2025 -> 09/2026)')
print('   (contribuição para a taxa do grupo inteiro; as 15 combinações com pior saldo na Hapvida, e o mesmo no mercado)')
for c in ('saude', 'odonto'):
    tabs = {}
    for g in ('Hapvida', 'Demais'):
        x = d[d.cobertura.eq(c) & d.grupo.eq(g) & d.contratacao.ne('outros') & d.faixa.ne('nao informada')
              & d.vinculo.isin(['titular', 'dependente'])]
        y = x.groupby(['mes', 'contratacao', 'faixa', 'vinculo'])[F].sum()
        q0 = x[x.mes.eq(meses[meses.index(ini) - 12])].ativos.sum()
        q1 = x[x.mes.eq(meses[meses.index(fim) - 12])].ativos.sum()
        out = {}
        for v in ('aderidos_org', 'cancelados_org'):
            u = y[v].unstack(['contratacao', 'faixa', 'vinculo'])
            a0 = u.loc[meses[meses.index(ini) - 11]:ini].sum()
            a1 = u.loc[meses[meses.index(fim) - 11]:fim].sum()
            out[f'{g} {v[:3]}'] = (a1 / q1 - a0 / q0) * 100
        out[f'{g} saldo'] = out[f'{g} ade'] - out[f'{g} can']
        tabs[g] = pd.DataFrame(out)
    r = tabs['Hapvida'].join(tabs['Demais'])
    print(f'\n{c}: soma da Hapvida = {r["Hapvida saldo"].sum():+.2f}; do mercado = {r["Demais saldo"].sum():+.2f}')
    print(r.reindex(r['Hapvida saldo'].sort_values().index[:15]).round(3).to_string())
