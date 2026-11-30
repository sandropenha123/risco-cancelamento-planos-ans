"""Definições do estudo Hapvida x mercado (somente dados públicos da ANS).

Grupo: registros cujo contato no cadastro de operadoras da ANS usa domínio do grupo (hapvida.com.br ou
intermedica.com.br), ativos e cancelados, consultados em 22/11/2026. A série é pró-forma: as carteiras
incorporadas contam como grupo em todo o período.
"""
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, 'dados')
COLETA = os.path.join(DADOS, 'ans_grupo_mercado')

ATIVAS = '368253 359017 348520 340782 392804 350249'.split()
INCORPORADAS = ('401196 323811 351563 402966 379891 343013 413275 324698 414298 325074 309338 328391 317501 414450 '
                '309699 360767 322946 368849 300683 006980 313891 413631 417823 348805 410632 346471 407755 414131 '
                '309192 314561 339245 410047 361712 306649 349755 349194 365319 302091 344362 361852 413038').split()
GRUPO = frozenset(ATIVAS + INCORPORADAS)

FAIXAS = ['0 a 18 anos', '19 a 23 anos', '24 a 28 anos', '29 a 33 anos', '34 a 38 anos', '39 a 43 anos',
          '44 a 48 anos', '49 a 53 anos', '54 a 58 anos', '59 anos ou mais']
CHAVES = ['mes', 'uf', 'grupo', 'cobertura', 'contratacao', 'faixa']
QTD = {'QT_BENEFICIARIO_ATIVO': 'ativos', 'QT_BENEFICIARIO_ADERIDO': 'aderidos',
       'QT_BENEFICIARIO_CANCELADO': 'cancelados'}
