# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# OBJETIVO: coletar velas da Binance e gravar o JSON bruto no volume (landing).
# SPRINT 1 · Prova: ingestão de API com código + Job, parâmetros, volumes

import os
import sys

# Garante que o Python encontre o pacote crypto360, que está na mesma pasta deste notebook
sys.path.append(os.getcwd())

from crypto360.ingest.coletor import coletar

# COMMAND ----------

# Parâmetros: estes valores são os padrões; no job, valem os do arquivo .yml
dbutils.widgets.text("catalogo", "crypto360")
dbutils.widgets.text("symbols", "BTCUSDT,ETHUSDT")
dbutils.widgets.text("dias", "2")

catalogo = dbutils.widgets.get("catalogo")
symbols = dbutils.widgets.get("symbols").split(",")   # "A,B" vira a lista ["A", "B"]
dias = int(dbutils.widgets.get("dias"))               # widget sempre devolve texto

# COMMAND ----------

# Caminho do volume: /Volumes/catalogo/schema/volume
base = f"/Volumes/{catalogo}/landing/raw"
arquivos = coletar(base, symbols, dias=dias)