# Relatório de entrega — Synthetic Intelligence Lab v1.2
Data: 19/12/2026. Base: ZIP v1.1 fornecido pelo usuário. Escopo: pesquisa offline, coleta pública somente leitura; nenhuma aposta, credencial de corretora, contratação ou alteração de outro projeto.

## Atualização v1.3 — 19/12/2026, 17:59 BRT

Pesquisa pública de catálogo e preços implementada e publicada; consulte [PESQUISA_V13.md](PESQUISA_V13.md) para método, limites e evidências. 129 testes aprovados, 144.000 ticks persistidos, 9 mercados consultados, 10 propostas registradas, referência neutra de −3,50% sob 50% de acertos; nenhum pareamento real ainda. Nenhuma operação, vantagem validada ou serviço pago contratado.

## Atualização operacional — 19/12/2026, 17:34 BRT

- [Execução coleta + publicação 50536326374](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50536326374): 111 testes aprovados; 108.000 ticks acumulados, 60 blocos, 21.600 ticks por mercado, 22,92% de cobertura de 24h, zero falhas e zero ausentes nos blocos persistidos. Janela encerrada em 17:30 BRT. Jobs collect e deploy concluídos com sucesso. Painel público conferido no navegador mostrando 108.000 ticks, sem dados brutos.
- [Primeira auditoria consolidada real 50536458158](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50536458158) concluída: 99.000 ticks dentro das últimas 24h (diferentes dos 108.000 acumulados), 200 hipóteses INCONCLUSIVAS, 600 testes planejados, nenhum calculável por insuficiência de cobertura/amostra; 10 configurações de modelos disponíveis. Simulação de risco permanece fictícia. Não há vantagem preditiva ou estratégia validada. Os limites do motor impedem testes com cobertura inferior a 95% por período.
- A fonte Pages foi efetivamente alterada para GitHub Actions; atualização após coleta bem-sucedida verificada no site. O painel conserva a última janela publicada e sinaliza atraso superior a 90 minutos. A auditoria consolidada foi programada para uma execução diária às 00:17 BRT (03:17 UTC); o disparo manual foi validado, o primeiro disparo diário ainda não foi observado. Os resultados da auditoria ficam no resumo da execução, não como recomendações de operação.

## Atualização operacional anterior — 19/12/2026, 17:29 BRT

- [Execução agendada 50535970621](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50535970621) concluída com sucesso, sem acionamento manual: 72.000 ticks reais, 40 blocos (14.400 ticks em oito blocos por mercado), 16,67% de cobertura das últimas 24h em cada mercado, zero falhas e zero ticks ausentes nos blocos gravados. 102 testes aprovados. A janela encerrou em 17:00 BRT.
- Automação de publicação preparada: validação de agregados, rejeição de dados fictícios/falhas, artefato contendo exclusivamente index.html e status.json sanitizado, retenção de um dia e job separado de publicação Pages. A publicação automática depende de seleção de GitHub Actions como fonte e de execução confirmada. Sem dados brutos, chaves ou resultados financeiros. A seção de demonstração permanece fictícia.

## Atualização operacional anterior — 19/12/2026, 17:21 BRT

- Repositório público e painel HTTPS no GitHub Pages: https://alefvia.github.io/Synthetic-Intelligence-Lab/
- Workers Free confirmado no painel Cloudflare; sem método de pagamento cadastrado. Banco dedicado `synthetic-lab` criado; teto conservador do coletor: 250 MB de payload.
- Primeira coleta D1 concluída com sucesso em [execução 50535136377](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50535136377), commit `8e8bef9`, job 155930206260: 102/102 testes aprovados, 36.000 ticks reais em 20 blocos, 7.200 por mercado, zero erros retornados. Consulta SQL independente no D1 confirmou as mesmas cinco contagens e zero ausentes nos blocos gravados.
- Cobertura da janela de 24h: 8,33% por mercado. Isso não significa 24h completas; aguardar coleta incremental antes de análise real. A referência do painel de estratégias continua fictícia; não há estratégia validada nem promessa de retorno.
- Agendamento configurado (minutos 7 e 37 UTC, sujeito à fila do GitHub). `FREE_PLAN_CONFIRMED=yes`. O primeiro teste manual foi bem-sucedido; execução agendada subsequente ainda não observada nesta atualização.
- A credencial D1 Write é limitada à categoria D1, mas no nível da conta, não de banco individual; a validade selecionada é 90 dias (19/03/2027). Os quatro workflows referenciam o secret `CF_D1_TOKEN_V2`; o secret anterior foi invalidado e não é mais referenciado. Nunca publicar chaves ou ticks brutos.
- Nenhum serviço pago contratado, nenhuma operação financeira, nenhum outro projeto alterado.

Os registros abaixo são evidências históricas do pacote offline e não substituem esta atualização operacional.

## Evidências da execução
- 72 testes originais reproduzidos antes das alterações.
- 100 testes automatizados aprovados após a consolidação (28 adicionais).
- 432.000 ticks fictícios em cinco mercados, 200 hipóteses e 600 testes estatísticos calculados em três períodos; nenhuma evidência replicada no controle uniforme.
- Dez configurações probabilísticas (cinco originais e cinco adicionais, incluindo três variantes de suavização). Seleção no conjunto de validação; somente o escolhido e as referências são avaliados no teste final.
- 1.350.000 ticks nos controles estatísticos sintéticos de três cenários, 30 repetições por cenário. Consulte validation_v12_demo.json; estes controles são de um mercado fictício por repetição.
- Teste de seleção do cenário IID enviesado atualizado: não obriga a selecionar um modelo específico quando o universo de modelos muda. Exige que não haja ganho contextual replicado no controle, o resultado cientificamente relevante. O candidato escolhido perdeu para a referência marginal no período final.
- Validação e auditoria agora compartilham mesma regra de conclusão, com sinal coerente nas hipóteses direcionais e correção Holm. P-valores continuam aproximados sob referência IID; resultados descritivos, não prova de previsão ou vantagem financeira.
- Catálogo possui hipóteses relacionadas/redundantes (por exemplo, dígito 0 e dígito abaixo de 1): 200 entradas, não 200 estratégias independentes.
- Testes de mensagens WebSocket com respostas simuladas, checagem de formato/precisão, lacunas, ausência de dados, checksum, limites e bloqueio de nuvem.
- pipeline.py executa leitura, qualidade, auditoria, ranking e comparação de modelos, com relatório HTML/JSON e origem explícita. Simulação Monte Carlo separada, exclusivamente fictícia. Nenhum dado real foi processado.

## Módulos e evidência de aceite
| Módulo | Estado |
|---|---|
| Interface | Painel local integrado |
| Integração API | Código e mocks; conexão real não validada |
| Coletor histórico | Código e mocks; dados reais não obtidos |
| Coletor em tempo real | Existente em versões antigas; não integrado/verificado neste ZIP, que usa coleta histórica periódica |
| Banco local | Validado SQLite |
| Banco na nuvem | Adaptador D1 preparado; conta não ativada/testada |
| Coleta autônoma | Workflow preparado; execução remota não validada |
| Motor estatístico | 200 entradas implementadas e auditadas com dados fictícios |
| Gerador/catálogo | Manifesto de hipóteses fixas versionado; não geração ilimitada |
| Aprendizado experimental | Dez configurações testadas em controles fictícios, sem treinamento real |
| Rentabilidade hipotética | Simulação matemática disponível; falta backtest com cotações históricas de contratos, não estimado por ticks |
| Simulador | Validado em cenários fictícios IID |
| Ranking | Local, por evidência descritiva; não por lucro |
| Validação avançada | Holm, controles, separação cronológica e bloqueios implementados; validação confirmatória real pendente |
| Plataforma online | Workflow e relatório local preparados; URL e hospedagem inexistentes |

## Bloqueios externos verificáveis
preflight_result.json mostra falha DNS no ambiente, biblioteca websocket-client não instalada e configuração D1 não confirmada. Não houve tentativa de contornar as restrições de rede nem de acessar contas. O código usa dependência fixada em requirements.txt; nos runners o workflow instala essa dependência. Testes locais simulam a API sem a dependência.
A hospedagem não foi contratada nem ativada. GitHub Actions usa somente runners padrão em repositório público dedicado e exige a variável FREE_PLAN_CONFIRMED=yes; D1 possui limite preventivo de armazenamento. A confirmação real do plano e das cotas é manual. Não use repositórios existentes de outros projetos. Nenhum segredo deve ser compartilhado pelo chat.
Não prometemos execução contínua ou confirmação de custo zero fora das condições gratuitas; os agendamentos podem atrasar, limites podem interromper consultas. Não existe evidência de uma estratégia lucrativa.
