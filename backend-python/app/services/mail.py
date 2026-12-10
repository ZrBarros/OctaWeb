import logging
import smtplib
from email.message import EmailMessage
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.config import Settings
from app.services.order_notifications import PedidoResumo, montar_email_status_pedido

logger = logging.getLogger("octacore")


class MailService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def enabled(self) -> bool:
        return bool(self.settings.smtp_host)

    def send(self, message: EmailMessage) -> None:
        smtp_class = smtplib.SMTP_SSL if self.settings.smtp_secure else smtplib.SMTP
        with smtp_class(self.settings.smtp_host, self.settings.smtp_port, timeout=15) as smtp:
            # Servidores de teste locais, como o Mailpit, não oferecem STARTTLS.
            if not self.settings.smtp_secure and self.settings.smtp_starttls:
                smtp.starttls()
            if self.settings.smtp_user and self.settings.smtp_password:
                smtp.login(self.settings.smtp_user, self.settings.smtp_password)
            smtp.send_message(message)

    def send_order_status(self, order: PedidoResumo) -> bool:
        """Avisa o cliente sobre a mudança de status; falhas de envio são registradas sem afetar o pedido."""
        if not self.enabled:
            return False
        try:
            self.send(montar_email_status_pedido(order, self.settings.smtp_from, self.settings.frontend_origin))
        except (OSError, smtplib.SMTPException):
            logger.exception("Falha ao enviar e-mail de status do pedido #%s", order.numero)
            return False
        return True

    def send_password_reset(self, email: str, token: str) -> bool:
        if not self.settings.smtp_host:
            return False
        parsed = urlsplit(self.settings.password_reset_url)
        query = dict(parse_qsl(parsed.query))
        query["token"] = token
        reset_url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))
        message = EmailMessage()
        message["From"] = self.settings.smtp_from
        message["To"] = email
        message["Subject"] = "Redefinição de senha — Octacore"
        message.set_content(f"Use este endereço para redefinir sua senha: {reset_url}\n\nSe você não solicitou a alteração, ignore esta mensagem.")
        self.send(message)
        return True

