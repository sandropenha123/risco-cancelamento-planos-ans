"""Análise de erros do risco de cancelamento (rodada 2). Só lê celulas_rodada2.parquet. Descritiva, sem veredito.

Uso: python -I analise_erros_v5.py
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
R2 = 'E:/projeto_integrador/piloto_fluxos/resultado_rodada2'
OUT = 'E:/projeto_integrador/artigo/versao5/dados'
os.makedirs(OUT, exist_ok=True)
c = pd.read_parquet(f'{R2}/celulas_rodada2.parquet')
MET = ['M2', 'M1', 'invertida']


def auc(x, k):
    y = x.vermelha.values
    return roc_auc_score(y, x[f'escore_{k}']) if 0 < y.sum() < len(y) else np.nan


# 1. estabilidade no tempo: nota por origem (média dos 8 recortes e no recorte idade x vínculo)
t = c.groupby(['corte', 'origem']).apply(lambda x: pd.Series({k: auc(x, k) for k in MET})).reset_index()
tempo = t.groupby('origem')[MET].mean().join(t[t.corte.eq('idade x vinculo')].set_index('origem')[MET],
                                              rsuffix='_idade_vinculo')
tempo.to_csv(f'{OUT}/erros_por_origem.csv', encoding='utf-8-sig')
print('## 1. Nota por origem (média dos 8 recortes; e no recorte idade x vínculo)')
print(tempo.round(3).to_string())

# 2. onde erra: nota por tipo de célula, no recorte idade x vínculo (13 origens juntas, nota por origem e média)
iv = c[c.corte.eq('idade x vinculo')].copy()
iv['sinal_passado'] = pd.qcut(iv.escore_persistencia.abs(), 3, labels=['pequena', 'média', 'grande'])
grupos = []
for nome, col in (('vínculo', 'vinculo'), ('piora no último ano (tamanho)', 'sinal_passado')):
    for cat, x in iv.groupby(col, observed=True):
        n = [x[x.origem.eq(o)] for o in sorted(x.origem.unique())]
        grupos.append({'grupo': nome, 'categoria': cat, 'casos': len(x), 'vermelhas': x.vermelha.mean(),
                       **{k: np.nanmean([auc(z, k) for z in n]) for k in MET}})
G = pd.DataFrame(grupos)
G.to_csv(f'{OUT}/erros_por_tipo.csv', index=False, encoding='utf-8-sig')
print('\n## 2. Nota por tipo de célula (idade x vínculo; média das origens)')
print(G.round(3).to_string(index=False))

# 3. alarmes falsos e acertos no topo 10 do recorte idade x vínculo, 13 origens
linhas = []
for k in MET:
    for o, x in iv.groupby('origem'):
        top = x.nlargest(10, f'escore_{k}')
        linhas.append(top.assign(metodo=k))
T = pd.concat(linhas)
T['resultado'] = np.where(T.vermelha, 'acerto', 'alarme falso')
resumo = T.groupby(['metodo', 'resultado']).size().unstack(fill_value=0)
print('\n## 3. Topo 10 do recorte idade x vínculo, 13 origens (130 posições por método)')
print(resumo.to_string())
for k in ('M2', 'invertida'):
    x = T[T.metodo.eq(k)]
    print(f'\n{k}: UFs mais frequentes no topo (acertos / alarmes falsos)')
    print(x.groupby(['uf', 'resultado']).size().unstack(fill_value=0).assign(total=lambda z: z.sum(1))
          .sort_values('total', ascending=False).head(8).to_string())
    f = x[~x.vermelha]
    print(f'{k}: alarmes falsos, escore real mediano {f.escore_real.median() * 100:.2f} ponto; '
          f'{(f.escore_real > -0.01).mean() * 100:.0f}% ficaram a menos de 1 ponto de virar vermelhos')
T.to_csv(f'{OUT}/erros_topo10.csv', index=False, encoding='utf-8-sig')
resumo.to_csv(f'{OUT}/erros_topo10_resumo.csv', encoding='utf-8-sig')
