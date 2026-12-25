import argparse
import csv
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import requests

log_lock = threading.Lock()


def carica_misure(percorso_csv, node_id):  # Per prendere le proprie misure
    misure = []
    with open(percorso_csv, mode='r', encoding='utf-8') as f:
        lettore = csv.DictReader(f)
        for riga in lettore:
            if riga['node_id'].strip() == node_id:
                misure.append({
                    'node_id': node_id,
                    'edificio': riga['edificio'].strip().upper(),
                    'temperatura_C': float(riga['temperatura_C']),
                    'umidita_pct': float(riga['umidita_pct']),
                    'pressione_hPa': float(riga['pressione_hPa']),
                })
    return misure


def invia_misura(seq, record, ts_invio, url, writer, log_file): #Esegue la POST in un thread separato e registra il risultato in modo thread-safe
    t0 = time.perf_counter()
    try:
        resp = requests.post(url, json=record, timeout=5)
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        status = resp.status_code
        esito = 'OK' if 200 <= status < 300 else f'HTTP_{status}'
    except requests.RequestException as e:
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        status = -1
        esito = f'ERR:{type(e).__name__}'

    with log_lock:
        writer.writerow([
            seq, record['node_id'], record['edificio'],
            ts_invio, f"{rtt_ms:.3f}", status, esito
        ])
        log_file.flush()


def main():
    parser = argparse.ArgumentParser(description='Client sensore HTTP asincrono')
    parser.add_argument('node_id', help='ID del sensore (es. sens01)')
    parser.add_argument('--csv', default='misure.csv', help='Percorso file misure.csv')
    parser.add_argument('--url', default='http://10.0.0.10:5000/sensor/data', help='Endpoint POST del COLLECTOR')
    parser.add_argument('--interval', '-T', type=float, default=1.0, help='Intervallo T in secondi tra un invio e il successivo')
    parser.add_argument('--duration', type=float, default=None, help='Durata massima in secondi')
    parser.add_argument('--max-invii', type=int, default=None, help='Numero massimo di invii')
    parser.add_argument('--log', default=None, help='File CSV di log (default: log_<node_id>.csv)')
    args = parser.parse_args()

    misure = carica_misure(args.csv, args.node_id)
    if not misure:
        raise SystemExit(f"Errore: nessuna riga trovata per '{args.node_id}' in {args.csv}")

    log_path = args.log or f"log_{args.node_id}.csv"
    inizio_esecuzione = time.monotonic()
    idx = 0
    inviati = 0

    with open(log_path, mode='w', newline='', encoding='utf-8') as log_file:
        writer = csv.writer(log_file)
        writer.writerow([
            'seq', 'node_id', 'edificio', 'timestamp_invio',
            'tempo_risposta_ms', 'status_code', 'esito'
        ])

        with ThreadPoolExecutor(max_workers=50) as executor:
            while True:
                # Controllo fine per durata
                if args.duration is not None and (time.monotonic() - inizio_esecuzione) >= args.duration:
                    break
                # Controllo fine per numero invii
                if args.max_invii is not None and inviati >= args.max_invii:
                    break

                t_inizio_ciclo = time.monotonic()
                record = dict(misure[idx])
                idx = (idx + 1) % len(misure)  # Ripartenza dalla prima riga

                ts_invio = datetime.now().isoformat(timespec='milliseconds')
                record['timestamp_invio'] = ts_invio

                inviati += 1
                executor.submit(invia_misura, inviati, record, ts_invio, args.url, writer, log_file)

                # Attesa residua per rispettare il periodo T
                trascorso = time.monotonic() - t_inizio_ciclo
                attesa = args.interval - trascorso
                if attesa > 0:
                    time.sleep(attesa)


if __name__ == '__main__':
    main()