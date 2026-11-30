"""Confere a cópia local (E:/dados_ans/2026-11-05) contra tudo o que já tinha sido coletado antes."""
import glob
import json
import os
import sys

import pandas as pd
import pyarrow.dataset as ds

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'E:/projeto_integrador/projeto_hapvida/src')
from comum import GRUPO  # noqa: E402

R = 'E:/dados_ans/2026-11-05/'
A = 'E:/projeto_integrador/projeto_ans/data/'
HAP = 'E:/projeto_integrador/projeto_hapvida/dados/'
Q = ['QT_BENEFICIARIO_ATIVO', 'QT_BENEFICIARIO_ADERIDO', 'QT_BENEFICIARIO_CANCELADO']
q = ['ativos', 'aderidos', 'cancelados']


def dif(a, b):
    i = a.index.union(b.index)
    return int((a.reindex(i, fill_value=0) - b.reindex(i, fill_value=0)).abs().values.sum())


man = pd.read_csv(R + 'manifesto.csv')
print('arquivos', len(man), '| convertidos', int(man.linhas.notna().sum()), '| datas da ANS',
      sorted(man.last_modified.str[5:16].unique()), '| GB', round(man.bytes.sum() / 1e9, 2),
      '| linhas', int(man.linhas.sum()))
ruins = []
for mes in sorted(os.listdir(R + 'parquet')):
    ctl = glob.glob(f'{R}controle/{mes}/*.json')
    if len(ctl) < 28 or any('linhas' not in json.load(open(c, encoding='utf-8')) for c in ctl):
        print(mes, 'incompleto, pulado')
        continue
    t = ds.dataset(R + 'parquet/' + mes, format='parquet')
    meta = json.load(open(f'{A}metadados/{mes}.json', encoding='utf-8'))['linhas']
    r = {'linhas': t.count_rows() - meta}
    n = t.to_table(columns=['SG_UF', 'CD_OPERADORA', 'COBERTURA_ASSIST_PLAN', 'DE_CONTRATACAO_PLANO',
                            'DE_FAIXA_ETARIA_REAJ', 'MODALIDADE_OPERADORA'] + Q).to_pandas()
    a = pd.read_parquet(f'{A}agregado/operadora/{mes}.parquet')
    k = ['SG_UF', 'CD_OPERADORA', 'COBERTURA_ASSIST_PLAN', 'DE_CONTRATACAO_PLANO']
    r['operadora'] = dif(a.groupby(k)[Q].sum(), n.groupby(k)[Q].sum())
    f = pd.read_parquet(f'{A}agregado_faixa/operadora_faixa/{mes}.parquet')
    k2 = k[:2] + ['DE_CONTRATACAO_PLANO', 'DE_FAIXA_ETARIA_REAJ']
    r['faixa'] = dif(f.groupby(k2)[Q].sum(), n[n.COBERTURA_ASSIST_PLAN.str.startswith('M')].groupby(k2)[Q].sum())
    det = f'{R}derivados/detalhe/{mes}.parquet'
    if os.path.exists(det):
        d = pd.read_parquet(det)
        d['grupo'] = d.registro.isin(GRUPO).map({True: 'Hapvida', False: 'Demais'})
        kk = ['mes', 'uf', 'grupo', 'cobertura', 'contratacao', 'faixa']
        r['detalhe'] = dif(d.groupby(['uf'])[q].sum(), n.groupby('SG_UF')[Q].sum().set_axis(q, axis=1).rename_axis('uf'))
        for pasta, s in (('ans_grupo_mercado', d), ('ans_fortaleza', d[d.local.eq('Fortaleza')])):
            p = f'{HAP}{pasta}/{mes}.parquet'
            if os.path.exists(p):
                r[pasta] = dif(pd.read_parquet(p).groupby(kk)[q].sum(), s.groupby(kk)[q].sum())
    if any(r.values()):
        ruins.append((mes, r))
    print(mes, r, flush=True)
print('MESES COM DIFERENÇA:', ruins if ruins else 'nenhum')
