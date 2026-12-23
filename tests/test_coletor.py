"""Testes da gravação. tmp_path é uma pasta temporária que o pytest cria para cada teste."""
import json

import pytest

from crypto360.ingest import coletor

VELAS = [[1, "100.5"], [2, "101.0"]]


def test_grava_envelope_com_payload_intacto(tmp_path, monkeypatch):
    monkeypatch.setattr(coletor, "fetch_klines", lambda *args: VELAS)
    arquivo = coletor.coletar(tmp_path, ["BTCUSDT"])[0]
    envelope = json.loads(arquivo.read_text(encoding="utf-8"))
    assert envelope["payload"] == VELAS
    assert envelope["qtd_velas"] == 2
    assert "symbol=BTCUSDT" in str(arquivo)


def test_rodar_duas_vezes_cria_dois_arquivos(tmp_path, monkeypatch):
    monkeypatch.setattr(coletor, "fetch_klines", lambda *args: VELAS)
    coletor.coletar(tmp_path, ["BTCUSDT"])
    coletor.coletar(tmp_path, ["BTCUSDT"])
    assert len(list(tmp_path.rglob("*.json"))) == 2


def test_sem_velas_falha(tmp_path, monkeypatch):
    monkeypatch.setattr(coletor, "fetch_klines", lambda *args: [])
    with pytest.raises(RuntimeError):
        coletor.coletar(tmp_path, ["BTCUSDT"])