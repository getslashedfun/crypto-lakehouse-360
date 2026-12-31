-- Databricks notebook source
-- OBJETIVO: carregar os mesmos arquivos de velas de três jeitos e comparar.
-- SPRINT 2 · Laboratório: as tabelas ficam no schema "lab", separadas da Bronze de verdade.

CREATE SCHEMA IF NOT EXISTS crypto360.lab
COMMENT 'Laboratório de estudo: pode ser apagado a qualquer momento';

-- COMMAND ----------

-- Espiar os arquivos ANTES de criar tabela. read_files lê a pasta inteira como se fosse uma tabela.
SELECT run_id, symbol, interval, date, qtd_velas, payload
FROM read_files('/Volumes/crypto360/landing/raw/binance/klines', format => 'json')
LIMIT 5;

-- COMMAND ----------

-- MÉTODO 1 · CTAS (CREATE TABLE AS SELECT) + read_files
-- Lê TODOS os arquivos e recria a tabela do zero, sempre.
CREATE OR REPLACE TABLE crypto360.lab.velas_ctas AS
SELECT
  *,                                        -- todos os campos do envelope
  _metadata.file_path AS _source_file,      -- de qual arquivo veio esta linha
  current_timestamp() AS _ingested_at       -- quando esta carga rodou
FROM read_files('/Volumes/crypto360/landing/raw/binance/klines', format => 'json');

-- COMMAND ----------

-- Conferência: rode esta célula, depois a do MÉTODO 1 de novo, e esta outra vez.
SELECT
  count(*)                     AS linhas,
  count(DISTINCT _source_file) AS arquivos,
  min(_ingested_at)            AS carga_mais_antiga,
  max(_ingested_at)            AS carga_mais_nova
FROM crypto360.lab.velas_ctas;

-- COMMAND ----------

-- O diário da tabela Delta: cada carga vira uma versão nova.
DESCRIBE HISTORY crypto360.lab.velas_ctas;

-- COMMAND ----------

-- MÉTODO 2 · COPY INTO
-- Precisa de uma tabela que já exista. Ela nasce vazia e sem colunas: o COPY INTO cria as colunas.
CREATE TABLE IF NOT EXISTS crypto360.lab.velas_copy;

-- COMMAND ----------

-- Carrega só os arquivos que esta tabela AINDA NÃO carregou.
COPY INTO crypto360.lab.velas_copy
FROM (
  SELECT
    *,
    _metadata.file_path AS _source_file,
    current_timestamp() AS _ingested_at
  FROM '/Volumes/crypto360/landing/raw/binance/klines'
)
FILEFORMAT = JSON
FORMAT_OPTIONS ('mergeSchema' = 'true')     -- junta os campos encontrados em todos os arquivos
COPY_OPTIONS ('mergeSchema' = 'true');      -- deixa a tabela ganhar colunas novas

-- COMMAND ----------

-- Comparação dos dois métodos lado a lado.
SELECT 'ctas' AS metodo, count(*) AS linhas, count(DISTINCT _ingested_at) AS cargas_na_tabela
FROM crypto360.lab.velas_ctas
UNION ALL
SELECT 'copy_into', count(*), count(DISTINCT _ingested_at)
FROM crypto360.lab.velas_copy;
