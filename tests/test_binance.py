"""Testes do coletor. Nenhum usa internet: a resposta da Binance é falsa."""
import pytest
import requests

from crypto360.ingest import binance


def resposta_falsa(status, texto="[]"):
    """Monta uma resposta HTTP de mentira."""
    resposta = requests.Response()
    resposta.status_code = status
    resposta._content = texto.encode()      # o corpo da resposta, em bytes
    return resposta


@pytest.fixture
def api(monkeypatch):
    """Troca requests.get por uma fila de respostas falsas e anula as esperas."""
    fila = []

    def get_falso(url, **kwargs):
        item = fila.pop(0)                  # pega a próxima resposta da fila
        if isinstance(item, Exception):
            raise item                      # simula queda de rede
        return item

    monkeypatch.setattr(binance.requests, "get", get_falso)
    monkeypatch.setattr(binance.time, "sleep", lambda segundos: None)
    return fila


def test_periodo_sem_velas_devolve_lista_vazia(api):
    api.append(resposta_falsa(200, "[]"))
    assert binance.fetch_klines("BTCUSDT", "1h", 0, 10) == []


def test_tenta_de_novo_em_429_500_e_timeout(api):
    api.extend([resposta_falsa(429), resposta_falsa(500), requests.Timeout(),
                resposta_falsa(200, "[[1]]")])
    assert binance.buscar_pagina("BTCUSDT", "1h", 0, 10) == [[1]]


def test_erro_400_falha_sem_repetir(api):
    api.extend([resposta_falsa(400), resposta_falsa(200)])
    with pytest.raises(requests.HTTPError):
        binance.buscar_pagina("BTCUSDT", "1h", 0, 10)
    assert len(api) == 1                    # a segunda resposta nem foi usada


def test_desiste_depois_de_5_tentativas(api):
    api.extend([resposta_falsa(503)] * 5)
    with pytest.raises(RuntimeError):
        binance.buscar_pagina("BTCUSDT", "1h", 0, 10)


def test_paginacao_junta_as_paginas(api, monkeypatch):
    monkeypatch.setattr(binance, "LIMITE", 2)      # página de 2 velas, para o teste ser pequeno
    api.extend([resposta_falsa(200, "[[1],[2]]"), resposta_falsa(200, "[[3]]")])
    assert binance.fetch_klines("BTCUSDT", "1h", 0, 10) == [[1], [2], [3]]