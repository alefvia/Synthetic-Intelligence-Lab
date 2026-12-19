# Decision Lab v1.4

[Abrir painel](https://alefvia.github.io/Synthetic-Intelligence-Lab/)

Escolha um dos cinco índices de volatilidade de 1 segundo. Confira o horário e o diagnóstico antes de interpretar os números. A tela suspende a conclusão quando a janela tem mais de 90 minutos ou o relógio está adiantado em relação ao aparelho. Depois de 26 horas a auditoria é considerada antiga. A atualização da página recarrega o último relatório publicado.

## O que cada resultado permite concluir

- **Dados insuficientes** indica menos de 95% de cobertura ou menos de 1.000 observações em alguma das etapas de 14, 5 e 5 horas. Esses cortes pertencem ao estudo. Não medem acurácia.
- **Auditoria pendente ou inconclusiva** indica que falta uma avaliação recente e utilizável.
- **Sem vantagem demonstrada** indica ausência de anomalia replicada ou ganho descritivo estável do modelo na janela avaliada. O estudo não prova a impossibilidade de uma vantagem.
- **Resultado para investigar** indica replicação estatística exploratória ou melhora descritiva do modelo. É preciso confirmar em dados independentes. A conclusão não representa lucro nem uma recomendação.

A auditoria usa as 40 hipóteses fixas por mercado e três períodos sem sobreposição. São 600 testes planejados com ajuste global de Holm. As hipóteses de frequência e dependência têm referência uniforme e independente. O painel ordena por replicação e pelo maior p ajustado entre as três etapas. Os testes correlacionados, as janelas sucessivas sobrepostas e a seleção de modelos limitam a inferência. A seleção entre 10 modelos usa validação e compara o escolhido com as referências em teste final. A frequência de pares no período final descreve apenas aquela amostra.

## Preços e simulação

Amostras de propostas públicas de par e ímpar nos últimos 86.400 segundos até a geração. A taxa teórica de equilíbrio é a soma dos custos dividida pela soma dos pagamentos brutos, sob uma probabilidade comum. O resultado com 50% é metade dos pagamentos brutos dividida pelo custo total, menos um. Ambos são arredondados. Para simular, escolha o pagamento médio ou digite valores fictícios. O cálculo pressupõe custo unitário e perda integral no erro. A taxa de acertos é fornecida pelo usuário.

O histórico agrupa por mercado, regra fixa e dia de Brasília, até sete dias incluindo hoje. Apenas observações com preço de referência confirmado e sequência contínua entram no pareamento. Usa o segundo de recebimento mais dois segundos, não a hora exata de entrada ou expiração de um contrato. A simulação calcula a soma dos pagamentos dos acertos menos os custos de todas as propostas pareadas. Par e ímpar podem compartilhar o mesmo horário. Amostras ausentes ou ainda não pareadas não são tratadas como erros. Não há negociação, probabilidade individual, histórico de conta ou lucro real.

A visualização de preços ao vivo é opcional e abre uma conexão do navegador à [API pública de ticks](https://developers.deriv.com/docs/data/ticks/). O gráfico retém até 60 pontos na memória do navegador. A troca de mercado ou o botão Parar interrompe a conexão. A consulta não depende de login e não muda a conclusão publicada. Não são enviados alertas externos.

## Operação

A coleta agendada para os minutos 07 e 37 pode atrasar. A auditoria diária é agendada às 00h17 de Brasília. A coleta recalcula a auditoria quando ainda não existe, tem 24 horas ou a janela ficou completa após dados insuficientes. O banco dedicado guarda somente a auditoria mais recente na tabela decision_audit_v14 e preserva as séries anteriores de ticks e de propostas. O workflow manual recover.yml preenche apenas lacunas das últimas 24h em até cinco passes. O painel recebe a auditoria na próxima publicação. Falhas de validação do resumo bloqueiam a conclusão. O banco não é publicado.

[Recuperação da janela de 19/12/2026](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50547379327) · [Coletas e publicações](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/workflows/collect.yml) · [Auditorias](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/workflows/consolidated.yml) · [Alerta da CVM](https://www.gov.br/cvm/pt-br/assuntos/noticias/2023/cvm-alerta-para-atuacao-irregular-de-deriv-com-e-binary-com)

## Primeira auditoria completa da versão 1.4

Na janela encerrada às 19h de 19/12/2026 em Brasília, foram analisados 432.000 ticks de cinco mercados. Foram calculados 600 testes e nenhuma das 200 hipóteses teve anomalia replicada. Nenhum dos cinco mercados apresentou ganho contextual replicado. O estudo de pagamentos tinha somente 20 propostas e dez pareamentos didáticos, em um instante por mercado. As frequências de cada regra no histórico ficam ocultas abaixo de 30 comparações, uma escolha de apresentação que não garante significância nem independência.

[Execução com dados reais](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50547897776) · [Validação técnica](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50547897761) · [Testes de tela com dados gerados](https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/50547897796)
