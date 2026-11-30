"""Rodada 2 do risco de cancelamento (doc 30). Não alterar depois do registro do hash.

Uso: python -I rodada2_risco.py CUBO.parquet RESULTADO_RODADA1 PASTA_SAIDA [--fumaca]
Com --fumaca, roda nas origens 37 a 39 (fora do teste) e não imprime nem grava nenhuma nota.
"""
import argparse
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seis_cenarios as S  # noqa: E402

INICIO2, CLIP, B2, VENCER = 24, 0.5, 2000, 9
FUMACA = [37, 38, 39]
METODOS = ['M2', 'M2_ridge', 'M2_xgb', 'M1', 'M1_ridge', 'M1_xgb', 'invertida', 'persistencia', 'regra']
PRINCIPAL = ('M2', 'invertida')
SECUNDARIAS = [('M1', 'invertida'), ('M2', 'M1'), ('M2', 'regra')]


def arvore():
    return XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                        reg_lambda=5, random_state=42, n_jobs=2)


def m1_componentes(c, t):
    """Refaz Cenario.modelo (rodada 1) com as mesmas sementes e devolve ridge, XGBoost e a média, por grupo."""
    X, y, w = [], [], []
    for s in range(S.INICIO, t - S.H + 1):
        for g in S.GRUPOS:
            m, b = c.valido(g, s) & c.treina, c.base(g, s)
            X.append(c.atributos(g, s)[m])
            y.append(np.log((c.real(g, s)[m] + 10) / (b[m] + 10)).clip(-1, 1))
            w.append(np.sqrt(b[m]))
    X, y, w = np.vstack(X), np.concatenate(y), np.concatenate(w)
    w = w / w.mean()
    esc = StandardScaler().fit(X)
    ridge = Ridge(alpha=10).fit(esc.transform(X), y, sample_weight=w)
    arv = arvore().fit(X, y, sample_weight=w)
    out = {k: {} for k in ('M1', 'M1_ridge', 'M1_xgb')}
    for g in S.GRUPOS:
        Z = c.atributos(g, t)
        pr, px = ridge.predict(esc.transform(Z)), arv.predict(Z)
        for k, p in (('M1', (pr + px) / 2), ('M1_ridge', pr), ('M1_xgb', px)):
            out[k][g] = np.maximum((c.base(g, t) + 10) * np.exp(np.clip(p, -1, 1)) - 10, 0)
    return out


def taxas(c, g, t):
    q = c.M[g]['ativos']
    r1 = c.base(g, t) / q[t - S.H].clip(100)
    r0 = c.base(g, t - S.H) / q[t - 2 * S.H].clip(100)
    return r1, r1 - r0


def atributos2(c, t):
    rh, dh = taxas(c, 'Hapvida', t)
    rm, dm = taxas(c, 'Demais', t)
    extra = np.column_stack([rh, rm, rh - rm, dh, dm, dh - dm, c.persistencia(t)])
    return np.clip(np.nan_to_num(np.column_stack([c.atributos('Hapvida', t), extra])), -20, 20)


def m2(c, t):
    X, y = [], []
    for s in range(INICIO2, t - S.H + 1):
        m = c.valido('Hapvida', s) & c.valido('Demais', s) & c.treina
        X.append(atributos2(c, s)[m])
        y.append(c.escore(s, {g: c.real(g, s) for g in S.GRUPOS})[m].clip(-CLIP, CLIP))
    X, y = np.vstack(X), np.concatenate(y)
    esc = StandardScaler().fit(X)
    ridge = Ridge(alpha=10).fit(esc.transform(X), y)
    arv = arvore().fit(X, y)
    Z = atributos2(c, t)
    pr, px = ridge.predict(esc.transform(Z)), arv.predict(Z)
    return {'M2': (pr + px) / 2, 'M2_ridge': pr, 'M2_xgb': px}


def top10(y, s):
    return y[np.argsort(-s, kind='stable')[:10]].mean()


def trabalho(args):
    cubo, rodada1, corte, colunas, fumaca, semente = args
    d = pd.read_parquet(cubo)
    M, info, meses = S.matrizes(d, 'saude', colunas)
    c = S.Cenario(M, info, 'cancelados')
    uf = pd.factorize(info.uf, sort=True)[0]
    chave = pd.MultiIndex.from_frame(info[['uf', 'nivel']])
    if not fumaca:
        bt = pd.read_parquet(f'{rodada1}/backtest.parquet')
        bt = bt[bt.cobertura.eq('saude') & bt.medida.eq('cancelados') & bt.corte.eq(corte)]
        bt = bt.set_index(['origem', 'grupo', 'uf', 'nivel'])
    dados, celulas, checagem = [], [], []
    for t in (FUMACA if fumaca else S.ORIGENS):
        m = c.valido('Hapvida', t) & c.valido('Demais', t) & c.treina
        real = c.escore(t, {g: c.real(g, t) for g in S.GRUPOS})
        y = real[m] > 0
        p1 = m1_componentes(c, t)
        sc = {k: c.escore(t, p1[k])[m] for k in p1}
        sc.update({k: v[m] for k, v in m2(c, t).items()})
        sc['persistencia'] = c.persistencia(t)[m]
        sc['invertida'] = -sc['persistencia']
        if fumaca:
            print('fumaça ok', corte, t, 'células', int(m.sum()), 'atributos M2', atributos2(c, t).shape, flush=True)
            continue
        gravado = {g: bt.loc[(meses[t], g)].modelo.reindex(chave).values for g in S.GRUPOS}
        regra = {g: bt.loc[(meses[t], g)].regra.reindex(chave).values for g in S.GRUPOS}
        sc['regra'] = c.escore(t, regra)[m]
        checagem.append({'corte': corte, 'origem': meses[t],
                         'auc_gravado': roc_auc_score(y, c.escore(t, gravado)[m]),
                         'auc_refeito': roc_auc_score(y, sc['M1'])})
        dados.append((t, y, sc, uf[m]))
        celulas.append(info[m].assign(corte=corte, origem=meses[t], vermelha=y, escore_real=real[m],
                                      **{f'escore_{k}': v for k, v in sc.items()}))
    if fumaca:
        return None
    ch = pd.DataFrame(checagem)
    dif = (ch.auc_gravado - ch.auc_refeito).abs().groupby(ch.corte).mean().max()
    if dif > 0.001:
        raise SystemExit(f'M1 refeito não bate com a rodada 1 em {corte}: {dif:.5f}')
    # notas por origem
    por_origem = [{'corte': corte, 'origem': meses[t], 'metodo': k, 'auc': roc_auc_score(y, s[k]), 'top10': top10(y, s[k]),
                   'vermelhas': y.mean(), 'celulas': len(y)} for t, y, s, _ in dados for k in METODOS]
    # reamostragem conjunta das UFs
    rng = np.random.default_rng(semente)
    ufs = np.unique(np.concatenate([u for *_, u in dados]))
    usados = sorted({k for par in [PRINCIPAL] + SECUNDARIAS for k in par})
    boot = {k: [] for k in usados}
    for _ in range(B2):
        peso = np.bincount(rng.choice(ufs, len(ufs)), minlength=uf.max() + 1)
        um = {k: [] for k in usados}
        for _, y, s, u in dados:
            w = peso[u]
            ok = w > 0
            if 0 < y[ok].sum() < ok.sum():
                for k in usados:
                    um[k].append(roc_auc_score(y[ok], s[k][ok], sample_weight=w[ok]))
        for k in usados:
            boot[k].append(np.mean(um[k]))
    boot = {k: np.array(v) for k, v in boot.items()}
    auc = {k: np.array([roc_auc_score(y, s[k]) for _, y, s, _ in dados]) for k in METODOS}
    linha = {'corte': corte, 'origens': len(dados), 'vermelhas': np.mean([y.mean() for _, y, _, _ in dados]),
             'celulas_media': np.mean([len(y) for _, y, _, _ in dados])}
    for k in METODOS:
        linha[f'auc_{k}'] = auc[k].mean()
        linha[f'top10_{k}'] = np.mean([top10(y, s[k]) for _, y, s, _ in dados])
    for a, b in [PRINCIPAL] + SECUNDARIAS:
        rot = f'{a}_x_{b}'
        dd, x = auc[a] - auc[b], boot[a] - boot[b]
        ic = np.percentile(x, [2.5, 97.5])
        linha.update({f'{rot}_ganho': dd.mean(), f'{rot}_ic_inf': ic[0], f'{rot}_ic_sup': ic[1],
                      f'{rot}_p': (1 + (x - x.mean() >= dd.mean()).sum()) / (len(x) + 1),
                      f'{rot}_datas': int((dd > 0).sum()), f'{rot}_ultima': dd[-1]})
    # previsão para 09/2027 (todas as células, inclusive Fortaleza)
    fim = c.T - 1
    p1 = m1_componentes(c, fim)
    prev = info.assign(corte=corte, origem=meses[fim], valido=c.valido('Hapvida', fim) & c.valido('Demais', fim),
                       escore_M1=c.escore(fim, p1['M1']), escore_persistencia=c.persistencia(fim),
                       **{f'escore_{k}': v for k, v in m2(c, fim).items()})
    prev['escore_invertida'] = -prev.escore_persistencia
    print('ok', corte, flush=True)
    return linha, por_origem, pd.concat(celulas), ch, prev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cubo')
    ap.add_argument('rodada1')
    ap.add_argument('saida')
    ap.add_argument('--fumaca', action='store_true')
    op = ap.parse_args()
    jobs = [(op.cubo, op.rodada1, corte, cols, op.fumaca, 300 + i) for i, (corte, cols) in enumerate(S.CORTES.items())]
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(trabalho, jobs))
    if op.fumaca:
        print('teste de fumaça concluído; nenhuma nota calculada')
        return
    os.makedirs(op.saida, exist_ok=True)
    placar = pd.DataFrame([r[0] for r in res])
    rot = f'{PRINCIPAL[0]}_x_{PRINCIPAL[1]}'
    placar[f'{rot}_p_holm'] = S.holm(placar[f'{rot}_p'])
    placar['veredito'] = np.where((placar[f'{rot}_ganho'] > 0) & (placar[f'{rot}_ic_inf'] > 0)
                                  & (placar[f'{rot}_p_holm'] < 0.05) & (placar[f'{rot}_datas'] >= VENCER)
                                  & (placar[f'{rot}_ultima'] >= 0), 'M2 vence a regra invertida', 'não vence')
    placar.to_csv(f'{op.saida}/placar_rodada2.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(sum((r[1] for r in res), [])).to_csv(f'{op.saida}/por_origem_rodada2.csv', index=False,
                                                      encoding='utf-8-sig')
    pd.concat(r[2] for r in res).to_parquet(f'{op.saida}/celulas_rodada2.parquet', index=False)
    pd.concat(r[3] for r in res).to_csv(f'{op.saida}/checagem_m1.csv', index=False, encoding='utf-8-sig')
    pd.concat(r[4] for r in res).to_parquet(f'{op.saida}/previsao_2027_rodada2.parquet', index=False)
    print(placar[['corte', 'auc_M2', 'auc_invertida', 'auc_M1', f'{rot}_ganho', f'{rot}_ic_inf', f'{rot}_p_holm',
                  f'{rot}_datas', f'{rot}_ultima', 'veredito']].round(3).to_string(index=False))


if __name__ == '__main__':
    main()
