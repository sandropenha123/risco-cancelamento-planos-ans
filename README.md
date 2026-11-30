# Onde a Hapvida vai perder clientes?

Projeto Integrador da Especialização em Ciência de Dados (UTFPR). O artigo está em
[`artigo/Artigo_v5.pdf`](artigo/Artigo_v5.pdf).

**Pergunta:** com dados públicos da ANS, dá para apontar, 12 meses antes, em que combinações de UF, tipo de
contratação, faixa etária e vínculo a taxa de saída (cancelamento) da Hapvida vai piorar mais que a do mercado? E um
modelo de aprendizado de máquina faz isso melhor que regras simples?

**Resposta curta:**
- Dá para ordenar o risco bem acima do sorteio, com área sob a curva ROC de 0,63 a 0,73.
- O sinal que torna isso possível é a reversão: a variação da saída num ano tende a se inverter no ano seguinte.
- Uma regra simples que usa essa reversão empata com dois modelos de ridge e XGBoost, inclusive um modelo treinado
  direto no risco e testado num protocolo registrado antes de rodar.
- O número de cancelamentos não é previsível com segurança, porque a série mensal é ruído em volta da tendência.

**Declaração:** o autor trabalha na Hapvida. Só foram usados dados públicos da ANS e informações divulgadas pela
empresa ao mercado. As demais operadoras aparecem somadas, sem identificação.

## Dados

- **Beneficiários:** ANS, *Informações consolidadas de beneficiários* (PDA 024), de 05/2021 a 09/2026, divulgação de
  05/11/2026. São 1.820 arquivos, 25,4 GB e 946 milhões de linhas.
  - Link: https://dadosabertos.ans.gov.br/FTP/PDA/informacoes_consolidadas_de_beneficiarios-024/
- **Cadastro de operadoras ativas e canceladas (ANS):** usado para identificar os registros do grupo.
- **Os dados brutos não estão no repositório.** Para baixá-los, use `src/dados/baixar_base.py`.

## Como reproduzir

Python 3.12. Instale as dependências com `pip install -r requirements.txt`.

1. **Dados:**
   - `src/dados/baixar_base.py`: baixa a base da ANS;
   - `src/dados/conferir_base.py`: confere a cópia contra os arquivos de controle;
   - `src/dados/cubo.py`: monta o cubo, já sem transferência de carteira;
   - `src/dados/comum.py`: define o grupo.
2. **Rodada 1:** `src/rodada1/seis_cenarios.py`, que segue o protocolo de `protocolos/24_...md` e `25_...md`.
3. **Rodada 2:** `src/rodada2/rodada2_risco.py`, que segue o protocolo de `protocolos/30_...md`. Use primeiro a opção
   `--fumaca` para o teste de fumaça.
4. **Números, figuras e artigo:** `src/artigo/numeros_v4.py`, `auditoria_v4.py`, `numeros_v5.py`,
   `analise_erros_v5.py`, `lista_2027_v5.py` e `figuras_v5.py`. Depois, `gerar_artigo.py` com o modelo SBC e o
   `conteudo.py`.

Os scripts usam caminhos absolutos da máquina do autor, como `E:/dados_ans/...` e `E:/projeto_integrador/...`. Ajuste
esses caminhos no início de cada arquivo antes de rodar.

## Protocolos

Cada rodada teve o protocolo escrito e registrado, com o hash SHA-256 dos arquivos, antes de rodar. Os registros
estão em `protocolos/registro_protocolo_*.txt`. Os caminhos citados nos registros são os da pasta de trabalho
original, como `piloto_fluxos/seis_cenarios.py`; aqui, os mesmos arquivos estão em `src/` e `protocolos/`, com hashes
idênticos. Para conferir, use `sha256sum` em cada arquivo.

## Resultados

| Pasta | Conteúdo |
|---|---|
| `resultados/rodada1/` | Placares do número, do risco e da razão de dependentes; previsão para 2027 |
| `resultados/rodada2/` | Placar do M2 contra a regra invertida; notas por origem; células; conferência do M1; previsão para 2027 |
| `resultados/artigo/` | Números, séries temporais, análise de erros e lista de 2027 usados no artigo |

## Licença e uso

Código para fins acadêmicos. Os dados são da ANS, sob a licença do Portal de Dados Abertos.
