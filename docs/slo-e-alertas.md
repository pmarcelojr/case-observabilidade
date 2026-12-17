# SLO e alertas — lab de observabilidade

> Definição de exercício. Não há conta de Datadog/Prometheus conectada a este
> lab; os alertas abaixo são propostas documentadas, prontas para serem
> criadas quando houver ambiente real.

## SLIs

| SLI | Definição | Fonte |
| --- | --- | --- |
| Disponibilidade | requisições `/orders` com status < 500 ÷ total | `http_requests_total` |
| Latência | p95 de `http_request_duration_seconds` em `/orders` | métricas do serviço |

## SLOs propostos (janela de 30 dias)

- **Disponibilidade:** 99,5% das requisições sem erro 5xx.
- **Latência:** p95 abaixo de 300 ms.

Error budget de disponibilidade: 0,5% das requisições da janela.

## Burn rate e alertas

| Alerta | Condição | Janela | Severidade |
| --- | --- | --- | --- |
| Burn rápido | consumo do budget 14,4x acima do ritmo (2% do budget em 1h) | 1h e 5m | página (urgente) |
| Burn lento | consumo 6x acima do ritmo | 6h e 30m | ticket |
| Latência | p95 > 300 ms | 10m | ticket |
| Serviço fora | `/health` sem resposta | 2m | página (urgente) |

A ideia do burn rate é alertar pela velocidade de consumo do error budget,
não por um pico isolado de erro: pico curto que não ameaça o SLO não acorda
ninguém; degradação sustentada, sim.

## Como isso viraria Datadog/Prometheus

- Prometheus: raspar `/metrics` e gravar regras de alerta equivalentes às da
  tabela, com `rate()` sobre `http_requests_total`.
- Datadog: enviar métricas via DogStatsD ou integração Prometheus, criar
  monitores de SLO com burn rate e dashboard com disponibilidade, p50/p95 e
  taxa de erro por endpoint.
- Logs JSON já carregam `request_id`, `status` e `latency_ms`, prontos para
  correlação log ⇄ métrica ⇄ trace quando o tracing entrar.
