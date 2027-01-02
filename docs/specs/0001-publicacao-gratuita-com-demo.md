# Spec 0001: publicar o Cadê Meu Pix com demonstração

Status: em implementação · 02/01/2027

## Objetivo

Colocar o projeto no ar sem custo, para servir de portfólio: qualquer pessoa abre o site, entende o que ele faz e testa o painel sem criar conta. A página inicial precisa ser pública e legível pelo Google.

## Onde cada parte roda

| Parte | Serviço | Por quê |
|-------|---------|---------|
| Site (repo `cade-meu-pix-front`) | Cloudflare Workers, só arquivos estáticos | Não dorme, e a conta já existe |
| API (este repo) | Vercel, plano Hobby | Roda FastAPI direto, sem cartão |
| Banco | Neon, plano gratuito | PostgreSQL de verdade, sem prazo |

O plano Hobby da Vercel é só para uso pessoal e não comercial. Se o projeto virar negócio, a API muda de plano ou de casa.

## Modo demonstração

Ligado por `DEMO_MODE=true`. Desligado (o padrão), nada muda para quem roda o projeto.

1. `POST /api/v1/auth/demo` cria um usuário temporário só para aquele visitante, com clientes, cobranças e pagamentos fictícios, e devolve os tokens. Ninguém vê nem altera os dados de outro visitante.
2. Com o modo desligado, a rota responde 404.
3. Usuários de demonstração com mais de `DEMO_TTL_HOURS` (24) são apagados, com todos os dados, na próxima chamada da rota. Não depende de agendador.
4. Há um teto de `DEMO_MAX_USERS` (200) ativos. Passou disso, a rota responde 503 e não cria nada.
5. `POST /api/v1/auth/register` responde 403 no modo demonstração: o ambiente público não guarda dados de pessoas reais.
6. `GET /api/v1/users/me` informa `is_demo`, para o painel mostrar o aviso.

Os dados fictícios cobrem todos os status (pendente, parcialmente pago, pago, vencido e cancelado), com datas calculadas a partir do dia do acesso. E-mails usam `example.com`, e nenhum telefone é enviado a lugar nenhum.

## Fora do ambiente publicado

Redis, Celery e o envio por WhatsApp e e-mail. A API não chama as filas: só o agendador chama. Cadastro, cobrança, pagamento, calendário e painel funcionam sem eles. Para rodar tudo, continua valendo o `docker compose`.

## Banco

- A URL do Neon vem como `postgresql://`; a aplicação converte para o driver `psycopg` instalado.
- Na Vercel cada instância abre o próprio pool, então ele fica pequeno, por variável de ambiente.
- O repositório não tem migrações do Alembic. As tabelas são criadas por `python -m app.scripts.criar_tabelas`, que pode rodar mais de uma vez. Migrações de verdade ficam para outra spec.

## Variáveis na Vercel

`DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS` (o endereço do site), `DEMO_MODE=true`, `DATABASE_POOL_SIZE=1`, `DATABASE_MAX_OVERFLOW=4`.

## Pronto quando

- [ ] Os testes desta spec passam, e os antigos continuam passando
- [ ] A demonstração funciona num PostgreSQL, não só no SQLite dos testes
- [ ] O site publicado abre, entra na demonstração e registra um pagamento
