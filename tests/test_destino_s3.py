"""Testes do destino S3. O moto imita a AWS na memória: sem conta, sem custo, sem internet."""
import json

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from crypto360.ingest import coletor
from crypto360.ingest.destino import salvar_texto

BUCKET = "bucket-de-teste"


@pytest.fixture
def s3(monkeypatch):
    # Credenciais falsas: garantem que o teste nunca use uma conta de verdade
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "teste")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "teste")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():                          # daqui para dentro, a AWS é de mentira
        cliente = boto3.client("s3")
        cliente.create_bucket(Bucket=BUCKET)
        yield cliente                         # entrega o cliente para o teste usar


def test_coletor_grava_no_s3(s3, monkeypatch):
    monkeypatch.setattr(coletor, "fetch_klines", lambda *args: [[1, "100.5"]])
    coletor.coletar(f"s3://{BUCKET}/landing", ["BTCUSDT"])

    objeto = s3.list_objects_v2(Bucket=BUCKET)["Contents"][0]
    assert objeto["Key"].startswith("landing/binance/klines/symbol=BTCUSDT/")
    corpo = s3.get_object(Bucket=BUCKET, Key=objeto["Key"])["Body"].read()
    assert json.loads(corpo)["payload"] == [[1, "100.5"]]


def test_s3_nao_sobrescreve(s3):
    salvar_texto(f"s3://{BUCKET}/landing", "a.json", "original")
    with pytest.raises(ClientError):
        salvar_texto(f"s3://{BUCKET}/landing", "a.json", "outro")
    assert s3.get_object(Bucket=BUCKET, Key="landing/a.json")["Body"].read() == b"original"