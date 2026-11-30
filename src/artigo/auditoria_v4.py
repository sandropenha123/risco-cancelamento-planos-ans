"""Auditoria do artigo v4 (27/11/2026). ANÁLISE POSTERIOR AO PROTOCOLO: não muda nenhum veredito dos docs 24 e 25.

1. O modelo contra a "persistência invertida" (onde piorou, vai melhorar), regra que não estava no protocolo.
   Usa as mesmas células, origens, rótulos e previsões gravadas em backtest.parquet; nada é treinado de novo.
2. Séries temporais: decomposição STL, estacionariedade e autocorrelação das taxas mensais de saída e entrada.
3. Reversão nas células: correlação entre a variação da taxa de saída num ano e no ano seguinte, por tamanho.

Uso: python -I auditoria_v4.py CUBO.parquet RESULTADO_DIR SAIDA_DIR
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, adfuller, kpss
from statsmodels.stats.diagnostic import acorr_ljungbox

warnings.simplefilter('ignore')
sys.path.insert(0, 'E:/projeto_integrador/piloto_fluxos')
import seis_cenarios as S  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
CUBO, R, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2711)

d = pd.read_parquet(CUBO)
b = pd.read_parquet(f'{R}/backtest.parquet')
b = b[b.cobertura.eq('saude') & b.medida.eq('cancelados')]
placar = pd.read_csv(f'{R}/placar_risco.csv')
placar = placar[placar.cobertura.eq('saude') & placar.medida.eq('cancelados')].set_index('corte')


def top10(y, s):
    return y[np.argsort(-s, kind='stable')[:10]].mean()


# ---------------------------------------------------------------- 1. modelo x persistência invertida
print('## 1. Risco de cancelamento (médico): modelo contra a persistência invertida (análise posterior)')
linhas, celulas = [], []
for corte, cols in S.CORTES.items():
    M, info, meses = S.matrizes(d, 'saude', cols)
    c = S.Cenario(M, info, 'cancelados')
    chave = pd.MultiIndex.from_frame(info[['uf', 'nivel']])
    bb = b[b.corte.eq(corte)].set_index(['origem', 'grupo', 'uf', 'nivel'])
    uf = pd.factorize(info.uf, sort=True)[0]
    dados = []
    for t in S.ORIGENS:
        prev = {g: bb.loc[(meses[t], g)].modelo.reindex(chave).values for g in S.GRUPOS}
        regra = {g: bb.loc[(meses[t], g)].regra.reindex(chave).values for g in S.GRUPOS}
        m = c.valido('Hapvida', t) & c.valido('Demais', t) & c.treina
        y = c.escore(t, {g: c.real(g, t) for g in S.GRUPOS})[m] > 0
        sc = {'modelo': c.escore(t, prev)[m], 'regra': c.escore(t, regra)[m], 'persistencia': c.persistencia(t)[m]}
        sc['invertida'] = -sc['persistencia']
        dados.append((t, y, sc, uf[m]))
        for k, s in sc.items():
            celulas.append({'corte': corte, 'origem': meses[t], 'metodo': k, 'auc': roc_auc_score(y, s),
                            'top10': top10(y, s), 'vermelhas': y.mean(), 'n': len(y)})
    auc = {k: np.array([roc_auc_score(y, s[k]) for _, y, s, _ in dados]) for k in dados[0][2]}
    # conferência: a nota do modelo e a da regra refeitas aqui têm de bater com o placar oficial
    assert abs(auc['modelo'].mean() - placar.loc[corte, 'auc_modelo']) < 1e-9, corte
    assert abs(auc['regra'].mean() - placar.loc[corte, 'auc_regra']) < 1e-9, corte
    assert abs(auc['persistencia'].mean() - placar.loc[corte, 'auc_persistencia']) < 1e-9, corte
    # reamostragem das UFs, como no protocolo (1.000 vezes)
    ufs = np.unique(np.concatenate([u for *_, u in dados]))
    dif = []
    for _ in range(1000):
        peso = np.bincount(rng.choice(ufs, len(ufs)), minlength=uf.max() + 1)
        um = []
        for _, y, s, u in dados:
            w = peso[u]
            ok = w > 0
            if 0 < y[ok].sum() < ok.sum():
                um.append(roc_auc_score(y[ok], s['modelo'][ok], sample_weight=w[ok])
                          - roc_auc_score(y[ok], s['invertida'][ok], sample_weight=w[ok]))
        dif.append(np.mean(um))
    dif = np.array(dif)
    dd = auc['modelo'] - auc['invertida']
    ic = np.percentile(dif, [2.5, 97.5])
    linhas.append({'corte': corte, 'auc_modelo': auc['modelo'].mean(), 'auc_invertida': auc['invertida'].mean(),
                   'auc_regra': auc['regra'].mean(), 'dif': dd.mean(), 'ic_inf': ic[0], 'ic_sup': ic[1],
                   'p_bilateral': min(1, 2 * min((dif - dif.mean() >= abs(dd.mean())).mean(),
                                                (dif - dif.mean() <= -abs(dd.mean())).mean()) + 2 / 1001),
                   'origens_modelo_melhor': int((dd > 0).sum()), 'ultima': dd[-1],
                   'top10_modelo': np.mean([top10(y, s['modelo']) for _, y, s, _ in dados]),
                   'top10_invertida': np.mean([top10(y, s['invertida']) for _, y, s, _ in dados]),
                   'vermelhas': np.mean([y.mean() for _, y, _, _ in dados]),
                   'corr_escores': np.mean([spearmanr(s['modelo'], s['invertida'])[0] for _, _, s, _ in dados])})
    print('ok', corte, flush=True)
T1 = pd.DataFrame(linhas)
T1.to_csv(f'{OUT}/modelo_x_invertida.csv', index=False, encoding='utf-8-sig')
pd.DataFrame(celulas).to_csv(f'{OUT}/modelo_x_invertida_por_origem.csv', index=False, encoding='utf-8-sig')
print(T1.round(3).to_string(index=False))

# ---------------------------------------------------------------- 2. séries mensais
print('\n## 2. Séries mensais de médico-hospitalar (por 100 vínculos do mês anterior), Brasil e Fortaleza')
x = d[d.cobertura.eq('saude') & d.uf.ne('XX')]
LOCAIS = {'Brasil': x, 'Fortaleza': x[x.uf.eq('CE') & x.local.eq('Fortaleza')]}
serie, diag = [], []
for nome, z in LOCAIS.items():
    for g in ('Hapvida', 'Demais'):
        y = z[z.grupo.eq(g)].groupby('mes')[['ativos', 'aderidos_org', 'cancelados_org']].sum()
        for v, rot in (('cancelados_org', 'saida'), ('aderidos_org', 'entrada')):
            taxa = (y[v] / y.ativos.shift(1) * 100).iloc[1:]
            r = STL(taxa.values, period=12, robust=True).fit()
            ft = max(0, 1 - np.var(r.resid) / np.var(r.trend + r.resid))
            fs = max(0, 1 - np.var(r.resid) / np.var(r.seasonal + r.resid))
            saz = pd.Series(r.seasonal, index=[m[5:] for m in taxa.index]).groupby(level=0).mean()
            dif1 = np.diff(taxa.values)
            a = acf(taxa.values, nlags=12)
            diag.append({'local': nome, 'grupo': g, 'taxa': rot, 'media': taxa.mean(),
                         'tendencia_2024_09': r.trend[taxa.index.get_loc('2024-09')], 'tendencia_2026_09': r.trend[-1],
                         'forca_tendencia': ft, 'forca_sazonal': fs, 'mes_pico': saz.idxmax(), 'pico': saz.max(),
                         'mes_vale': saz.idxmin(), 'vale': saz.min(),
                         'adf_p_nivel': adfuller(taxa.values, autolag='AIC')[1],
                         'kpss_p_nivel': kpss(taxa.values, regression='c', nlags='auto')[1],
                         'adf_p_dif': adfuller(dif1, autolag='AIC')[1],
                         'acf1': a[1], 'acf12': a[12],
                         'ljungbox_p12': acorr_ljungbox(taxa.values, lags=[12]).lb_pvalue.iloc[0]})
            serie.append(pd.DataFrame({'local': nome, 'grupo': g, 'taxa': rot, 'mes': taxa.index, 'valor': taxa.values,
                                       'tendencia': r.trend, 'sazonal': r.seasonal, 'resto': r.resid}))
D2 = pd.DataFrame(diag)
D2.to_csv(f'{OUT}/series_diagnostico.csv', index=False, encoding='utf-8-sig')
pd.concat(serie).to_csv(f'{OUT}/series_stl.csv', index=False, encoding='utf-8-sig')
print(D2.round(3).to_string(index=False))

# ---------------------------------------------------------------- 3. reversão nas células
print('\n## 3. Variação da taxa de saída da Hapvida num ano contra a do ano seguinte (células idade x vínculo)')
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
REV = pd.concat(rev)
REV['tamanho'] = pd.qcut(REV.ativos, 4, labels=['menores', '2º quartil', '3º quartil', 'maiores'])
out = []
for (g, tam), z in REV.groupby(['grupo', 'tamanho'], observed=True):
    out.append({'grupo': g, 'tamanho': tam, 'casos': len(z), 'ativos_mediana': z.ativos.median(),
                'spearman': spearmanr(z.antes, z.depois)[0],
                'inclinacao': np.polyfit(z.antes, z.depois, 1)[0]})
for g, z in REV.groupby('grupo'):
    out.append({'grupo': g, 'tamanho': 'todas', 'casos': len(z), 'ativos_mediana': z.ativos.median(),
                'spearman': spearmanr(z.antes, z.depois)[0], 'inclinacao': np.polyfit(z.antes, z.depois, 1)[0]})
D3 = pd.DataFrame(out)
D3.to_csv(f'{OUT}/reversao_celulas.csv', index=False, encoding='utf-8-sig')
print(D3.round(3).to_string(index=False))
