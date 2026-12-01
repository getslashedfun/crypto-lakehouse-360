# Treino até 27/11 (enquanto a AWS verifica a conta)

Três laboratórios curtos. Cada um treina algo que o Sprint 1 vai usar e algo que cai na prova.
Nada aqui depende da AWS. Nada aqui vai para o Git, exceto as respostas que você quiser anotar.

| Dia | Lab | Tempo | Prova |
|---|---|---|---|
| 25/11 | 1 · Delta por dentro (SQL) | 40 min | Delta, UC, Jobs |
| 26/11 | 2 · Python da Binance (notebook rascunho) | 45 min | Ingestão via API, Volumes |
| 27/11 | 3 · Checar AWS + desenhar o `fetch_klines` no papel | 30 min | Troubleshooting, Jobs |

---

## Lab 1 · Delta por dentro (SQL Editor)

**Onde:** menu da esquerda → **SQL Editor** → nova query. No topo, escolha o warehouse **Serverless Starter Warehouse**.
Rode um comando de cada vez (selecione a linha e Ctrl+Enter).

```sql
-- 1. Que tipo de tabela é essa? Procure as linhas Type, Provider, Location, Owner
DESCRIBE EXTENDED crypto360.ops.connectivity_check;

-- 2. O "log" da tabela: cada escrita vira uma versão. Veja version, timestamp, operation
DESCRIBE HISTORY crypto360.ops.connectivity_check;
```

Agora rode o job de novo **pela interface**: menu **Jobs & Pipelines** → `[dev ...] crypto360_conectividade` → **Run now**.
Espere ficar verde (aba **Runs**) e volte ao SQL Editor:

```sql
-- 3. Apareceu uma versão nova? Qual operation?
DESCRIBE HISTORY crypto360.ops.connectivity_check;

-- 4. Time travel: a tabela como era na primeira versão x agora
SELECT count(*) FROM crypto360.ops.connectivity_check VERSION AS OF 0;
SELECT count(*) FROM crypto360.ops.connectivity_check;

-- 5. Agregação simples: latência média por domínio
SELECT dominio, count(*) AS testes, avg(latencia_ms) AS latencia_media
FROM crypto360.ops.connectivity_check
GROUP BY dominio
ORDER BY latencia_media DESC;

-- 6. O volume: o que é e o que tem dentro (vazio por enquanto)
DESCRIBE VOLUME crypto360.landing.raw;
LIST '/Volumes/crypto360/landing/raw';
```

**Responda antes de abrir a resposta:**

1. No passo 1, o `Type` é MANAGED ou EXTERNAL? Por quê, se no código não escrevemos isso?
2. Se você rodar `DROP TABLE` nessa tabela, os arquivos somem? E se ela fosse EXTERNAL?
3. Por que o `count` da versão 0 é menor que o atual?
4. O `VACUUM` afetaria o passo 4? Como?
5. Rodar pela interface (Run now) e rodar com `databricks bundle run` executam a **mesma** cópia do notebook? Qual cópia?

<details><summary>Respostas</summary>

1. MANAGED: `saveAsTable` sem `LOCATION` cria tabela gerenciada; o UC decide onde ficam os arquivos.
2. Gerenciada: `DROP` apaga metadados e, depois de alguns dias, os arquivos. Externa: apaga só o registro, os arquivos ficam no storage.
3. Cada `append` acrescentou 6 linhas; a versão 0 só tem a primeira carga. Time travel lê o estado antigo pelo transaction log.
4. Sim: `VACUUM` apaga arquivos que nenhuma versão recente usa (retenção padrão de 7 dias). Depois disso, `VERSION AS OF` antigo falha. Mesma ideia da regra de lifecycle do S3.
5. Sim: os dois rodam a cópia implantada em `.bundle/crypto360/dev`, não a do Git folder.

</details>

**No ODI era:** não havia time travel; você recuperaria pelo backup do banco ou por uma tabela de histórico feita à mão. O `DESCRIBE HISTORY` faz o papel do log de execução do Operator, só que no nível da tabela.

---

## Lab 2 · Python da Binance (notebook rascunho)

**Onde:** **Workspace** → **Home** (a sua pasta, **fora** do Git folder) → **Create** → **Notebook**. Nome: `rascunho_klines`.
Fica fora do repositório de propósito: é caderno de treino, pode errar à vontade.
Cada bloco abaixo é **uma célula**. Digite (não cole) para fixar.

```python
# Célula 1 · Chamar a API e ver o formato bruto
import requests

url = "https://data-api.binance.vision/api/v3/klines"
params = {"symbol": "BTCUSDT", "interval": "1h", "limit": 5}   # dicionário vira ?symbol=...&interval=...

resposta = requests.get(url, params=params, timeout=10)
print(resposta.status_code)          # 200 = OK
velas = resposta.json()              # converte o texto JSON em objeto Python
print(type(velas), len(velas))       # list, 5
print(velas[0])                      # a primeira vela: uma LISTA de 12 posições
```

```python
# Célula 2 · Entender a vela. A Binance devolve posição, não nome. Este mapa dá nome a cada posição:
# 0 abertura(ms) 1 open 2 high 3 low 4 close 5 volume 6 fechamento(ms) 7 volume_quote 8 trades
from datetime import datetime, timezone

v = velas[0]
abertura = datetime.fromtimestamp(v[0] / 1000, tz=timezone.utc)   # ms -> segundos -> data UTC
print(abertura, "close =", v[4], type(v[4]))                      # repare: o preço vem como TEXTO (str)
```

```python
# Célula 3 · Função: transforma UMA vela (lista) em dicionário com nomes. "def" cria a função.
def vela_para_dict(v):
    return {
        "open_time": datetime.fromtimestamp(v[0] / 1000, tz=timezone.utc),
        "open":  float(v[1]),     # float() converte texto em número decimal
        "high":  float(v[2]),
        "low":   float(v[3]),
        "close": float(v[4]),
        "volume": float(v[5]),
        "trades": int(v[8]),
    }

linhas = [vela_para_dict(v) for v in velas]   # "list comprehension": aplica a função em cada vela
linhas[0]
```

```python
# Célula 4 · Para o Spark. Desta vez deixamos o Spark INFERIR o schema e depois conferimos.
df = spark.createDataFrame(linhas)
df.printSchema()       # que tipos ele adivinhou? open_time virou timestamp?
display(df)
```

```python
# Célula 5 · Gravar o bruto no VOLUME, como o coletor vai fazer. Volume aceita Python comum (open/write).
import json, os, uuid

run_id = uuid.uuid4().hex[:8]                                  # id curto e único desta execução
pasta = "/Volumes/crypto360/landing/raw/treino/klines"
os.makedirs(pasta, exist_ok=True)                              # cria a pasta se não existir

envelope = {                                                   # o "envelope": metadados + payload bruto
    "fonte": "binance", "endpoint": url, "parametros": params,
    "requisitado_em": datetime.now(timezone.utc).isoformat(),
    "payload": velas,
}
with open(f"{pasta}/{run_id}.json", "w") as f:                 # "with" fecha o arquivo sozinho no fim
    json.dump(envelope, f)

display(dbutils.fs.ls(pasta))                                  # lista o que tem na pasta
```

```python
# Célula 6 · Ler de volta com o Spark (prévia do Sprint 2)
display(spark.read.json(pasta))     # rode a célula 5 duas vezes antes: quantos arquivos? quantas linhas?
```

**Responda:**

1. Por que o preço veio como texto, e onde isso vira problema se ninguém converter?
2. Na célula 4 o Spark acertou os tipos. Por que no `conectividade.py` declaramos schema na mão?
3. Rodar a célula 5 duas vezes cria dois arquivos. Isso é bug ou desejado na landing?
4. Por que gravamos o JSON **inteiro e bruto** em vez de já gravar a tabela limpa?

<details><summary>Respostas</summary>

1. JSON com número decimal perde precisão; a Binance manda texto para não arredondar. Sem converter, `sum(close)` não funciona e a ordenação vira alfabética ("100" < "99").
2. Inferência depende dos dados: a coluna `erro` toda nula não tem tipo. Schema explícito é contrato (e mais rápido).
3. Desejado: landing é imutável e só acumula. A deduplicação acontece depois (silver, AUTO CDC no Sprint 3).
4. Para poder reprocessar sem chamar a API de novo. É o motivo de existir a camada bruta (landing/bronze).

</details>

**Na prova:** ingestão de API sem conector = código (notebook ou script) + Job; arquivo não estruturado ou semiestruturado vai para **volume**; caminho sempre `/Volumes/catalogo/schema/volume/...`.
**No ODI era:** o web service gravava num diretório de staging, e o LKM File lia de lá. Aqui o volume é esse diretório, só que governado pelo Unity Catalog.

Ao terminar, pode apagar a pasta de treino: `dbutils.fs.rm("/Volumes/crypto360/landing/raw/treino", recurse=True)`.

---

## Lab 3 · 27/11: checar a AWS e desenhar o coletor

1. **AWS:** abra o **CloudShell**. Se abrir, rode `aws sts get-caller-identity` e mande print (borre o número da conta). Isso destrava a decisão D2.
2. **No papel (ou num .txt):** escreva em português, passo a passo, o que a função `fetch_klines(symbol, interval, inicio, fim)` precisa fazer para trazer **30 dias** de velas de 1h sabendo que:
   - cada chamada devolve no máximo 1000 velas;
   - a API pode responder 429 (muitas requisições) ou 500 (erro do servidor);
   - a internet pode travar.

   Dicas: quantas chamadas são 30 dias de 1h? Como saber de onde começa a próxima chamada? O que fazer num 429?

Esse rascunho é o roteiro que vamos transformar em código no primeiro passo do Sprint 1.
