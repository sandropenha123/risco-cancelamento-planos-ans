"""Números novos do artigo v5 (os demais vêm de numeros_v4.py e auditoria_v4.py). Só lê; nada é refeito.

Uso: python -I numeros_v5.py CUBO.parquet
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
RAIZ = 'E:/projeto_integrador'
d = pd.read_parquet(sys.argv[1])
N = {'cubo_linhas': len(d)}

# tamanho da base bruta, da conferência da cópia local (piloto_fluxos/conferir_base.log)
lin = open(f'{RAIZ}/piloto_fluxos/conferir_base.log', encoding='utf-8').readline()
N['base_arquivos'] = int(re.search(r'arquivos (\d+)', lin).group(1))
N['base_gb'] = float(re.search(r'GB ([\d.]+)', lin).group(1))
N['base_linhas'] = int(re.search(r'linhas (\d+)', lin).group(1))

# picos de dezembro nas entradas da Hapvida em Fortaleza (médico-hospitalar)
s = d[d.cobertura.eq('saude') & d.uf.eq('CE')]
f = s[s.local.eq('Fortaleza') & s.grupo.eq('Hapvida')]
m = s[s.local.eq('Fortaleza') & s.grupo.eq('Demais')].groupby('mes').ativos.sum()
for mes in ('2021-12', '2023-12'):
    x = f[f.mes.eq(mes)]
    N[f'FOR_entradas_{mes}'] = x.aderidos_org.sum()
    N[f'FOR_entradas_{mes}_empresarial_pct'] = x[x.contratacao.eq('empresarial')].aderidos_org.sum() / x.aderidos_org.sum() * 100
    N[f'FOR_entradas_{mes}_transferencia'] = (x.aderidos - x.aderidos_org).sum()
    ant = f'{mes[:4]}-11'
    N[f'FOR_mercado_variacao_{mes}'] = m[mes] - m[ant]
a = f.groupby('mes').ativos.sum()
N['FOR_ativos_2023-11'], N['FOR_ativos_2023-12'], N['FOR_ativos_2024-06'] = a['2023-11'], a['2023-12'], a['2024-06']

# vínculos de médico-hospitalar deixados de fora por categoria não informada (setembro de 2026)
x = d[d.cobertura.eq('saude') & d.mes.eq('2026-09')]
fora = x.uf.eq('XX') | x.contratacao.eq('outros') | x.faixa.eq('nao informada') | x.vinculo.eq('nao informado')
N['fora_pct'] = x[fora].ativos.sum() / x.ativos.sum() * 100
N['fora_vinculos'] = x[fora].ativos.sum()

S = pd.DataFrame(sorted(N.items()), columns=['nome', 'valor'])
S.to_csv(f'{RAIZ}/artigo/versao5/dados/numeros_v5.csv', index=False, encoding='utf-8-sig')
print(S.to_string(index=False))
