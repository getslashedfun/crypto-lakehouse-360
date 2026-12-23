# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# OBJETIVO: gravar uma foto diária do cadastro dos ativos (vira SCD tipo 2 no Sprint 3).
# SPRINT 1 · Prova: volumes, parâmetros, SCD

import os
import sys

# Garante que o Python encontre o pacote crypto360, que está na mesma pasta deste notebook
sys.path.append(os.getcwd())

from crypto360.ingest.cadastro import coletar_cadastro

# COMMAND ----------

dbutils.widgets.text("catalogo", "crypto360")
dbutils.widgets.text("symbols", "BTCUSDT,ETHUSDT")

catalogo = dbutils.widgets.get("catalogo")
symbols = dbutils.widgets.get("symbols").split(",")   # "A,B" vira a lista ["A", "B"]

# COMMAND ----------

coletar_cadastro(f"/Volumes/{catalogo}/landing/raw", symbols)