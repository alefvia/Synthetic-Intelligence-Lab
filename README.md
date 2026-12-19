# Synthetic Intelligence Lab v1.4

[Abrir painel](https://alefvia.github.io/Synthetic-Intelligence-Lab/) · [Como interpretar o diagnóstico](DECISION.md)

Escolha o mercado, confira a janela analisada e as hipóteses testadas, compare os pagamentos e simule cenários. O monitor ao vivo funciona apenas quando ativado no navegador. A pesquisa não compra contratos e não indica entradas.

## Histórico de versões

# Synthetic Intelligence Lab v1.3 — pesquisa pública de mercados e preços

Nova etapa de investigação: o workflow de coleta tenta consultar o catálogo público de até 11 símbolos (cinco de volatilidade e um representante de cada uma das seis famílias adicionais), e até dez propostas nominais de paridade por janela de meia hora. A tabela independente `study_quotes_v13` guarda observações de preços, sem credencial da corretora, ID da proposta, compras ou ordens. Limite: 30.000 observações; sem exclusão automática. O coletor histórico continua independente. São publicados apenas contagens, disponibilidade descritiva e uma referência matemática sob 50% de probabilidade; resultados pareados representam um tick posterior à captura e **não** a liquidação de um contrato ou lucro real. A investigação de novas famílias limita-se ao catálogo nesta fase: não presume disponibilidade binária ou oportunidade. Leia [documentação v1.3](PESQUISA_V13.md).

# Synthetic Intelligence Lab v1.2 — status operacional

**Coleta e publicação automáticas confirmadas:** 108.000 ticks reais acumulados, 60 blocos e 22,92% de cobertura por mercado na [execução 50536326374](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50536326374), com 111 testes aprovados e zero falhas. O [painel público](https://alefvia.github.io/Synthetic-Intelligence-Lab/) é atualizado após cada coleta bem-sucedida e publica apenas agregados, sem ticks brutos ou credenciais. Demonstrações fictícias permanecem separadas. A [primeira auditoria real](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50536458158) encontrou 200 hipóteses inconclusivas por insuficiência de cobertura; nenhuma estratégia validada. [Auditoria consolidada diária](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/workflows/consolidated.yml) programada para 00:17 BRT, sujeita à fila; o primeiro disparo diário ainda não foi observado. Consulte o [relatório operacional](STATUS_FINAL.md) e [ATIVACAO.md](ATIVACAO.md). As instruções abaixo são o histórico das versões anteriores.

# Synthetic Intelligence Lab v0.4 — pesquisa sem mensalidade

Coletor histórico de dados públicos, não executa ordens nem solicita credenciais da Deriv. A versão anterior permanece independente. O projeto é experimental, não comprova vantagem estatística.

## Ativação única (GitHub + Cloudflare)
1. Crie um **novo** repositório público em https://github.com/new (sugestão: synthetic-intelligence-lab). Não use um projeto existente. Código público; dados brutos e segredos não serão publicados. Se quiser manter o código privado, não use este workflow: ele bloqueia repositórios privados para evitar consumo faturável.
2. Em https://dash.cloudflare.com/, confirme que está no plano Workers Free e crie um banco D1 dedicado (nome sugerido: synthetic-lab). Não ative Workers Paid. Verifique as cotas compartilhadas da conta. Copie Account ID e Database ID. Crie um token de API com D1 Write limitado à conta necessária; não use chave global.
3. No novo repositório, faça upload do conteúdo deste pacote (incluindo a pasta oculta `.github/workflows/collect.yml`; se o upload web não preservar a pasta, crie o arquivo pelo caminho indicado). Não envie os bancos locais ou `status.json`.
4. Em Settings → Secrets and variables → Actions, crie os secrets `CF_ACCOUNT_ID`, `CF_DATABASE_ID`, `CF_D1_TOKEN`. Não cole o token no chat, código ou logs. Na aba Variables, crie `FREE_PLAN_CONFIRMED` com valor `yes` somente após verificar ambos os planos gratuitos. O token é usado apenas pelo runner e não é exposto ao navegador.
5. Actions → Coleta historica gratuita → Run workflow. Confira a aba Summary. Uma execução verde confirma apenas a execução; a cobertura deve ser conferida separadamente. Em caso de erro, não mude para plano pago. Desative o workflow para interromper. O agendamento executa aos minutos 7 e 37 em UTC; atrasos e desativação por inatividade são possíveis.

## Teste local (opcional)
Python 3.12+:
```
python -m pip install -r requirements.txt
python -m unittest -v
python collector.py --mode demo
python collector.py --mode live --local
```
O modo demo usa `demo.sqlite`, exclusivamente dados fictícios. O live local usa `market.sqlite` e exige internet. `status.json` identifica a origem. O modo cloud exige a variável de confirmação e os três secrets. Não há painel web publicado: o resumo do workflow é o painel inicial. Para usar em outro local, exporte os blocos autorizados do D1 e confira os termos de uso da fonte antes de redistribuir dados.

## Limites e arquitetura
- Cinco símbolos candidatos: 1HZ10V, 1HZ25V, 1HZ50V, 1HZ75V e 1HZ100V. Disponibilidade e precisão real precisam de validação ao vivo.
- Blocos UTC de 30 min, gzip + base64, checksum SHA-256. Um bloco por símbolo e intervalo; preço decimal preservado, conflitos não sobrescrevem dados silenciosamente. Nenhum tick é inventado em modo live.
- Cinco blocos novos por rodada ideal; até 20 blocos por rodada padrão, incluindo reparos das últimas 24h. A prioridade é o bloco recente mais os atrasados mais antigos. Lacunas anteriores à janela precisam de backfill manual; não há garantia de recuperação integral. `--lookback` permite até 336 blocos (7 dias) e `--max-blocks` até 8 por mercado em uma execução manual local. A cobertura pressupõe 1 tick/s e é apenas um indicador de completude.
- Capacidade teórica: 432 mil ticks/dia; 240 blocos/dia normais, sem contar índices e reparos. D1 Free: 500 MB por banco, 5 GB por conta, 100 mil linhas escritas/dia e 5 milhões lidas/dia. O programa pausa em 250 MB de payload acumulado, deixando margem para estrutura/índices; isso não é medição exata do tamanho do D1. Não exclui dados antigos automaticamente. A cota é compartilhada com outros projetos, monitore a conta. Não há garantia absoluta de custo se a conta estiver em plano pago; a confirmação é manual, não uma verificação de faturamento via API.
- GitHub Actions: runners padrão gratuitos para repositórios públicos. Não usa artefatos persistentes ou runners pagos. Código e resumo de cobertura públicos, ticks ficam no D1. O workflow não cria serviços nem altera cobrança. Repositórios públicos inativos por 60 dias podem ter agendamento desativado. Não há garantia de disponibilidade contínua.
- Não publica dados brutos ou gráficos de trading. Não inclui compra/venda de contratos, previsões ou IA de estratégias nesta versão.

## Referências
https://developers.deriv.com/docs/data/ticks-history/
https://developers.cloudflare.com/d1/platform/limits/
https://developers.cloudflare.com/d1/platform/pricing/
https://developers.cloudflare.com/api/d1/methods/query/
https://docs.github.com/en/actions/concepts/billing-and-usage
https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows

## v0.5 — auditoria estatística exploratória
A v0.5 mantém a infraestrutura da v0.4 e adiciona `research.py` (sem dependências adicionais) e o workflow manual `Auditoria estatistica gratuita`. O motor lê blocos existentes, confere integridade, divide uma janela UTC de 1–7 dias em três períodos sem sobreposição (aproximadamente 60/20/20, por blocos) e investiga 13 hipóteses fixas por mercado: 10 frequências individuais, paridade, uniformidade e independência de pares consecutivos não sobrepostos. Em cinco mercados há 65 hipóteses e 195 testes por rodada, com correção global de Holm. São exigidos 1.000 ticks e cobertura de 95% por período; o teste de pares exige contagens esperadas mínimas de cinco. Não são conectados pares através de lacunas. Anomalia replicada requer significância nos três períodos e sinal consistente para contrastes direcionais. Nenhuma anomalia demonstra previsibilidade ou lucratividade; as referências de uniformidade/independência são hipóteses, não características garantidas da fonte. P-valores aproximados dependem de condições de independência temporal; não se deve tratar janelas repetidas como validação independente. É necessário um protocolo pré-registrado e novas amostras para pesquisa confirmatória.

Após preencher a janela com o coletor, execute `python research.py --source demo --days 1` para dados fictícios ou `python research.py --source local --days 1` para o banco real local. `--end` aceita um timestamp UTC múltiplo de 1800 para reprodução. `--source cloud` exige os mesmos secrets e confirmação de plano gratuito; o workflow manual apresenta apenas totais e cobertura, sem publicar dados brutos ou o relatório detalhado. Os arquivos locais `research.json` e `research.html` guardam métricas e relatório visual. O modo demo deve ser usado somente com `demo.sqlite`; não misture bancos. Não há envio de ordens, recomendações financeiras, sinais ou IA treinada. O painel é um relatório estático local, não uma aplicação hospedada. A conexão real e a infraestrutura cloud permanecem não validadas.

## v0.6 — simulação matemática e controles sintéticos
Mantém os módulos da v0.5 e adiciona `simulator.py`, `validation.py`, `test_v06.py` e os relatórios de demonstração. Não depende de serviços externos para executar os novos módulos. Nenhum modelo foi treinado com dados reais e não há sinais ou execução de contratos.

- `python simulator.py` gera `simulation.json`: Monte Carlo IID com 2.000 trajetórias de até 100 tentativas, saldo inicial de 100 unidades fictícias, ganho de 0,8 unidade ou perda de uma unidade, probabilidade fixada em 50%. Métricas: expectativa teórica, equilíbrio matemático, quantis, proporção de resultados negativos, esgotamento e queda máxima desde o pico. O simulador para quando o saldo é inferior a uma unidade. A expectativa por tentativa é a do modelo sem truncamento; o resultado realizado pode diferir devido à parada. Parâmetros não são cotações ou estimativas de mercado.
- `python validation.py` gera `validation.json`: 30 repetições de três períodos de 5.000 ticks por cenário, um mercado fictício por repetição, com sementes reproduzíveis. Controles uniforme IID, viés marginal forte artificial e dependência artificial por pares repetidos. A correção de Holm é aplicada aos 39 testes de cada repetição. Não confundir com auditoria simultânea de cinco mercados. Zero detecções em uma amostra limitada não comprova ausência de falsos positivos; controles fortes não medem sensibilidade a efeitos pequenos.
- `python -m unittest -v` executa os 32 testes, incluindo 12 novos. O painel `report_v06.html` é um relatório estático local, não um painel conectado.

A integração ao vivo, as contas gratuitas e a coleta autônoma permanecem pendentes. Nenhuma implantação ou contratação foi feita nesta rodada. Os resultados incluídos são exclusivamente fictícios. Os módulos novos não precisam de alteração de configuração na nuvem.

## v0.7 — aprendizado estatístico experimental e controle temporal

Adiciona `learning.py`, `test_learning.py` e o workflow manual `Comparacao experimental gratuita`. Mantém a coleta, auditoria e simulação matemática das versões anteriores. Não há novas dependências. O mecanismo de aprendizado é um conjunto de modelos probabilísticos categóricos simples, não uma rede neural, serviço de IA ou robô de operações. Não gera sinais nem publica previsões individuais; apenas compara métricas agregadas de distribuição.

- Cinco modelos fixos: uniforme, distribuição marginal aprendida, contexto de um dígito, contexto de dois dígitos e contexto de paridade. Os três modelos contextuais são gerados por um espaço de hipóteses fixo; suavização de 50 pseudo-observações da distribuição marginal. Os modelos aprendem apenas no primeiro período (aprox. 60%); seleção por log-loss na validação (20%); teste final (20%) limitado ao modelo selecionado e às duas referências. Não há atualização com dados de validação ou teste.
- Todos os modelos usam os mesmos exemplos, com dois ticks anteriores contíguos; o contexto é reiniciado em cada lacuna e fronteira entre períodos. Mínimo 1.000 exemplos e 95% de cobertura por período. Menor log-loss e Brier são melhores. A classificação de ganho contextual descritivo exige ganho vs marginal na validação e no teste final, pelo menos cinco blocos finais com 1.000 exemplos cada e ganho em 80% ou mais deles. Não constitui teste inferencial; blocos podem ser correlacionados. Não há ajuste de múltiplas comparações para esta etapa; o protocolo deve ser congelado e validado em dados posteriores antes de conclusões confirmatórias. A ausência de ganho não prova aleatoriedade.
- `python learning.py` gera `learning.json` e `learning.html` com quatro controles artificiais de 54.000 ticks cada (216.000 no total): IID uniforme, IID com viés marginal, dependência artificial estável e dependência que desaparece no teste final. Semente 702. A estabilidade artificial foi sinalizada, o cenário que desapareceu não replicou o ganho. Esses são controles de software, não medidas de mercado. `python learning.py --source demo --days 1` lê o banco fictício; `--source local` lê o banco local; `--source cloud` usa as credenciais D1 existentes. Janela de 1–7 dias, `--end` UTC alinhado a 1800s. Origem real declarada, não atestada pelo módulo.
- `python -m unittest -v` executa 50 testes de regressão (18 novos). O workflow é manual, só roda em repositório público com confirmação explícita de plano gratuito, e publica apenas totais agregados. A ativação e a conexão real ainda não foram verificadas. O painel HTML é estático local. Não foram criados repositórios, contas, serviços pagos nem operações financeiras.

## v0.8 — auditoria de qualidade dos dados
`python diagnostics.py` executa controles fictícios de 86.400 ticks, completos e com uma interrupção artificial de 1.000 segundos. `python diagnostics.py --source local --days 1` verifica o banco local; `--source demo` verifica o banco fictício; `--source cloud` requer confirmação e credenciais D1 existentes. Relata cobertura, segundos ausentes, quantidade de lacunas, maior lacuna e entropia marginal. A referência de um tick por segundo é nominal. Entropia não demonstra independência. Os 60 testes locais passaram. Nenhuma implantação foi realizada.

## v0.9 — catálogo versionado de hipóteses
`python registry.py` gera `hypotheses.json` com 200 hipóteses descritivas (40 por mercado), identificadores estáveis e SHA-256 do catálogo. Destas, 65 correspondem à auditoria existente e 135 são propostas ainda não implementadas como testes. O catálogo não é evidência de mercado nem mecanismo de previsão. Seis testes novos verificam contagem, unicidade, distribuição, estados e estabilidade do manifesto. Nenhuma infraestrutura externa foi ativada.

## v1.0 — expansão da auditoria
Todos os 40 testes por mercado agora têm implementação (200 no total, 600 por auditoria de três períodos). Os 27 novos testes por mercado incluem igualdade e paridade em dez defasagens e sete limiares. Pares disjuntos por defasagem; lacunas interrompem histórico. Referência IID uniforme e aproximação normal, não evidência de retorno. Correção Holm global; concordância de sinal para efeitos direcionais. Hospedagem, API real e validação econômica continuam pendentes. Nenhum serviço contratado.

## v1.1
Ranking descritivo e painel integrado local: `python dashboard.py` gera dashboard.html e dashboard_summary.json com dados fictícios. `python -m unittest -q` passou 72 testes. Não há hospedagem ativa, cotações de contratos nem validação real.

## v1.2 — pacote consolidado
Comece por STATUS_FINAL.md e ATIVACAO.md. Execute python -m unittest -v (100 testes) e python pipeline.py --source controls --out output_demo para reproduzir a entrega offline. O comando aceita --source demo/local/cloud, --days 1..7, --end UTC alinhado a 1800 e --out. O padrão não requer API, conta ou depósito. Veja também python preflight.py, python validation.py e python learning.py. Relatórios reais devem ficar privados. A simulação financeira permanece fictícia e não é backtest de contratos. A versão v1.2 usa coleta histórica periódica; não afirma ter hospedagem ativa ou stream integrado. Os resultados de versões anteriores incluídos como arquivos históricos não devem ser confundidos com evidência desta versão.

