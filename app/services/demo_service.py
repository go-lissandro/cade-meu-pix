"""Conta temporária da demonstração pública, uma por visitante."""
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, hash_password
from app.models.charge import Charge
from app.models.client import Client
from app.models.message_log import MessageLog
from app.models.payment import Payment
from app.models.resend_config import ResendConfig
from app.models.user import User
from app.schemas.auth import TokenResponse

# (nome, telefone, ativo)
CLIENTES = [
    ("Padaria Pão da Serra", "31900000001", True),
    ("Studio Bem Viver Pilates", "31900000002", True),
    ("Oficina Dois Irmãos", "31900000003", True),
    ("Marina Duarte", "31900000004", True),
    ("Pet Shop Patas e Cia", "31900000005", True),
    ("Academia Corpo em Dia", "31900000006", False),
]

# (cliente, descrição, valor, vencimento em dias a partir de hoje, status, valor já pago)
COBRANCAS = [
    (0, "Manutenção do site, mês atual", "350.00", 5, "pending", "0"),
    (1, "Mensalidade do sistema", "189.90", 0, "pending", "0"),
    (4, "Cadastro de produtos", "420.00", 12, "pending", "0"),
    (2, "Conserto de computador", "780.00", 3, "partially_paid", "300.00"),
    (3, "Aulas particulares, pacote de 4", "480.00", -2, "partially_paid", "240.00"),
    (0, "Manutenção do site, mês anterior", "350.00", -25, "paid", "350.00"),
    (1, "Mensalidade do sistema, mês anterior", "189.90", -30, "paid", "189.90"),
    (3, "Aula avulsa", "130.00", -12, "paid", "130.00"),
    (2, "Troca de fonte", "260.00", -8, "overdue", "0"),
    (4, "Visita técnica", "150.00", -15, "overdue", "0"),
    (5, "Instalação de rede", "900.00", -20, "canceled", "0"),
]


class DemoService:
    def __init__(self, db: Session):
        self.db = db

    def enter(self) -> TokenResponse:
        if not settings.DEMO_MODE:
            raise HTTPException(status_code=404, detail="Not Found")

        self._delete_expired()
        active = self.db.query(User).filter(User.is_demo.is_(True)).count()
        if active >= settings.DEMO_MAX_USERS:
            self.db.commit()  # mantém a limpeza dos antigos
            raise HTTPException(
                status_code=503,
                detail="A demonstração está cheia agora. Tente de novo mais tarde.",
            )

        user = self._create_user_with_samples()
        self.db.commit()
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    def _delete_expired(self) -> None:
        limit = datetime.now(timezone.utc) - timedelta(hours=settings.DEMO_TTL_HOURS)
        users = select(User.id).where(User.is_demo.is_(True), User.created_at < limit)
        charges = select(Charge.id).where(Charge.user_id.in_(users))
        # Dos filhos para os pais: clients é referenciado por charges com RESTRICT
        for condition, model in (
            (Payment.charge_id.in_(charges), Payment),
            (MessageLog.charge_id.in_(charges), MessageLog),
            (ResendConfig.charge_id.in_(charges), ResendConfig),
            (Charge.user_id.in_(users), Charge),
            (Client.user_id.in_(users), Client),
            (User.id.in_(users), User),
        ):
            self.db.query(model).filter(condition).delete(synchronize_session=False)

    def _create_user_with_samples(self) -> User:
        user = User(
            name="Visitante",
            email=f"demo-{uuid.uuid4().hex}@example.com",
            # ninguém entra por senha nesta conta: só pelos tokens devolvidos
            hashed_password=hash_password(secrets.token_urlsafe(32)),
            is_demo=True,
        )
        self.db.add(user)
        self.db.flush()

        clients = [
            Client(
                user_id=user.id,
                name=name,
                phone=phone,
                email=f"cliente{i}@example.com",
                status="active" if active else "inactive",
            )
            for i, (name, phone, active) in enumerate(CLIENTES, start=1)
        ]
        self.db.add_all(clients)
        self.db.flush()

        today = date.today()
        now = datetime.now(timezone.utc)
        for client, description, amount, days, status, paid in COBRANCAS:
            due = today + timedelta(days=days)
            charge = Charge(
                user_id=user.id,
                client_id=clients[client].id,
                amount=Decimal(amount),
                description=description,
                due_date=due,
                send_at=now + timedelta(days=days - 3),
                status=status,
            )
            if Decimal(paid) > 0:
                charge.payments.append(
                    Payment(amount_paid=Decimal(paid), payment_date=min(due, today), method="pix")
                )
            self.db.add(charge)
        return user
