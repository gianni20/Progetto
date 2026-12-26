import os
import glob
import pandas as pd
import matplotlib.pyplot as plt

# Cartella principale dell'esperimento 7.b (quella che contiene T1, T01, T001)
CARTELLA_BASE = os.path.dirname(os.path.abspath(__file__))

# Configurazione delle prove: (nome_cartella, etichetta_grafico, valore_T_in_secondi)
PROVE = [
    ('T1', 'T = 1 s', 1.0),
    ('T01', 'T = 0.1 s', 0.1),
    ('T001', 'T = 0.01 s', 0.01),
]

COLORI = {
    'T1': '#1f77b4',    # blu
    'T01': '#ff7f0e',   # arancione
    'T001': '#d62728',  # rosso
}

DURATA_TEST_S = 60.0


def carica_prova(nome_cartella, T_sec):
    """Carica i log dei sensori (C) e dati_ricevuti.csv per una singola prova."""
    percorso_prova = os.path.join(CARTELLA_BASE, nome_cartella)
    if not os.path.isdir(percorso_prova):
        raise FileNotFoundError(f"Cartella non trovata: {percorso_prova}")

    # 1. Log dei 4 sensori del Sito C
    pattern_log = os.path.join(percorso_prova, f'log_7b_{nome_cartella}_sens*.csv')
    file_log = sorted(glob.glob(pattern_log))
    if not file_log:
        raise FileNotFoundError(f"Nessun log trovato con pattern: {pattern_log}")

    dfs_log = [pd.read_csv(f) for f in file_log]
    df_log = pd.concat(dfs_log, ignore_index=True)
    df_log['ts'] = pd.to_datetime(df_log['timestamp_invio'])
    t0_log = df_log['ts'].min()
    df_log['sec'] = (df_log['ts'] - t0_log).dt.total_seconds()
    df_log_ok = df_log[df_log['esito'] == 'OK'].copy()

    # 2. Dati ricevuti dal COLLECTOR
    path_dati = os.path.join(percorso_prova, 'dati_ricevuti.csv')
    if not os.path.isfile(path_dati):
        raise FileNotFoundError(f"File mancante: {path_dati}")

    df_dati = pd.read_csv(path_dati)
    # Usa timestamp_ricezione se presente, altrimenti timestamp_invio
    col_ts = 'timestamp_ricezione' if 'timestamp_ricezione' in df_dati.columns else 'timestamp_invio'
    df_dati['ts'] = pd.to_datetime(df_dati[col_ts])
    t0_dati = df_dati['ts'].min()
    df_dati['sec'] = (df_dati['ts'] - t0_dati).dt.total_seconds()

    # Misure totali e throughput medio
    n_ricevute = len(df_dati)
    throughput_medio = n_ricevute / DURATA_TEST_S
    carico_offerto = 4.0 / T_sec  # 4 sensori nel Sito C

    return {
        'nome': nome_cartella,
        'T': T_sec,
        'df_log': df_log_ok,
        'df_log_tot': df_log,
        'df_dati': df_dati,
        'n_ricevute': n_ricevute,
        'throughput_medio': throughput_medio,
        'carico_offerto': carico_offerto,
    }


def stampa_riepilogo(dati_prove):
    print("\n=== RIEPILOGO ESPERIMENTO 7.b (Sito C: sens09-sens12) ===")
    for nome, etichetta, _ in PROVE:
        p = dati_prove[nome]
        rit = p['df_log']['tempo_risposta_ms']
        err = len(p['df_log_tot']) - len(p['df_log'])
        print(
            f"{etichetta:10s} | Offerti: ~{p['carico_offerto']:5.0f} msg/s | "
            f"Ricevuti: {p['n_ricevute']:5d} ({p['throughput_medio']:6.2f} msg/s) | "
            f"Ritardo medio: {rit.mean():7.2f} ms (std: {rit.std():6.2f}, "
            f"min: {rit.min():6.2f}, max: {rit.max():7.2f}) | Errori: {err}"
        )
    print("==========================================================\n")


def grafico_1_saturazione(dati_prove):
    """Doppio asse Y: Misure ricevute/s vs Ritardo medio al variare di T."""
    etichette = [et for _, et, _ in PROVE]
    throughput = [dati_prove[nome]['throughput_medio'] for nome, _, _ in PROVE]
    ritardi_medi = [dati_prove[nome]['df_log']['tempo_risposta_ms'].mean() for nome, _, _ in PROVE]

    x = range(len(PROVE))
    fig, ax1 = plt.subplots(figsize=(9, 5))

    # Asse sinistro: barre blu (throughput)
    barre = ax1.bar(x, throughput, width=0.45, color='#4c72b0', alpha=0.85, label='Misure ricevute/s (media)')
    ax1.set_xlabel('Periodo di invio T (4 sensori del Sito C)')
    ax1.set_ylabel('Misure ricevute al secondo (msg/s)', color='#4c72b0')
    ax1.tick_params(axis='y', labelcolor='#4c72b0')
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(etichette)
    ax1.grid(axis='y', linestyle='--', alpha=0.5)

    for b in barre:
        h = b.get_height()
        ax1.annotate(
            f'{h:.1f} msg/s',
            xy=(b.get_x() + b.get_width() / 2, h),
            xytext=(0, 4),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=9,
            color='#2b4b7c',
        )

    # Asse destro: linea rossa (ritardo medio)
    ax2 = ax1.twinx()
    ax2.plot(x, ritardi_medi, color='#d62728', marker='o', linewidth=2.2, markersize=8, label='Ritardo medio (ms)')
    ax2.set_ylabel('Ritardo medio di consegna (ms)', color='#d62728')
    ax2.tick_params(axis='y', labelcolor='#d62728')

    for xi, r in zip(x, ritardi_medi):
        ax2.annotate(
            f'{r:.1f} ms',
            xy=(xi, r),
            xytext=(0, 8),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=9,
            color='#9b1c1c',
            fontweight='bold',
        )

    # Legenda combinata
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

    ax1.set_title('Esperimento 7.b — Throughput vs Ritardo medio sul link radio')
    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7b_1_saturazione_doppio_asse.png'), dpi=150)


def grafico_2_throughput_temporale(dati_prove):
    """Andamento temporale (0–60 s) delle misure ricevute al secondo per ciascun T."""
    fig, ax = plt.subplots(figsize=(10, 5))

    for nome, etichetta, _ in PROVE:
        df = dati_prove[nome]['df_dati'].copy()
        df['sec_int'] = df['sec'].astype(int)
        serie = df.groupby('sec_int').size()
        # Limita all'intervallo 0..60 s
        serie = serie[(serie.index >= 0) & (serie.index <= 60)]
        ax.plot(serie.index, serie.values, color=COLORI[nome], linewidth=1.8, label=etichetta)

    ax.set_title('Esperimento 7.b — Misure ricevute al secondo dal COLLECTOR (0–60 s)')
    ax.set_xlabel('Tempo trascorso (s)')
    ax.set_ylabel('Misure ricevute / secondo')
    ax.set_xlim(0, 60)
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.6)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7b_2_throughput_temporale.png'), dpi=150)


def grafico_3_ritardo_temporale(dati_prove):
    """Andamento temporale (0–60 s) del ritardo medio di consegna per ciascun T."""
    fig, ax = plt.subplots(figsize=(10, 5))

    for nome, etichetta, _ in PROVE:
        df = dati_prove[nome]['df_log'].copy()
        df['sec_int'] = df['sec'].astype(int)
        serie = df.groupby('sec_int')['tempo_risposta_ms'].mean()
        serie = serie[(serie.index >= 0) & (serie.index <= 60)]
        ax.plot(serie.index, serie.values, color=COLORI[nome], linewidth=1.8, label=etichetta)

    ax.set_title('Esperimento 7.b — Andamento temporale del ritardo di consegna (0–60 s)')
    ax.set_xlabel('Tempo trascorso (s)')
    ax.set_ylabel('Ritardo medio di risposta (ms)')
    ax.set_xlim(0, 60)
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.6)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7b_3_ritardo_temporale.png'), dpi=150)


def main():
    dati_prove = {}
    for nome, _, T_sec in PROVE:
        dati_prove[nome] = carica_prova(nome, T_sec)

    stampa_riepilogo(dati_prove)
    grafico_1_saturazione(dati_prove)
    grafico_2_throughput_temporale(dati_prove)
    grafico_3_ritardo_temporale(dati_prove)

    print(
        "Grafici salvati in", CARTELLA_BASE, ":\n"
        " - 7b_1_saturazione_doppio_asse.png\n"
        " - 7b_2_throughput_temporale.png\n"
        " - 7b_3_ritardo_temporale.png"
    )
    plt.show()


if __name__ == '__main__':
    main()