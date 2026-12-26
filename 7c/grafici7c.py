import os
import glob
import pandas as pd
import matplotlib.pyplot as plt

# Cartella principale dell'esperimento 7.c
CARTELLA_BASE = os.path.dirname(os.path.abspath(__file__))

# Configurazione delle prove: (percorso_relativo, pattern_log, etichetta, colore)
PROVE = [
    (os.path.join('..', '7b', 'T1'), 'log_7b_T1_sens*.csv', 'Loss 0%', '#1f77b4'),
    ('loss5', 'log_7c_loss5_sens*.csv', 'Loss 5%', '#ff7f0e'),
    ('loss10', 'log_7c_loss10_sens*.csv', 'Loss 10%', '#d62728'),
]


def carica_prova(percorso_relativo, pattern_log):
    """Carica e unisce i log dei 4 sensori del Sito C per una singola prova."""
    cartella = os.path.normpath(os.path.join(CARTELLA_BASE, percorso_relativo))
    if not os.path.isdir(cartella):
        raise FileNotFoundError(f"Cartella non trovata: {cartella}")

    file_log = sorted(glob.glob(os.path.join(cartella, pattern_log)))
    if not file_log:
        raise FileNotFoundError(f"Nessun file trovato con pattern '{pattern_log}' in {cartella}")

    dfs = [pd.read_csv(f) for f in file_log]
    df = pd.concat(dfs, ignore_index=True)
    df['ts'] = pd.to_datetime(df['timestamp_invio'])
    t0 = df['ts'].min()
    df['sec'] = (df['ts'] - t0).dt.total_seconds()

    df_ok = df[df['esito'] == 'OK'].copy()
    return df_ok, df


def stampa_riepilogo(dati_prove):
    print("\n=== RIEPILOGO ESPERIMENTO 7.c (Sito C, T = 1 s, 60 s) ===")
    for etichetta, (df_ok, df_tot) in dati_prove.items():
        s = df_ok['tempo_risposta_ms']
        err = len(df_tot) - len(df_ok)
        print(
            f"{etichetta:8s} | OK: {len(df_ok):3d} | Errori: {err:2d} | "
            f"Media: {s.mean():6.2f} ms | Mediana: {s.median():6.2f} ms | "
            f"Std: {s.std():6.2f} ms | Min: {s.min():6.2f} ms | Max: {s.max():6.2f} ms"
        )
    print("=========================================================\n")


def grafico_1_barre(dati_prove):
    """Grafico a barre: tempo medio ± deviazione standard al variare del loss."""
    etichette = [et for _, _, et, _ in PROVE]
    colori = [col for _, _, _, col in PROVE]
    medie = [dati_prove[et][0]['tempo_risposta_ms'].mean() for et in etichette]
    stds = [dati_prove[et][0]['tempo_risposta_ms'].std() for et in etichette]

    fig, ax = plt.subplots(figsize=(8, 5))
    barre = ax.bar(etichette, medie, yerr=stds, capsize=5, color=colori, alpha=0.85, edgecolor='black', linewidth=0.5)

    ax.set_title('Esperimento 7.c — Ritardo HTTP medio al variare del Packet Loss (Sito C, T = 1 s)')
    ax.set_xlabel('Packet loss sul collegamento radio (r3–r4)')
    ax.set_ylabel('Tempo di risposta medio (ms)')
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    for barra, std in zip(barre, stds):
        h = barra.get_height()
        ax.annotate(
            f'{h:.1f} ms',
            xy=(barra.get_x() + barra.get_width() / 2, h + std),
            xytext=(0, 4),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=9,
            fontweight='bold',
        )

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7c_1_barre_loss.png'), dpi=150)


def grafico_2_boxplot(dati_prove):
    """Boxplot per mostrare la mediana stabile e i picchi dovuti alle ritrasmissioni TCP."""
    etichette = [et for _, _, et, _ in PROVE]
    colori = [col for _, _, _, col in PROVE]
    valori = [dati_prove[et][0]['tempo_risposta_ms'].values for et in etichette]

    fig, ax = plt.subplots(figsize=(8, 5))
    bp = ax.boxplot(valori, tick_labels=etichette, patch_artist=True, showfliers=True)
    for patch, col in zip(bp['boxes'], colori):
        patch.set_facecolor(col)
        patch.set_alpha(0.55)

    ax.set_title('Esperimento 7.c — Distribuzione ritardo HTTP e picchi TCP (Sito C, T = 1 s)')
    ax.set_xlabel('Packet loss sul collegamento radio (r3–r4)')
    ax.set_ylabel('Tempo di risposta (ms)')
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7c_2_boxplot_loss.png'), dpi=150)


def grafico_3_temporale(dati_prove):
    """Andamento temporale (0–60 s) del ritardo medio per i 3 livelli di loss."""
    fig, ax = plt.subplots(figsize=(10, 5))

    for _, _, etichetta, colore in PROVE:
        df = dati_prove[etichetta][0].copy()
        df['sec_int'] = df['sec'].astype(int)
        serie = df.groupby('sec_int')['tempo_risposta_ms'].mean()
        serie = serie[(serie.index >= 0) & (serie.index <= 60)]
        ax.plot(serie.index, serie.values, color=colore, linewidth=1.6, alpha=0.9, label=etichetta)

    ax.set_title('Esperimento 7.c — Andamento temporale del ritardo HTTP (0–60 s)')
    ax.set_xlabel('Tempo trascorso (s)')
    ax.set_ylabel('Tempo di risposta medio (ms)')
    ax.set_xlim(0, 60)
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.6)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7c_3_andamento_temporale.png'), dpi=150)


def main():
    dati_prove = {}
    for percorso_rel, pattern, etichetta, _ in PROVE:
        dati_prove[etichetta] = carica_prova(percorso_rel, pattern)

    stampa_riepilogo(dati_prove)
    grafico_1_barre(dati_prove)
    grafico_2_boxplot(dati_prove)
    grafico_3_temporale(dati_prove)

    print(
        "Grafici salvati in", CARTELLA_BASE, ":\n"
        " - 7c_1_barre_loss.png\n"
        " - 7c_2_boxplot_loss.png\n"
        " - 7c_3_andamento_temporale.png"
    )
    plt.show()


if __name__ == '__main__':
    main()