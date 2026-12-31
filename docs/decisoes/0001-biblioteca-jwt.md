# ADR 0001 — Biblioteca de JWT: PyJWT

**Status:** aceito · **Data:** 2026-12-31

## Contexto

A autenticação usa JWT assinado com HS256 (chave simétrica). Antes a
biblioteca era o `python-jose`, praticamente sem manutenção e que puxa a
dependência `ecdsa`. O `pip-audit` apontou advisories **sem correção
publicada** nas duas (`python-jose` e `ecdsa`).

## Decisão

Adotar o **PyJWT** no lugar do `python-jose`.

## Justificativa

- Mantido ativamente e usado na documentação oficial do FastAPI.
- Não arrasta o `ecdsa`; depois da troca o `pip-audit` fica limpo.
- A API cobre o uso do projeto (HS256): `jwt.encode`, `jwt.decode` e as
  exceções em `jwt.PyJWTError`.

## Alternativas consideradas

- **python-jose:** descartado pela falta de manutenção e pelos advisories sem correção.
- **joserfc / Authlib:** mais completos (JWE, JWK, OAuth/SSO). Seriam a escolha se o
  projeto precisasse de OAuth (login Google, SSO) ou recursos do JOSE além do JWT.

## Consequências

- O PyJWT avisa quando a `SECRET_KEY` tem menos de 32 bytes; em produção usar 32+ bytes.
- Se for preciso OAuth/SSO no futuro, reavaliar o Authlib.
