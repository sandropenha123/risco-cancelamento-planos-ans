"""Lista de 2027 pela regra registrada no doc 30 (o M2 não venceu no recorte idade x vínculo, então vale a
persistência invertida), com as taxas de saída e a concordância com o M2 e o M1. Só lê; nada é treinado.

Uso: python -I lista_2027_v5.py CUBO.parquet
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, 'E:/projeto_integrador/piloto_fluxos')
import seis_cenarios as S  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 30)
RAIZ = 'E:/projeto_integrador'
placar = pd.read_csv(f'{RAIZ}/piloto_fluxos/resultado_rodada2/placar_rodada2.csv').set_index('corte')
assert placar.loc['idade x vinculo', 'veredito'] == 'não vence'
p = pd.read_parquet(f'{RAIZ}/piloto_fluxos/resultado_rodada2/previsao_2027_rodada2.parquet')
p = p[p.corte.eq('idade x vinculo')].reset_index(drop=True)

d = pd.read_parquet(sys.argv[1])
M, info, meses = S.matrizes(d, 'saude', S.CORTES['idade x vinculo'])
c = S.Cenario(M, info, 'cancelados')
t = c.T - 1
assert (info.uf.values == p.uf.values).all() and (info.nivel.values == p.nivel.values).all()
for g, rot in (('Hapvida', 'hap'), ('Demais', 'mer')):
    q = M[g]['ativos']
    p[f'{rot}_ativos'] = q[t]
    p[f'{rot}_saida_ate_2025'] = c.base(g, t - 12) / q[t - 24].clip(100) * 100
    p[f'{rot}_saida_ate_2026'] = c.base(g, t) / q[t - 12].clip(100) * 100
v = p[p.valido].copy()
for k in ('invertida', 'M2', 'M1'):
    v[f'pos_{k}'] = v[f'escore_{k}'].rank(ascending=False, method='first').astype(int)
dez = int(np.ceil(len(v) * 0.10))
top = v.nsmallest(10, 'pos_invertida').copy()
top['no_topo10pct_M2'] = top.pos_M2 <= dez
top['no_topo10pct_M1'] = top.pos_M1 <= dez
nucleo = v[(v.pos_invertida <= dez) & (v.pos_M2 <= dez) & (v.pos_M1 <= dez)]
print(f'células válidas: {len(v)} | 10% = {dez} células')
print(top[['uf', 'faixa', 'vinculo', 'hap_ativos', 'hap_saida_ate_2025', 'hap_saida_ate_2026', 'mer_saida_ate_2025',
           'mer_saida_ate_2026', 'pos_invertida', 'pos_M2', 'pos_M1', 'no_topo10pct_M2', 'no_topo10pct_M1']]
      .round(1).to_string(index=False))
print('\nnas 10 primeiras da regra invertida: no topo 10% do M2', int(top.no_topo10pct_M2.sum()), '| do M1',
      int(top.no_topo10pct_M1.sum()))
print('\nnúcleo: células no topo 10% dos três métodos:', len(nucleo))
print(nucleo[['uf', 'faixa', 'vinculo', 'hap_ativos', 'pos_invertida', 'pos_M2', 'pos_M1']].to_string(index=False))
f = v[v.uf.eq('FOR')]
print('\nFortaleza: melhor posição na regra invertida', int(f.pos_invertida.min()), 'de', len(v), '| no M2',
      int(f.pos_M2.min()), '| no M1', int(f.pos_M1.min()), '| células da cidade', len(f))
print('UFs entre os 10% de maior escore da regra invertida:', v[v.pos_invertida <= dez].uf.value_counts().to_dict())
top.to_csv(f'{RAIZ}/artigo/versao5/dados/lista_2027_invertida_top10.csv', index=False, encoding='utf-8-sig')
nucleo.to_csv(f'{RAIZ}/artigo/versao5/dados/lista_2027_nucleo.csv', index=False, encoding='utf-8-sig')
pd.DataFrame([{'validas': len(v), 'dez_pct': dez, 'top10_no_M2': int(top.no_topo10pct_M2.sum()),
               'top10_no_M1': int(top.no_topo10pct_M1.sum()), 'nucleo': len(nucleo),
               'for_pos_invertida': int(f.pos_invertida.min()), 'for_pos_M2': int(f.pos_M2.min()),
               'for_pos_M1': int(f.pos_M1.min()), 'for_celulas': len(f)}]).to_csv(
    f'{RAIZ}/artigo/versao5/dados/lista_2027_resumo.csv', index=False, encoding='utf-8-sig')
