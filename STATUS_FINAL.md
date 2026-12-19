# Relatório de entrega — Synthetic Intelligence Lab v1.2
Data: 19/12/2026. Base: ZIP v1.1 fornecido pelo usuário. Escopo: pesquisa offline, coleta pública somente leitura; nenhuma aposta, credencial de corretora, contratação ou alteração de outro projeto.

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
