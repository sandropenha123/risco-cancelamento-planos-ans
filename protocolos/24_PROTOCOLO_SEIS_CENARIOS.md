# 24 — Protocolo dos seis cenários (22/11/2026)

Documento de estudo. Escrito antes de treinar qualquer modelo destes cenários. Depois do registro do hash
(`piloto_fluxos/registro_protocolo.txt`) não se edita: qualquer mudança vira documento novo.

## Pedido do usuário

Seis cenários, 12 meses à frente, Hapvida x mercado, abertos por contratação, idade e vínculo (com a RDT, razão de
dependentes por titulares), para achar onde o modelo é melhor que o acaso e onde há risco ou informação reveladora.

| | Médico-hospitalar | Odontológico |
|---|---|---|
| Ativos | 1 | 2 |
| Aderidos | 3 | 4 |
| Cancelados | 5 | 6 |

## Dados

- Cópia local da divulgação de 05/11/2026 (65 meses). Grupo pró-forma de `comum.py`. Mercado é o resto, sem o grupo.
- Alvo de ativos: estoque em t+12. Alvo de aderidos e cancelados: soma de t+1 a t+12.
- Fluxos sem transferência de carteira, pela regra de `projeto_hapvida/src/cubo.py` (só passado e o próprio mês).
  O resultado com fluxos brutos sai como sensibilidade e não muda o veredito.
- Recortes separados: UF; UF x contratação; UF x idade; UF x vínculo. Fortaleza é relatada à parte: não treina nem
  entra nas métricas. Ficam fora UF XX e categorias não informadas do recorte em questão.
- Uma célula entra na data t se tem 1.000 ativos ou mais em t e, nos fluxos, 100 ou mais em 12 meses.

## Avaliação

- 13 origens mensais: 09/2024 a 09/2025. Treino, escolha de regra e padronização só com alvos encerrados até a origem.
- Acaso: no número, repetir o último valor (passeio aleatório); no risco, sorteio (AUC 0,5).
- Regra simples: uma por cenário, recorte e grupo, escolhida em cada origem pelo erro no passado, entre as listadas
  em `piloto_fluxos/seis_cenarios.py`.
- Um único modelo candidato: média de regressão ridge (alfa 10) e XGBoost (200 árvores, profundidade 3, taxa 0,05),
  global entre UFs e entre os dois grupos, sem ajuste de hiperparâmetros.
- Erro: WAPE em 12 meses.

## Vereditos do número (48 testes: 6 cenários x 4 recortes x 2 grupos)

Para dizer que A vence B, as quatro condições:
1. ganho de WAPE com IC de 95% por UF acima de zero;
2. p < 0,05 no teste de troca de sinal por UF, com correção de Holm nos 48 testes;
3. vence em 9 ou mais das 13 origens;
4. não perde na última origem.

| Veredito | Condição |
|---|---|
| MODELO JUSTIFICADO | vence o acaso e a regra simples |
| MODELO ÚTIL | vence o acaso e não a regra simples |
| REGRA BASTA | só a regra simples vence o acaso |
| NÃO JUSTIFICA | ninguém vence o acaso |

## Risco contra o mercado (24 testes: 6 cenários x 4 recortes, só Hapvida)

Vermelho nos 12 meses seguintes, com margem de 1 ponto:
- ativos: a Hapvida cai e varia pelo menos 1 ponto percentual pior que o mercado;
- aderidos: entram menos por 100 beneficiários e a piora supera a do mercado em 1 por 100 ou mais;
- cancelados: saem mais por 100 beneficiários e a piora supera a do mercado em 1 por 100 ou mais.

Mesmos vereditos, com AUC no lugar do erro e Holm nos 24 testes. Comparo também o acerto nos 10 primeiros com a
frequência de vermelhos.

## RDT

Dependentes / titulares de ativos, de aderidos e de cancelados, derivada das previsões do recorte de vínculo, sem
modelo novo (12 testes: 2 coberturas x 3 medidas x 2 grupos, com Holm). Por idade, o % de dependentes é descritivo.

## O que não vale

- Trocar modelo, regra, margem, período ou recorte depois de ver o placar e chamar de vitória.
- Esconder cenário perdedor: os 48, os 24 e os 12 são todos publicados.
- Chamar de prova em tempo real: a ANS revisa o passado, e os totais de ativos e de saldo deste período já foram
  vistos na exploração.
