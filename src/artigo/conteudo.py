"""Texto do artigo (versão 5): as 6 seções do modelo do professor, a análise de séries temporais e as duas rodadas.

Marcação: **negrito**, *itálico*. Nenhum número é digitado: todos vêm de
- artigo/versao4/dados (numeros_v4.py) e artigo/versao4/auditoria (auditoria_v4.py);
- artigo/versao5/dados (analise_erros_v5.py);
- piloto_fluxos/resultado (rodada 1, docs 24 e 25) e piloto_fluxos/resultado_rodada2 (rodada 2, doc 30).
"""
import os

import sys

import numpy as np
import pandas as pd
import sklearn
import statsmodels
import xgboost


def _v(modulo):
    """Versão principal de uma biblioteca (ex.: 1.9), para a seção de método."""
    return '.'.join(modulo.__version__.split('.')[:2])

DIR = os.path.dirname(os.path.abspath(__file__))
RAIZ = 'E:/projeto_integrador'
D4 = f'{RAIZ}/artigo/versao4/dados'
AUD = f'{RAIZ}/artigo/versao4/auditoria'
D5 = f'{DIR}/dados'
R1 = f'{RAIZ}/piloto_fluxos/resultado'
R2 = f'{RAIZ}/piloto_fluxos/resultado_rodada2'
FIG = os.path.join(DIR, 'figuras') + '/'

TITULO = ('Onde a Hapvida Vai Perder Clientes? Previsão do Risco de Cancelamento de Planos Médico-Hospitalares em '
          'Comparação com o Mercado')
AUTOR = 'Sandro Rangel Andrade da Penha'
EMAIL = 'sandropenha1827@gmail.com'


# ------------------------------------------------------------------ formatação
def num(v, casas=1, sinal=False):
    v = float(v)
    if round(v, casas) == 0:
        v, sinal = 0.0, False
    t = f'{v:+,.{casas}f}' if sinal else f'{v:,.{casas}f}'
    return t.replace(',', 'X').replace('.', ',').replace('X', '.').replace('-', '−')


def pct(v, casas=0):
    return num(float(v) * 100, casas)


def pval(v):
    v = float(v)
    if v < 0.001:
        return '< 0,001'
    return num(v, 3) if v < 0.055 else num(v, 2)


def mil(v, casas=0):
    return num(float(v) / 1e3, casas)


def mi(v, casas=1):
    return num(float(v) / 1e6, casas)


def faixa(a, b, casas=2, f=num):
    x, y = f(min(a, b), casas), f(max(a, b), casas)
    return x if x == y else f'{x} a {y}'


def entre(a, b, casas=2, f=num):
    x, y = f(min(a, b), casas), f(max(a, b), casas)
    return f'de {x}' if x == y else f'entre {x} e {y}'


def en(v, casas=2):
    return f'{float(v):.{casas}f}'


# ------------------------------------------------------------------ leitura
TX = pd.read_csv(f'{D4}/taxas_setembro.csv')
DEC = pd.read_csv(f'{D4}/decomposicao.csv')
RDT = pd.read_csv(f'{D4}/familias.csv')
CEL = pd.read_csv(f'{D4}/celulas_risco.csv').set_index('corte')
N = dict(pd.read_csv(f'{D4}/numeros.csv').values)
SD = pd.read_csv(f'{AUD}/series_diagnostico.csv')
REV = pd.read_csv(f'{AUD}/reversao_celulas.csv')

RISCO1 = pd.read_csv(f'{R1}/placar_risco.csv')
RISCO1 = RISCO1[RISCO1.cobertura.eq('saude')]
RC1 = RISCO1[RISCO1.medida.eq('cancelados')].set_index('corte')
NUMERO = pd.read_csv(f'{R1}/placar_numero.csv')
NC = NUMERO[NUMERO.cobertura.eq('saude') & NUMERO.medida.eq('cancelados') & NUMERO.grupo.eq('Hapvida')].set_index(
    'corte')

CORTES = ['UF', 'contratacao', 'idade', 'vinculo', 'contratacao x idade', 'contratacao x vinculo', 'idade x vinculo',
          'contratacao x idade x vinculo']
SIMPLES, CRUZADOS = CORTES[:4], CORTES[4:]
NOME = {'UF': 'UF', 'contratacao': 'contratação', 'idade': 'idade', 'vinculo': 'vínculo',
        'contratacao x idade': 'contratação e idade', 'contratacao x vinculo': 'contratação e vínculo',
        'idade x vinculo': 'idade e vínculo', 'contratacao x idade x vinculo': 'contratação, idade e vínculo'}
VER = {'MODELO JUSTIFICADO': 'modelo justificado', 'MODELO ÚTIL': 'modelo útil', 'REGRA BASTA': 'regra basta',
       'NÃO JUSTIFICA': 'não justifica'}


def tx(local, grupo, ate, col):
    x = TX[TX.local.eq(local) & TX.grupo.eq(grupo) & TX.ate.eq(ate)]
    assert len(x) == 1
    return float(x[col].iloc[0])


def dec(corte, cat):
    x = DEC[DEC.corte.eq(corte) & DEC.categoria.eq(cat) & DEC.grupo.eq('Hapvida') & DEC.fluxo.eq('can')]
    assert len(x) == 1
    return float(x.contribuicao.iloc[0])


def rdt(recorte, grupo, ate, col='ativos'):
    x = RDT[RDT.recorte.eq(recorte) & RDT.grupo.eq(grupo) & RDT.ate.eq(ate)]
    assert len(x) == 1
    return float(x[col].iloc[0])


def sd(local, grupo, taxa):
    x = SD[SD.local.eq(local) & SD.grupo.eq(grupo) & SD.taxa.eq(taxa)]
    assert len(x) == 1
    return x.iloc[0]


def rev(grupo, tamanho='todas'):
    x = REV[REV.grupo.eq(grupo) & REV.tamanho.eq(tamanho)]
    assert len(x) == 1
    return x.iloc[0]


# ------------------------------------------------------------------ números gerais
A25, A26 = '2025-09', '2026-09'
HAP26, MER26 = tx('Brasil', 'Hapvida', A26, 'ativos_fim'), tx('Brasil', 'Demais', A26, 'ativos_fim')
TOTAL26 = HAP26 + MER26
VAR_HAP, VAR_MER = tx('Brasil', 'Hapvida', A26, 'variacao'), tx('Brasil', 'Demais', A26, 'variacao')
E25, S25 = tx('Brasil', 'Hapvida', A25, 'entram'), tx('Brasil', 'Hapvida', A25, 'saem')
E26, S26 = tx('Brasil', 'Hapvida', A26, 'entram'), tx('Brasil', 'Hapvida', A26, 'saem')
ME26, MS26 = tx('Brasil', 'Demais', A26, 'entram'), tx('Brasil', 'Demais', A26, 'saem')
FH26, FVAR = tx('Fortaleza', 'Hapvida', A26, 'ativos_fim'), tx('Fortaleza', 'Hapvida', A26, 'variacao')
FM26, FMVAR = tx('Fortaleza', 'Demais', A26, 'ativos_fim'), tx('Fortaleza', 'Demais', A26, 'variacao')
FE25, FE26 = tx('Fortaleza', 'Hapvida', A25, 'entram'), tx('Fortaleza', 'Hapvida', A26, 'entram')
FS25, FS26 = tx('Fortaleza', 'Hapvida', A25, 'saem'), tx('Fortaleza', 'Hapvida', A26, 'saem')
TRANSF22, TRANSF22P = tx('Brasil', 'Hapvida', '2022-09', 'transf_entrada'), tx('Brasil', 'Hapvida', '2022-09',
                                                                                'transf_entrada_pct')
SUBIDA = S26 - S25
D_OUT_JUN = N['saidas_Hapvida_out_jun_2026'] - N['saidas_Hapvida_out_jun_2025']
D_JUL_SET = N['saidas_Hapvida_jul_set_2026'] - N['saidas_Hapvida_jul_set_2025']
SH, EH = sd('Brasil', 'Hapvida', 'saida'), sd('Brasil', 'Hapvida', 'entrada')
SM, EM = sd('Brasil', 'Demais', 'saida'), sd('Brasil', 'Demais', 'entrada')
FEH, FSH = sd('Fortaleza', 'Hapvida', 'entrada'), sd('Fortaleza', 'Hapvida', 'saida')
RH, RM, RH4 = rev('Hapvida'), rev('Demais'), rev('Hapvida', 'maiores')
MESES = {'01': 'janeiro', '02': 'fevereiro', '03': 'março', '04': 'abril', '05': 'maio', '06': 'junho', '07': 'julho',
         '08': 'agosto', '09': 'setembro', '10': 'outubro', '11': 'novembro', '12': 'dezembro'}


def mes(v):
    return MESES[f'{int(v):02d}']
NV5 = dict(pd.read_csv(f'{D5}/numeros_v5.csv').values)
FOR_SHARE = FH26 / (FH26 + FM26) * 100
BR_SHARE = HAP26 / TOTAL26 * 100


# ------------------------------------------------------------------ tabelas que não dependem da rodada 2
def tab_trabalhos(legenda):
    linhas = [
        ['Trabalho', 'Dados', 'Método', 'Resultado', 'Diferença deste estudo'],
        ['Verbeke et al. [2012]', 'Clientes de telecomunicações', 'Muitos classificadores; medida de lucro no topo da '
         'lista', 'Classificadores com desempenho parecido; poucas variáveis bastam', 'Dados públicos agregados, '
         'comparando a empresa com o mercado'],
        ['Günther et al. [2014]', 'Clientes de uma seguradora', 'Regressão logística longitudinal, mês a mês',
         'Bom desempenho fora da amostra e em períodos posteriores', 'Aponta onde a saída piora, e não quem sai'],
        ['Jamjoom [2021]', 'Clientes de uma operadora de plano de saúde', 'Regressão logística, rede neural, árvore e '
         'K-means (CRISP-DM)', 'Modelos úteis ao marketing; desempenho muda com a divisão dos dados',
         'Sem dados individuais; avaliação no tempo'],
        ['Coimbra et al. [2023]', 'Uso de aplicativos móveis', 'Atributos do comportamento no tempo, na borda',
         'Previsão local, sem enviar dados do usuário', 'Atributos temporais de séries públicas por célula'],
        ['Montero-Manso e Hyndman [2021]; Makridakis et al. [2022]', 'Séries de vários domínios; vendas do Walmart',
         'Modelos globais; árvores treinadas no conjunto das séries', 'Modelos globais competitivos; referências '
         'simples difíceis de vencer', 'Modelo global sobre células de UF e perfil'],
        ['Reis [2018]', 'Beneficiários e população', 'Projeção demográfica até 2030', 'Efeito do envelhecimento '
         'sobre as despesas', 'Prevê a saída, e não o total, e testa com dados posteriores'],
    ]
    return {'legenda': legenda, 'larguras': [1650, 1450, 1850, 1850, 1700], 'linhas': linhas, 'fonte': 16,
            'espaco': 10}


def tab_concorrentes(legenda):
    linhas = [
        ['Concorrente', 'O que prevê', 'Como', 'Parâmetros'],
        ['Acaso', 'Número e risco', 'Repete os cancelamentos dos últimos 12 meses; no risco, sorteio', '—'],
        ['Regra simples', 'Número', 'A melhor de 9 regras (repetir, tendência, meia tendência, mediana mensal, ritmo '
         'de 6 ou 3 meses, taxa constante e duas taxas nacionais), escolhida pelo erro no passado', '—'],
        ['Persistência', 'Risco', 'Repete a piora observada nos 12 meses anteriores', '—'],
        ['Persistência invertida', 'Risco', 'A mesma piora, com o sinal trocado: onde piorou, vai melhorar', '—'],
        ['M1 (rodada 1)', 'Número', 'Média de ridge e XGBoost sobre o logaritmo da razão entre os cancelamentos '
         'seguintes e os anteriores; peso pela raiz do volume', 'Ridge: α = 10. XGBoost: 200 árvores, '
         'profundidade 3, taxa 0,05, amostragem 0,8, λ = 5, semente 42'],
        ['M2 (rodada 2)', 'Risco', 'Média de ridge e XGBoost sobre o próprio escore de risco; atributos do M1 mais 7 '
         'de reversão; pesos iguais', 'Os mesmos do M1'],
    ]
    return {'legenda': legenda, 'larguras': [1600, 1100, 3650, 2150], 'linhas': linhas, 'fonte': 16, 'espaco': 10}


def tab_series(legenda):
    linhas = [['Série (por 100 vínculos por mês)', 'Média', 'Tendência 09/2024 → 09/2026', 'Força da tendência',
               'Força da sazonali­dade', 'Mês de pico', 'ADF (p)', 'KPSS (p)', 'Ljung-Box (p)']]
    for (local, g, taxa, rot) in (('Brasil', 'Hapvida', 'saida', 'Saída, Hapvida, Brasil'),
                                  ('Brasil', 'Demais', 'saida', 'Saída, mercado, Brasil'),
                                  ('Brasil', 'Hapvida', 'entrada', 'Entrada, Hapvida, Brasil'),
                                  ('Brasil', 'Demais', 'entrada', 'Entrada, mercado, Brasil'),
                                  ('Fortaleza', 'Hapvida', 'saida', 'Saída, Hapvida, Fortaleza'),
                                  ('Fortaleza', 'Hapvida', 'entrada', 'Entrada, Hapvida, Fortaleza')):
        r = sd(local, g, taxa)
        kp = '≥ 0,10' if r.kpss_p_nivel >= 0.1 else pval(r.kpss_p_nivel)
        linhas.append([rot, num(r.media, 2), f'{num(r.tendencia_2024_09, 2)} → {num(r.tendencia_2026_09, 2)}',
                       num(r.forca_tendencia, 2), num(r.forca_sazonal, 2), mes(r.mes_pico), pval(r.adf_p_nivel), kp,
                       pval(r.ljungbox_p12)])
    return {'legenda': legenda, 'larguras': [1850, 600, 1150, 850, 900, 850, 800, 700, 750], 'linhas': linhas,
            'fonte': 16, 'espaco': 10}


def tab_numero(legenda):
    linhas = [['Recorte', 'Acaso', 'Regra', 'M1', 'Ganho do M1 sobre o acaso', 'Origens em que vence',
               'Vence na última origem', 'p corrigido', 'Veredito']]
    for k in CORTES:
        r = NC.loc[k]
        linhas.append([NOME[k], num(r.wape_acaso), num(r.wape_regra), num(r.wape_modelo), pct(r.ma_ganho) + '%',
                       f'{int(r.ma_datas)} de 13', 'sim' if r.ma_ultima >= 0 else 'não', pval(r.ma_p_holm),
                       VER[r.veredito]])
    return {'legenda': legenda, 'larguras': [1900, 650, 650, 650, 900, 900, 900, 800, 1150], 'linhas': linhas,
            'grupos': [('', 1), ('WAPE em 12 meses (%)', 3), ('M1 contra o acaso', 4), ('', 1)], 'fonte': 16,
            'espaco': 10}


# ------------------------------------------------------------------ texto que não depende da rodada 2
INTRO_CONTEXTO = [
    ('h1', '1. Introdução'),
    ('p', f'Em setembro de 2026, os planos de saúde médico-hospitalares tinham {mi(TOTAL26)} milhões de vínculos no '
          'Brasil, segundo a Agência Nacional de Saúde Suplementar (ANS). O grupo Hapvida, que reúne desde 2022 a '
          f'Hapvida e a NotreDame Intermédica, respondia por {mi(HAP26, 2)} milhões, {num(HAP26 / TOTAL26 * 100, 0)}% '
          f'do total. Nos 12 meses anteriores, o grupo perdeu {num(-VAR_HAP)}% desses vínculos, enquanto o restante do '
          f'mercado cresceu {num(VAR_MER)}%. A perda veio da saída: para cada 100 vínculos do início do período, '
          f'saíram {num(S26)} e entraram {num(E26)}; um ano antes, tinham sido {num(S25)} e {num(E25)}.'),
    ('p', 'Um cancelamento pode ser pedido pelo cliente ou decidido pela operadora, por exemplo ao encerrar um contrato '
          'deficitário. A base da ANS não separa os dois casos; por isso, aqui, perder clientes quer dizer perder '
          'vínculos, por qualquer motivo.'),
]

TRABALHOS = [
    ('h1', '2. Trabalhos Relacionados'),
    ('p', 'A previsão de cancelamento de clientes, conhecida como *churn*, é estudada há décadas em setores de '
          'assinatura. Em telecomunicações, Verbeke et al. [2012] compararam um grande número de classificadores, '
          'concluíram que muitos têm desempenho parecido e que poucas variáveis bastam, e propuseram avaliar os '
          'modelos pelo lucro obtido ao abordar os clientes do topo da lista de risco. Em seguros, Günther et al. '
          '[2014] estimaram, mês a mês, a probabilidade de cada cliente deixar uma seguradora, com regressão '
          'logística longitudinal e variáveis que mudam com o tempo. Em saúde suplementar, Jamjoom [2021] usou dados '
          'de uma operadora de plano de saúde e comparou regressão logística, rede neural, árvore de decisão e '
          'K-means, no roteiro CRISP-DM; concluiu que os modelos servem à estratégia de marketing da empresa e que o '
          'melhor desempenho de cada técnica depende da divisão entre treino e teste. Na SBC, Coimbra et al. [2023] '
          'criaram atributos a partir do comportamento dos usuários no tempo para prever o abandono de aplicativos '
          'móveis, com o cálculo feito no próprio aparelho, sem enviar os dados do usuário.'),
    ('p', 'Esses estudos usam dados individuais que só a própria empresa tem e perguntam quem vai sair. Este trabalho '
          'usa contagens públicas de vínculos por célula (UF, contratação, idade e vínculo), compara uma operadora com '
          'o restante do mercado na mesma célula e pergunta onde a saída vai piorar, uma análise que qualquer analista '
          'ou regulador pode reproduzir. Como Coimbra et al. [2023], usa atributos construídos a partir do '
          'comportamento no tempo, mas de séries públicas.'),
    ('p', 'Quanto ao método, a literatura de previsão mostra que regras simples são difíceis de superar e devem ser a '
          'base de comparação [Hyndman e Athanasopoulos 2021; Makridakis et al. 2022], que um modelo global, treinado '
          'com muitas séries ao mesmo tempo, pode prever tão bem quanto um modelo para cada série [Montero-Manso e '
          'Hyndman 2021], que a média de modelos diferentes costuma errar menos que cada um deles [Wang et al. 2023] e '
          'que a avaliação deve simular o uso real, com previsões feitas em várias datas [Tashman 2000]. Na saúde '
          'suplementar brasileira, os estudos de demanda partem da demografia, como a projeção até 2030 de Reis '
          '[2018], e as análises do grupo Hapvida tratam da concentração de mercado, como a de Atra [2020] sobre a '
          'fusão com a NotreDame Intermédica. Não foram encontrados trabalhos que prevejam, com dados públicos, onde '
          'uma operadora vai perder mais vínculos que o mercado. A Tabela 1 resume a comparação.'),
    ('tab', tab_trabalhos('Tabela 1. Trabalhos relacionados e o que este estudo faz de diferente')),
]

METODO_DADOS = [
    ('h1', '3. Metodologia'),
    ('p', 'A Figura 1 resume o processo, descrito a seguir. O código e os protocolos estão no repositório do projeto '
          '(Seção 6).'),
    ('fig', FIG + 'fig1_processo.png', 14.5, 'Figura 1. Etapas do estudo, dos dados abertos à lista de risco'),
    ('h2', '3.1. Base de dados'),
    ('p', 'Os dados vêm do conjunto *Informações consolidadas de beneficiários*, do Portal de Dados Abertos da ANS [ANS '
          f'2026a]: {num(NV5["base_arquivos"], 0)} arquivos mensais por UF, com {num(NV5["base_gb"])} GB e '
          f'{mi(NV5["base_linhas"], 0)} milhões de linhas, de maio de 2021 a setembro de 2026 (65 meses), na '
          'divulgação de 5 de novembro de 2026. Cada linha traz, por operadora, município, faixa etária, tipo de '
          'contratação, vínculo (titular ou dependente) e cobertura, o número de beneficiários ativos e os que entraram '
          '(aderidos) e saíram (cancelados) no mês. Foram usados só os planos médico-hospitalares. A cópia local foi '
          'conferida contra os arquivos de controle da ANS, sem diferença em nenhum mês. Os dados são públicos e '
          'agregados, sem identificação de pessoas, e a contagem é de vínculos: quem tem dois planos conta duas vezes.'),
    ('p', 'O grupo Hapvida reúne os registros de operadora cujo contato, no cadastro de operadoras ativas e canceladas '
          'da ANS [ANS 2026b], usa endereço do grupo (hapvida.com.br ou intermedica.com.br): 6 registros ativos e 41 '
          'incorporados, que contam como parte do grupo em todo o período. O mercado é a soma de todas as outras '
          'operadoras, sem identificação. Fortaleza foi separada do restante do Ceará pelo município e analisada como caso à parte porque é onde a '
          f'Hapvida tem mais peso: {num(FOR_SHARE)}% dos vínculos da cidade, contra {num(BR_SHARE)}% no país. Somados por mês, '
          'UF, local, grupo, cobertura, contratação, faixa e vínculo, os dados viram uma tabela de '
          f'{mil(NV5["cubo_linhas"], 0)} mil linhas.'),
    ('h2', '3.2. Pré-processamento'),
    ('p', 'Quando uma carteira muda de registro, por incorporação ou venda, a base mostra uma saída em massa num '
          'registro e uma entrada em massa em outro, embora ninguém tenha mudado de plano. Em cada UF e mês, um '
          'registro tem pico quando as entradas ou as saídas passam de três vezes a mediana dos seus 12 meses '
          'anteriores, com excesso de pelo menos 1.000 vínculos; a parte em que picos de entrada e de saída coincidem '
          'é retirada dos dois lados. A regra só usa o passado e o próprio mês. Nos 12 meses até setembro de 2022, ela '
          f'retirou {mil(TRANSF22)} mil entradas da Hapvida ({num(TRANSF22P)}% do total), transferências entre registros '
          'do próprio grupo.'),
    ('p', 'A unidade de análise é a célula: uma UF combinada com categorias de até três aberturas, o tipo de '
          'contratação (individual, empresarial e adesão), a faixa etária (as dez faixas de reajuste da ANS) e o '
          'vínculo. Isso dá oito recortes, da UF sozinha à UF com as três aberturas. Os vínculos sem UF, sem vínculo '
          'informado ou com a contratação classificada como outros ficam de fora; em setembro de 2026, eram '
          f'{num(NV5["fora_pct"], 2)}% do total ({mil(NV5["fora_vinculos"])} mil). No teste de risco, uma célula entra '
          'numa data se, nos '
          'dois grupos, tem pelo menos 1.000 vínculos ativos e 100 cancelamentos nos 12 meses anteriores; na previsão '
          f'do número, basta a Hapvida. São de {num(CEL.celulas_media.min(), 0)} a {num(CEL.celulas_media.max(), 0)} '
          f'células por data, em {num(CEL.ufs.max(), 0)} UFs. Fortaleza recebe previsões, mas fica fora do treino e das '
          'medidas, para não contar o Ceará duas vezes.'),
    ('h2', '3.3. Análise das séries temporais'),
    ('p', 'As taxas mensais de entrada e de saída, por 100 vínculos do mês anterior, foram analisadas como séries '
          'temporais. A decomposição STL robusta [Cleveland et al. 1990], com período de 12 meses, separa a tendência, '
          'a sazonalidade e o resto, e a força de cada parte vai de 0 a 1 [Hyndman e Athanasopoulos 2021]. Os testes '
          'ADF [Dickey e Fuller 1979] e KPSS [Kwiatkowski et al. 1992] verificam se a série oscila em torno de um '
          'nível, e o de Ljung-Box [Ljung e Box 1978], com 12 defasagens, se um mês ajuda a prever os seguintes. Para '
          'medir a reversão, calculou-se, nas células de idade e vínculo, a correlação de Spearman entre a variação da '
          'taxa de saída nos 12 meses até cada data e a dos 12 meses seguintes.'),
    ('h2', '3.4. Divisão dos dados'),
    ('p', 'Não há divisão aleatória, que misturaria passado e futuro. A avaliação usa a origem móvel [Tashman 2000]: em '
          'cada uma de 13 datas mensais, as origens, de setembro de 2024 a setembro de 2025, os métodos são treinados '
          'só com janelas de 12 meses já encerradas naquela data, a partir de abril de 2023 (no M2, de maio de 2023, '
          'porque ele usa a variação do ano anterior), e preveem os 12 meses seguintes, que são comparados com o que '
          'aconteceu.'),
    ('h2', '3.5. Concorrentes e modelos'),
    ('p', 'A Tabela 2 resume os concorrentes. Os dois modelos são a média de dois métodos de natureza diferente [Wang et '
          'al. 2023]: uma regressão ridge [Hoerl e Kennard 1970], linear e com penalidade, e o XGBoost [Chen e '
          'Guestrin 2016], um conjunto de árvores de decisão. Os dois são globais, treinados com todas as células, UFs '
          'e os dois grupos ao mesmo tempo [Montero-Manso e Hyndman 2021]. As variáveis do M1 são as previsões das '
          'regras, as taxas de entrada e de saída e o saldo dos últimos 12 meses, da Hapvida e do mercado na mesma '
          'célula, o tamanho da célula, a participação da Hapvida nela, o grupo e a categoria. O M2 recebe essas e mais '
          'sete, todas ligadas à reversão: as taxas de saída atuais dos dois grupos e a diferença entre elas, a '
          'variação de cada uma no último ano e a diferença entre elas, e o escore da persistência. Não houve ajuste de '
          'hiperparâmetros, para não escolher o modelo olhando o teste. Tudo foi feito em Python '
          f'{sys.version.split()[0][:4]}, com pandas {_v(pd)}, scikit-learn {_v(sklearn)}, XGBoost {_v(xgboost)} e '
          f'statsmodels {_v(statsmodels)}.'),
    ('tab', tab_concorrentes('Tabela 2. Concorrentes, o que cada um prevê e seus parâmetros')),
]

METODO_AVALIACAO = [
    ('h2', '3.6. Avaliação'),
    ('p', 'A pergunta principal é de risco. Em cada célula, a taxa de saída é o número de cancelamentos em 12 meses, '
          '*C*, para cada 100 vínculos ativos no início do período, *A*:'),
    ('eq', '*s* = 100 · *C* / *A*', 1),
    ('p', 'Sendo *h* a variação da taxa da Hapvida entre os 12 meses anteriores e os 12 meses seguintes, e *m* a do '
          'mercado na mesma célula, o escore de risco é'),
    ('eq', '*e* = mín(*h*, *h* − *m* − 1)', 2),
    ('p', 'e a célula é vermelha quando *e* > 0: a taxa da Hapvida sobe e sobe pelo menos 1 ponto a mais que a do '
          'mercado. Por exemplo, se a taxa da Hapvida passa de 30 para 33 por 100 e a do mercado de 25 para 26, então '
          '*h* = 3, *m* = 1 e *e* = 1, e a célula é vermelha. Cada concorrente calcula o escore com as suas previsões, '
          'e a medida é a área sob a curva ROC (AUC), aqui chamada de nota de ordenação: a probabilidade de uma célula '
          'que ficou vermelha ter escore maior que uma que não ficou [Hanley e McNeil 1982; Fawcett 2006]. A nota 0,5 '
          'é a de um sorteio, e 1, a de uma ordenação perfeita. Também se mediu o acerto no topo, a proporção de '
          'vermelhas entre as 10 células de maior escore. A segunda pergunta é o número de cancelamentos da Hapvida em '
          'cada célula, medido pelo WAPE, em que *y* é o valor real e *ŷ* a previsão:'),
    ('eq', 'WAPE = 100 · Σ |*ŷ* − *y*| / Σ *y*', 3),
    ('p', 'Para dizer que um método vence outro, exigem-se quatro condições: (1) o intervalo de confiança de 95% do '
          'ganho, obtido por reamostragem das UFs [Efron e Tibshirani 1993], fica acima de zero; (2) o valor p, '
          'corrigido pelo método de Holm [Holm 1979] para o número de testes, fica abaixo de 0,05; (3) o método vence '
          'em pelo menos 9 das 13 origens; e (4) não perde na mais recente. A reamostragem é por UF porque células da '
          'mesma UF não são independentes; foram 1.000 reamostragens na rodada 1 e 2.000 na rodada 2.'),
    ('p', 'Os testes foram feitos em duas rodadas, cada uma com o protocolo escrito e registrado com assinatura digital '
          '(*hash*) dos arquivos antes de rodar, para que nada pudesse ser ajustado depois de ver o resultado. Na '
          'rodada 1 (22/11/2026), o M1 foi comparado com o acaso e a regra simples, nos planos médico-hospitalares e '
          'odontológicos, num total de 192 testes; aqui só os médico-hospitalares são discutidos, e a correção de '
          'Holm considera todos os testes da família (48 no risco e 96 no número). Depois dela, percebeu-se que a '
          'persistência invertida, que não estava no protocolo, empatava com o M1. A rodada 2 (27/11/2026) teve então '
          'um único critério de sucesso, definido antes de rodar: o M2 só seria considerado melhor se vencesse a '
          'persistência invertida nas mesmas quatro condições acima, com a correção de Holm para os 8 recortes. Como '
          'usa as mesmas 13 origens e foi desenhada já sabendo da reversão, a rodada 2 não é um teste independente; o '
          'teste realmente novo serão os dados de 2027.'),
]

RESULT_SERIES = [
    ('h1', '4. Resultados Experimentais'),
    ('h2', '4.1. As séries de entrada e de saída'),
    ('p', f'Nos 12 meses até setembro de 2026, a Hapvida perdeu {num(-VAR_HAP)}% dos vínculos e o mercado cresceu '
          f'{num(VAR_MER)}%. A saída da Hapvida subiu de {num(S25)} para {num(S26)} por 100 vínculos do início do '
          f'período, e a entrada ficou em {num(E26)}; no mercado, foram {num(ME26)} e {num(MS26)}. A Figura 2 mostra '
          'as mesmas taxas mês a mês, com a tendência estimada pela STL, e a Tabela 3 resume os testes.'),
    ('fig', FIG + 'fig2_series_stl.png', 13.5,
     'Figura 2. Taxas mensais de entrada e de saída por 100 vínculos do mês anterior (linhas finas) e tendência da '
     'decomposição STL (linhas grossas), na Hapvida e no mercado, no Brasil e em Fortaleza'),
    ('tab', tab_series('Tabela 3. Diagnóstico das séries mensais de médico-hospitalar (testes a 5%; Ljung-Box com 12 '
                       'defasagens)')),
    ('p', f'A tendência da saída da Hapvida passou de {num(SH.tendencia_2024_09, 2)} para '
          f'{num(SH.tendencia_2026_09, 2)} por 100 vínculos por mês, enquanto a do mercado foi de '
          f'{num(SM.tendencia_2024_09, 2)} para {num(SM.tendencia_2026_09, 2)}. Em volta dessa tendência, a saída '
          f'mensal não tem memória: a autocorrelação de um mês é de {num(SH.acf1, 2)}, e o Ljung-Box não rejeita o '
          f'ruído (p = {pval(SH.ljungbox_p12)}). A sazonalidade da saída é fraca ({num(SH.forca_sazonal, 2)}). A '
          f'entrada, ao contrário, tem calendário forte ({num(EH.forca_sazonal, 2)}), com pico em '
          f'{mes(EH.mes_pico)} na Hapvida e em {mes(EM.mes_pico)} no mercado. O ADF rejeita a raiz unitária e o KPSS '
          'não rejeita a estacionariedade na maioria das séries: as taxas oscilam em torno de um nível que muda '
          'devagar. Para a previsão, isso quer dizer que o número de cancelamentos de um mês é quase todo ruído em '
          'volta da tendência.'),
    ('p', 'A alta da saída não se concentrou no fim do período. De outubro de 2025 a junho '
          f'de 2026, saíram da Hapvida {mil(D_OUT_JUN)} mil vínculos a mais que um ano antes; de julho a setembro de '
          f'2026, foram {mil(D_JUL_SET)} mil a mais. Dos {num(SUBIDA)} pontos de aumento da '
          f'saída, {num(dec("vinculo", "titular"))} vieram de titulares, {num(dec("contratacao", "empresarial"))} do '
          f'plano empresarial e {num(dec("uf", "SP"))} de São Paulo; a saída subiu em todas as faixas etárias.'),
    ('p', f'Fortaleza mostra outro padrão. A Hapvida tinha {mil(FH26)} mil vínculos na cidade em setembro de 2026, '
          f'{num(-FVAR)}% a menos que um ano antes, e o mercado, {mil(FM26)} mil, com alta de {num(FMVAR)}%. Ali, a '
          f'saída ficou estável (tendência de {num(FSH.tendencia_2024_09, 2)} e {num(FSH.tendencia_2026_09, 2)} por mês), '
          f'e a entrada caiu: a tendência foi de {num(FEH.tendencia_2024_09, 2)} para {num(FEH.tendencia_2026_09, 2)} '
          f'por mês, e a soma de 12 meses, de {num(FE25)} para {num(FE26)} por 100. A série de entradas tem dois picos '
          f'de dezembro (Figura 2): {mil(NV5["FOR_entradas_2021-12"], 1)} mil entradas em 2021 e '
          f'{mil(NV5["FOR_entradas_2023-12"], 1)} mil em 2023, '
          f'{num(NV5["FOR_entradas_2023-12_empresarial_pct"], 0)}% em planos empresariais, sem transferência de '
          'carteira, que explicam a alternância de anos fortes e fracos nas entradas anuais.'),
    ('p', 'Por fim, a variação da taxa de saída de uma célula num ano tende a se inverter no ano seguinte. A correlação '
          f'de Spearman entre as duas variações foi de {num(RH.spearman, 2)} na Hapvida e de {num(RM.spearman, 2)} no '
          f'mercado, e de {num(RH4.spearman, 2)} no quarto de células maiores da Hapvida (mediana de '
          f'{mil(RH4.ativos_mediana, 0)} mil vínculos). Por isso a reversão não é só ruído de células pequenas; parte é '
          'regressão à média [Barnett et al. 2005], e parte parece ser dinâmica real da carteira. Esse é o sinal que os '
          'métodos de risco podem aproveitar.'),
]


# ------------------------------------------------------------------ rodada 2, erros e lista
P2 = pd.read_csv(f'{R2}/placar_rodada2.csv').set_index('corte').loc[CORTES]
assert (P2.veredito == 'não vence').all()
ERR_T = pd.read_csv(f'{D5}/erros_por_origem.csv').set_index('origem')
ERR_G = pd.read_csv(f'{D5}/erros_por_tipo.csv')
ERR_TOP = pd.read_csv(f'{D5}/erros_topo10_resumo.csv').set_index('metodo')
ERR_TOPC = pd.read_csv(f'{D5}/erros_topo10.csv')
LT = pd.read_csv(f'{D5}/lista_2027_invertida_top10.csv')
LN = pd.read_csv(f'{D5}/lista_2027_nucleo.csv')
LR = pd.read_csv(f'{D5}/lista_2027_resumo.csv').iloc[0]
INV1 = 1 - RC1.auc_persistencia
D1 = RC1.auc_modelo - INV1
IV = P2.loc['idade x vinculo']
MELHOR_M2 = [k for k in CORTES if P2.loc[k, 'M2_x_invertida_ganho'] > 0]
PIOR_SEG = [k for k in CORTES if P2.loc[k, 'M2_x_invertida_ic_sup'] < 0]
INICIO_T, MEIO_T, FIM_T = ['2024-09', '2024-10', '2024-11', '2024-12', '2025-01'], ['2025-03', '2025-04', '2025-05',
                                                                                   '2025-06'], ['2025-07', '2025-08',
                                                                                                '2025-09']


def eg(grupo, cat, k):
    x = ERR_G[ERR_G.grupo.eq(grupo) & ERR_G.categoria.eq(cat)]
    assert len(x) == 1
    return float(x[k].iloc[0])


def falsos(metodo, n=1):
    x = ERR_TOPC[ERR_TOPC.metodo.eq(metodo) & ~ERR_TOPC.vermelha]
    return x.uf.value_counts().head(n)


F_INV, F_M2 = falsos('invertida', 1), falsos('M2', 3)
FALSO_MED = {k: ERR_TOPC[ERR_TOPC.metodo.eq(k) & ~ERR_TOPC.vermelha].escore_real.median() * 100
             for k in ('M2', 'invertida', 'M1')}
UF_LONGO = {'AM': 'Amazonas', 'RJ': 'Rio de Janeiro', 'DF': 'Distrito Federal', 'GO': 'Goiás', 'MS': 'Mato Grosso do Sul',
            'MT': 'Mato Grosso', 'SE': 'Sergipe', 'MA': 'Maranhão', 'SC': 'Santa Catarina', 'ES': 'Espírito Santo'}


EXTENSO = {2: 'dois', 3: 'três', 4: 'quatro', 5: 'cinco', 6: 'seis', 7: 'sete'}


def ic(v):
    """Limite de intervalo com 2 casas; com 3 quando arredondar para zero esconderia o sinal (ex.: −0,002)."""
    return num(v, 3) if v != 0 and abs(v) < 0.005 else num(v, 2)


def tab_risco(legenda):
    linhas = [['Recorte', 'Vermelhas', 'Regra', 'Invertida', 'M1', 'M2', 'M2 − invertida [IC 95%]', 'p',
               'Origens', 'Topo 10: invertida, M1, M2']]
    for k in CORTES:
        r = P2.loc[k]
        linhas.append([NOME[k], pct(r.vermelhas) + '%', num(r.auc_regra, 2), num(r.auc_invertida, 2),
                       num(r.auc_M1, 2), num(r.auc_M2, 2),
                       f'{num(r.M2_x_invertida_ganho, 2)} [{ic(r.M2_x_invertida_ic_inf)}; '
                       f'{ic(r.M2_x_invertida_ic_sup)}]', pval(r.M2_x_invertida_p_holm),
                       num(r.M2_x_invertida_datas, 0),
                       f'{pct(r.top10_invertida)}, {pct(r.top10_M1)}, {pct(r.top10_M2)}%'])
    return {'legenda': legenda, 'larguras': [1250, 950, 600, 850, 550, 550, 1400, 550, 750, 1050], 'linhas': linhas,
            'grupos': [('', 2), ('Nota de ordenação (AUC)', 4), ('M2 contra a invertida (rodada 2)', 3), ('', 1)],
            'fonte': 16, 'espaco': 10}


def tab_componentes(legenda):
    linhas = [['Recorte', 'Ridge', 'XGBoost', 'Média', 'Ridge', 'XGBoost', 'Média']]
    for k in CORTES:
        r = P2.loc[k]
        linhas.append([NOME[k]] + [num(r[f'auc_{c}'], 2) for c in ('M1_ridge', 'M1_xgb', 'M1', 'M2_ridge', 'M2_xgb',
                                                                    'M2')])
    return {'legenda': legenda, 'larguras': [2500, 1000, 1000, 1000, 1000, 1000, 1000], 'linhas': linhas,
            'grupos': [('', 1), ('M1 (prevê o número)', 3), ('M2 (prevê o escore)', 3)], 'fonte': 16, 'espaco': 10}


def tab_lista(legenda):
    linhas = [['Posição', 'UF', 'Faixa etária', 'Vínculo', 'Vínculos da Hapvida', 'Hapvida', 'Mercado',
               'Posição no M2', 'Posição no M1']]
    for _, r in LT.iterrows():
        linhas.append([num(r.pos_invertida, 0), r.uf, r.faixa.replace(' anos', ''), r.vinculo, num(r.hap_ativos, 0),
                       f'{num(r.hap_saida_ate_2025)} → {num(r.hap_saida_ate_2026)}',
                       f'{num(r.mer_saida_ate_2025)} → {num(r.mer_saida_ate_2026)}', num(r.pos_M2, 0),
                       num(r.pos_M1, 0)])
    return {'legenda': legenda, 'larguras': [700, 450, 1150, 1050, 1000, 1150, 1150, 850, 850], 'linhas': linhas,
            'grupos': [('', 5), ('Saídas por 100 vínculos (12 meses até 09/2025 → até 09/2026)', 2), ('', 2)],
            'fonte': 16, 'espaco': 10}


def m(lista, col, k='idade_vinculo'):
    return ERR_T.loc[lista, f'{col}_{k}' if k else col]



# ------------------------------------------------------------------ panorama dos testes (o que dá para prever)
NUM_ALL = pd.read_csv(f'{R1}/placar_numero.csv')


def _n(cob, med, grupo):
    return NUM_ALL[NUM_ALL.cobertura.eq(cob) & NUM_ALL.medida.eq(med) & NUM_ALL.grupo.eq(grupo)]


def _r(med):
    return RISCO1[RISCO1.medida.eq(med)]


def fx(s, casas=1):
    return faixa(s.min(), s.max(), casas)


def tab_panorama(legenda):
    L = [['O que se prevê (12 meses à frente)', 'Medida', 'Acaso', 'Regra simples', 'Modelo (M1)', 'Quem resolve']]
    for rot, cob, med, g in (('Vidas ativas da Hapvida', 'saude', 'ativos', 'Hapvida'),
                             ('Vidas ativas do mercado', 'saude', 'ativos', 'Demais'),
                             ('Entradas da Hapvida', 'saude', 'aderidos', 'Hapvida'),
                             ('Cancelamentos da Hapvida', 'saude', 'cancelados', 'Hapvida')):
        x = _n(cob, med, g)
        quem = {'ativos': 'regra ou modelo, empatados', 'aderidos': 'ninguém com segurança',
                'cancelados': 'modelo erra menos, sem segurança'}[med]
        L.append([rot, 'WAPE (%)', fx(x.wape_acaso), fx(x.wape_regra), fx(x.wape_modelo), quem])
    for rot, med, quem in (('Onde a Hapvida perde mais vidas que o mercado', 'ativos', 'regra, modelo e persistência'),
                           ('Onde a entrada da Hapvida cai mais', 'aderidos', 'regra e modelo, empatados'),
                           ('Onde a saída da Hapvida piora mais', 'cancelados', 'regra invertida e modelos, empatados')):
        x = _r(med)
        L.append([rot, 'AUC', '0,50', fx(x.auc_regra, 2), fx(x.auc_modelo, 2), quem])
    x = _n('odonto', 'cancelados', 'Demais')
    L.append(['Cancelamentos odontológicos do mercado', 'WAPE (%)', fx(x.wape_acaso), fx(x.wape_regra),
              fx(x.wape_modelo), f'modelo, com segurança em {int((x.veredito == "MODELO JUSTIFICADO").sum())} recortes'])
    return {'legenda': legenda, 'larguras': [2500, 850, 1000, 1100, 1100, 1950], 'linhas': L, 'fonte': 16, 'espaco': 10}


PAN_AT = _n('saude', 'ativos', 'Hapvida')
PAN_ATM = _n('saude', 'ativos', 'Demais')
PAN_RA = _r('ativos')
PAN_OD = _n('odonto', 'cancelados', 'Demais')
PANORAMA = [
    ('h2', '4.2. Panorama: o que dá para prever'),
    ('p', 'A Tabela 4 resume os testes de médico-hospitalar da rodada 1, nos oito recortes, e o único cenário de todo o '
          'protocolo em que o modelo venceu com segurança. Com dados públicos, muita coisa é previsível 12 meses à '
          f'frente. As vidas ativas da Hapvida são previstas com erro de {fx(PAN_AT.wape_regra)}% pela regra simples, e '
          f'as do mercado com {fx(PAN_ATM.wape_regra)}%. Onde a Hapvida vai perder mais vidas que o mercado é apontado '
          f'com nota de até {num(PAN_RA.auc_modelo.max(), 2)}, e onde a entrada vai cair, com nota de até '
          f'{num(_r("aderidos").auc_modelo.max(), 2)}. Em quase todos esses casos, porém, uma regra simples já faz o '
          'trabalho, e o modelo não acrescenta com segurança. A exceção é o número de cancelamentos de planos '
          f'odontológicos do mercado, em que o modelo errou {fx(PAN_OD.wape_modelo)}%, contra {fx(PAN_OD.wape_regra)}% '
          f'da regra e {fx(PAN_OD.wape_acaso)}% do acaso, e passou em todos os critérios em '
          f'{int((PAN_OD.veredito == "MODELO JUSTIFICADO").sum())} recortes. As seções seguintes detalham o risco de '
          'cancelamento da Hapvida, o cenário principal.'),
    ('tab', tab_panorama('Tabela 4. Panorama da rodada 1: erro (WAPE, menor é melhor) ou nota de ordenação (AUC, '
                         'maior é melhor) nos oito recortes, de cada concorrente')),
]

RESULT_RISCO = [
    ('h2', '4.3. Risco de cancelamento'),
    ('p', f'Na rodada 1, o M1 teve nota de ordenação {entre(RC1.auc_modelo.min(), RC1.auc_modelo.max())} nos oito '
          f'recortes, contra {faixa(RC1.auc_regra.min(), RC1.auc_regra.max())} da regra simples, e passou nas quatro '
          'condições contra o acaso e a regra nos quatro recortes cruzados, com valor p corrigido de '
          f'{pval(RC1.loc[CRUZADOS, "mr_p_holm"].max())}, no limite da resolução do teste. A regra simples fica perto do '
          'sorteio porque foi escolhida pelo erro no número, e não para ordenar. A persistência teve nota '
          f'{entre(RC1.auc_persistencia.min(), RC1.auc_persistencia.max())}, bem abaixo do sorteio, como a reversão da '
          f'Seção 4.1 faz esperar. Invertida, ela tem nota {entre(INV1.min(), INV1.max())}, praticamente igual à do M1: '
          'a diferença '
          f'ficou {entre(D1.min(), D1.max())}, sem significância em nenhum recorte.'),
    ('p', 'A rodada 2 deu ao modelo uma chance justa. O M2, treinado direto no escore de risco e com sete atributos de '
          f'reversão, teve nota {entre(P2.auc_M2.min(), P2.auc_M2.max())} e não venceu a persistência invertida em '
          f'nenhum recorte (Tabela 5 e Figura 3). Foi melhor em {EXTENSO[len(MELHOR_M2)]} recortes '
          f'({"; ".join(NOME[k] for k in MELHOR_M2)}), mas sem significância (valor p '
          f'corrigido de pelo menos {pval(P2.loc[MELHOR_M2, "M2_x_invertida_p_holm"].min())}), e ficou abaixo dela nos '
          'demais; no recorte com as três aberturas, o intervalo de confiança da diferença ficou todo abaixo de zero '
          f'({num(P2.loc[PIOR_SEG[0], "M2_x_invertida_ic_inf"], 2)} a '
          f'{num(P2.loc[PIOR_SEG[0], "M2_x_invertida_ic_sup"], 3)}). Contra a regra simples do protocolo, o M2 '
          f'ganhou de {faixa(P2.M2_x_regra_ganho.min(), P2.M2_x_regra_ganho.max())} na nota, vantagem parecida com a do '
          f'M1 ({faixa(RC1.mr_ganho.min(), RC1.mr_ganho.max())}). O sinal que permite ordenar o risco é a reversão, e '
          'uma regra de uma linha o captura tão bem quanto os modelos. É o que a literatura de previsão encontra com frequência [Makridakis et al. 2022], e mostra por '
          'que a escolha da referência decide a conclusão.'),
    ('fig', FIG + 'fig3_auc_recortes.png', 13.0,
     'Figura 3. Nota de ordenação (área sob a curva ROC, média das 13 origens) da regra simples, da persistência '
     'invertida, do M1 e do M2 no risco de cancelamento da Hapvida'),
    ('tab', tab_risco('Tabela 5. Risco de cancelamento da Hapvida contra o mercado nos 8 recortes: células vermelhas, '
                      'nota de ordenação dos concorrentes, comparação do M2 com a persistência invertida (ganho, valor '
                      'p corrigido para 8 testes e origens em que o M2 é melhor, de 13) e acerto no topo 10')),
    ('p', 'A Figura 4 mostra as curvas ROC no recorte de idade e vínculo, com as 13 origens juntas. Cada curva diz '
          'quantas das células que de fato pioraram o método aponta para cada proporção de alarmes falsos aceita. As '
          'curvas da persistência invertida, do M1 e do M2 ficam praticamente sobrepostas, bem acima da diagonal do '
          'sorteio, e a da regra simples fica sobre ela.'),
    ('fig', FIG + 'fig4_roc.png', 8.5,
     'Figura 4. Curvas ROC do risco de cancelamento no recorte de idade e vínculo, com as 13 origens juntas; entre '
     'parênteses, a área sob a curva desse conjunto, que difere pouco da média por origem da Tabela 5'),
    ('h2', '4.4. Comparação entre os modelos'),
    ('p', 'A Tabela 6 separa os componentes. No M1, o ridge sozinho teve nota '
          f'{entre(P2.auc_M1_ridge.min(), P2.auc_M1_ridge.max())}, quase igual à da média, e o XGBoost, '
          f'{entre(P2.auc_M1_xgb.min(), P2.auc_M1_xgb.max())}: a parte linear carrega o resultado. No M2, os dois '
          f'componentes se alternam, com o ridge {entre(P2.auc_M2_ridge.min(), P2.auc_M2_ridge.max())} e o XGBoost '
          f'{entre(P2.auc_M2_xgb.min(), P2.auc_M2_xgb.max())}. Em nenhum recorte a média foi claramente melhor que o '
          'melhor dos seus componentes, e treinar o modelo direto no escore de risco não o deixou melhor que o M1.'),
    ('tab', tab_componentes('Tabela 6. Nota de ordenação de cada componente dos modelos e da média, nos 8 recortes')),
    ('h2', '4.5. Análise de erros'),
    ('p', 'Os erros foram analisados no recorte de idade e vínculo, o da lista de 2027. Primeiro, o desempenho muda no '
          'tempo. Nas origens de setembro de 2024 a janeiro de 2025, a nota da persistência invertida ficou em '
          f'{faixa(m(INICIO_T, "invertida").min(), m(INICIO_T, "invertida").max())} e a do M2, em '
          f'{faixa(m(INICIO_T, "M2").min(), m(INICIO_T, "M2").max())}. Nas três últimas origens, cujos 12 meses '
          'seguintes chegam a meados de 2026, quando a saída acelerou, a da invertida caiu para '
          f'{faixa(m(FIM_T, "invertida").min(), m(FIM_T, "invertida").max())}, e a do M2 ficou em '
          f'{faixa(m(FIM_T, "M2").min(), m(FIM_T, "M2").max())}. Isso sugere uma mudança no padrão das '
          'saídas, que a reversão não captura. Segundo, a invertida depende de haver sinal: nas células cuja piora '
          f'no último ano foi pequena, teve nota de {num(eg("piora no último ano (tamanho)", "pequena", "invertida"), 2)}, '
          f'contra {num(eg("piora no último ano (tamanho)", "pequena", "M2"), 2)} do M2; nas de piora grande, '
          f'{num(eg("piora no último ano (tamanho)", "grande", "invertida"), 2)}, contra '
          f'{num(eg("piora no último ano (tamanho)", "grande", "M2"), 2)}.'),
    ('p', 'Terceiro, no topo da lista. Nas 13 origens, das 130 posições do topo 10, o M1 acertou '
          f'{int(ERR_TOP.loc["M1", "acerto"])}, o M2 {int(ERR_TOP.loc["M2", "acerto"])} e a invertida '
          f'{int(ERR_TOP.loc["invertida", "acerto"])}. Dos {int(ERR_TOP.loc["invertida", "alarme falso"])} alarmes '
          f'falsos da invertida, {int(F_INV.iloc[0])} foram no {UF_LONGO[F_INV.index[0]]}: células cuja saída tinha '
          'caído e que não voltaram a piorar, provavelmente porque a carteira do estado cresceu com contratos novos. '
          'Os alarmes falsos do M2 se espalharam mais (' + ', '.join(f'{UF_LONGO[u]}, {int(n)}' for u, n in F_M2.items())
          + f'). Os alarmes falsos não foram quase acertos: o escore real mediano deles foi de {num(FALSO_MED["M2"], 1)} '
          f'pontos no M2 e de {num(FALSO_MED["invertida"], 1)} na invertida, longe do limite de zero.'),
]


PERDEU_ULTIMA = int((NC.ma_ultima < 0).sum())
assert not NC.veredito.str.startswith('MODELO').any()
ADER = RISCO1[RISCO1.medida.eq('aderidos')]
_p = pd.read_parquet(f'{R2}/previsao_2027_rodada2.parquet')
_p = _p[_p.corte.eq('idade x vinculo') & _p.valido].copy()
_p['pos'] = _p.escore_invertida.rank(ascending=False, method='first')
UF_TOP10PCT_AM = int(_p[_p.pos <= LR.dez_pct].uf.eq('AM').sum())
PLU = {'titular': 'titulares', 'dependente': 'dependentes'}
UF_EM = {'AM': 'no Amazonas', 'RJ': 'no Rio de Janeiro', 'MS': 'em Mato Grosso do Sul', 'MT': 'em Mato Grosso',
         'SE': 'em Sergipe', 'MA': 'no Maranhão', 'DF': 'no Distrito Federal', 'GO': 'em Goiás', 'SC': 'em Santa Catarina',
         'ES': 'no Espírito Santo', 'BA': 'na Bahia', 'PA': 'no Pará', 'CE': 'no Ceará'}

RESULT_FIM = [
    ('h2', '4.6. Número de cancelamentos'),
    ('p', f'A Tabela 7 traz a segunda pergunta. O M1 teve o menor erro nos oito recortes: WAPE de '
          f'{faixa(NC.wape_modelo.min(), NC.wape_modelo.max(), 1)}%, contra '
          f'{faixa(NC.wape_regra.min(), NC.wape_regra.max(), 1)}% da regra e '
          f'{faixa(NC.wape_acaso.min(), NC.wape_acaso.max(), 1)}% do acaso. Mas não passou nos critérios: perdeu para '
          f'o acaso na origem mais recente em {PERDEU_ULTIMA} dos 8 recortes, e, com 96 testes na família, o valor p '
          f'corrigido ficou entre {pval(NC.ma_p_holm.min())} e {pval(NC.ma_p_holm.max())}. É o que a Seção 4.1 faz '
          'esperar: o número mensal de saídas é quase todo ruído em volta da tendência, e o ganho médio do modelo não '
          'é estável de uma origem para outra.'),
    ('tab', tab_numero('Tabela 7. Número de cancelamentos da Hapvida em 12 meses: erro do acaso, da regra e do M1, e '
                       'comparação do M1 com o acaso (valor p corrigido para 96 testes)')),
    ('h2', '4.7. Lista de risco para 2027 e o caso de Fortaleza'),
    ('p', 'Como o M2 não venceu no recorte de idade e vínculo, a lista de 2027 usa, pela regra registrada antes da '
          'rodada 2, a persistência invertida, calculada com os dados até setembro de 2026 (Tabela 8). Ela aponta '
          'células em que a saída da Hapvida caiu no último ano, ou subiu menos que a do mercado, e que por isso tendem '
          f'a piorar. Das {num(LR.dez_pct, 0)} células do topo de 10%, {UF_TOP10PCT_AM} são do Amazonas, onde a '
          f'carteira cresceu de {mil(N["AM_ativos_2024-09"])} mil para {mil(N["AM_ativos_2025-09"])} mil vínculos no ano '
          f'até setembro de 2025 e a saída caiu, no ano seguinte, de {num(N["AM_saem_2025-09"])} para '
          f'{num(N["AM_saem_2026-09"])} por 100. A lista deve ser lida com cautela: no teste, o topo 10 da invertida '
          f'nesse recorte acertou só {pct(IV.top10_invertida)}%, perto da proporção de células vermelhas '
          f'({pct(IV.vermelhas)}%), e apenas {int(LR.top10_no_M2)} das 10 células estão entre as 10% de maior escore '
          f'do M2, e {int(LR.top10_no_M1)} entre as do M1. Só {int(LR.nucleo)} células estão no topo de 10% dos três '
          'métodos: '
          + '; '.join(f'{PLU[r.vinculo]} de {r.faixa} {UF_EM[r.uf]}' for _, r in LN.iterrows()) + '. Além disso, '
          f'{int((LT.hap_ativos < 3000).sum())} das 10 células da lista têm menos de 3 mil vínculos, e a taxa de saída de '
          'células tão pequenas oscila muito de um ano para outro.'),
    ('tab', tab_lista('Tabela 8. As dez células de maior risco para os 12 meses até 09/2027 pela persistência '
                      'invertida, recorte de idade e vínculo, com a posição de cada uma no M2 e no M1 (entre '
                      f'{num(LR.validas, 0)} células)')),
    ('p', f'Fortaleza não entra no topo de 10% de nenhum método: a melhor posição de uma das {num(LR.for_celulas, 0)} '
          f'células da cidade foi a {num(LR.for_pos_invertida, 0)}ª na invertida, a {num(LR.for_pos_M2, 0)}ª no M2 e a '
          f'{num(LR.for_pos_M1, 0)}ª no M1. Isso confirma a Seção 4.1: em Fortaleza, a perda vem da queda das '
          'entradas, e não da alta das saídas. Para o risco de queda das entradas, os métodos ordenam bem as células '
          f'(nota {entre(ADER.auc_modelo.min(), ADER.auc_modelo.max())} no M1 e '
          f'{entre(ADER.auc_regra.min(), ADER.auc_regra.max())} na regra simples, na rodada 1), sem vantagem segura do '
          'modelo, e o acompanhamento da cidade pode ser feito com a regra.'),
]

CONCLUSAO = [
    ('h1', '5. Conclusão'),
    ('p', 'Este trabalho testou se dados públicos da ANS permitem prever, 12 meses antes, onde a Hapvida vai perder '
          'clientes de planos médico-hospitalares. A resposta é sim. As vidas ativas da Hapvida e do mercado são '
          'previstas com erro pequeno, e as células em que a Hapvida vai perder mais vidas que o mercado, ou em que a '
          'saída vai piorar, são apontadas bem acima do sorteio, com dados que qualquer analista pode obter. O sinal '
          'que permite prever onde a saída piora é a reversão: a variação da saída num ano tende a se inverter no '
          'seguinte, também nas células grandes. Esse sinal é capturado por uma regra simples, validada em 13 datas, '
          'tão bem quanto por dois modelos de aprendizado de máquina, inclusive um treinado direto no risco e testado '
          'num protocolo registrado antes. O modelo só venceu com segurança no número de cancelamentos de planos '
          'odontológicos do mercado. O número de cancelamentos da Hapvida é o mais difícil de prever, porque a série '
          'mensal é quase toda ruído em volta da tendência.'),
    ('p', 'As contribuições são um procedimento reprodutível, com dados abertos e duas rodadas de testes registradas '
          'antes de rodar; uma regra de previsão simples e validada, que pode ser atualizada a cada mês; a análise das '
          'séries de entrada e saída, que explica os resultados; e um alerta de método: comparado só com as regras do '
          'primeiro protocolo, o modelo pareceria muito melhor do que é. Para o caso estudado, o risco de saída se '
          'concentra no Amazonas, onde a carteira cresceu depressa, e Fortaleza perde vínculos pela queda das '
          'entradas, e não pela saída.'),
    ('p', 'O estudo tem limitações. A contagem é de vínculos, e não de pessoas; a base não separa o cancelamento pedido '
          'pelo cliente do decidido pela operadora, e encerramentos de contratos decididos pela empresa são eventos que o '
          'histórico não antecipa; a ANS revisa meses passados; as janelas de origens vizinhas se '
          'sobrepõem, e os valores p são aproximados; a rodada 2 usou as mesmas origens da primeira; e o estudo mostra '
          'onde o risco é maior, mas não por quê. Como trabalhos futuros, propõe-se testar a lista com os dados reais '
          'de 2027, o teste de fato independente; separar os cancelamentos decididos pela operadora quando houver '
          'informação pública; estudar as entradas, que explicam o caso de Fortaleza; e descer ao nível de município.'),
    ('h1', '6. Links'),
    ('bullet', 'Link para o vídeo da apresentação: [inserir o link do vídeo após a gravação]'),
    ('bullet', 'Link para o repositório do projeto (códigos, protocolos e resultados): '
               'https://github.com/sandropenha123/risco-cancelamento-planos-ans'),
    ('bullet', 'Beneficiários (ANS): https://dadosabertos.ans.gov.br/FTP/PDA/informacoes_consolidadas_de_beneficiarios-024/'),
    ('bullet', 'Cadastro de operadoras (ANS): https://dadosabertos.ans.gov.br/FTP/PDA/operadoras_de_plano_de_saude_ativas/'),
]

REFERENCIAS = [
    ('h1', 'Referências'),
    ('ref', 'ANS (2026a). Informações consolidadas de beneficiários. Portal de Dados Abertos da Agência Nacional de Saúde '
            'Suplementar. Disponível em: https://dadosabertos.ans.gov.br/FTP/PDA/'
            'informacoes_consolidadas_de_beneficiarios-024/. Acesso em: 5 nov. 2026.'),
    ('ref', 'ANS (2026b). Operadoras de planos de saúde ativas e canceladas. Portal de Dados Abertos da Agência Nacional '
            'de Saúde Suplementar. Disponível em: https://dadosabertos.ans.gov.br/FTP/PDA/. Acesso em: 22 nov. 2026.'),
    ('ref', 'Atra, P. G. (2020). *Análise econômica de uma fusão de empresas líderes no setor de saúde suplementar*. '
            'Trabalho de Formatura (Engenharia de Produção), Escola Politécnica da Universidade de São Paulo, São Paulo.'),
    ('ref', 'Barnett, A. G., van der Pols, J. C., and Dobson, A. J. (2005). Regression to the mean: what it is and how '
            'to deal with it. *International Journal of Epidemiology*, 34(1):215–220.'),
    ('ref', 'Chen, T. and Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proceedings of the 22nd ACM '
            'SIGKDD International Conference on Knowledge Discovery and Data Mining*, pages 785–794. ACM.'),
    ('ref', 'Cleveland, R. B., Cleveland, W. S., McRae, J. E., and Terpenning, I. (1990). STL: A seasonal-trend '
            'decomposition procedure based on loess. *Journal of Official Statistics*, 6(1):3–73.'),
    ('ref', 'Coimbra, G. T., Santos, V. H. R., Maia, P. A., Silva, L. O., Souza, R. P., Silva, F. A., and Silva, T. R. '
            'M. B. (2023). Previsão de churn na borda: uma solução com atributos temporais e preservação de privacidade. '
            'In *Anais do Simpósio Brasileiro de Computação Ubíqua e Pervasiva (SBCUP)*, pages 121–130. SBC.'),
    ('ref', 'Dickey, D. A. and Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a '
            'unit root. *Journal of the American Statistical Association*, 74(366):427–431.'),
    ('ref', 'Efron, B. and Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall, New York.'),
    ('ref', 'Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8):861–874.'),
    ('ref', 'Günther, C.-C., Tvete, I., Aas, K., Sandnes, G., and Borgan, Ø. (2014). Modelling and predicting customer '
            'churn from an insurance company. *Scandinavian Actuarial Journal*, 2014(1):58–71.'),
    ('ref', 'Hanley, J. A. and McNeil, B. J. (1982). The meaning and use of the area under a receiver operating '
            'characteristic (ROC) curve. *Radiology*, 143(1):29–36.'),
    ('ref', 'Hoerl, A. E. and Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. '
            '*Technometrics*, 12(1):55–67.'),
    ('ref', 'Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of '
            'Statistics*, 6(2):65–70.'),
    ('ref', 'Hyndman, R. J. and Athanasopoulos, G. (2021). *Forecasting: principles and practice*. OTexts, Melbourne, '
            '3rd edition.'),
    ('ref', 'Jamjoom, A. A. (2021). The use of knowledge extraction in predicting customer churn in B2B. *Journal of Big '
            'Data*, 8:110.'),
    ('ref', 'Kwiatkowski, D., Phillips, P. C. B., Schmidt, P., and Shin, Y. (1992). Testing the null hypothesis of '
            'stationarity against the alternative of a unit root. *Journal of Econometrics*, 54(1–3):159–178.'),
    ('ref', 'Ljung, G. M. and Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika*, '
            '65(2):297–303.'),
    ('ref', 'Makridakis, S., Spiliotis, E., and Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, '
            'and conclusions. *International Journal of Forecasting*, 38(4):1346–1364.'),
    ('ref', 'Montero-Manso, P. and Hyndman, R. J. (2021). Principles and algorithms for forecasting groups of time '
            'series: Locality and globality. *International Journal of Forecasting*, 37(4):1632–1653.'),
    ('ref', 'Reis, A. (2018). *Projeção das despesas assistenciais da saúde suplementar (2018-2030)*. Texto para '
            'Discussão n. 70, Instituto de Estudos de Saúde Suplementar (IESS), São Paulo.'),
    ('ref', 'Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *International '
            'Journal of Forecasting*, 16(4):437–450.'),
    ('ref', 'Verbeke, W., Dejaeger, K., Martens, D., Hur, J., and Baesens, B. (2012). New insights into churn prediction '
            'in the telecommunication sector: A profit driven data mining approach. *European Journal of Operational '
            'Research*, 218(1):211–229.'),
    ('ref', 'Wang, X., Hyndman, R. J., Li, F., and Kang, Y. (2023). Forecast combinations: An over 50-year review. '
            '*International Journal of Forecasting*, 39(4):1518–1547.'),
]

# ------------------------------------------------------------------ resumo, abstract e fim da introdução
RESUMO = (
    f'A Hapvida perdeu {num(-VAR_HAP)}% dos vínculos médico-hospitalares nos 12 meses até setembro de 2026, enquanto o '
    f'mercado cresceu {num(VAR_MER)}%. Este trabalho testa se dados públicos da ANS permitem prever, 12 meses antes, '
    'onde a Hapvida vai perder clientes. Em testes registrados antes de rodar, as vidas ativas foram '
    f'previstas com erro de {fx(PAN_AT.wape_regra)}%, e as células em que a Hapvida perde mais vidas que o mercado foram '
    f'ordenadas com área sob a curva ROC de até {num(PAN_RA.auc_modelo.max(), 2)}; onde a saída piora, de até '
    f'{num(P2.auc_invertida.max(), 2)}. A análise das séries mostrou que a variação da saída num ano tende a se inverter '
    'no seguinte, e uma regra simples que usa essa inversão previu tão bem quanto modelos de ridge e XGBoost.'
)
ABSTRACT = (
    f'Hapvida lost {en(-VAR_HAP, 1)}% of its medical plan members in the 12 months to September 2026, while the market '
    f'grew {en(VAR_MER, 1)}%. This work tests whether open data from the Brazilian regulator (ANS) can predict, 12 '
    'months ahead, where Hapvida will lose members. In tests registered before running, active members '
    f'were forecast with {en(PAN_AT.wape_regra.min(), 1)} to {en(PAN_AT.wape_regra.max(), 1)}% error, and the cells '
    'where Hapvida loses more members than the market were ranked with an area under the ROC curve of up to '
    f'{en(PAN_RA.auc_modelo.max())}; where cancellations worsen, up to {en(P2.auc_invertida.max())}. Time series '
    'analysis showed that yearly changes in cancellations tend to reverse, and a simple rule using this reversal '
    'predicted as well as ridge and XGBoost models.'
)

INTRO_FIM = [
    ('p', 'Para quem acompanha o setor, a pergunta prática não é só quanto a Hapvida vai perder, mas onde. Este trabalho '
          'busca responder: com dados públicos, é possível apontar, 12 meses antes, em que combinações de unidade da '
          'federação (UF), tipo de contratação, faixa etária e vínculo (titular ou dependente) a taxa de saída da '
          'Hapvida vai piorar mais que a do mercado? E um modelo de aprendizado de máquina faz isso melhor que regras '
          'simples? Não foram encontrados estudos que façam essa pergunta com dados públicos (Seção 2). Para isso, as séries mensais de entrada e saída foram analisadas (decomposição, estacionariedade '
          'e autocorrelação), e o acaso, regras simples e dois modelos de ridge e XGBoost foram comparados em 13 datas '
          'e 8 recortes, em duas rodadas de testes com protocolo registrado antes de rodar.'),
    ('p', 'O trabalho mostra que, com dados públicos, dá para prever 12 meses antes quantas vidas a Hapvida terá e onde '
          'ela vai perder mais clientes que o mercado; que o sinal que permite prever onde a saída piora é a reversão '
          'de um ano para o outro, capturada por uma regra simples tão bem quanto por dois modelos de aprendizado de '
          'máquina; e, pela análise das séries, por que o número de cancelamentos é difícil de prever e por que '
          'Fortaleza perde vínculos pela entrada.'),
    ('p', '**Declaração de vínculo.** O autor trabalha na Hapvida. Este estudo usa exclusivamente dados públicos da ANS. '
          'As análises e opiniões são do autor e não representam a '
          'posição da empresa. As demais operadoras aparecem somadas, como mercado, sem identificação.'),
    ('p', 'A Seção 2 apresenta os trabalhos relacionados; a Seção 3, a metodologia; a Seção 4, os resultados; e a Seção '
          '5, a conclusão, com as limitações e os trabalhos futuros.'),
]

CORPO = (INTRO_CONTEXTO + INTRO_FIM + TRABALHOS + METODO_DADOS + METODO_AVALIACAO + RESULT_SERIES + PANORAMA + RESULT_RISCO
         + RESULT_FIM + CONCLUSAO + REFERENCIAS)
