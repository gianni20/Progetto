import os
import glob
import pandas as pd
import matplotlib.pyplot as plt

CARTELLA_BASE = os.path.dirname(os.path.abspath(__file__))

COLORI = {'A': '#1f77b4', 'B': '#2ca02c', 'C': '#d62728'}
ATTESO_PER_SENSORE = 1440


def carica_dati():
    """Carica dati_ricevuti.csv (collector) e i 12 log_7e_sens*.csv (sensori)."""
    path_dati = os.path.join(CARTELLA_BASE, 'dati_ricevuti.csv')
    if not os.path.isfile(path_dati):
        raise FileNotFoundError(f"File mancante: {path_dati}")
    df_dati = pd.read_csv(path_dati)

    file_log = sorted(glob.glob(os.path.join(CARTELLA_BASE, 'log_7e_sens*.csv')))
    if not file_log:
        raise FileNotFoundError(f"Nessun file 'log_7e_sens*.csv' trovato in {CARTELLA_BASE}")
    df_log = pd.concat([pd.read_csv(f) for f in file_log], ignore_index=True)
    df_log_ok = df_log[df_log['esito'] == 'OK'].copy()

    return df_dati, df_log_ok, df_log


def stampa_riepilogo(df_dati, df_log_ok, df_log_tot):
    print("\n=== RIEPILOGO ESPERIMENTO 7.e (Dataset completo, T = 0.01 s) ===")
    tot_atteso = 12 * ATTESO_PER_SENSORE
    print(f"Totale misure ricevute dal COLLECTOR: {len(df_dati)} / {tot_atteso} ({len(df_dati)/tot_atteso*100:.2f}%)")
    errori = len(df_log_tot) - len(df_log_ok)
    print(f"Totale invii OK dai log: {len(df_log_ok)} | Errori/timeout: {errori}\n")

    print("--- Statistiche ambientali per edificio ---")
    for ed in ['A', 'B', 'C']:
        sub = df_dati[df_dati['edificio'] == ed]
        print(
            f"Edificio {ed} ({len(sub):4d} misure) | "
            f"Temp: {sub['temperatura_C'].mean():5.2f} °C (std {sub['temperatura_C'].std():.2f}) | "
            f"Umid: {sub['umidita_pct'].mean():5.2f}% (std {sub['umidita_pct'].std():.2f}) | "
            f"Press: {sub['pressione_hPa'].mean():6.2f} hPa (std {sub['pressione_hPa'].std():.2f})"
        )

    print("\n--- Ritardo HTTP medio per edificio ---")
    for ed in ['A', 'B', 'C']:
        s = df_log_ok[df_log_ok['edificio'] == ed]['tempo_risposta_ms']
        print(f"Edificio {ed} | Media: {s.mean():7.2f} ms | Mediana: {s.median():7.2f} ms | Std: {s.std():6.2f} ms")
    print("==============================================================\n")


def grafico_ritardo_sensori(df_log_ok):
    """Tempo di risposta HTTP medio per singolo sensore sotto carico simultaneo."""
    sensori = sorted(df_log_ok['node_id'].unique())
    stat = df_log_ok.groupby('node_id')['tempo_risposta_ms'].agg(['mean', 'std']).reindex(sensori)
    colori = [COLORI[df_log_ok.loc[df_log_ok['node_id'] == s, 'edificio'].iloc[0]] for s in sensori]

    fig, ax = plt.subplots(figsize=(11, 5))
    barre = ax.bar(
        sensori,
        stat['mean'],
        yerr=stat['std'].fillna(0),
        capsize=3,
        color=colori,
        alpha=0.85,
        edgecolor='black',
        linewidth=0.5,
    )

    ax.set_title('Esperimento 7.e — Tempo di risposta HTTP medio per sensore (12 sensori, T = 0.01 s)')
    ax.set_xlabel('Sensore')
    ax.set_ylabel('Tempo di risposta medio (ms)')
    ax.tick_params(axis='x', rotation=45)
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    for barra, std in zip(barre, stat['std'].fillna(0)):
        h = barra.get_height()
        ax.annotate(
            f'{h:.0f}',
            xy=(barra.get_x() + barra.get_width() / 2, h + std),
            xytext=(0, 3),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=8,
        )

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA_BASE, '7e_3_ritardo_sensori.png'), dpi=150)


def main():
    df_dati, df_log_ok, df_log_tot = carica_dati()
    stampa_riepilogo(df_dati, df_log_ok, df_log_tot)
    grafico_ritardo_sensori(df_log_ok)

    print(
        "Grafici salvati in", CARTELLA_BASE, ":\n"
        " - 7e_ritardo_sensori.png"
    )
    plt.show()


if __name__ == '__main__':
    main()