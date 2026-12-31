# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# OBJETIVO: carregar os mesmos arquivos de velas com o Auto Loader, o terceiro jeito.
# SPRINT 2 · Laboratório: as tabelas ficam no schema "lab", separadas da Bronze de verdade.

ORIGEM = "/Volumes/crypto360/landing/raw/binance/klines"      # onde estão os arquivos JSON
CONTROLE = "/Volumes/crypto360/lab/controle/velas_auto"       # onde o Auto Loader guarda a memória dele
TABELA = "crypto360.lab.velas_auto"                           # tabela de destino

# COMMAND ----------

# Volume para guardar a memória do Auto Loader (não são dados de velas)
spark.sql("CREATE VOLUME IF NOT EXISTS crypto360.lab.controle COMMENT 'Checkpoints dos laboratórios'")

# COMMAND ----------

from pyspark.sql.functions import col, current_timestamp


def contar():
    """Conta as linhas da tabela; devolve 0 se ela ainda não existe."""
    return spark.table(TABELA).count() if spark.catalog.tableExists(TABELA) else 0


def carregar():
    """Carrega só os arquivos novos e devolve quantas linhas entraram."""
    antes = contar()                                           # linhas antes da carga
    leitura = (
        spark.readStream                                       # leitura incremental: só o que é novo
        .format("cloudFiles")                                  # cloudFiles é o nome técnico do Auto Loader
        .option("cloudFiles.format", "json")                   # formato dos arquivos
        .option("cloudFiles.inferColumnTypes", "true")         # descobre os tipos; sem isso, tudo vira texto
        .option("cloudFiles.schemaLocation", CONTROLE)         # onde guardar as colunas descobertas
        .load(ORIGEM)
        .withColumn("_source_file", col("_metadata.file_path"))   # de qual arquivo veio
        .withColumn("_ingested_at", current_timestamp())          # quando entrou
    )

    carga = (
        leitura.writeStream
        .option("checkpointLocation", CONTROLE)                # lista dos arquivos já carregados
        .option("mergeSchema", "true")                         # deixa a tabela ganhar colunas novas
        .trigger(availableNow=True)                            # carrega tudo o que há de novo e PARA
        .toTable(TABELA)
    )
    carga.awaitTermination()                                   # espera a carga terminar
    return contar() - antes                                    # linhas depois menos linhas antes

# COMMAND ----------

# Rode esta célula DUAS vezes e compare o número.
print("linhas carregadas agora:", carregar())

# COMMAND ----------

# Comparação dos três métodos lado a lado.
display(spark.sql("""
SELECT 'ctas' AS metodo, count(*) AS linhas, count(DISTINCT _source_file) AS arquivos
FROM crypto360.lab.velas_ctas
UNION ALL
SELECT 'copy_into', count(*), count(DISTINCT _source_file) FROM crypto360.lab.velas_copy
UNION ALL
SELECT 'auto_loader', count(*), count(DISTINCT _source_file) FROM crypto360.lab.velas_auto
"""))

# COMMAND ----------

# A memória do Auto Loader: um registro por arquivo que ele já conhece.
display(spark.sql(f"""
SELECT regexp_extract(path, '[^/]+$', 0) AS arquivo, discovery_time
FROM cloud_files_state('{CONTROLE}')
ORDER BY discovery_time DESC, arquivo DESC
"""))
