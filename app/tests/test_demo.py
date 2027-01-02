"""Modo demonstração (docs/specs/0001-publicacao-gratuita-com-demo.md)."""
from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.models.charge import Charge
from app.models.client import Client
from app.models.payment import Payment
from app.models.user import User

URL = "/api/v1/auth/demo"


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True)


def _entrar(client):
    r = client.post(URL)
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_desligado_por_padrao(client, db):
    assert client.post(URL).status_code == 404
    assert db.query(User).count() == 0


def test_visitante_entra_e_ve_dados_de_exemplo(client, demo):
    headers = _entrar(client)

    eu = client.get("/api/v1/users/me", headers=headers).json()
    assert eu["is_demo"] is True

    resumo = client.get("/api/v1/dashboard/summary", headers=headers).json()
    for campo in ("total_pending", "total_paid", "total_overdue", "total_partially_paid"):
        assert resumo[campo] >= 1, campo
    assert float(resumo["amount_to_receive"]) > 0
    assert float(resumo["amount_received"]) > 0

    cobrancas = client.get("/api/v1/charges/?limit=100", headers=headers).json()["items"]
    assert {c["status"] for c in cobrancas} == {"pending", "partially_paid", "paid", "overdue", "canceled"}


def test_dados_de_exemplo_sao_coerentes(client, db, demo):
    _entrar(client)
    hoje = datetime.now(timezone.utc).date()
    for c in db.query(Charge).all():
        if c.status == "paid":
            assert c.amount_paid == c.amount
        elif c.status == "partially_paid":
            assert 0 < c.amount_paid < c.amount
        else:
            assert c.amount_paid == 0
        if c.status == "overdue":
            assert c.due_date < hoje
    assert all(c.email.endswith("@example.com") for c in db.query(Client).all())


def test_painel_da_demo_aceita_alteracoes(client, demo):
    headers = _entrar(client)
    pendente = client.get("/api/v1/charges/?status=pending", headers=headers).json()["items"][0]
    r = client.post(f"/api/v1/charges/{pendente['id']}/payments/", headers=headers, json={
        "amount_paid": pendente["amount"], "payment_date": "2027-01-02", "method": "pix",
    })
    assert r.status_code == 201, r.text
    assert client.get(f"/api/v1/charges/{pendente['id']}", headers=headers).json()["status"] == "paid"


def test_cada_visitante_tem_os_proprios_dados(client, demo):
    a, b = _entrar(client), _entrar(client)
    cliente = client.get("/api/v1/clients/", headers=a).json()["items"][0]
    assert client.get(f"/api/v1/clients/{cliente['id']}", headers=b).status_code == 404


def test_apaga_visitantes_antigos_com_todos_os_dados(client, db, demo):
    _entrar(client)
    antigo = db.query(User).one()
    antigo.created_at = datetime.now(timezone.utc) - timedelta(hours=settings.DEMO_TTL_HOURS + 1)
    db.commit()
    antigo_id = antigo.id
    por_visita = {m: db.query(m).count() for m in (Client, Charge, Payment)}

    _entrar(client)
    db.expire_all()
    assert db.query(User).filter(User.id == antigo_id).count() == 0
    assert db.query(User).count() == 1
    for modelo, total in por_visita.items():
        assert db.query(modelo).count() == total, modelo.__name__


def test_nunca_apaga_conta_real(client, db, demo):
    real = User(name="Real", email="real@example.com", hashed_password="x",
                created_at=datetime.now(timezone.utc) - timedelta(days=365))
    db.add(real)
    db.commit()
    _entrar(client)
    assert db.query(User).filter(User.email == "real@example.com").count() == 1


def test_teto_de_visitantes(client, db, demo, monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MAX_USERS", 1)
    _entrar(client)
    assert client.post(URL).status_code == 503
    assert db.query(User).count() == 1


def test_cadastro_fechado_so_na_demo(client, monkeypatch):
    dados = {"name": "Ana", "email": "ana@example.com", "password": "senha_segura_123"}
    monkeypatch.setattr(settings, "DEMO_MODE", True)
    assert client.post("/api/v1/auth/register", json=dados).status_code == 403
    monkeypatch.setattr(settings, "DEMO_MODE", False)
    r = client.post("/api/v1/auth/register", json=dados)
    assert r.status_code == 201
