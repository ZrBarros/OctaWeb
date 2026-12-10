"""E-mail enviado ao cliente quando o administrador altera o status de um pedido.

A montagem da mensagem não depende do banco nem do SMTP: recebe uma cópia simples dos dados do
pedido (`PedidoResumo`), o que permite testá-la isoladamente e enviá-la depois que a requisição
já respondeu, quando a sessão do banco não está mais disponível.
"""

from dataclasses import dataclass
from decimal import Decimal
from email.message import EmailMessage
from html import escape

from app.models import Pedido

STATUS_LABELS = {
    "PENDENTE": "Pendente",
    "CONFIRMADO": "Confirmado",
    "EM_SEPARACAO": "Em separação",
    "DISPONIVEL_RETIRADA": "Disponível para retirada",
    "ENTREGUE": "Entregue",
    "CANCELADO": "Cancelado",
}

FINAL_STATUSES = {"ENTREGUE", "CANCELADO"}


@dataclass(frozen=True)
class ItemResumo:
    produto: str
    tamanho: str
    quantidade: int
    preco_unitario: Decimal


@dataclass(frozen=True)
class PedidoResumo:
    numero: int
    status: str
    cliente_nome: str
    cliente_email: str
    forma_retirada: str
    valor_total: Decimal
    itens: tuple[ItemResumo, ...]

    @classmethod
    def de_pedido(cls, pedido: Pedido) -> "PedidoResumo":
        itens = tuple(ItemResumo(item.variacao.produto.nome, item.variacao.tamanho, item.quantidade, item.preco_unitario) for item in pedido.itens)
        return cls(pedido.id, pedido.status, pedido.usuario.nome, pedido.usuario.email, pedido.forma_retirada, pedido.valor_total, itens)


def _reais(valor: Decimal) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _descricao_status(pedido: PedidoResumo) -> str:
    if pedido.status == "DISPONIVEL_RETIRADA":
        if pedido.forma_retirada == "CAMPUS":
            return "Seu pedido já está disponível para retirada no campus. Leve este número de pedido no momento da retirada."
        return "Seu pedido está pronto. A diretoria vai entrar em contato pelo telefone informado para combinar a retirada."
    return {
        "PENDENTE": "Recebemos seu pedido e ele aguarda confirmação.",
        "CONFIRMADO": "Seu pedido foi confirmado e logo entrará em separação.",
        "EM_SEPARACAO": "Estamos separando os itens do seu pedido.",
        "ENTREGUE": "Pedido entregue. Obrigado por apoiar a Octacore!",
        "CANCELADO": "Seu pedido foi cancelado e os itens voltaram ao estoque. Em caso de dúvida, fale com a diretoria da atlética.",
    }.get(pedido.status, "O status do seu pedido foi atualizado.")


def _descricao_item(item: ItemResumo) -> str:
    tamanho = "" if item.tamanho == "UNICO" else f" (tamanho {item.tamanho})"
    return f"{item.quantidade}x {item.produto}{tamanho}"


def montar_email_status_pedido(pedido: PedidoResumo, remetente: str, frontend_origin: str) -> EmailMessage:
    status = STATUS_LABELS.get(pedido.status, pedido.status)
    primeiro_nome = pedido.cliente_nome.split()[0] if pedido.cliente_nome.strip() else "torcedor"
    link = f"{frontend_origin.rstrip('/')}/meus-pedidos{'#historico' if pedido.status in FINAL_STATUSES else ''}"
    descricao = _descricao_status(pedido)
    linhas_itens = [f"- {_descricao_item(item)}: {_reais(item.preco_unitario * item.quantidade)}" for item in pedido.itens]

    message = EmailMessage()
    message["From"] = remetente
    message["To"] = pedido.cliente_email
    message["Subject"] = f"Pedido #{pedido.numero}: {status} — Octacore"
    message.set_content(
        "\n".join(
            [
                f"Olá, {primeiro_nome}!",
                "",
                f"O status do seu pedido #{pedido.numero} mudou para: {status}.",
                descricao,
                "",
                "Itens:",
                *linhas_itens,
                f"Total: {_reais(pedido.valor_total)}",
                "",
                f"Acompanhe seus pedidos em: {link}",
                "",
                "Atlética Octacore — Computação UFAL",
                "Esta é uma mensagem automática; não é preciso respondê-la.",
            ]
        )
    )

    itens_html = "".join(
        f'<tr><td style="padding:6px 0">{escape(_descricao_item(item))}</td><td style="padding:6px 0;text-align:right">{_reais(item.preco_unitario * item.quantidade)}</td></tr>' for item in pedido.itens
    )
    message.add_alternative(
        f"""<!DOCTYPE html>
<html lang="pt-BR"><body style="margin:0;background:#f4eef6;font-family:Arial,Helvetica,sans-serif;color:#24132c">
<div style="max-width:560px;margin:0 auto;padding:24px">
  <div style="background:#2a0f36;color:#fff;padding:20px 24px;border-radius:12px 12px 0 0">
    <strong style="font-size:18px;letter-spacing:.04em">OCTACORE</strong>
    <div style="font-size:12px;color:#e6c3ef">A.A.A. Computação · UFAL</div>
  </div>
  <div style="background:#fff;padding:24px;border-radius:0 0 12px 12px">
    <p style="margin:0 0 12px">Olá, {escape(primeiro_nome)}!</p>
    <p style="margin:0 0 8px">O status do seu pedido <strong>#{pedido.numero}</strong> mudou para:</p>
    <p style="display:inline-block;margin:0 0 16px;padding:8px 14px;border-radius:999px;background:#ff7f3f;color:#fff;font-weight:bold">{escape(status)}</p>
    <p style="margin:0 0 20px;line-height:1.5">{escape(descricao)}</p>
    <table style="width:100%;border-collapse:collapse;font-size:14px;border-top:1px solid #eadcee">{itens_html}
      <tr><td style="padding:10px 0;border-top:1px solid #eadcee"><strong>Total</strong></td><td style="padding:10px 0;border-top:1px solid #eadcee;text-align:right"><strong>{_reais(pedido.valor_total)}</strong></td></tr>
    </table>
    <p style="margin:24px 0 0"><a href="{escape(link)}" style="display:inline-block;padding:12px 18px;border-radius:8px;background:#8c1aa4;color:#fff;text-decoration:none;font-weight:bold">Ver meus pedidos</a></p>
  </div>
  <p style="margin:16px 0 0;font-size:11px;color:#7d6884;text-align:center">Mensagem automática da loja da Atlética Octacore; não é preciso respondê-la.</p>
</div></body></html>""",
        subtype="html",
    )
    return message
