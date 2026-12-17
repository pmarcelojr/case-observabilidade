# Post-mortem simulado — degradação do /orders

> **Exercício fictício.** Nenhum incidente real aconteceu; este documento
> treina o formato de post-mortem usando o comportamento configurável do lab
> (`ERROR_RATE` e `BASE_LATENCY_MS` elevados de propósito).

## Resumo

Durante uma janela simulada de 40 minutos, a taxa de erro do `POST /orders`
subiu para cerca de 20% e o p95 de latência passou de 300 ms, consumindo
error budget em ritmo de burn rápido.

## Linha do tempo (simulada)

- **T+0** — deploy fictício eleva latência base e taxa de erro do serviço.
- **T+6m** — alerta de burn rápido dispara (janelas de 1h e 5m).
- **T+12m** — logs JSON filtrados por `status >= 500` mostram erro
  concentrado em `/orders`; `/health` segue ok, descartando queda total.
- **T+20m** — causa identificada no exercício: configuração de erro/latência
  fora do padrão.
- **T+40m** — configuração revertida; erro e p95 voltam ao normal.

## Causa raiz (do exercício)

Configuração incorreta de parâmetros do serviço após deploy, sem validação
automática dos valores antes de subir.

## O que funcionou

- Alerta por burn rate pegou a degradação antes de virar reclamação.
- `request_id` nos logs permitiu seguir requisições individuais.

## Ações de melhoria

1. Validar variáveis de ambiente na subida do serviço (falhar rápido).
2. Dashboard com disponibilidade, p95 e burn rate lado a lado.
3. Adicionar tracing para separar tempo de rede, aplicação e dependências.
