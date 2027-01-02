# Cadê Meu Pix

Sistema de gestão de cobranças que automatiza o envio de lembretes por WhatsApp e acompanha o status de cada pagamento. Pensado para autônomos e pequenos negócios que cobram clientes de forma recorrente e hoje fazem isso na mão.

> **Frontend:** o painel web que consome esta API está em [cade-meu-pix-front](https://github.com/go-lissandro/cade-meu-pix-front).

## O que resolve

Cadastrar clientes e cobranças, disparar a cobrança pelo WhatsApp na data certa, reenviar segundo uma regra configurável e ter um painel com o que está pendente, pago e vencido — sem depender de planilha nem de lembrete manual.

## Funcionalidades

- Autenticação JWT com access e refresh token
- CRUD de clientes e de cobranças, isolados por usuário
- Agendamento de envio e reenvio automático das cobranças
- Envio por WhatsApp e e-mail, processado de forma assíncrona em filas separadas
- Registro de cada tentativa de envio (log de mensagens)
- Dashboard com totais: pendente, pago, vencido, parcialmente pago e valor a receber
- Listagens paginadas

## Stack

Python 3.12 · FastAPI · PostgreSQL · SQLAlchemy 2.0 · Alembic · Celery + Redis · Docker · pydantic-settings · JWT · bcrypt

## Arquitetura

Organizado em camadas, com responsabilidades separadas:

```
api/           endpoints HTTP (auth, clients, charges, payments, dashboard, users)
services/      regras de negócio
repositories/  acesso a dados (padrão Repository)
models/        modelos ORM (SQLAlchemy)
schemas/       validação de entrada e saída (Pydantic)
workers/tasks/ Celery: filas whatsapp, email, resend e status, mais o agendador (beat)
integrations/  clientes de APIs externas (WhatsApp, e-mail)
```

As cobranças são enviadas por tarefas assíncronas: o agendador (Celery beat) verifica o que precisa sair, e os workers processam cada fila, registrando sucesso ou falha.

## Como rodar

```bash
cd app
cp .env.example .env        # ajuste SECRET_KEY e as credenciais
docker compose up --build   # sobe Postgres, Redis, API, worker e beat
```

- API: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs

Sem Docker: `pip install -e ".[dev]"` dentro de `app/` e, a partir dali, `uvicorn app.main:app --reload`.

## Testes

```bash
cd app
pip install -e ".[dev]"
python -m pytest
```

> Projeto pessoal, em evolução.

## Autor

Projeto de **Lissandro Miranda Rocha**, desenvolvedor full stack em Belo Horizonte.

- Página do projeto: [Cadê Meu Pix — Lissandro Miranda Rocha](https://go-lissandro.github.io/projetos/cade-meu-pix/)
- Portfólio: [Lissandro Miranda Rocha](https://go-lissandro.github.io/)
- LinkedIn: [lissandro-miranda-rocha](https://www.linkedin.com/in/lissandro-miranda-rocha)
