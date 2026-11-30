"""Resume o placar do doc 24 e monta a lista de risco de 09/2027 (Hapvida contra o mercado). Só lê resultados."""
import sys

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 300)
R = sys.argv[1]
ORD = {'MODELO JUSTIFICADO': 0, 'MODELO ÚTIL': 1, 'REGRA BASTA': 2, 'NÃO JUSTIFICA': 3}

n = pd.read_csv(f'{R}/placar_numero.csv')
print('## Número (48): erro em 12 meses (WAPE %) e veredito')
n['ganho modelo x acaso %'] = (n.ma_ganho * 100).round(1)
n['ganho modelo x regra %'] = (n.mr_ganho * 100).round(1)
t = n.pivot_table(index=['cobertura', 'medida', 'corte'], columns='grupo',
                  values=['wape_acaso', 'wape_regra', 'wape_modelo'], aggfunc='first').round(2)
t.columns = [f'{g} {m[5:]}' for m, g in t.columns]
v = n.pivot_table(index=['cobertura', 'medida', 'corte'], columns='grupo', values='veredito', aggfunc='first')
v.columns = [f'{g} veredito' for g in v.columns]
print(t.join(v).to_string())
print('\ncontagem:', n.veredito.value_counts().to_dict())
print(n[n.veredito.str.startswith('MODELO')][['cobertura', 'medida', 'corte', 'grupo', 'ganho modelo x acaso %',
                                               'ma_ic_inf', 'ma_datas', 'ganho modelo x regra %', 'mr_ic_inf',
                                               'mr_datas', 'mr_p_holm', 'regra_ultima']].round(3).to_string(index=False))

r = pd.read_csv(f'{R}/placar_risco.csv')
print('\n## Risco Hapvida x mercado (24): AUC (0,5 = sorteio) e acerto nos 10 primeiros')
cols = ['cobertura', 'medida', 'corte', 'origens', 'vermelhos', 'auc_modelo', 'auc_regra', 'auc_persistencia',
        'top10_modelo', 'top10_regra', 'top10_persistencia', 'ma_ic_inf', 'mr_ganho', 'mr_ic_inf', 'mr_datas',
        'mr_p_holm', 'veredito']
print(r[[c for c in cols if c in r]].round(3).to_string(index=False))
print('contagem:', r.veredito.value_counts().to_dict())

d = pd.read_csv(f'{R}/placar_rdt.csv')
print('\n## RDT (12)')
print(d[['cobertura', 'medida', 'grupo', 'wape_acaso', 'wape_regra', 'wape_modelo', 'ma_ganho', 'mr_ganho',
         'veredito']].round(3).to_string(index=False))

s = pd.read_csv(f'{R}/placar_sensibilidade_bruto.csv')
print('\n## Sensibilidade: fluxos brutos, com transferência de carteira (não muda veredito)')
print(s[['cobertura', 'medida', 'corte', 'grupo', 'wape_acaso', 'wape_regra', 'wape_modelo', 'veredito']]
      .round(2).to_string(index=False))

p = pd.read_parquet(f'{R}/previsao_2027.parquet')
h = p[p.grupo.eq('Hapvida') & p.valido].copy()
m = p[p.grupo.eq('Demais')][['uf', 'nivel', 'cobertura', 'medida', 'corte', 'atual', 'modelo', 'regra']]
h = h.merge(m, on=['uf', 'nivel', 'cobertura', 'medida', 'corte'], suffixes=('', '_mercado'))
melhor = r.set_index(['cobertura', 'medida', 'corte'])
h['usar'] = [('modelo' if melhor.loc[(c, me, co), 'veredito'] == 'MODELO JUSTIFICADO' else 'regra')
             for c, me, co in zip(h.cobertura, h.medida, h.corte)]
h['risco'] = np.where(h.usar.eq('modelo'), h.risco_modelo, h.risco_regra)
h['previsto'] = np.where(h.usar.eq('modelo'), h.modelo, h.regra)
h['variacao %'] = (h.previsto / h.atual.clip(1) - 1) * 100
print('\n## 09/2027: vermelhos previstos da Hapvida (risco > 0), maiores em pessoas, por cenário e recorte')
for (c, me, co), x in h[h.risco > 0].groupby(['cobertura', 'medida', 'corte']):
    x = x.assign(pessoas=(x.previsto - x.atual).round()).sort_values('pessoas', ascending=me == 'cancelados' and False)
    x = x.reindex(x.pessoas.abs().sort_values(ascending=False).index)
    print(f'\n{c} {me} {co}: {len(x)} vermelhos de {int((h.cobertura.eq(c) & h.medida.eq(me) & h.corte.eq(co)).sum())}'
          f' (com {x.usar.iat[0]})')
    print(x[['uf', 'nivel', 'atual', 'previsto', 'variacao %', 'risco', 'risco_observado']].head(12)
          .round(3).to_string(index=False))
h.to_csv(f'{R}/lista_risco_2027.csv', index=False, encoding='utf-8-sig')
