# 30 — Protocolo da segunda rodada: risco de cancelamento (27/11/2026)

Documento de estudo. Escrito **depois** de conhecer a rodada 1 (docs 26 e 29) e **antes** de rodar a rodada 2. Depois
do registro do hash (`piloto_fluxos/registro_protocolo_30.txt`) não se edita: qualquer mudança vira adendo.

## Por que existe

A análise do doc 29 mostrou que a persistência invertida empata com o modelo da rodada 1 (M1) nos 8 recortes. A
persistência invertida é a regra "onde a saída piorou no último ano, vai melhorar". Em 27/11, o autor pediu os
caminhos A e B. O caminho B dá ao modelo uma chance justa de vencer essa regra, com tudo decidido antes.

## O que continua igual à rodada 1

- **Dados:** cópia local da ANS (divulgação de 05/11/2026), médico-hospitalar, cancelamentos sem transferência de
  carteira.
- **Recortes e células:** os mesmos 8 recortes; as células e os mínimos (1.000 ativos e 100 cancelamentos, nos dois
  grupos); Fortaleza fora do treino e das medidas.
- **Origens:** as 13 da rodada 1, de 09/2024 a 09/2025, com horizonte de 12 meses.
- **Rótulo:** a célula é vermelha quando o escore real é maior que zero, com margem de 1 ponto.
- **Medidas:** a nota (AUC, média das 13 origens) e o acerto entre as 10 células de maior escore.

## O que é novo

1. **Concorrente de referência:** a persistência invertida. O escore dela é a piora observada nos 12 meses até a
   origem, com o sinal trocado.
2. **Modelo candidato M2:**
   - **Composição:** média de uma regressão ridge (alfa 10, atributos padronizados) e de um XGBoost de regressão.
   - **Parâmetros do XGBoost:** 200 árvores, profundidade 3, taxa de 0,05, amostragem de 0,8 nas linhas e nas
     colunas, penalidade 5 e semente 42.
   - **Alvo:** o escore de risco real dos 12 meses seguintes, limitado a −0,5 e 0,5. É o próprio escore que define
     o vermelho, e não o número de cancelamentos.
   - **Pesos:** iguais por célula.
   - **Atributos:** os mesmos do M1 (atributos da Hapvida e do mercado na célula), mais sete:
     - as taxas de saída atuais dos dois grupos e a diferença entre elas;
     - a variação da taxa de saída de cada grupo no último ano e a diferença entre elas;
     - o escore de persistência.
   - **Treino em cada origem t:** janelas s de 05/2023 (s = 24) até t − 12, só com células válidas nos dois grupos e
     sem Fortaleza.
   - **Sem ajuste de hiperparâmetros.**
3. **Componentes, só para descrever, sem veredito:** o ridge sozinho e o XGBoost sozinho, no M1 e no M2.
   - O M1 é refeito com a mesma semente.
   - Se a nota da média refeita diferir da gravada na rodada 1 em mais de 0,001 em algum recorte, a rodada para e o
     motivo é investigado antes de qualquer outro resultado.

## Teste principal: 8 testes, um por recorte

O M2 é comparado com a persistência invertida pelas quatro condições do protocolo:
1. o intervalo de confiança de 95% do ganho na nota, por reamostragem das UFs (2.000 vezes), fica acima de zero;
2. o valor p, com correção de Holm nos 8 testes, fica abaixo de 0,05;
3. o M2 é melhor em pelo menos 9 das 13 origens;
4. o M2 não é pior na origem mais recente.

**Veredito por recorte:** "M2 vence a regra invertida" ou "não vence".

## Comparações descritivas, sem veredito

- M1 contra a persistência invertida;
- M2 contra M1;
- M2 contra a regra do protocolo;
- os componentes;
- a persistência;
- o acerto entre as 10 primeiras células de todos os métodos.

## Lista de 2027 (regra decidida agora)

- **Se o M2 vencer no recorte de idade e vínculo,** a lista usa o M2: as células com escore previsto maior que zero,
  ordenadas pelo escore.
- **Se não vencer,** a lista usa a regra mais simples entre as que empatam, a persistência invertida, com as 10
  primeiras células. O texto informa quantas delas também estão entre as 10% de maior escore do M2 e do M1.

## Teste de fumaça

Antes da rodada, o código roda nas origens 37 a 39 (06/2024 a 08/2024), que ficam fora do teste. Serve só para ver se
o código funciona: nenhuma nota é impressa nem gravada.

## Correções

- Se o código falhar durante a rodada, a correção vai para um adendo com novo hash, antes de qualquer resultado ser
  lido.
- Não vale nenhuma mudança motivada pelo resultado.

## O que não vale

- Trocar atributos, hiperparâmetros, alvo, recortes, origens ou critérios depois de ver o resultado.
- Chamar a rodada 2 de teste independente. As origens são as mesmas da rodada 1, e o autor já sabe que a reversão
  existe. O teste realmente novo é a comparação com os dados de 2027, quando saírem.
- Esconder o resultado se o M2 perder. Ele vai para o artigo de qualquer forma.
