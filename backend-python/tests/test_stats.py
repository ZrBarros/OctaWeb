from app.services.stats import Partida, calcular_estatisticas


def partida(adversario: str, octa: int, rival: int, modalidade: tuple[int, str, str] = (1, "Futsal", "futsal")) -> Partida:
    return Partida(modalidade[0], modalidade[1], modalidade[2], adversario, octa, rival)


VOLEI = (2, "Voleibol", "voleibol")


def test_sem_resultados_retorna_zeros() -> None:
    stats = calcular_estatisticas([])
    assert stats["resumo"] == {"jogos": 0, "vitorias": 0, "empates": 0, "derrotas": 0, "pontos": 0, "pontosPro": 0, "pontosContra": 0, "saldo": 0, "aproveitamento": 0.0}
    assert stats["porModalidade"] == []
    assert stats["porAdversario"] == []


def test_resumo_conta_vitorias_empates_derrotas_e_placar() -> None:
    stats = calcular_estatisticas([partida("Atlética A", 3, 1), partida("Atlética B", 2, 2), partida("Atlética C", 0, 1)])
    resumo = stats["resumo"]
    assert (resumo["jogos"], resumo["vitorias"], resumo["empates"], resumo["derrotas"]) == (3, 1, 1, 1)
    assert (resumo["pontosPro"], resumo["pontosContra"], resumo["saldo"]) == (5, 4, 1)
    # 1 vitória (3) + 1 empate (1) = 4 pontos de 9 possíveis.
    assert resumo["pontos"] == 4
    assert resumo["aproveitamento"] == 44.4


def test_agrupa_por_modalidade_e_ordena_pelo_melhor_desempenho() -> None:
    stats = calcular_estatisticas([partida("A", 0, 2), partida("B", 3, 0, VOLEI), partida("C", 3, 1, VOLEI)])
    nomes = [item["nome"] for item in stats["porModalidade"]]
    assert nomes == ["Voleibol", "Futsal"]
    volei = stats["porModalidade"][0]
    assert volei["slug"] == "voleibol" and volei["jogos"] == 2 and volei["aproveitamento"] == 100.0
    assert stats["porModalidade"][1]["aproveitamento"] == 0.0


def test_agrupa_adversario_ignorando_maiusculas_e_espacos() -> None:
    stats = calcular_estatisticas([partida("Atlética Medicina", 1, 0), partida("  atlética   medicina ", 0, 0, VOLEI)])
    assert len(stats["porAdversario"]) == 1
    adversario = stats["porAdversario"][0]
    assert adversario["adversario"] == "Atlética Medicina"
    assert (adversario["jogos"], adversario["vitorias"], adversario["empates"]) == (2, 1, 1)


def test_desempate_por_saldo_quando_pontos_e_aproveitamento_iguais() -> None:
    stats = calcular_estatisticas([partida("A", 1, 0), partida("B", 5, 0, VOLEI)])
    assert [item["nome"] for item in stats["porModalidade"]] == ["Voleibol", "Futsal"]


def test_exibe_a_grafia_mais_usada_do_adversario() -> None:
    stats = calcular_estatisticas([partida("Atlética X", 1, 0), partida("atlética x", 1, 0), partida("Atlética X", 1, 0)])
    assert stats["porAdversario"][0]["adversario"] == "Atlética X"
    empate = calcular_estatisticas([partida("Atlética X", 1, 0), partida("atlética x", 1, 0)])
    assert empate["porAdversario"][0]["adversario"] == "Atlética X"
