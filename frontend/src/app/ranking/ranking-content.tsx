"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import type { ApiItem, ApiResultsStats } from "@/lib/api-types";
import { useApiData } from "@/lib/use-api";
import styles from "./page.module.css";

const emptyPerformance = { jogos: 0, vitorias: 0, empates: 0, derrotas: 0, pontos: 0, pontosPro: 0, pontosContra: 0, saldo: 0, aproveitamento: 0 };
const emptyStats: ApiItem<ApiResultsStats> = { data: { resumo: emptyPerformance, porModalidade: [], porAdversario: [], filtros: { campeonatos: [], anos: [], campeonato: null, ano: null } } };
const tones = ["purple", "orange", "green", "yellow"] as const;

function formatPercent(value: number) {
  return `${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;
}

function formatBalance(value: number) {
  return value > 0 ? `+${value}` : String(value);
}

export function RankingContent() {
  const [championship, setChampionship] = useState("");
  const [year, setYear] = useState("");
  const query = new URLSearchParams();
  if (championship) query.set("championship", championship);
  if (year) query.set("year", year);
  const path = `/results/stats${query.size ? `?${query}` : ""}`;
  const { data: response, loading, error } = useApiData<ApiItem<ApiResultsStats>>(path, emptyStats);
  const stats = response.data;
  const summary = [
    { label: "Jogos Disputados", value: stats.resumo.jogos, tone: "purple" },
    { label: "Vitórias", value: stats.resumo.vitorias, tone: "green" },
    { label: "Empates", value: stats.resumo.empates, tone: "yellow" },
    { label: "Derrotas", value: stats.resumo.derrotas, tone: "red" },
  ] as const;
  const hasResults = stats.resumo.jogos > 0;
  const filterLabel = [championship || "Todos os campeonatos", year || "todas as temporadas"].join(" · ");

  return (
    <>
      <div className={styles.filters} aria-label="Filtrar estatísticas">
        <label>
          <span>Campeonato</span>
          <select value={championship} onChange={(event) => setChampionship(event.target.value)}>
            <option value="">Todos</option>
            {stats.filtros.campeonatos.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label>
          <span>Temporada</span>
          <select value={year} onChange={(event) => setYear(event.target.value)}>
            <option value="">Todas</option>
            {stats.filtros.anos.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <p className={styles.dataNotice} aria-live="polite">{loading ? "Calculando estatísticas…" : error ? error : `Dados dos resultados cadastrados · ${filterLabel}`}</p>
      </div>

      <section className={styles.summary} aria-label="Resumo da temporada">
        {summary.map((item) => (
          <article className={styles.summaryCard} key={item.label}>
            <strong className={styles[item.tone]}>{item.value}</strong>
            <h2>{item.label}</h2>
          </article>
        ))}
      </section>
      <p className={styles.statsLine}>
        <span>Aproveitamento geral <strong>{formatPercent(stats.resumo.aproveitamento)}</strong></span>
        <span>Pontos feitos <strong>{stats.resumo.pontosPro}</strong></span>
        <span>Pontos sofridos <strong>{stats.resumo.pontosContra}</strong></span>
        <span>Saldo <strong>{formatBalance(stats.resumo.saldo)}</strong></span>
      </p>

      <div className={styles.panels}>
        <section className={styles.rankingPanel} aria-labelledby="ranking-title">
          <div className={styles.panelHeading}><h2 id="ranking-title">Desempenho por adversário</h2><span>V · E · D</span></div>
          {hasResults ? (
            <ol className={styles.rankingList}>
              <li className={styles.currentTeam}>
                <span className={styles.position} aria-hidden="true" />
                <span className={styles.teamMark} aria-hidden="true"><Image src="/images/logo-octacore.png" alt="" width={33} height={33} /></span>
                <strong>OCTACORE (UFAL) · geral</strong>
                <span className={styles.record}>{stats.resumo.vitorias} · {stats.resumo.empates} · {stats.resumo.derrotas}</span>
                <span className={styles.points}>{stats.resumo.pontos} pts</span>
              </li>
              {stats.porAdversario.map((team, index) => (
                <li key={team.adversario}>
                  <span className={styles.position}>{index + 1}º</span>
                  <span className={styles.teamMark} aria-hidden="true">●</span>
                  <strong>vs. {team.adversario}</strong>
                  <span className={styles.record} aria-label={`${team.vitorias} vitórias, ${team.empates} empates e ${team.derrotas} derrotas`}>{team.vitorias} · {team.empates} · {team.derrotas}</span>
                  <span className={styles.points}>{team.pontos} pts</span>
                </li>
              ))}
            </ol>
          ) : <p className={styles.emptyState}>{loading ? "Carregando…" : "Nenhum resultado cadastrado para este filtro."}</p>}
        </section>

        <section className={styles.performancePanel} aria-labelledby="performance-title">
          <h2 id="performance-title">Aproveitamento por modalidade</h2>
          {hasResults ? (
            <ul>
              {stats.porModalidade.map((modality, index) => (
                <li key={modality.modalidadeId}>
                  <div className={styles.performanceLabel}>
                    <Link href={`/modalidades/${modality.slug}`}>{modality.nome}</Link>
                    <span>{formatPercent(modality.aproveitamento)} · {modality.jogos} {modality.jogos === 1 ? "jogo" : "jogos"}</span>
                  </div>
                  <div className={styles.track} role="meter" aria-label={`Aproveitamento em ${modality.nome}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={modality.aproveitamento}>
                    <span className={styles[tones[index % tones.length]]} style={{ width: `${modality.aproveitamento}%` }} />
                  </div>
                </li>
              ))}
            </ul>
          ) : <p className={styles.emptyState}>{loading ? "Carregando…" : "Sem jogos para calcular o aproveitamento."}</p>}
          <p className={styles.formula}>Vitória vale 3 pontos e empate vale 1. Aproveitamento = pontos ganhos ÷ pontos possíveis.</p>
        </section>
      </div>
    </>
  );
}
