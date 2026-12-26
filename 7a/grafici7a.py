import os
import re
import glob
import pandas as pd
import matplotlib.pyplot as plt

# Cartella con i file dell'esperimento 7.a
CARTELLA = os.path.dirname(os.path.abspath(__file__))

# Mappatura edifici -> sensori e file ping
EDIFICI = {
    'A': {'sensori': ['sens01', 'sens02', 'sens03', 'sens04'], 'ping': 'ping_7a_A.txt'},
    'B': {'sensori': ['sens05', 'sens06', 'sens07', 'sens08'], 'ping': 'ping_7a_B.txt'},
    'C': {'sensori': ['sens09', 'sens10', 'sens11', 'sens12'], 'ping': 'ping_7a_C.txt'},
}

COLORI = {'A': '#1f77b4', 'B': '#2ca02c', 'C': '#d62728'}


def leggi_rtt_ping(percorso):
    """Estrae l'RTT medio (in ms) dall'output di ping."""
    with open(percorso, 'r', encoding='utf-8') as f:
        testo = f.read()
    # Cerca la riga finale: rtt min/avg/max/mdev = 11.2/12.3/14.1/0.8 ms
    m = re.search(r'rtt min/avg/max/\w+ = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)', testo)
    if m:
        return {
            'min': float(m.group(1)),
            'avg': float(m.group(2)),
            'max': float(m.group(3)),
            'mdev': float(m.group(4)),
        }
    return None


def carica_dati():
    """Carica tutti i log CSV e i file ping della cartella 7a."""
    dfs = []
    for path in sorted(glob.glob(os.path.join(CARTELLA, 'log_7a_sens*.csv'))):
        df = pd.read_csv(path)
        dfs.append(df)

    if not dfs:
        raise FileNotFoundError(
            f"Nessun log 'log_7a_sens*.csv' trovato in {CARTELLA}"
        )

    dati_http = pd.concat(dfs, ignore_index=True)
    # Converti timestamp per l'andamento temporale (0..60 s)
    dati_http['ts'] = pd.to_datetime(dati_http['timestamp_invio'])
    t0 = dati_http['ts'].min()
    dati_http['sec'] = (dati_http['ts'] - t0).dt.total_seconds()
    # Tieni solo gli invii andati a buon fine (escludi eventuali timeout/errori)
    dati_http_ok = dati_http[dati_http['esito'] == 'OK'].copy()

    dati_ping = {}
    for ed, info in EDIFICI.items():
        path_ping = os.path.join(CARTELLA, info['ping'])
        dati_ping[ed] = leggi_rtt_ping(path_ping)

    return dati_http_ok, dati_ping


def stampa_riepilogo(dati_http, dati_ping):
    print("\n=== RIEPILOGO ESPERIMENTO 7.a ===")
    for ed in ['A', 'B', 'C']:
        sub = dati_http[dati_http['edificio'] == ed]['tempo_risposta_ms']
        rtt = dati_ping[ed]['avg'] if dati_ping[ed] else float('nan')
        print(
            f"Edificio {ed} | Ping RTT medio: {rtt:6.2f} ms | "
            f"HTTP medio: {sub.mean():6.2f} ms (std: {sub.std():5.2f}, "
            f"min: {sub.min():6.2f}, max: {sub.max():6.2f}) | "
            f"Overhead HTTP: {sub.mean() - rtt:+.2f} ms"
        )
    print("=================================\n")


def grafico_1_barre(dati_http, dati_ping):
    """Opzione 1: Barre raggruppate (RTT ping vs Tempo di risposta HTTP medio)."""
    edifici = ['A', 'B', 'C']
    rtt_medi = [dati_ping[ed]['avg'] for ed in edifici]
    http_medi = [dati_http[dati_http['edificio'] == ed]['tempo_risposta_ms'].mean() for ed in edifici]
    http_std = [dati_http[dati_http['edificio'] == ed]['tempo_risposta_ms'].std() for ed in edifici]

    x = range(len(edifici))
    larghezza = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    b1 = ax.bar([i - larghezza/2 for i in x], rtt_medi, larghezza, label='RTT Ping medio (ICMP)', color='#4c72b0')
    b2 = ax.bar([i + larghezza/2 for i in x], http_medi, larghezza, yerr=http_std, capsize=4,
                label='Tempo risposta HTTP medio ± std', color='#dd8452')

    ax.set_title('Esperimento 7.a — RTT Ping vs Ritardo di consegna HTTP per Edificio')
    ax.set_xlabel('Edificio')
    ax.set_ylabel('Tempo (ms)')
    ax.set_xticks(list(x))
    ax.set_xticklabels([f'Edificio {ed}' for ed in edifici])
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    # Etichette numeriche sopra le barre
    for barra in b1:
        h = barra.get_height()
        ax.annotate(f'{h:.1f} ms', xy=(barra.get_x() + barra.get_width()/2, h),
                    xytext=(0, 3), textcoords='offset points', ha='center', va='bottom', fontsize=9)
    for barra, std in zip(b2, http_std):
        h = barra.get_height()
        ax.annotate(f'{h:.1f} ms', xy=(barra.get_x() + barra.get_width()/2, h + std),
                    xytext=(0, 3), textcoords='offset points', ha='center', va='bottom', fontsize=9)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA, '7a_1_barre_rtt_vs_http.png'), dpi=150)


def grafico_2_temporale(dati_http, dati_ping):
    """Opzione 3: Andamento temporale (0–60 s) del ritardo HTTP per edificio."""
    fig, ax = plt.subplots(figsize=(10, 5))

    for ed in ['A', 'B', 'C']:
        sub = dati_http[dati_http['edificio'] == ed].copy()
        # Media al secondo tra i 4 sensori dell'edificio per una curva più leggibile
        sub['sec_int'] = sub['sec'].astype(int)
        serie = sub.groupby('sec_int')['tempo_risposta_ms'].mean()

        ax.plot(serie.index, serie.values, color=COLORI[ed], linewidth=1.8, label=f'HTTP medio Edificio {ed}')
        if dati_ping[ed]:
            ax.axhline(dati_ping[ed]['avg'], color=COLORI[ed], linestyle='--', alpha=0.7,
                       label=f'RTT Ping {ed} ({dati_ping[ed]["avg"]:.1f} ms)')

    ax.set_title('Esperimento 7.a — Andamento temporale del ritardo HTTP (T = 1 s, 60 s)')
    ax.set_xlabel('Tempo trascorso (s)')
    ax.set_ylabel('Tempo di risposta (ms)')
    ax.set_xlim(0, 60)
    ax.legend(loc='upper right', fontsize=8, ncol=2)
    ax.grid(True, linestyle='--', alpha=0.6)

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA, '7a_2_andamento_temporale.png'), dpi=150)


def grafico_3_sensori(dati_http):
    """Confronta il ritardo medio dei singoli sensori."""
    sensori = sorted(dati_http['node_id'].unique())
    statistiche = (
        dati_http.groupby('node_id')['tempo_risposta_ms']
        .agg(['mean', 'std'])
        .reindex(sensori)
    )

    fig, ax = plt.subplots(figsize=(11, 5))
    colori = [
        COLORI[dati_http.loc[dati_http['node_id'] == sensore, 'edificio'].iloc[0]]
        for sensore in sensori
    ]
    barre = ax.bar(
        sensori,
        statistiche['mean'],
        yerr=statistiche['std'].fillna(0),
        capsize=3,
        color=colori,
        alpha=0.85,
        edgecolor='black',
        linewidth=0.5,
    )

    ax.set_title("Esperimento 7.a — Tempo di risposta HTTP medio per sensore")
    ax.set_xlabel("Sensore")
    ax.set_ylabel("Tempo medio (ms)")
    ax.tick_params(axis='x', rotation=45)
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    for barra in barre:
        altezza = barra.get_height()
        ax.annotate(
            f'{altezza:.1f}',
            xy=(barra.get_x() + barra.get_width() / 2, altezza),
            xytext=(0, 3),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=8,
        )

    fig.tight_layout()
    fig.savefig(os.path.join(CARTELLA, '7a_3_confronto_sensori.png'), dpi=150)


def main():
    dati_http, dati_ping = carica_dati()
    stampa_riepilogo(dati_http, dati_ping)
    grafico_1_barre(dati_http, dati_ping)
    grafico_2_temporale(dati_http, dati_ping)
    grafico_3_sensori(dati_http)
    print(
        "Grafici salvati: "
        "7a_1_barre_rtt_vs_http.png, "
        "7a_2_andamento_temporale.png, "
        "7a_3_confronto_sensori.png"
    )
    plt.show()


if __name__ == '__main__':
    main()