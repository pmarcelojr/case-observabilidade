# Lab de observabilidade

Case prático de observabilidade: um serviço HTTP pequeno e instrumentado,
com métricas, logs estruturados, SLO, alertas propostos e post-mortem
simulado. O objetivo é tornar o invisível visível — o que um backend faz
quando ninguém está olhando.

> **Aviso de simulação:** projeto pessoal de estudo, com dados 100%
> fictícios. Não tem relação com sistemas reais de nenhum empregador.

## Problema

Backend sem observabilidade vira caixa-preta: quando degrada, descobre-se
pela reclamação. Este lab exercita o ciclo completo em miniatura — medir,
alertar pelo que importa (SLO e burn rate), investigar com logs
correlacionados e registrar o aprendizado em post-mortem.

## Arquitetura

```mermaid
flowchart LR
    C[Script de carga] -->|POST /orders| S[Serviço Python stdlib]
    S -->|logs JSON| L[stdout]
    S -->|GET /metrics| P[Prometheus / Datadog - proposta]
    P --> A[Alertas por SLO e burn rate]
```

## Como rodar

Pré-requisito: Python 3.12. Sem dependências externas.

```bash
# serviço (porta 8080)
python3 -m app.service

# em outro terminal: carga de 200 requisições
python3 scripts/load.py --requests 200

# métricas
curl http://localhost:8080/metrics

# testes
python3 -m unittest discover -s tests -v
```

Comportamento configurável por variáveis de ambiente:

| Variável | Padrão | Efeito |
| --- | --- | --- |
| `PORT` | `8080` | porta HTTP |
| `BASE_LATENCY_MS` | `20` | latência base simulada |
| `JITTER_MS` | `30` | variação aleatória de latência |
| `ERROR_RATE` | `0.02` | fração de respostas 500 simuladas |

Exemplo de degradação controlada: `ERROR_RATE=0.2 BASE_LATENCY_MS=400 python3 -m app.service`.

## Endpoints

| Método e rota | Descrição |
| --- | --- |
| `GET /health` | saúde do serviço |
| `POST /orders` | pedido simulado, com latência e erro configuráveis |
| `GET /metrics` | métricas em formato texto estilo Prometheus |

Logs em JSON por requisição, com `request_id` de correlação, status e
latência — prontos para coleta por Datadog, Loki ou CloudWatch Logs.

## Documentos

- [SLO e alertas](docs/slo-e-alertas.md) — SLIs, SLOs, burn rate e alertas
  propostos para Datadog/Prometheus (sem conta conectada).
- [Post-mortem simulado](docs/post-mortem-simulado.md) — exercício fictício
  de incidente, claramente rotulado.

## Decisões e trade-offs

- **Somente biblioteca padrão:** zero instalação, foco no conceito de
  observabilidade e não em framework. Em produção, framework e SDK de
  telemetria fariam esse papel.
- **Métricas em memória:** simples e suficiente para o lab; reiniciar zera
  os contadores. Em produção, a coleta contínua pelo Prometheus/Datadog é a
  fonte histórica.
- **Erro e latência configuráveis:** permite ensaiar incidente e validar
  alerta sem depender de falha real.
- **Alerta por burn rate, não por pico:** protege o SLO sem acordar ninguém
  por ruído.

## Roadmap

1. Conectar Datadog real (métricas, logs e dashboard) em ambiente de estudo.
2. Tracing distribuído com correlação log ⇄ trace.
3. Histogramas de latência no `/metrics` para p95 calculado no servidor de
   métricas, não só no script de carga.
4. Deploy em AWS (ECS ou Lambda) com o mesmo contrato de métricas e logs.
