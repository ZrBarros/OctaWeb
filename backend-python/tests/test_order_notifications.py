import smtplib
from decimal import Decimal

import pytest

from app.config import Settings
from app.services.mail import MailService
from app.services.order_notifications import ItemResumo, PedidoResumo, montar_email_status_pedido

REMETENTE = "Octacore <nao-responda@octacore.local>"
FRONTEND = "http://localhost:3000"


def pedido(status: str = "DISPONIVEL_RETIRADA", retirada: str = "CAMPUS", nome: str = "Maria Souza") -> PedidoResumo:
    itens = (ItemResumo("Camisa Octacore", "M", 2, Decimal("59.90")), ItemResumo("Caneca", "UNICO", 1, Decimal("1035.00")))
    return PedidoResumo(42, status, nome, "maria@example.com", retirada, Decimal("1154.80"), itens)


def texto(message) -> str:
    return message.get_body(preferencelist=("plain",)).get_content()


def html(message) -> str:
    return message.get_body(preferencelist=("html",)).get_content()


def test_cabecalhos_e_resumo_do_pedido() -> None:
    message = montar_email_status_pedido(pedido(), REMETENTE, FRONTEND)
    assert message["To"] == "maria@example.com"
    assert message["From"] == REMETENTE
    assert message["Subject"] == "Pedido #42: Disponível para retirada — Octacore"
    corpo = texto(message)
    assert "Olá, Maria!" in corpo
    assert "- 2x Camisa Octacore (tamanho M): R$ 119,80" in corpo
    # Tamanho único não aparece e valores acima de mil usam ponto de milhar.
    assert "- 1x Caneca: R$ 1.035,00" in corpo
    assert "Total: R$ 1.154,80" in corpo
    assert "http://localhost:3000/meus-pedidos" in corpo


def test_texto_de_retirada_depende_da_forma_escolhida() -> None:
    assert "retirada no campus" in texto(montar_email_status_pedido(pedido(retirada="CAMPUS"), REMETENTE, FRONTEND))
    assert "telefone informado" in texto(montar_email_status_pedido(pedido(retirada="COMBINAR"), REMETENTE, FRONTEND))


@pytest.mark.parametrize("status", ["ENTREGUE", "CANCELADO"])
def test_status_final_leva_ao_historico(status: str) -> None:
    corpo = texto(montar_email_status_pedido(pedido(status=status), REMETENTE, FRONTEND + "/"))
    assert "http://localhost:3000/meus-pedidos#historico" in corpo


def test_html_escapa_dados_do_cliente() -> None:
    conteudo = html(montar_email_status_pedido(pedido(nome="<script>alert(1)</script> Souza"), REMETENTE, FRONTEND))
    assert "<script>" not in conteudo
    assert "&lt;script&gt;" in conteudo


def settings(**overrides) -> Settings:
    values = {"smtp_host": "localhost", "smtp_port": 1025, "smtp_starttls": False}
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


class FakeSMTP:
    sent: list = []
    starttls_called = False

    def __init__(self, host, port, timeout) -> None:
        self.address = (host, port)

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None

    def starttls(self) -> None:
        FakeSMTP.starttls_called = True

    def login(self, *args) -> None:
        return None

    def send_message(self, message) -> None:
        FakeSMTP.sent.append(message)


def test_envia_sem_starttls_quando_desativado(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSMTP.sent, FakeSMTP.starttls_called = [], False
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    assert MailService(settings()).send_order_status(pedido()) is True
    assert len(FakeSMTP.sent) == 1 and FakeSMTP.sent[0]["To"] == "maria@example.com"
    assert FakeSMTP.starttls_called is False


def test_sem_smtp_configurado_nao_envia(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSMTP.sent = []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    assert MailService(settings(smtp_host=None)).send_order_status(pedido()) is False
    assert FakeSMTP.sent == []


def test_falha_no_smtp_nao_propaga_erro(monkeypatch: pytest.MonkeyPatch) -> None:
    def indisponivel(*args, **kwargs):
        raise ConnectionRefusedError("SMTP fora do ar")

    monkeypatch.setattr(smtplib, "SMTP", indisponivel)
    assert MailService(settings()).send_order_status(pedido()) is False
