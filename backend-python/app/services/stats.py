"""Cálculo de ranking e estatísticas esportivas a partir dos resultados cadastrados.

A regra de pontuação segue o padrão dos campeonatos universitários: vitória vale 3 pontos,
empate vale 1 e derrota não pontua. O aproveitamento é a razão entre os pontos ganhos e
os pontos possíveis (3 por jogo), expresso em porcentagem com uma casa decimal.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

PONTOS_VITORIA = 3
PONTOS_EMPATE = 1


@dataclass(frozen=True)
class Partida:
    """Dados mínimos de um resultado, independentes do banco, para facilitar os testes."""

    modalidade_id: int
    modalidade_nome: str
    modalidade_slug: str
    adversario: str
    placar_octa: int
    placar_adversario: int


@dataclass
class Desempenho:
    jogos: int = 0
    vitorias: int = 0
    empates: int = 0
    derrotas: int = 0
    pontos_pro: int = 0
    pontos_contra: int = 0

    def registrar(self, partida: Partida) -> None:
        self.jogos += 1
        self.pontos_pro += partida.placar_octa
        self.pontos_contra += partida.placar_adversario
        if partida.placar_octa > partida.placar_adversario:
            self.vitorias += 1
        elif partida.placar_octa == partida.placar_adversario:
            self.empates += 1
        else:
            self.derrotas += 1

    @property
    def pontos(self) -> int:
        return self.vitorias * PONTOS_VITORIA + self.empates * PONTOS_EMPATE

    @property
    def aproveitamento(self) -> float:
        if self.jogos == 0:
            return 0.0
        return round(self.pontos * 100 / (self.jogos * PONTOS_VITORIA), 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "jogos": self.jogos,
            "vitorias": self.vitorias,
            "empates": self.empates,
            "derrotas": self.derrotas,
            "pontos": self.pontos,
            "pontosPro": self.pontos_pro,
            "pontosContra": self.pontos_contra,
            "saldo": self.pontos_pro - self.pontos_contra,
            "aproveitamento": self.aproveitamento,
        }


@dataclass
class _Grupo:
    desempenho: Desempenho = field(default_factory=Desempenho)
    dados: dict[str, Any] = field(default_factory=dict)


def _ordenar(grupos: Iterable[_Grupo]) -> list[_Grupo]:
    # Melhor desempenho primeiro: pontos, aproveitamento, saldo e, por fim, mais jogos disputados.
    return sorted(grupos, key=lambda g: (-g.desempenho.pontos, -g.desempenho.aproveitamento, -(g.desempenho.pontos_pro - g.desempenho.pontos_contra), -g.desempenho.jogos))


def calcular_estatisticas(partidas: Iterable[Partida]) -> dict[str, Any]:
    """Consolida as partidas em resumo geral, desempenho por modalidade e por adversário."""
    resumo = Desempenho()
    por_modalidade: dict[int, _Grupo] = {}
    por_adversario: dict[str, _Grupo] = {}
    grafias: defaultdict[str, Counter[str]] = defaultdict(Counter)

    for partida in partidas:
        resumo.registrar(partida)

        modalidade = por_modalidade.setdefault(partida.modalidade_id, _Grupo(dados={"modalidadeId": partida.modalidade_id, "nome": partida.modalidade_nome, "slug": partida.modalidade_slug}))
        modalidade.desempenho.registrar(partida)

        # Agrupa adversários ignorando diferenças de maiúsculas e espaços extras no cadastro.
        nome = " ".join(partida.adversario.split())
        adversario = por_adversario.setdefault(nome.casefold(), _Grupo())
        adversario.desempenho.registrar(partida)
        grafias[nome.casefold()][nome] += 1

    # Exibe a grafia mais usada; no empate, a que apareceu primeiro (a lista chega da mais antiga para a mais recente).
    for chave, grupo in por_adversario.items():
        grupo.dados = {"adversario": max(grafias[chave].items(), key=lambda item: item[1])[0]}

    return {
        "resumo": resumo.to_dict(),
        "porModalidade": [{**g.dados, **g.desempenho.to_dict()} for g in _ordenar(por_modalidade.values())],
        "porAdversario": [{**g.dados, **g.desempenho.to_dict()} for g in _ordenar(por_adversario.values())],
    }
