import type { Metadata } from "next";
import Link from "next/link";
import { RankingContent } from "./ranking-content";
import styles from "./page.module.css";

export const metadata: Metadata = { title: "Ranking e Estatísticas | Octacore" };

export default function RankingPage() {
  return (
    <main className={styles.main}>
      <div className={styles.container}>
        <div className={styles.eyebrow}><span>ARENA STATS</span><i aria-hidden="true" /></div>
        <h1>Ranking e Estatísticas Esportivas</h1>
        <p className={styles.intro}>Veja o desempenho das nossas equipes, calculado automaticamente a partir dos resultados de cada partida.</p>
        <RankingContent />
        <Link href="/modalidades" className={styles.backLink}>← Ver modalidades</Link>
      </div>
    </main>
  );
}
