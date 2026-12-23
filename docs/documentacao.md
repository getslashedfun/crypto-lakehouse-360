# Crypto Lakehouse 360: documentação funcional e técnica

Atualizado em 23/12/2026. Cobre os Sprints 0 e 1.

## Resumo

O Crypto Lakehouse 360 coleta os preços públicos de Bitcoin e Ethereum na Binance e guarda o dado bruto no Databricks, pronto para virar indicadores e dashboard. A coleta roda sozinha desde 16/12/2026: foram 44 execuções agendadas até 23/12, todas com sucesso.

Este documento cobre os Sprints 0 e 1, que estão concluídos. A parte funcional explica o que o projeto entrega; a técnica explica como ele funciona e como operar. O código está no [repositório do GitHub](https://github.com/getslashedfun/crypto-lakehouse-360).

| Dado na landing | Volume | Período |
| --- | --- | --- |
| Velas históricas de 1h | 25.560 por ativo, em 70 arquivos CSV (7,9 MB) | Janeiro de 2024 a novembro de 2026 |
| Velas recentes de 1h | 625 diferentes por ativo, em 80 arquivos JSON | 27/11/2026 a 23/12/2026, sem lacunas |
| Cadastro dos ativos | 8 arquivos JSON, um por execução | 16/12/2026 a 23/12/2026 |

## Arquitetura

Três jobs buscam dados na Binance e gravam arquivos em um único lugar, a landing. As próximas camadas vão ler só dela, sem voltar à fonte.

![Arquitetura: a coleta até a landing já roda; da Bronze em diante vem a seguir](img/arquitetura.png)

## Documentação funcional

O projeto responde a uma pergunta: como está o mercado de BTC e ETH, com dados completos, atualizados e rastreáveis até a origem. É um projeto de estudo e portfólio, sem uso comercial e sem recomendação de investimento.

### Escopo

| Dentro do escopo | Fora do escopo |
| --- | --- |
| BTCUSDT e ETHUSDT, mercado à vista | Outros ativos e mercado futuro |
| Velas de 1 hora | Dados em tempo real |
| Dados públicos da Binance | Ordens, carteiras ou custódia |
| Uso educacional | Dados pessoais |

### Requisitos funcionais

| Código | O que o sistema faz | Situação |
| --- | --- | --- |
| RF01 | Coleta as velas recentes a cada 4 horas | Pronto |
| RF02 | Guarda o histórico desde janeiro de 2024 | Pronto |
| RF03 | Registra todo dia o cadastro dos ativos | Pronto |
| RF04 | Elimina velas repetidas e separa registros inválidos | Sprint 3 |
| RF05 | Calcula indicadores e velas de 4h e 1 dia | Sprint 4 |
| RF06 | Mostra os resultados em dashboard e assistente | Sprint 9 |

### Regras de negócio

1. **O dado bruto nunca é alterado.** Cada coleta cria um arquivo novo, e nada é sobrescrito.
2. **Repetição na landing é esperada.** Cada coleta busca 2 dias, para cobrir falhas anteriores. A Silver ficará com uma linha por vela.
3. **Coleta incompleta é falha.** Se um ativo não vier, o job para com erro antes de gravar aquele arquivo.
4. **Todo horário é UTC.** Brasília está 3 horas atrás.
5. **A última vela pode estar aberta.** Ela ainda muda até a hora fechar, e a próxima coleta traz o valor final.
6. **Arquivo histórico só entra se estiver íntegro.** O conteúdo é conferido com o checksum publicado pela Binance.

### Glossário

| Termo | Significado |
| --- | --- |
| Vela (kline) | Resumo de 1 hora: abertura, máxima, mínima, fechamento e volume |
| Landing | Área onde o arquivo chega e fica como veio |
| Bronze, Silver, Gold | Camadas: dado carregado, dado limpo, dado pronto para consumo |
| Envelope | JSON que junta o dado bruto e as informações da coleta |
| Idempotência | Rodar de novo sem mudar o resultado |

## Fluxo dos dados

Cada coleta agendada termina de dois jeitos: um arquivo novo no volume ou um e-mail de aviso.

![Fluxo de uma coleta agendada: o coletor tenta de novo antes de acusar falha](img/fluxo-coleta.png)

Falha passageira é rede fora, demora, limite de chamadas (429) ou erro do servidor (5xx). Outros erros, como ativo inexistente (400), falham na hora, porque repetir não resolve.

A carga histórica segue outro caminho, um mês de cada vez:

1. Verifica se o CSV do mês já está na landing. Se estiver, pula.
2. Baixa o ZIP e o checksum da Binance.
3. Compara os dois. Se não baterem, falha antes de gravar.
4. Extrai o CSV e grava no volume.

## Documentação técnica

Quatro jobs do Databricks executam notebooks curtos, que só leem parâmetros. A lógica fica no pacote Python `crypto360`, coberto por 15 testes automáticos.

### Jobs

| Job | Quando roda | Notebook | Duração média | Novas tentativas |
| --- | --- | --- | --- | --- |
| `crypto360_coletor_klines` | A cada 4 horas, no minuto 5 | `coletor_klines.py` | 17 s | 2 |
| `crypto360_coletor_cadastro` | Todo dia às 00:15 UTC | `coletor_cadastro.py` | 16 s | 2 |
| `crypto360_carga_historica` | Manual | `carga_historica.py` | 92 s | 1 |
| `crypto360_conectividade` | Manual | `conectividade.py` | 37 s | Nenhuma |

Todos usam compute serverless. No ambiente de desenvolvimento, o nome recebe o prefixo `[dev usuario]`.

### Parâmetros

| Parâmetro | Padrão | Usado em |
| --- | --- | --- |
| `catalogo` | `crypto360` | Todos os jobs |
| `symbols` | `BTCUSDT,ETHUSDT` | Coletores e carga histórica |
| `dias` | `2` | Coletor de velas |
| `inicio` | `2024-01` | Carga histórica |
| `fim` | Vazio: último mês encerrado | Carga histórica |

### Módulos

| Arquivo em `src/crypto360/ingest` | Responsabilidade |
| --- | --- |
| `binance.py` | Chama a API, repete em falha passageira e busca em páginas de 1.000 velas |
| `coletor.py` | Monta o envelope das velas e manda gravar |
| `cadastro.py` | Coleta e grava o cadastro dos ativos |
| `historico.py` | Baixa os ZIPs mensais, confere o checksum e extrai o CSV |
| `destino.py` | Grava em pasta, volume ou S3, sem sobrescrever |

### Fontes

| Fonte | Endereço | Formato |
| --- | --- | --- |
| Velas recentes | `data-api.binance.vision/api/v3/klines` | JSON |
| Cadastro | `data-api.binance.vision/api/v3/exchangeInfo` | JSON |
| Histórico mensal | `data.binance.vision/data/spot/monthly/klines` | ZIP com CSV |

Nenhuma delas exige chave de acesso.

### Unity Catalog

| Objeto | Conteúdo | Situação |
| --- | --- | --- |
| `crypto360.landing.raw` | Volume gerenciado com os arquivos brutos | Em uso |
| `crypto360.ops.connectivity_check` | Tabela Delta com o teste de acesso às fontes | Em uso |
| `crypto360.bronze` | Dado como chegou, em tabela | Vazio, Sprint 2 |
| `crypto360.silver` | Dado limpo e sem repetição | Vazio, Sprint 3 |
| `crypto360.gold` | Indicadores e agregações | Vazio, Sprint 4 |

### Estrutura da landing

```
/Volumes/crypto360/landing/raw/binance/
  klines/symbol=BTCUSDT/interval=1h/date=2026-12-23/<run_id>.json
  klines_history/symbol=BTCUSDT/interval=1h/BTCUSDT-1h-2026-11.csv
  exchange_info/date=2026-12-23/<run_id>.json
```

As pastas no formato `chave=valor` viram colunas quando o Spark lê os arquivos. A pasta `date` é a data da coleta, não a data da vela.

### Envelope das velas

| Campo | Conteúdo |
| --- | --- |
| `run_id` | Data e hora da coleta mais 8 caracteres aleatórios |
| `fonte`, `endpoint` | De onde veio |
| `symbol`, `interval` | Ativo e intervalo |
| `start_ms`, `end_ms` | Período pedido, em milissegundos |
| `requisitado_em` | Momento da coleta, em UTC |
| `qtd_velas` | Quantidade recebida |
| `payload` | Lista de velas, exatamente como a Binance enviou |

O envelope do cadastro tem só `run_id`, `fonte`, `endpoint`, `requisitado_em` e `payload`.

### Posições da vela

A Binance envia cada vela como uma lista de 12 posições, sem nomes. O CSV histórico segue a mesma ordem.

| Posição | Campo | Posição | Campo |
| --- | --- | --- | --- |
| 0 | Abertura (horário) | 6 | Fechamento (horário) |
| 1 | Preço de abertura | 7 | Volume em USDT |
| 2 | Máxima | 8 | Número de negócios |
| 3 | Mínima | 9 | Volume comprador, no ativo |
| 4 | Preço de fechamento | 10 | Volume comprador, em USDT |
| 5 | Volume no ativo | 11 | Sem uso |

**Atenção à unidade do horário.** No CSV de dezembro de 2024 ela é milissegundo (13 dígitos); no de novembro de 2026, microssegundo (16 dígitos). A API usa milissegundo. A Silver vai padronizar.

## Operação

Os dois coletores rodam sozinhos. Quando uma execução agendada falha de vez, o Databricks avisa por e-mail quem fez o deploy.

### O que fazer em cada situação

| Situação | Ação |
| --- | --- |
| Coletor falhou uma vez | Nada: a próxima coleta busca os 2 últimos dias e cobre a falha |
| Coletor parado por mais de 2 dias | Rodar com mais dias, por exemplo `dias=10` |
| Um mês novo fechou | Rodar `carga_historica`: ela grava só os meses que faltam |
| Arquivo mensal ficou incompleto | Apagar o arquivo do volume e rodar `carga_historica` |
| Dúvida se a Binance responde | Rodar `conectividade` |

### Comandos

```
python -m pytest
databricks bundle deploy -p crypto360
databricks bundle run coletor_klines -p crypto360
databricks bundle run coletor_klines -p crypto360 --params dias=10
databricks bundle run carga_historica -p crypto360
```

### Do código ao job

1. Atualizar a `main` no PC e criar uma branch.
2. Alterar o código e rodar os testes.
3. Fazer commit, push e abrir o pull request no GitHub.
4. Revisar e fazer o merge.
5. Atualizar a `main` no PC e rodar `bundle deploy`.
6. Fazer o Pull no Git folder do Databricks, que serve só para consulta.

O merge não atualiza o job: quem faz isso é o deploy.

## Decisões, limites e próximos sprints

A decisão que mais mudou o desenho foi a ADR-004: a landing saiu do S3 e foi para o volume do Databricks. O texto completo de cada uma está em [docs/decisions.md](decisions.md).

| ADR | Decisão | Motivo | Situação |
| --- | --- | --- | --- |
| 001 | Projeto novo, separado do BTC-LAKEHOUSE | Aprender escrevendo do zero | Aceita |
| 002 | Binance como fonte principal | API sem chave e histórico completo | Aceita |
| 003 | S3 como landing | Praticar AWS | Substituída pela 004 |
| 004 | Volume como landing, S3 opcional | A conta AWS não liberou a credencial necessária | Aceita |

As ADRs 005 a 009 são propostas e serão decididas nos próximos sprints.

### Limites atuais

- O Databricks Free Edition tem cota diária de uso, por isso a coleta é a cada 4 horas e só com dois ativos.
- A gravação no S3 foi testada apenas com um S3 simulado (moto), nunca em um bucket real.
- Só existe o ambiente de desenvolvimento (`dev`).
- O deploy é manual.

### Próximos sprints

| Sprint | Entrega |
| --- | --- |
| 2 | Bronze: três formas de carregar os arquivos e a definitiva |
| 3 | Silver: tipos, regras de qualidade e eliminação de repetidos |
| 4 | Gold: velas de 4h e 1 dia, indicadores e score |
| 5 | Orquestração de ponta a ponta |
| 6 | Governança e segurança |
| 7 | Otimização e solução de problemas |
| 8 | CI/CD, com deploy automático |
| 9 | Dashboard e assistente de IA |
