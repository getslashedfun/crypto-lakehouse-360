# Sprint 1 · Coletor da Binance e landing no volume

Objetivo: trazer velas de 1h de BTCUSDT e ETHUSDT para o volume, sem perder dado e sem sobrescrever arquivo.
Domínios da prova: Ingestão (21%), Troubleshooting (10%) e uma prévia de Jobs.

Mudança em relação ao plano v2: a landing é o volume `crypto360.landing.raw` e o coletor roda como Job (ADR-004).

## Passos

| # | Passo | Onde | Pronto quando |
|---|---|---|---|
| 1 | `buscar_pagina`: uma chamada à API, com timeout e novas tentativas | PC | 24 velas na tela |
| 2 | `fetch_klines`: paginação para períodos com mais de 1000 velas | PC | 60 dias = 1440 velas, sem repetição |
| 3 | Testes com respostas falsas: vazia, 429, 500, 400, timeout | PC | pytest passa sem internet |
| 4 | Envelope JSON e gravação no volume, sempre em arquivo novo | PC e Databricks | arquivo visível no Catalog |
| 5 | Notebook do coletor e job no bundle | Databricks | `bundle run` verde |
| 6 | Agendamento a cada 4h, com retry e timeout do job | Databricks | execução agendada no histórico |
| 7 | Snapshot diário do `exchangeInfo` | Databricks | 1 arquivo por dia |
| 8 | Histórico em ZIP, conferido pelo checksum | Databricks | meses carregados no volume |
| 9 | Destino S3 opcional, testado com moto | PC | teste passa sem conta AWS |

## Aceite do sprint

- Arquivos em `/Volumes/crypto360/landing/raw/binance/klines/symbol=.../interval=1h/date=.../<run_id>.json`.
- Executar de novo cria arquivo novo e não apaga o histórico.
- Falha de HTTP aparece no log do job com o `run_id`.
- Testes passam sem internet.

## Perguntas para responder no fim

1. Por que repetir a chamada num erro 429 ou 500, mas não num erro 400?
2. Por que a landing pode ter velas repetidas, e em que camada isso se resolve?
3. Qual a diferença entre o retry dentro do código e o retry configurado no job?
4. Por que o arquivo bruto vai para um volume, e não direto para uma tabela?
