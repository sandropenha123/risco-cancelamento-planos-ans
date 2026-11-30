"""Cubo dos seis cenários, feito só com a cópia local da ANS (src/baixar_base.py). Não acessa a internet.

1. detalhe/AAAAMM.parquet: mês x UF x local x registro x cobertura x contratação x idade x vínculo.
2. cubo.parquet: o mesmo sem registro (grupo x demais), com fluxos brutos e sem transferência de carteira.

Transferência de carteira, só com o passado e o próprio mês: em cada UF, cobertura e mês, um registro tem pico
quando passa de 3 vezes a mediana dos seus 12 meses anteriores e o excesso é de pelo menos 1.000 vínculos. O que
houver de pico de entrada e de saída ao mesmo tempo (o menor dos dois totais) é transferência: sai dos dois lados,
na proporção dos excessos. O saldo do Brasil não muda. Ativos nunca são alterados.
Uso: python -I src/cubo.py [--so-detalhe]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import FAIXAS, GRUPO, QTD  # noqa: E402

BASE = 'E:/dados_ans/2026-11-05'
SAIDA = f'{BASE}/derivados'
FORTALEZA = '230440'
PICO, EXCESSO = 3, 1000
CHAVES = ['mes', 'uf', 'local', 'registro', 'cobertura', 'contratacao', 'faixa', 'vinculo']


def completo(mes):
    controles = glob.glob(f'{BASE}/controle/{mes}/*.json')
    if len(controles) < 28:
        return False
    for c in controles:
        with open(c, encoding='utf-8') as f:
            if 'linhas' not in json.load(f):
                return False
    return True


def detalhar(mes):
    destino = f'{SAIDA}/detalhe/{mes}.parquet'
    if os.path.exists(destino) or not completo(mes):
        return
    cols = ['ID_CMPT_MOVEL', 'SG_UF', 'CD_MUNICIPIO', 'CD_OPERADORA', 'COBERTURA_ASSIST_PLAN', 'DE_CONTRATACAO_PLANO',
            'DE_FAIXA_ETARIA_REAJ', 'TIPO_VINCULO']
    partes = []
    for arq in sorted(glob.glob(f'{BASE}/parquet/{mes}/*.parquet')):
        t = ds.dataset(arq).to_table(columns=cols + list(QTD))
        ce = os.path.basename(arq) == 'CE.parquet'
        usar = cols if ce else [c for c in cols if c != 'CD_MUNICIPIO']
        d = t.group_by(usar).aggregate([(c, 'sum') for c in QTD]).to_pandas()
        cob, con, vin = [d[c].fillna('') for c in ('COBERTURA_ASSIST_PLAN', 'DE_CONTRATACAO_PLANO', 'TIPO_VINCULO')]
        simples = ~con.str.contains('+', regex=False)
        r = pd.DataFrame({
            'mes': d.ID_CMPT_MOVEL.str[:7],
            'uf': d.SG_UF,
            'local': np.where(d.CD_MUNICIPIO.eq(FORTALEZA), 'Fortaleza', 'resto') if ce else 'resto',
            'registro': d.CD_OPERADORA.str.zfill(6),
            'cobertura': np.select([cob.str.startswith('M'), cob.str.startswith('O')], ['saude', 'odonto'], 'outra'),
            'contratacao': np.select([simples & con.str.startswith('Individual'),
                                      simples & con.str.startswith('Coletivo Emp'),
                                      simples & con.str.startswith('Coletivo por')],
                                     ['individual', 'empresarial', 'adesao'], 'outros'),
            'faixa': d.DE_FAIXA_ETARIA_REAJ.where(d.DE_FAIXA_ETARIA_REAJ.isin(FAIXAS), 'nao informada'),
            'vinculo': np.select([vin.str.startswith('Titular'), vin.str.startswith('Dep')],
                                 ['titular', 'dependente'], 'nao informado'),
        })
        for origem, nome in QTD.items():
            r[nome] = d[f'{origem}_sum'].fillna(0).astype('int64')
        partes.append(r.groupby(CHAVES)[list(QTD.values())].sum().reset_index())
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    pd.concat(partes, ignore_index=True).to_parquet(destino + '.parcial', index=False)
    os.replace(destino + '.parcial', destino)
    print(f'{mes} detalhado', flush=True)


def fracoes_transferidas(arqs):
    """Fração de cada fluxo de um registro (mês x UF x cobertura) que é transferência de carteira."""
    k = ['uf', 'cobertura', 'registro']
    tot = pd.concat(pd.read_parquet(a, columns=['mes'] + k + ['aderidos', 'cancelados'])
                    .groupby(['mes'] + k)[['aderidos', 'cancelados']].sum() for a in arqs)
    exc, vol = {}, {}
    for nome in ('aderidos', 'cancelados'):
        v = tot[nome].unstack('mes').fillna(0)
        antes = v.T.shift(1).rolling(12, min_periods=3).median().T
        antes = antes.apply(lambda s: s.fillna(v.iloc[:, :12].median(axis=1)))
        e = v - antes
        exc[nome], vol[nome] = e.where(v.gt(PICO * antes) & e.ge(EXCESSO), 0), v
    somas = {n: e.groupby(level=['uf', 'cobertura']).sum() for n, e in exc.items()}
    par = np.minimum(somas['aderidos'], somas['cancelados'])
    saida = {}
    for nome, e in exc.items():
        parte = (par / somas[nome].where(somas[nome].gt(0))).fillna(0)
        idx = pd.MultiIndex.from_arrays([e.index.get_level_values('uf'), e.index.get_level_values('cobertura')])
        tirar = e.values * parte.reindex(idx).values
        f = pd.DataFrame(tirar / np.where(vol[nome].values > 0, vol[nome].values, 1), index=e.index, columns=e.columns)
        s = f.stack().rename(f'f_{nome}')
        saida[nome] = s[s > 0]
    return pd.concat(saida.values(), axis=1).fillna(0).reset_index()


def montar():
    arqs = sorted(glob.glob(f'{SAIDA}/detalhe/*.parquet'))
    if len(arqs) != 65:
        raise SystemExit(f'há {len(arqs)} de 65 meses detalhados')
    fr = fracoes_transferidas(arqs)
    fr.to_parquet(f'{SAIDA}/transferencias.parquet', index=False)
    partes = []
    chaves = ['mes', 'uf', 'local', 'grupo', 'cobertura', 'contratacao', 'faixa', 'vinculo']
    for a in arqs:
        d = pd.read_parquet(a)
        d = d.merge(fr[fr.mes.eq(d.mes.iat[0])], how='left', on=['mes', 'uf', 'cobertura', 'registro'])
        d['grupo'] = np.where(d.registro.isin(GRUPO), 'Hapvida', 'Demais')
        for nome in ('aderidos', 'cancelados'):
            d[f'{nome}_org'] = d[nome] * (1 - d[f'f_{nome}'].fillna(0).astype(float))
        partes.append(d.groupby(chaves)[['ativos', 'aderidos', 'cancelados', 'aderidos_org', 'cancelados_org']]
                      .sum().reset_index())
    pd.concat(partes, ignore_index=True).to_parquet(f'{SAIDA}/cubo.parquet', index=False)
    print('cubo pronto')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--so-detalhe', action='store_true')
    op = ap.parse_args()
    for mes in sorted(os.path.basename(p) for p in glob.glob(f'{BASE}/parquet/*')):
        detalhar(mes)
    if not op.so_detalhe:
        montar()


if __name__ == '__main__':
    main()
