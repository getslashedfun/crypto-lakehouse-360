# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# OBJETIVO: carregar o histórico mensal de velas (CSV) no volume. Roda sob demanda.
# SPRINT 1 · Prova: carga em lote (batch) x incremental, idempotência

import os
import sys

# Garante que o Python encontre o pacote crypto360, que está na mesma pasta deste notebook
sys.path.append(os.getcwd())

from crypto360.ingest.historico import carregar_historico

# COMMAND ----------

dbutils.widgets.text("catalogo", "crypto360")
dbutils.widgets.text("symbols", "BTCUSDT,ETHUSDT")
dbutils.widgets.text("inicio", "2024-01")
dbutils.widgets.text("fim", "")                       # vazio = último mês encerrado

catalogo = dbutils.widgets.get("catalogo")
symbols = dbutils.widgets.get("symbols").split(",")
inicio = dbutils.widgets.get("inicio")
fim = dbutils.widgets.get("fim")

# COMMAND ----------

carregar_historico(f"/Volumes/{catalogo}/landing/raw", symbols, inicio, fim)