# 25 — Adendo ao protocolo dos seis cenários: cruzamentos (22/11/2026)

Documento de estudo. Escrito antes de qualquer resultado real dos cenários: até aqui o motor só rodou em dados
sintéticos. Depois do registro do hash (`piloto_fluxos/registro_protocolo_25.txt`) não se edita.

## Pedido do usuário

"Não são só 6 cenários: tem a combinação entre eles." Além de cada abertura sozinha, os cruzamentos.

## O que muda no doc 24

1. **Recortes:** UF combinada com todas as combinações de contratação, idade e vínculo, 8 no total:
   - UF;
   - UF x contratação; UF x idade; UF x vínculo;
   - UF x contratação x idade; UF x contratação x vínculo; UF x idade x vínculo;
   - UF x contratação x idade x vínculo.
2. **Tamanho das famílias, com Holm em cada uma:**
   - número: 96 testes (2 coberturas x 3 medidas x 8 recortes x 2 grupos);
   - risco: 48 testes;
   - RDT: 48 testes (os 4 recortes com vínculo). Titular e dependente são pareados na mesma UF e nas mesmas
     outras aberturas.
3. **Execução:** um processo por cobertura e recorte, com XGBoost em 2 linhas de execução. O resultado não muda.

O resto do doc 24 continua valendo sem mudança: dados, alvo, transferência de carteira, mínimos por célula,
origens, regras, modelo, métricas, critérios de veredito e o que não vale.

## Consequência esperada

Nos recortes cruzados há mais células pequenas, que ficam de fora pelo mínimo de 1.000 ativos, e o ruído é maior.
Com mais testes, a correção de Holm fica mais exigente. Um cruzamento só conta como achado se passar nas mesmas
quatro condições.
