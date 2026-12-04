# 35 — Roteiro do vídeo do Projeto Integrador — 04/12/2026

Slides: `artigo/slides/Slides_ProjetoIntegrador.pdf`, com 16 slides. Também estão no GitHub, na pasta `artigo/`.

## 1. O que o professor pede

- **Duração:** de 8 a 15 minutos. O ideal é perto de 10. Este roteiro dá cerca de 12 min.
- **Conteúdo:** apresentar o projeto seguindo a estrutura do artigo: problema, trabalhos relacionados,
  metodologia, resultados e conclusão.
- **Item da nota:** o vídeo é o N6 e vale cerca de 1/6 da nota. Sem vídeo, ele vale zero.
- **Entrega:**
  - o link do vídeo vai dentro do artigo, na Seção 6;
  - o mesmo link vai na tarefa do Moodle, junto com o PDF, até 11/12.
- **Publicação:**
  - no YouTube, como "Não listado";
  - ou no Google Drive, com "Qualquer pessoa com o link".
  - Teste o link numa aba anônima antes de enviar.
- **O que conta a favor:**
  - áudio limpo;
  - seguir a ordem do artigo;
  - mostrar os resultados;
  - mostrar rapidamente o código.

## 2. Como gravar (sem PowerPoint)

| Opção | Como fazer | Quando usar |
|---|---|---|
| **Clipchamp** (já vem no Windows 11) | Abra o Clipchamp → "Gravar e criar" → "Tela e câmera". Escolha a tela com os slides, o microfone e, se quiser, a câmera no canto. Ele grava, deixa cortar o começo e o fim e exporta em MP4 | **Recomendado.** É o mais simples para ter a voz e o rosto e para cortar erros |
| **Ferramenta de Captura** (Win + Shift + R, no Windows 11) | Escolha a área da tela, ligue o microfone no menu e clique em Iniciar | Gravação rápida, só tela e voz |
| **OBS Studio** (gratuito; precisa instalar) | Cena com "Captura de tela" e "Dispositivo de captura de vídeo" (câmera) | Se quiser mais controle de imagem e som |
| **Google Meet** | Crie uma reunião só sua, compartilhe a tela e use "Gravar". O vídeo vai para o Drive | Se a sua conta Google tiver gravação habilitada |

**Para passar os slides:** abra `Slides_ProjetoIntegrador.pdf` no navegador ou no leitor de PDF, em tela cheia
(F11 ou Ctrl + L), e passe com as setas do teclado. Deixe `Slides_com_falas.pdf` ou este roteiro no celular, para ler
sem aparecer na gravação.

**Para mostrar o código (30 s, no slide 6):** antes de gravar, deixe uma aba aberta no repositório
(github.com/sandropenha123/risco-cancelamento-planos-ans) na pasta `protocolos/` e no arquivo
`src/rodada2/rodada2_risco.py`. Durante a gravação, troque de janela com Alt + Tab, mostre os arquivos e volte.

## 3. Dicas

1. **Som é o mais importante.** Use um fone com microfone; o do celular serve. Grave num cômodo fechado, com
   cortinas, longe de ventilador e ar-condicionado. Faça um teste de 20 segundos e escute antes de gravar tudo.
2. **Não leia palavra por palavra.** Use o roteiro como guia e fale com as suas palavras. Lido, o texto soa
   robótico. Ensaie uma vez inteira antes, cronometrando.
3. **Fale devagar.** Cerca de 130 palavras por minuto. Pare um segundo ao trocar de slide.
4. **Grave em partes, se preferir.** Dá para gravar slide por slide no Clipchamp e juntar depois. Errou? Pare, respire
   e repita a frase; depois corte o erro.
5. **Câmera é opcional,** mas aparecer no canto dá presença. Se usar: luz de frente (janela ou luminária atrás da
   tela), câmera na altura dos olhos e fundo neutro.
6. **Aponte para os números.** Nos slides com gráfico, mova o mouse devagar até o que está falando, por exemplo a
   linha do sorteio no slide 12.
7. **Mensagem positiva.** O fio do vídeo é: "com dados públicos dá para prever onde a Hapvida vai perder clientes, e
   o que funciona é uma regra simples bem validada". A comparação entre modelos é uma parte da história, não o
   centro.
8. **Antes de enviar,** assista ao vídeo inteiro uma vez e confira se a voz está audível do começo ao fim.

## 4. Roteiro, slide por slide (cerca de 12 min)

As falas são sugestões; adapte ao seu jeito.

### Slide 1 — Título (0:00 a 0:40)
"Olá, eu sou o Sandro Penha, aluno da Especialização em Ciência de Dados da UTFPR. Este é o meu Projeto Integrador:
'Onde a Hapvida vai perder clientes? Previsão do risco de cancelamento de planos médico-hospitalares em comparação com
o mercado'. O estudo usa apenas dados públicos da ANS, e as outras operadoras aparecem somadas, sem identificação."

### Slide 2 — O problema (0:40 a 1:40)
"Em setembro de 2026, a Hapvida tinha 8,4 milhões de vínculos em planos médico-hospitalares, 16% do mercado. Em 12
meses, a carteira dela encolheu 3,7%, enquanto a do restante do mercado cresceu 1,7%. O que mudou foram os
cancelamentos: para cada 100 vínculos, eram cancelados 34,5 por ano e passaram a ser 38,4. As adesões ficaram
praticamente iguais. A pergunta prática não é só quantos clientes a empresa vai perder, mas onde: em que estado, tipo de
contrato, faixa de idade e tipo de vínculo."

### Slide 3 — As perguntas (1:40 a 2:20)
"O trabalho tem duas perguntas. A primeira: com dados públicos, dá para apontar, com 12 meses de antecedência, onde o
cancelamento da Hapvida vai piorar mais que o do mercado? A segunda: um modelo de aprendizado de máquina faz isso melhor
que regras simples? E há uma lacuna: os estudos de cancelamento, o chamado churn, usam dados individuais de clientes
e perguntam quem vai sair. Não encontrei estudos que façam esta pergunta com dados públicos, comparando a empresa com o
mercado."

### Slide 4 — Trabalhos relacionados (2:20 a 3:00)
"Na literatura, Verbeke e colegas mostraram em telecomunicações que muitos classificadores empatam. Günther e colegas
estimaram a saída de clientes de uma seguradora mês a mês. Jamjoom usou dados de uma operadora de plano de saúde, e
Coimbra e colegas, num trabalho da SBC, criaram atributos a partir do comportamento no tempo. E a literatura de
previsão mostra que referências simples são difíceis de vencer. A diferença aqui: uso contagens públicas e pergunto
onde, não quem."

### Slide 5 — Dados e processo (3:00 a 3:50)
"Os dados são do Portal de Dados Abertos da ANS: 946 milhões de linhas, de maio de 2021 a setembro de 2026. Separei o
grupo Hapvida, com as empresas incorporadas, do resto do mercado, e retirei as transferências de carteira, que parecem
cancelamentos mas não são. A unidade de análise é a célula: um estado combinado com tipo de contratação, faixa etária e
vínculo. A figura mostra o caminho: dados, preparação, células, análise das séries, testes e a lista de risco."

### Slide 6 — Como testei (3:50 a 5:00, com 30 s de código)
"Como testei: em cada uma de 13 datas, de setembro de 2024 a setembro de 2025, os métodos usam só o passado e preveem
os 12 meses seguintes, que comparo com o que de fato aconteceu. Uma célula é vermelha quando o cancelamento da
Hapvida piora mais de 1 ponto acima do mercado. A medida é a nota de ordenação: 0,5 é um sorteio e 1 é acerto total. E,
para dizer que um método vence, exigi quatro critérios estatísticos, entre eles vencer em pelo menos 9 das 13 datas e
não perder na última. O mais importante: escrevi o protocolo e registrei uma assinatura digital dos arquivos antes de
rodar. Vou mostrar rapidamente."
*(Alt + Tab: mostre `protocolos/` e o `rodada2_risco.py` no GitHub.)*
"Aqui estão os protocolos e o registro do hash, e aqui o código da segunda rodada. Assim ninguém pode ajustar o teste
depois de ver o resultado."

### Slide 7 — A resposta curta (5:00 a 5:40)
"Antes do detalhe, a resposta curta. Com dados públicos dá para apontar, 12 meses antes, onde o cancelamento vai
piorar, com nota de até 0,73, contra 0,5 de um sorteio. Uma regra simples, a persistência invertida, faz isso tão bem quanto os modelos. O número
exato de cancelamentos é mais difícil: o modelo erra cerca de 10%, contra 14% de repetir o último ano, mas sem
segurança estatística."

### Slide 8 — A série (5:40 a 6:20)
"Analisei a taxa mensal de cancelamento como série temporal, com a decomposição STL. A tendência da Hapvida subiu de
3,0 para 3,5 cancelamentos por 100 vínculos ao mês, enquanto a do mercado ficou estável. Tirando tendência e
sazonalidade, o que sobra mês a mês é ruído: o teste de Ljung-Box não acha padrão."

### Slide 9 — De onde veio a alta (6:20 a 7:00)
"De onde veio a alta? A taxa anual subiu 3,9 pontos, de 34,5 para 38,4 cancelamentos por 100 vínculos. Os titulares
respondem por 3 desses pontos, os planos empresariais por 2,3 e São Paulo, sozinho, por 2,2."

### Slide 10 — A reversão (7:00 a 7:50)
"Este é o achado mais importante das séries. Cada ponto é a média de um décimo das células. As células cujo
cancelamento mais subiu num ano tendem a cair no ano seguinte, e as que mais caíram tendem a subir. A correlação foi
de menos 0,29 na Hapvida, e também nas células grandes, então não é só ruído de célula pequena. Esse é o sinal que
permite prever."

### Slide 11 — Resultado do risco (7:50 a 8:50)
"Na primeira rodada, o modelo M1, uma média de regressão ridge com XGBoost, teve nota de 0,63 a 0,71 e superou a regra
simples do protocolo, que ficou perto de 0,5. Mas a persistência, que repete a piora do último ano, ficou abaixo do
sorteio: onde o cancelamento piorou, ele tende a melhorar. Ao inverter essa regra, ela empata com o modelo. Então fiz
uma segunda rodada, também registrada antes, com um modelo novo treinado direto no risco. Ele também não superou a
regra invertida. Conclusão: o que permite prever é a reversão, e uma regra simples já a captura."

### Slide 12 — Curva ROC (8:50 a 9:20)
"A curva ROC mostra isso de forma visual. As curvas da regra invertida e dos dois modelos estão praticamente
sobrepostas, bem acima da diagonal do sorteio. E a regra do protocolo inicial está em cima da diagonal. A lição de
método: comparado só com ela, o modelo pareceria muito melhor do que é."

### Slide 13 — Análise de erros (9:20 a 10:00)
"Os métodos erram em momentos diferentes. Nas primeiras datas, a regra invertida foi bem melhor; nas últimas, quando o
cancelamento acelerou, ela caiu e o M2 ficou à frente. Quando a piora no último ano foi pequena, a regra tem pouco
sinal. Por isso a média empata, mas os erros não são os mesmos."

### Slide 14 — O número de cancelamentos (10:00 a 10:40)
"A outra pergunta era o número exato de cancelamentos da Hapvida. O modelo errou de 9,6 a 11,4%, contra 12,3 a 15,1%
de repetir os últimos 12 meses. Mas perdeu na data mais recente em 7 dos 8 recortes e não passou nos critérios. Só a regra simples passou
contra o acaso, e num único recorte. O motivo é o que a série mostrou: mês a mês é ruído."

### Slide 15 — Lista de risco para 2027 (10:40 a 11:20)
"Com os dados até setembro de 2026, montei a lista de risco para 2027. O Amazonas concentra o risco: 14 das 39
células do topo, num estado onde a carteira cresceu depressa. A lista pede cautela: no teste, o topo dela acertou 35%,
perto da proporção de células vermelhas, e metade das 10 primeiras células é pequena. Ela serve para escolher onde
olhar primeiro, não para decidir sozinha."

### Slide 16 — Conclusão (11:20 a 12:10)
"Concluindo: sim, dá para prever, com 12 meses de antecedência e só com dados públicos, onde a Hapvida vai perder
clientes. O padrão que permite isso é a reversão do cancelamento de um ano para o outro, e uma regra simples, a persistência invertida,
validada em 13 datas, faz o trabalho tão bem quanto modelos de aprendizado de máquina. O próximo passo é conferir a lista com os
dados reais de 2027. O código, os protocolos e os resultados estão no GitHub, no link do slide. Obrigado."

## 5. Depois de gravar

1. Assista ao vídeo inteiro e confira o som e a duração, que deve ficar entre 8 e 15 minutos.
2. Suba no YouTube como "Não listado", com o título do artigo, e teste o link numa aba anônima.
3. Me passe o link. Eu coloco no artigo (Seção 6), gero o PDF final e atualizo o GitHub.
4. Envie no Moodle até 11/12: o PDF do artigo e o link do vídeo.
