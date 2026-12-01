# Decisões de arquitetura (ADR)

ADR = *Architecture Decision Record*. Cada decisão importante vira um registro curto: o **contexto** (o problema), as **opções** avaliadas, a **decisão** e as **consequências** (o que ganhamos e o que perdemos).
Uma ADR não é apagada quando muda de ideia: ela recebe o status **Substituída** e aponta para a nova. Assim o histórico do "porquê" fica preservado.

Status possíveis: **Proposta** · **Aceita** · **Substituída por ADR-XXX**

| ADR | Decisão | Status | Data |
|---|---|---|---|
| 001 | Projeto novo, separado do BTC-LAKEHOUSE | Aceita | 19/11/2026 |
| 002 | Binance como fonte principal; Kraken como 2ª fonte opcional | Aceita | 19/11/2026 |
| 003 | S3 (AWS Free Plan) como landing; núcleo em Volumes e tabelas gerenciadas | Substituída por ADR-004 | 19/11/2026 |
| 004 | Landing no volume do Unity Catalog; S3 como destino opcional | Aceita | 01/12/2026 |
| 005 a 009 | Ver "Propostas para os próximos sprints" no fim | Proposta | |

---

## ADR-001 · Projeto novo, separado do BTC-LAKEHOUSE

**Contexto.** Já existe o BTC-LAKEHOUSE (portfólio anterior, outro workspace). O objetivo agora é **aprender escrevendo**: ingestão, pipeline e CI/CD feitos por mim, do zero, com cobertura dos domínios da prova Data Engineer Associate.

**Opções.**
1. Evoluir o BTC-LAKEHOUSE.
2. Projeto novo, em workspace Free Edition próprio, com o antigo só como referência.

**Decisão.** Opção 2. Repositório `crypto-lakehouse-360`, workspace e perfil de CLI `crypto360` próprios.

**Consequências.**
- (+) Cada linha de código tem autor e motivo conhecidos; o histórico do Git conta a evolução sprint a sprint.
- (+) Isolamento: cota, catálogo e permissões de um não interferem no outro.
- (−) Refaz coisas que já existem; aceito, porque refazer é o treino.

**Na prova.** Plataforma: workspace, Unity Catalog com catálogo próprio por projeto, bundle com target `dev`.
**No ODI era** como criar um repositório de trabalho novo em vez de reaproveitar o de outro cliente.

---

## ADR-002 · Binance como fonte principal; Kraken como 2ª fonte opcional

**Contexto.** Preciso de dados de mercado públicos, gratuitos, sem dado pessoal, com histórico longo e uma API REST real (paginação, limite de requisições, erros).

**Opções.**

| Fonte | Histórico | Observação |
|---|---|---|
| Binance (`data-api.binance.vision` + `data.binance.vision`) | Completo: API paginada + ZIPs mensais com checksum | Acessível a partir do serverless (teste do Sprint 0: HTTP 200) |
| Kraken OHLC | Só as últimas **720** velas | Bom como 2ª fonte para comparar |
| CoinGecko | Market cap; plano grátis limitado | Opcional, exige chave (vira exemplo de secret) |

**Decisão.** Binance principal (velas 1h de BTCUSDT e ETHUSDT); Kraken como 2ª fonte opcional no Sprint 4.

**Consequências.**
- (+) Dois modos de ingestão do mesmo dado: API incremental e arquivo histórico em lote, o que cobre "batch × incremental" da prova.
- (+) A API pública não exige chave; o exemplo de secret fica para a CoinGecko.
- (−) Dependência de um domínio externo; mitigada pelo job de conectividade (`ops.connectivity_check`).

**Na prova.** Ingestão: API sem conector gerenciado = código (notebook ou script) + Job.
**No ODI era** um data server REST/web service apontando para a origem.

---

## ADR-003 · S3 (AWS Free Plan) como landing; núcleo em Volumes e tabelas gerenciadas

**Status: Substituída por ADR-004.**

**Contexto.** O Free Edition não permite storage próprio, mas o mercado usa landing em object storage da nuvem (S3, ADLS, GCS). Queria praticar AWS sem que o lakehouse dependesse dela.

**Decisão (19/11).** Coletor no GitHub Actions grava o bruto no S3 (`crypto360-landing-9n1ace`, us-east-2); uma "ponte" leva os arquivos para o volume `crypto360.landing.raw`; daí em diante tudo é Unity Catalog.

**O que foi feito.** Bucket criado e configurado (privado, versionado, SSE-S3, lifecycle de 30 dias para versões antigas e 7 dias para uploads incompletos). A credencial para o GitHub e o Databricks acessarem o bucket não pôde ser criada (ver ADR-004).

---

## ADR-004 · Landing no volume do Unity Catalog; S3 como destino opcional

**Contexto.**
- A conta AWS nasceu no novo modo simplificado ("Moonshot Mode"). Nele, **Provedores de identidade (OIDC)** exigem "Ativar recursos avançados". Segundo o FAQ do Free Tier, essa ativação **não tem volta para o Free plan**.
- O **CloudShell** ficou bloqueado por "verificação da conta em andamento" de 25/11 a pelo menos 01/12 (o prazo informado era 2 dias), o que impediu testar via CLI tanto o OIDC quanto um usuário IAM.
- O teste de conectividade mostrou que o serverless alcança `s3.amazonaws.com`: o problema é **credencial**, não rede.

**Opções avaliadas (pontes S3 → Databricks).**

| Opção | Como funciona | Situação |
|---|---|---|
| A · External location | Storage credential (role IAM) + external location no UC; Auto Loader lê direto do S3 | Exige role com confiança cruzada e storage próprio, que o Free Edition não oferece. Não testada |
| B · Chave de usuário IAM em secret | Usuário IAM com escopo mínimo; chave no GitHub Secrets e num secret scope do Databricks | Bloqueada: o CloudShell não abriu para criar o usuário |
| OIDC (GitHub Actions → role) | Credencial temporária, sem segredo guardado | Bloqueada: exige ativar recursos avançados |
| C · **Volume como landing** | Coletor roda como **Job do Databricks** e grava direto em `/Volumes/crypto360/landing/raw/` | **Viável hoje**, sem credencial nova |

**Decisão.** Opção C. A landing é o volume gerenciado `crypto360.landing.raw`. O coletor roda como Job agendado no bundle. O código do coletor recebe o parâmetro `destino = volume | s3`; o caminho S3 é testado com **moto** (S3 simulado, sem conta). Não ativar recursos avançados na AWS.

**Consequências.**
- (+) Nenhum segredo novo, nenhum risco de cobrança, nenhuma dependência de verificação da AWS.
- (+) Para a prova não muda nada: `read_files`, `COPY INTO` e Auto Loader funcionam igual em volume e em S3.
- (+) Jobs, schedule e parâmetros entram mais cedo (Sprint 1), e esses temas caem na prova.
- (−) Perde a prática real de IAM/OIDC na AWS; fica coberta só na teoria e no teste com moto.
- (−) O coletor consome a cota diária do Free Edition; mitigado com coleta a cada 4h e só dois ativos.

**Quando revisar.** Se a conta AWS for verificada: testar a opção B (usuário `crypto360-coletor` só com PutObject/GetObject no prefixo `landing/`). Se funcionar, abrir uma ADR nova que substitui esta e troca o destino padrão, sem mexer no resto do pipeline.

**Na prova.** Volume gerenciado × externo; caminho `/Volumes/catalogo/schema/volume/`; arquivo não estruturado ou semiestruturado vai para volume; credencial nunca no código (`dbutils.secrets.get`); hierarquia de identidade de máquina: federação OIDC > service principal com OAuth M2M > token pessoal (PAT) só para teste.
**No ODI era** como trocar o data server físico de um contexto: o mapping não muda, só a topologia por trás dele.

---

## Propostas para os próximos sprints

Registradas agora para não perder o motivo; viram "Aceita" no sprint em que forem aplicadas.

| ADR | Proposta | Motivo | Sprint |
|---|---|---|---|
| 005 | Um pipeline declarativo para todo o medalhão, em modo triggered | Free Edition: um pipeline ativo por tipo e cota diária | 2 |
| 006 | Velas 1h de BTCUSDT e ETHUSDT; 4h e 1d derivados na Gold | Uma coleta, três timeframes; mais ativos só depois de medir a cota | 1 e 4 |
| 007 | DECIMAL na Silver, DOUBLE nos indicadores | Valor exato onde é preço; desempenho onde é estatística | 3 e 4 |
| 008 | Dados de pessoas só fictícios | Termos do Free Edition (uso não comercial) e LGPD | 6 |
| 009 | Streaming contínuo e WebSocket ficam como evolução | Serverless aceita só AvailableNow/Once; vela de 1h não precisa de segundos | 9 |
