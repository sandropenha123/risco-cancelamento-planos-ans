"""Figuras do artigo v5. Só lê arquivos já gerados (auditoria do v4 e as duas rodadas).

Uso: python -I figuras_v5.py
Paleta conferida com o validador (azul, laranja, roxo e verde passam em todas as checagens, inclusive daltonismo);
o cinza é só referência (mercado), nunca série categórica.
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

RAIZ = 'E:/projeto_integrador'
AUD = f'{RAIZ}/artigo/versao4/auditoria'
R2 = f'{RAIZ}/piloto_fluxos/resultado_rodada2'
FIG = f'{RAIZ}/artigo/versao5/figuras'
os.makedirs(FIG, exist_ok=True)

TINTA, TEXTO2, GRADE, FUNDO = '#0b0b0b', '#52514e', '#e6e5e0', '#f4f3ef'
AZUL, LARANJA, ROXO, VERDE, CINZA = '#2a78d6', '#eb6834', '#7a4fc0', '#1f9e6e', '#8a8984'
plt.rcParams.update({
    'font.size': 8, 'font.family': 'DejaVu Sans', 'axes.edgecolor': TEXTO2, 'axes.labelcolor': TEXTO2,
    'xtick.color': TEXTO2, 'ytick.color': TEXTO2, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRADE, 'grid.linewidth': 0.6, 'lines.linewidth': 2,
    'legend.frameon': False, 'savefig.dpi': 250, 'savefig.bbox': 'tight', 'axes.axisbelow': True,
})


def br(v, casas=1):
    return f'{v:.{casas}f}'.replace('.', ',')


# ---------------------------------------------------------------- Figura 1: o processo
def figura_processo():
    etapas = [
        ('Dados da ANS', '65 meses (05/2021 a\n09/2026) e operadoras'),
        ('Preparação', 'Hapvida x mercado; retira\ntransferência de carteira'),
        ('Células', 'UF x contratação\nx idade x vínculo'),
        ('Séries temporais', 'STL, ADF, KPSS,\nLjung-Box, reversão'),
        ('Origens móveis', '13 datas mensais;\nprevisão de 12 meses'),
        ('Concorrentes', 'acaso, regras, persis-\ntência, M1 e M2'),
        ('Avaliação', 'AUC, topo 10, WAPE;\ncritérios e Holm'),
        ('Lista de 09/2027', 'células de maior risco\ne o caso Fortaleza'),
    ]
    fig, ax = plt.subplots(figsize=(7.0, 2.3))
    ax.set_xlim(0, 4)
    ax.set_ylim(0, 2)
    ax.axis('off')
    w, h = 0.86, 0.72
    pos = [(i + 0.07, 1.14) for i in range(4)] + [(3 - i + 0.07, 0.12) for i in range(4)]
    for k, ((t, s), (x, y)) in enumerate(zip(etapas, pos)):
        cor = AZUL if t in ('Concorrentes', 'Avaliação') else TEXTO2
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.06', fc=FUNDO, ec=cor,
                                    lw=1.2))
        ax.text(x + w / 2, y + h - 0.17, f'{k + 1}. {t}', ha='center', va='center', fontsize=7.2, fontweight='bold',
                color=TINTA)
        ax.text(x + w / 2, y + 0.27, s, ha='center', va='center', fontsize=6.2, color=TEXTO2, linespacing=1.25)
    seta = dict(arrowstyle='-|>', color=TEXTO2, lw=1, mutation_scale=8)
    for i in range(3):
        ax.annotate('', xy=(pos[i + 1][0] - 0.01, 1.5), xytext=(pos[i][0] + w + 0.01, 1.5), arrowprops=seta)
        ax.annotate('', xy=(pos[i + 5][0] + w + 0.01, 0.48), xytext=(pos[i + 4][0] - 0.01, 0.48), arrowprops=seta)
    ax.annotate('', xy=(pos[4][0] + w / 2, 0.12 + h + 0.01), xytext=(pos[3][0] + w / 2, 1.13), arrowprops=seta)
    fig.savefig(f'{FIG}/fig1_processo.png')
    plt.close(fig)


# ---------------------------------------------------------------- Figura 2: séries mensais com a tendência (STL)
TETO = {'entrada': 6.0, 'saida': 5.0}


def figura_series():
    s = pd.read_csv(f'{AUD}/series_stl.csv')
    s['data'] = pd.to_datetime(s.mes + '-01')
    fig, axs = plt.subplots(2, 2, figsize=(6.4, 3.9), sharex=True)
    for j, local in enumerate(('Brasil', 'Fortaleza')):
        for i, (taxa, rot) in enumerate((('entrada', 'Entradas por 100 vínculos'), ('saida', 'Saídas por 100 vínculos'))):
            ax = axs[i, j]
            for g, cor, nome in (('Demais', CINZA, 'Mercado'), ('Hapvida', AZUL, 'Hapvida')):
                x = s[s.local.eq(local) & s.grupo.eq(g) & s.taxa.eq(taxa)]
                ax.plot(x.data, x.valor.clip(upper=TETO[taxa]), color=cor, lw=0.8, alpha=0.45)
                # picos acima do eixo: marcados no topo, com o valor, em vez de cortados sem aviso
                for _, p in x[x.valor > TETO[taxa]].iterrows():
                    ax.annotate(f'{p.data:%m/%Y}: {br(p.valor)}', (p.data, TETO[taxa]), textcoords='offset points',
                                xytext=(3, -8), fontsize=6.3, color=cor)
                ax.plot(x.data, x.tendencia, color=cor, lw=2.2, label=f'{nome} (tendência)')
                ax.annotate(br(x.tendencia.iloc[-1], 2), (x.data.iloc[-1], x.tendencia.iloc[-1]), textcoords='offset points',
                            xytext=(4, 0), va='center', fontsize=6.8, color=TINTA)
            ax.set_ylim(0, TETO[taxa])
            if i == 0:
                ax.set_title(local, fontsize=9, color=TINTA, loc='left', fontweight='bold')
            if j == 0:
                ax.set_ylabel(rot + '\npor mês', fontsize=7.5)
    for ax in axs[1]:
        ax.tick_params(axis='x', labelsize=7)
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=2, bbox_to_anchor=(0.55, 1.04), fontsize=8)
    fig.tight_layout(h_pad=0.8, w_pad=1.6)
    fig.savefig(f'{FIG}/fig2_series_stl.png')
    plt.close(fig)


# ---------------------------------------------------------------- Figura 3: nota de ordenação nos 8 recortes
CORTES = ['UF', 'contratacao', 'idade', 'vinculo', 'contratacao x idade', 'contratacao x vinculo', 'idade x vinculo',
          'contratacao x idade x vinculo']
NOME = {'UF': 'UF', 'contratacao': 'contratação', 'idade': 'idade', 'vinculo': 'vínculo',
        'contratacao x idade': 'contratação e idade', 'contratacao x vinculo': 'contratação e vínculo',
        'idade x vinculo': 'idade e vínculo', 'contratacao x idade x vinculo': 'contratação, idade e vínculo'}


def figura_auc():
    r = pd.read_csv(f'{R2}/placar_rodada2.csv').set_index('corte').loc[CORTES]
    fig, ax = plt.subplots(figsize=(5.8, 3.1))
    y = list(range(len(CORTES)))[::-1]
    cols = ['auc_M2', 'auc_M1', 'auc_invertida', 'auc_regra']
    for k, yy in zip(CORTES, y):
        a = r.loc[k, cols]
        ax.plot([a.min(), a.max()], [yy, yy], color=GRADE, lw=3, zorder=1, solid_capstyle='round')
    for col, cor, mk, nome, dy in (('auc_regra', LARANJA, 's', 'Regra simples', 0.27),
                                   ('auc_invertida', ROXO, '^', 'Persistência invertida', 0.09),
                                   ('auc_M1', VERDE, 'D', 'M1 (prevê o número)', -0.09),
                                   ('auc_M2', AZUL, 'o', 'M2 (prevê o escore)', -0.27)):
        ax.scatter(r[col], [v + dy for v in y], color=cor, marker=mk, s=30, zorder=3, label=nome, edgecolors='white',
                   linewidths=0.6)
    for k, yy in zip(CORTES, y):
        v = r.loc[k, 'auc_M2']
        ax.annotate(br(v, 2), (r.loc[k, cols].max(), yy), textcoords='offset points', xytext=(7, -3), fontsize=7,
                    color=AZUL)
    ax.axvline(0.5, color=TEXTO2, lw=1, ls=(0, (3, 2)), zorder=2)
    ax.text(0.505, len(CORTES) - 0.45, 'sorteio', ha='left', fontsize=7, color=TEXTO2)
    rot = [NOME[k] + (' *' if r.loc[k, 'veredito'] == 'M2 vence a regra invertida' else '') for k in CORTES]
    ax.set_yticks(y, rot)
    ax.set_ylim(-0.6, len(CORTES) - 0.1)
    ax.set_xlim(0.4, 0.8)
    ax.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8], ['0,4', '0,5', '0,6', '0,7', '0,8'])
    ax.set_xlabel('Área sob a curva ROC (média das 13 origens)', fontsize=8)
    ax.grid(axis='y', visible=False)
    ax.legend(loc='upper center', bbox_to_anchor=(0.42, 1.2), ncol=2, fontsize=7, handletextpad=0.3,
              columnspacing=1.0)
    fig.savefig(f'{FIG}/fig3_auc_recortes.png')
    plt.close(fig)


def figura_roc():
    """Curvas ROC no recorte de idade e vínculo, com as 13 origens juntas (cada célula-origem é um caso)."""
    from sklearn.metrics import roc_auc_score, roc_curve
    c = pd.read_parquet(f'{R2}/celulas_rodada2.parquet')
    c = c[c.corte.eq('idade x vinculo')]
    fig, ax = plt.subplots(figsize=(3.9, 3.6))
    ax.plot([0, 1], [0, 1], color=TEXTO2, lw=1, ls=(0, (3, 2)), label='Sorteio (0,50)')
    for col, cor, nome in (('escore_regra', LARANJA, 'Regra simples'), ('escore_invertida', ROXO, 'Persistência invertida'),
                           ('escore_M1', VERDE, 'M1'), ('escore_M2', AZUL, 'M2')):
        f, v, _ = roc_curve(c.vermelha, c[col])
        a = roc_auc_score(c.vermelha, c[col])
        ax.plot(f, v, color=cor, lw=1.8, label=f'{nome} ({br(a, 2)})')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ['0', '0,25', '0,5', '0,75', '1'])
    ax.set_yticks([0, .25, .5, .75, 1], ['0', '0,25', '0,5', '0,75', '1'])
    ax.set_xlabel('Proporção de alarmes falsos', fontsize=8)
    ax.set_ylabel('Proporção de células vermelhas apontadas', fontsize=8)
    ax.set_aspect('equal')
    ax.legend(loc='lower right', fontsize=6.8, title='Método (AUC)', title_fontsize=7)
    fig.savefig(f'{FIG}/fig4_roc.png')
    plt.close(fig)


if __name__ == '__main__':
    figura_roc()
    figura_processo()
    figura_series()
    if os.path.exists(f'{R2}/placar_rodada2.csv'):
        figura_auc()
    print('figuras em', FIG)
