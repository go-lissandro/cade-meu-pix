"""Cria as tabelas que faltam no banco de DATABASE_URL. Pode rodar mais de uma vez.

Uso, na raiz do repositório: python -m app.scripts.criar_tabelas
"""
from sqlalchemy import inspect

import app.models  # noqa: F401  (registra os modelos no metadata)
from app.core.database import engine
from app.models.base import Base

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Tabelas:", ", ".join(sorted(inspect(engine).get_table_names())))
