"""Implementa o doc 24 com o adendo do doc 25 (cruzamentos). Não alterar depois do registro do hash.

Uso: python -I seis_cenarios.py CUBO.parquet PASTA_SAIDA [--cobs ...] [--cortes ...] [--medidas ...]
(os filtros servem só para depurar; o resultado oficial roda sem eles)
"""
import argparse
import itertools
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

warnings.simplefilter('ignore')
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

H, INICIO, ORIGENS, MIN_ATIVOS, MIN_FLUXO, MARGEM = 12, 23, list(range(40, 53)), 1000, 100, 0.01
GRUPOS = ('Hapvida', 'Demais')
COBS = ('saude', 'odonto')
MEDIDAS = ('ativos', 'aderidos', 'cancelados')
DIM = {'contratacao': 'contratacao', 'idade': 'faixa', 'vinculo': 'vinculo'}
CORTES = {'UF': ()}
for k in (1, 2, 3):
    for combo in itertools.combinations(DIM, k):
        CORTES[' x '.join(combo)] = tuple(DIM[c] for c in combo)
FORA = ('outros', 'nao informada', 'nao informado')
VENCER = 9  # das 13 origens
B = 4000
PROCESSOS = 8


def matrizes(d, cob, colunas):
    """{grupo: {variável: T x células}}, com as células na mesma ordem nos dois grupos. Fortaleza entra como 'FOR'."""
    d = d[d.cobertura.eq(cob) & d.uf.ne('XX')]
    for c in colunas:
        d = d[~d[c].isin(FORA)]
    if not colunas:
        d = d.assign(nivel='total')
    elif len(colunas) == 1:
        d = d.assign(nivel=d[colunas[0]].astype(str))
    else:
        d = d.assign(nivel=d[colunas[0]].astype(str).str.cat(d[list(colunas[1:])].astype(str), sep='|'))
    d = pd.concat([d, d[d.local.eq('Fortaleza')].assign(uf='FOR')])
    meses, ufs, niveis = [sorted(d[c].unique()) for c in ('mes', 'uf', 'nivel')]
    cel = pd.MultiIndex.from_product([ufs, niveis], names=['uf', 'nivel'])
    variaveis = ['ativos', 'aderidos', 'cancelados', 'aderidos_org', 'cancelados_org']
    M = {}
    for g in GRUPOS:
        s = d[d.grupo.eq(g)].groupby(['mes', 'uf', 'nivel'])[variaveis].sum()
        M[g] = {v: s[v].unstack(['uf', 'nivel']).reindex(index=meses, columns=cel).fillna(0).values.astype(float)
                for v in variaveis}
    info = cel.to_frame(index=False)
    for i, c in enumerate(colunas):
        info[c] = info.nivel.str.split('|').str[i]
    return M, info, meses


class Cenario:
    def __init__(self, M, info, medida, sufixo='_org'):
        self.M, self.info, self.medida, self.suf = M, info, medida, sufixo
        self.estoque = medida == 'ativos'
        self.col = 'ativos' if self.estoque else medida + sufixo
        self.treina = info.uf.ne('FOR').values
        self.niv = pd.factorize(info.nivel, sort=True)[0]
        self.T = len(M[GRUPOS[0]]['ativos'])
        self.cache = {}

    def soma(self, g, t, v=None, k=H):
        return self.M[g][v or self.col][t - k + 1:t + 1].sum(0)

    def base(self, g, t):
        return self.M[g][self.col][t] if self.estoque else self.soma(g, t)

    def real(self, g, t):
        return self.base(g, t + H)

    def valido(self, g, t):
        ok = self.M[g]['ativos'][t] >= MIN_ATIVOS
        return ok if self.estoque else ok & (self.base(g, t) >= MIN_FLUXO)

    def por_nivel(self, x):
        return np.bincount(self.niv, np.where(self.treina, x, 0), minlength=self.niv.max() + 1)[self.niv]

    def regras(self, g, t):
        if (g, t) not in self.cache:
            b, v, q = self.base(g, t), self.M[g][self.col], self.M[g]['ativos']
            ant = self.base(g, t - H)
            nac = b * (self.por_nivel(b) / self.por_nivel(ant).clip(1)).clip(.5, 2)
            if self.estoque:
                r = {'repetir': b, 'tendencia': b + (b - ant), 'meia tendencia': b + (b - ant) / 2,
                     'mediana mensal': b + H * np.median(np.diff(v[t - H:t + 1], axis=0), 0),
                     'ultimos 6 meses': b + 2 * (b - v[t - 6]), 'taxa do Brasil': nac}
            else:
                razao = np.where(ant > 0, b / np.maximum(ant, 1), 1).clip(.5, 2)
                r = {'repetir': b, 'tendencia': b * razao, 'meia tendencia': b * np.sqrt(razao),
                     'mediana mensal': H * np.median(v[t - H + 1:t + 1], 0),
                     'ultimos 6 meses': 2 * self.soma(g, t, k=6), 'ultimos 3 meses': 4 * self.soma(g, t, k=3),
                     'taxa constante': b / q[t - H:t].mean(0).clip(1) * q[t], 'taxa do Brasil': nac,
                     'taxa media do Brasil': q[t] * self.por_nivel(b) / self.por_nivel(q[t - H:t].mean(0)).clip(1)}
            self.cache[g, t] = {k: np.maximum(x, 0) for k, x in r.items()}
        return self.cache[g, t]

    def regra(self, g, t):
        erro = {}
        for s in range(INICIO, t - H + 1):
            m, y = self.valido(g, s) & self.treina, self.real(g, s)
            for k, p in self.regras(g, s).items():
                erro[k] = erro.get(k, 0) + np.abs(p - y)[m].sum() / max(y[m].sum(), 1)
        k = min(erro, key=erro.get)
        return k, self.regras(g, t)[k]

    def atributos(self, g, t):
        outro = GRUPOS[1 - GRUPOS.index(g)]
        L = []
        for x in (g, outro):
            b, q0 = self.base(x, t), self.M[x]['ativos'][t - H].clip(100)
            L += [np.log((p + 10) / (b + 10)) for k, p in self.regras(x, t).items() if k != 'repetir']
            ent, sai = [self.soma(x, t, v + self.suf) / q0 for v in ('aderidos', 'cancelados')]
            L += [ent, sai, ent - sai]
        q, qo = self.M[g]['ativos'][t], self.M[outro]['ativos'][t]
        L += [np.log1p(q), q / (q + qo).clip(1), np.full(len(q), float(g == 'Hapvida'))]
        L += list(np.eye(self.niv.max() + 1)[self.niv].T)
        return np.clip(np.nan_to_num(np.column_stack(L)), -20, 20)

    def modelo(self, t):
        X, y, w = [], [], []
        for s in range(INICIO, t - H + 1):
            for g in GRUPOS:
                m, b = self.valido(g, s) & self.treina, self.base(g, s)
                X.append(self.atributos(g, s)[m])
                y.append(np.log((self.real(g, s)[m] + 10) / (b[m] + 10)).clip(-1, 1))
                w.append(np.sqrt(b[m]))
        X, y, w = np.vstack(X), np.concatenate(y), np.concatenate(w)
        w = w / w.mean()
        esc = StandardScaler().fit(X)
        ridge = Ridge(alpha=10).fit(esc.transform(X), y, sample_weight=w)
        arv = XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                           reg_lambda=5, random_state=42, n_jobs=2).fit(X, y, sample_weight=w)
        saida = {}
        for g in GRUPOS:
            Z = self.atributos(g, t)
            p = ((ridge.predict(esc.transform(Z)) + arv.predict(Z)) / 2).clip(-1, 1)
            saida[g] = np.maximum((self.base(g, t) + 10) * np.exp(p) - 10, 0)
        return saida

    def escore(self, t, prox):
        """Maior que zero = vermelho. `prox` traz o valor de t+12 por grupo (real ou previsto)."""
        d = {}
        for g in GRUPOS:
            q, b = self.M[g]['ativos'], self.base(g, t)
            d[g] = (prox[g] / q[t].clip(100) - 1 if self.estoque
                    else prox[g] / q[t].clip(100) - b / q[t - H].clip(100))
        sinal = 1 if self.medida == 'cancelados' else -1
        h, m = sinal * d['Hapvida'], sinal * d['Demais']
        return np.minimum(h, h - m - MARGEM)

    def persistencia(self, t):
        """O escore de risco que de fato ocorreu nos 12 meses até t."""
        return self.escore(t - H, {g: self.base(g, t) for g in GRUPOS})


def prever(c, origens=ORIGENS):
    P = {}
    for t in origens:
        mod = c.modelo(t)
        P[t] = {}
        for g in GRUPOS:
            nome, reg = c.regra(g, t)
            P[t][g] = {'acaso': c.base(g, t), 'regra': reg, 'modelo': mod[g], 'nome': nome}
    return P


def comparar_erro(Ea, Eb, uf, rng):
    """A contra B. Ea e Eb: origens x células, erros absolutos."""
    nu = uf.max() + 1
    a, b = [np.bincount(uf, e.sum(0), minlength=nu) for e in (Ea, Eb)]
    tem = np.bincount(uf, minlength=nu) > 0
    a, b = a[tem], b[tem]
    q = rng.integers(0, len(a), (B, len(a)))
    ic = np.percentile(1 - a[q].sum(1) / b[q].sum(1).clip(1e-9), [2.5, 97.5])
    d = b - a
    s = rng.choice([-1., 1.], (20000, len(d)))
    return {'ganho': 1 - a.sum() / max(b.sum(), 1e-9), 'ic_inf': ic[0], 'ic_sup': ic[1],
            'p': (1 + (s @ d >= d.sum()).sum()) / 20001, 'datas': int((Ea.sum(1) < Eb.sum(1)).sum()),
            'ultima': 1 - Ea[-1].sum() / max(Eb[-1].sum(), 1e-9)}


def avaliar_numero(E, Y, uf, rng):
    r = {f'wape_{k}': e.sum() / max(Y.sum(), 1e-9) * 100 for k, e in E.items()}
    for a, b, rot in (('modelo', 'acaso', 'ma'), ('modelo', 'regra', 'mr'), ('regra', 'acaso', 'ra')):
        r.update({f'{rot}_{k}': v for k, v in comparar_erro(E[a], E[b], uf, rng).items()})
    return r


def avaliar_risco(c, P, rng):
    uf = pd.factorize(c.info.uf, sort=True)[0]
    fs = ('modelo', 'regra', 'persistencia')
    dados = []
    for t in P:
        m = c.valido('Hapvida', t) & c.valido('Demais', t) & c.treina
        y = c.escore(t, {g: c.real(g, t) for g in GRUPOS})[m] > 0
        if 0 < y.sum() < len(y):
            S = {k: c.escore(t, {g: P[t][g][k] for g in GRUPOS})[m] for k in fs[:2]}
            S['persistencia'] = c.persistencia(t)[m]
            dados.append((t, y, S, uf[m]))
    if len(dados) < VENCER:
        return {'origens': len(dados)}
    auc = {k: np.array([roc_auc_score(y, S[k]) for _, y, S, _ in dados]) for k in fs}
    r = {'origens': len(dados), 'vermelhos': np.mean([y.mean() for _, y, _, _ in dados])}
    for k in fs:
        r[f'auc_{k}'] = auc[k].mean()
        r[f'top10_{k}'] = np.mean([y[np.argsort(-S[k], kind='stable')[:10]].mean() for _, y, S, _ in dados])
    ufs = np.unique(uf[c.treina])
    am = {k: [] for k in fs}
    for _ in range(1000):
        peso = np.bincount(rng.choice(ufs, len(ufs)), minlength=uf.max() + 1)
        um = {k: [] for k in fs}
        for _, y, S, u in dados:
            w = peso[u]
            ok = w > 0
            if 0 < y[ok].sum() < ok.sum():
                for k in fs:
                    um[k].append(roc_auc_score(y[ok], S[k][ok], sample_weight=w[ok]))
        if um['modelo']:
            for k in fs:
                am[k].append(np.mean(um[k]))
    am = {k: np.array(v) for k, v in am.items()}
    for rot, a, b in (('ma', 'modelo', None), ('mr', 'modelo', 'regra'), ('ra', 'regra', None)):
        d = auc[a] - (auc[b] if b else .5)
        x = am[a] - (am[b] if b else .5)
        ic = np.percentile(x, [2.5, 97.5])
        # p do bootstrap centrado na hipótese de diferença zero
        p = (1 + (x - x.mean() >= d.mean()).sum()) / (len(x) + 1)
        r.update({f'{rot}_ganho': d.mean(), f'{rot}_ic_inf': ic[0], f'{rot}_ic_sup': ic[1], f'{rot}_p': p,
                  f'{rot}_datas': int((d > 0).sum()), f'{rot}_ultima': d[-1]})
    return r


def holm(p):
    p = np.nan_to_num(np.asarray(p, float), nan=1.0)
    o = np.argsort(p)
    aj = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o]).clip(max=1)
    saida = np.empty(len(p))
    saida[o] = aj
    return saida


def vereditos(linhas):
    d = pd.DataFrame(linhas)
    v = {}
    for rot in ('ma', 'mr', 'ra'):
        for k in ('ganho', 'ic_inf', 'ic_sup', 'p', 'datas', 'ultima'):
            if f'{rot}_{k}' not in d:
                d[f'{rot}_{k}'] = np.nan
        d[f'{rot}_p_holm'] = holm(d[f'{rot}_p'])
        v[rot] = ((d[f'{rot}_ganho'] > 0) & (d[f'{rot}_ic_inf'] > 0) & (d[f'{rot}_p_holm'] < .05)
                  & (d[f'{rot}_datas'] >= VENCER) & (d[f'{rot}_ultima'] >= 0))
    d['veredito'] = np.select([v['ma'] & v['mr'], v['ma'], v['ra']],
                              ['MODELO JUSTIFICADO', 'MODELO ÚTIL', 'REGRA BASTA'], 'NÃO JUSTIFICA')
    return d


def avaliar_rdt(c, P, ident, rng):
    """Pareia cada célula de titulares com a de dependentes da mesma UF e das mesmas outras aberturas."""
    resto = [x for x in c.info.columns if x not in ('nivel', 'vinculo')]
    i = c.info.assign(i=np.arange(len(c.info)), treina=c.treina)
    par = i[i.vinculo.eq('titular') & i.treina].merge(i[i.vinculo.eq('dependente')], on=resto, suffixes=('_t', '_d'))
    tit, dep = par.i_t.values, par.i_d.values
    uf = pd.factorize(par.uf)[0]
    linhas = []
    for g in GRUPOS:
        E, Y = {k: [] for k in ('acaso', 'regra', 'modelo')}, []
        for t in P:
            y = c.real(g, t)
            ok = c.valido(g, t)[tit] & c.valido(g, t)[dep] & (y[tit] > 0)
            rr = np.where(ok, y[dep] / y[tit].clip(1), 0)
            for k in E:
                p = P[t][g][k]
                E[k].append(np.where(ok, np.abs(p[dep] / p[tit].clip(1) - rr) * y[tit], 0))
            Y.append(np.where(ok, y[dep], 0))
        linhas.append({**ident, 'grupo': g, **avaliar_numero({k: np.array(e) for k, e in E.items()}, np.array(Y), uf, rng)})
    return linhas


def trabalho(args):
    """Um processo por cobertura e recorte. Devolve as linhas; o veredito é dado depois, com todos juntos."""
    cubo, cob, corte, colunas, medidas, semente = args
    d = pd.read_parquet(cubo)
    rng = np.random.default_rng(semente)
    num, sens, risco, rdt, prev, historico = [], [], [], [], [], []
    if True:
        if True:
            M, info, meses = matrizes(d, cob, colunas)
            assert len(meses) == 65, len(meses)
            for med in medidas:
                for suf in ('_org', '') if med != 'ativos' else ('_org',):
                    c = Cenario(M, info, med, suf)
                    P = prever(c)
                    ident = {'cobertura': cob, 'medida': med, 'corte': corte}
                    uf = pd.factorize(info.uf[c.treina])[0]
                    for g in GRUPOS:
                        val = np.array([c.valido(g, t) for t in P])[:, c.treina]
                        Y = np.array([c.real(g, t) for t in P])[:, c.treina] * val
                        E = {k: np.abs(np.array([P[t][g][k] for t in P])[:, c.treina] * val - Y)
                             for k in ('acaso', 'regra', 'modelo')}
                        r = {**ident, 'grupo': g, **avaliar_numero(E, Y, uf, rng),
                             'regra_ultima': P[ORIGENS[-1]][g]['nome']}
                        (num if suf else sens).append(r)
                    if not suf:
                        continue
                    risco.append({**ident, **avaliar_risco(c, P, rng)})
                    if 'vinculo' in colunas:
                        rdt += avaliar_rdt(c, P, ident, rng)
                    for t in P:
                        for g in GRUPOS:
                            historico.append(info.assign(**ident, origem=meses[t], grupo=g, valido=c.valido(g, t),
                                                         real=c.real(g, t),
                                                         **{k: P[t][g][k] for k in ('acaso', 'regra', 'modelo')}))
                    fim = c.T - 1
                    F = prever(c, [fim])[fim]
                    esc = {k: c.escore(fim, {g: F[g][k] for g in GRUPOS}) for k in ('modelo', 'regra')}
                    for g in GRUPOS:
                        prev.append(info.assign(**ident, grupo=g, origem=meses[fim], valido=c.valido(g, fim),
                                                atual=F[g]['acaso'], regra=F[g]['regra'], modelo=F[g]['modelo'],
                                                nome_regra=F[g]['nome'], risco_modelo=esc['modelo'],
                                                risco_regra=esc['regra'], risco_observado=c.persistencia(fim)))
                print('ok', cob, corte, med, flush=True)
    return num, sens, risco, rdt, prev, historico


def rodar(cubo, saida, cobs=COBS, cortes=tuple(CORTES), medidas=MEDIDAS):
    os.makedirs(saida, exist_ok=True)
    jobs = [(cubo, cob, corte, CORTES[corte], medidas, 24 + i)
            for i, (cob, corte) in enumerate(itertools.product(cobs, cortes))]
    jobs.sort(key=lambda j: -len(j[3]))  # os recortes maiores primeiro
    with ProcessPoolExecutor(PROCESSOS) as ex:
        res = list(ex.map(trabalho, jobs))
    num, sens, risco, rdt, prev, historico = [sum((r[k] for r in res), []) for k in range(6)]
    for nome, linhas in (('numero', num), ('risco', risco), ('rdt', rdt), ('sensibilidade_bruto', sens)):
        vereditos(linhas).to_csv(f'{saida}/placar_{nome}.csv', index=False, encoding='utf-8-sig')
    pd.concat(prev).to_parquet(f'{saida}/previsao_2027.parquet', index=False)
    pd.concat(historico).to_parquet(f'{saida}/backtest.parquet', index=False)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cubo')
    ap.add_argument('saida')
    ap.add_argument('--cobs', nargs='*', default=list(COBS))
    ap.add_argument('--cortes', nargs='*', default=list(CORTES))
    ap.add_argument('--medidas', nargs='*', default=list(MEDIDAS))
    op = ap.parse_args()
    rodar(op.cubo, op.saida, tuple(op.cobs), tuple(op.cortes), tuple(op.medidas))
