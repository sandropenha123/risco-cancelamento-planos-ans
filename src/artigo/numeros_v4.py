"""Números do artigo v4 (médico-hospitalar, risco de cancelamento). Só lê o cubo e os resultados: nenhum teste é
refeito e nada do protocolo (docs 24 e 25) muda. Cada número do texto sai daqui ou dos placares.

Uso: python -I numeros_v4.py CUBO.parquet RESULTADO_DIR SAIDA_DIR
"""
import os
import sys

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
CUBO, R, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)

d = pd.read_parquet(CUBO)
d = d[d.cobertura.eq('saude') & d.uf.ne('XX')]
meses = sorted(d.mes.unique())
assert len(meses) == 65, len(meses)
SET = [m for m in meses if m.endswith('-09')][1:]  # 2022-09 a 2026-09
INI, FIM = SET[-2], SET[-1]
F = ['ativos', 'aderidos', 'cancelados', 'aderidos_org', 'cancelados_org']
FORA = ('outros', 'nao informada', 'nao informado')
N = {}  # números soltos do texto


def ant(m, k=12):
    return meses[meses.index(m) - k]


def janela(s, fim, k=12):
    return s.loc[meses[meses.index(fim) - k + 1]:fim].sum()


def salvar(df, nome):
    df.to_csv(f'{OUT}/{nome}.csv', index=False, encoding='utf-8-sig')


# ---------------------------------------------------------------- 1. entram e saem por 100, até cada setembro
CE = d[d.uf.eq('CE')]
LOCAIS = {'Brasil': d, 'Fortaleza': CE[CE.local.eq('Fortaleza')], 'resto do CE': CE[CE.local.eq('resto')]}
linhas = []
for nome, x in LOCAIS.items():
    for g in ('Hapvida', 'Demais'):
        y = x[x.grupo.eq(g)].groupby('mes')[F].sum()
        for fim in SET:
            q0 = y.ativos[ant(fim)]
            e, s = janela(y.aderidos_org, fim) / q0 * 100, janela(y.cancelados_org, fim) / q0 * 100
            linhas.append({'local': nome, 'grupo': g, 'ate': fim, 'ativos_inicio': q0, 'ativos_fim': y.ativos[fim],
                           'variacao': (y.ativos[fim] / q0 - 1) * 100, 'entram': e, 'saem': s, 'saldo': e - s,
                           'transf_entrada': janela(y.aderidos - y.aderidos_org, fim),
                           'transf_entrada_pct': (1 - janela(y.aderidos_org, fim) / janela(y.aderidos, fim)) * 100})
TX = pd.DataFrame(linhas)
salvar(TX, 'taxas_setembro')
print('## 1. Entram e saem por 100 (sem transferência de carteira)')
print(TX.round(2).to_string(index=False))

# tendência mensal da saída (STL robusta), como na exploração
for g in ('Hapvida', 'Demais'):
    y = d[d.grupo.eq(g)].groupby('mes')[F].sum()
    taxa = (y.cancelados_org / y.ativos.shift(1) * 100).iloc[1:]
    r = STL(taxa.values, period=12, robust=True).fit()
    N[f'tendencia_saida_{g}_2024-09'] = r.trend[taxa.index.get_loc('2024-09')]
    N[f'tendencia_saida_{g}_2026-09'] = r.trend[-1]
    # cancelamentos nos nove meses de out a jun e no último trimestre (jul a set), contra os mesmos meses um ano antes
    for rot, a, b in (('out_jun_2026', '2025-10', '2026-06'), ('out_jun_2025', '2024-10', '2025-06'),
                      ('jul_set_2026', '2026-07', '2026-09'), ('jul_set_2025', '2025-07', '2025-09')):
        N[f'saidas_{g}_{rot}'] = y.cancelados_org.loc[a:b].sum()

# ---------------------------------------------------------------- 2. de onde vem a alta da saída da Hapvida
dec = []
for corte in ('vinculo', 'contratacao', 'faixa', 'uf'):
    x = d[~d[corte].isin(FORA)]
    for g in ('Hapvida', 'Demais'):
        y = x[x.grupo.eq(g)].groupby(['mes', corte])[F].sum()
        q = y.ativos.unstack()
        Q0, Q1 = q.loc[ant(INI)].sum(), q.loc[ant(FIM)].sum()
        for v in ('aderidos_org', 'cancelados_org'):
            u = y[v].unstack()
            a0 = u.loc[meses[meses.index(INI) - 11]:INI].sum()
            a1 = u.loc[meses[meses.index(FIM) - 11]:FIM].sum()
            for cat in u.columns:
                dec.append({'corte': corte, 'categoria': cat, 'grupo': g, 'fluxo': v[:3],
                            'contribuicao': (a1[cat] / Q1 - a0[cat] / Q0) * 100})
DEC = pd.DataFrame(dec)
salvar(DEC, 'decomposicao')
print('\n## 2. Contribuição para a mudança da taxa de saída da Hapvida (pontos por 100)')
h = DEC[DEC.grupo.eq('Hapvida') & DEC.fluxo.eq('can')]
for corte, x in h.groupby('corte'):
    x = x.sort_values('contribuicao', ascending=False)
    print(corte, '| soma', round(x.contribuicao.sum(), 2), '|',
          ', '.join(f'{a.categoria} {a.contribuicao:.2f}' for a in x.head(5).itertuples()))

# ---------------------------------------------------------------- 3. famílias: dependentes por 100 titulares
v = d[d.vinculo.isin(['titular', 'dependente'])]
rdt = []
for chave, x in (('total', v), ('empresarial', v[v.contratacao.eq('empresarial')])):
    for g in ('Hapvida', 'Demais'):
        y = x[x.grupo.eq(g)].groupby(['mes', 'vinculo'])[F].sum()
        for fim in SET:
            a = y.xs(fim, level='mes')
            ad = y.aderidos_org.unstack('vinculo').loc[meses[meses.index(fim) - 11]:fim].sum()
            rdt.append({'recorte': chave, 'grupo': g, 'ate': fim,
                        'ativos': a.ativos.dependente / a.ativos.titular * 100,
                        'aderidos': ad.dependente / ad.titular * 100})
RDT = pd.DataFrame(rdt)
salvar(RDT, 'familias')
print('\n## 3. Dependentes por 100 titulares')
print(RDT.round(1).to_string(index=False))

# ---------------------------------------------------------------- 4. Amazonas e Rio de Janeiro
def uf_grupo(uf, g='Hapvida', contr=None):
    x = d[d.uf.eq(uf) & d.grupo.eq(g)]
    if contr:
        x = x[x.contratacao.eq(contr)]
    return x.groupby('mes')[F].sum()


for uf in ('AM', 'RJ'):
    y = uf_grupo(uf)
    for fim in SET[-3:]:
        N[f'{uf}_ativos_{fim}'] = y.ativos[fim]
    for fim in SET[-2:]:
        q0 = y.ativos[ant(fim)]
        N[f'{uf}_entram_{fim}'] = janela(y.aderidos_org, fim) / q0 * 100
        N[f'{uf}_saem_{fim}'] = janela(y.cancelados_org, fim) / q0 * 100
    for c in ('empresarial',):
        z = uf_grupo(uf, contr=c)
        for fim in SET[-2:]:
            q0 = z.ativos[ant(fim)]
            N[f'{uf}_{c}_entram_{fim}'] = janela(z.aderidos_org, fim) / q0 * 100
            N[f'{uf}_{c}_saem_{fim}'] = janela(z.cancelados_org, fim) / q0 * 100
rj = uf_grupo('RJ')
N['RJ_entradas_2026-03'] = rj.aderidos_org['2026-03']
N['RJ_entradas_mediana_12m_antes'] = rj.aderidos_org.loc[ant('2026-03'):ant('2026-03', 1)].median()
emp = uf_grupo('RJ', contr='empresarial')
N['RJ_entradas_2026-03_empresarial_pct'] = emp.aderidos_org['2026-03'] / rj.aderidos_org['2026-03'] * 100

# ---------------------------------------------------------------- 5. células do teste de risco por recorte
CORTES = ['UF', 'contratacao', 'idade', 'vinculo', 'contratacao x idade', 'contratacao x vinculo', 'idade x vinculo',
          'contratacao x idade x vinculo']
b = pd.read_parquet(f'{R}/backtest.parquet', columns=['uf', 'nivel', 'cobertura', 'medida', 'corte', 'origem', 'grupo',
                                                       'valido'])
b = b[b.cobertura.eq('saude') & b.medida.eq('cancelados') & b.uf.ne('FOR')]
w = b.pivot_table(index=['corte', 'origem', 'uf', 'nivel'], columns='grupo', values='valido', aggfunc='first')
w['ok'] = w.Hapvida.astype(bool) & w.Demais.astype(bool)
cel = []
for corte in CORTES:
    x = w.loc[corte]
    por_origem = x.groupby('origem').ok.sum()
    ok = x[x.ok].reset_index()
    cel.append({'corte': corte, 'niveis': x.index.get_level_values('nivel').nunique(),
                'ufs': ok.uf.nunique(), 'celulas_media': por_origem.mean(), 'celulas_min': por_origem.min(),
                'celulas_max': por_origem.max(), 'casos': por_origem.sum()})
CEL = pd.DataFrame(cel)
salvar(CEL, 'celulas_risco')
print('\n## 5. Células do teste de risco (médico, cancelados; válidas nos dois grupos; sem Fortaleza)')
print(CEL.round(1).to_string(index=False))

# ---------------------------------------------------------------- 6. placar só de médico-hospitalar
pl = []
for fam, arq in (('numero', 'placar_numero'), ('risco', 'placar_risco'), ('rdt', 'placar_rdt')):
    x = pd.read_csv(f'{R}/{arq}.csv')
    x = x[x.cobertura.eq('saude')]
    for ver, n in x.veredito.value_counts().items():
        pl.append({'familia': fam, 'veredito': ver, 'testes': n})
PL = pd.DataFrame(pl)
salvar(PL, 'placar_medico')
print('\n## 6. Placar de médico-hospitalar')
print(PL.pivot_table(index='familia', columns='veredito', values='testes', fill_value=0).to_string())

n = pd.read_csv(f'{R}/placar_numero.csv')
n = n[n.cobertura.eq('saude') & n.medida.eq('cancelados') & n.grupo.eq('Hapvida')]
print('\nNúmero de cancelamentos da Hapvida: condições que falharam')
print(n[['corte', 'wape_acaso', 'wape_regra', 'wape_modelo', 'ma_ganho', 'ma_ic_inf', 'ma_p_holm', 'ma_datas',
         'ma_ultima', 'mr_ganho', 'mr_p_holm', 'mr_datas', 'mr_ultima', 'veredito']].round(3).to_string(index=False))

# ---------------------------------------------------------------- 7. lista de 2027, recorte idade x vínculo
L = pd.read_csv(f'{R}/lista_risco_2027.csv')
L = L[L.cobertura.eq('saude') & L.medida.eq('cancelados') & L.corte.eq('idade x vinculo')].copy()
assert set(L.usar) == {'modelo'}
base = d[d.vinculo.isin(['titular', 'dependente']) & d.faixa.ne('nao informada')]
base = pd.concat([base, base[base.local.eq('Fortaleza')].assign(uf='FOR')])
q = base[base.mes.isin([INI, FIM])].groupby(['uf', 'faixa', 'vinculo', 'grupo', 'mes']).ativos.sum().unstack(
    ['grupo', 'mes'])
q.columns = [f'ativos_{g}_{m}' for g, m in q.columns]
L = L.merge(q.reset_index(), on=['uf', 'faixa', 'vinculo'], how='left')
for g, pre in (('Hapvida', ''), ('Demais', '_mercado')):
    L[f'taxa_{g}_antes'] = L[f'atual{pre}'] / L[f'ativos_{g}_{INI}'].clip(100) * 100
    L[f'taxa_{g}_prevista'] = L[f'modelo{pre}'] / L[f'ativos_{g}_{FIM}'].clip(100) * 100
hh = (L.taxa_Hapvida_prevista - L.taxa_Hapvida_antes) / 100
mm = (L.taxa_Demais_prevista - L.taxa_Demais_antes) / 100
L['escore_conferido'] = np.minimum(hh, hh - mm - 0.01)
dif = (L.escore_conferido - L.risco).abs().max()
print(f'\n## 7. Lista 2027 (idade x vínculo): {len(L)} células, {(L.risco > 0).sum()} vermelhas; '
      f'maior diferença entre o escore refeito e o gravado: {dif:.2e}')
assert dif < 1e-6, 'escore refeito não bate com o gravado'
L = L.sort_values('risco', ascending=False)
L['posicao'] = np.arange(1, len(L) + 1)
salvar(L, 'lista_2027_idade_vinculo')
V = L[L.risco > 0]
print('vermelhas por UF:', V.uf.value_counts().to_dict())
print('Fortaleza e CE vermelhas:', int(V.uf.isin(['FOR', 'CE']).sum()))
cols = ['posicao', 'uf', 'faixa', 'vinculo', f'ativos_Hapvida_{FIM}', 'atual', 'previsto', 'taxa_Hapvida_antes',
        'taxa_Hapvida_prevista', 'taxa_Demais_antes', 'taxa_Demais_prevista', 'risco']
print(V[cols].head(12).round(2).to_string(index=False))
N['lista_celulas'] = len(L)
N['lista_vermelhas'] = len(V)
N['lista_vermelhas_cancel_atual'] = V.atual.sum()
N['lista_vermelhas_cancel_previsto'] = V.previsto.sum()

S = pd.DataFrame(sorted(N.items()), columns=['nome', 'valor'])
salvar(S, 'numeros')
print('\n## Números soltos')
print(S.to_string(index=False))
