"""Configuração da API publicada (docs/specs/0001-publicacao-gratuita-com-demo.md)."""
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from app.core.config import Settings

RAIZ = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("url", [
    "postgres://u:s@host/db?sslmode=require",
    "postgresql://u:s@host/db?sslmode=require",
    "postgresql+psycopg://u:s@host/db?sslmode=require",
])
def test_url_do_neon_usa_o_driver_instalado(url):
    s = Settings(DATABASE_URL=url, SECRET_KEY="x")
    assert s.DATABASE_URL == "postgresql+psycopg://u:s@host/db?sslmode=require"


def test_sqlite_continua_igual():
    assert Settings(DATABASE_URL="sqlite:///./test.db", SECRET_KEY="x").DATABASE_URL == "sqlite:///./test.db"


def test_requirements_da_vercel_acompanha_o_pyproject():
    linhas = (RAIZ / "requirements.txt").read_text().splitlines()
    vercel = {x.strip() for x in linhas if x.strip() and not x.startswith("#")}
    projeto = set(tomllib.loads((RAIZ / "app/pyproject.toml").read_text())["project"]["dependencies"])
    filas = {d for d in projeto if d.startswith(("celery", "redis"))}
    assert vercel == projeto - filas


def test_api_sobe_sem_celery_nem_redis():
    codigo = (
        "import sys; sys.modules['celery'] = None; sys.modules['redis'] = None; "
        "from app.main import app; assert app"
    )
    env = {"DATABASE_URL": "sqlite:///./test.db", "SECRET_KEY": "x", "PYTHONPATH": str(RAIZ)}
    r = subprocess.run([sys.executable, "-c", codigo], env=env, cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_vercel_aponta_para_a_api():
    conf = json.loads((RAIZ / "vercel.json").read_text())
    assert list(conf["functions"]) == ["app/main.py"]
