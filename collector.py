import csv
import os
import threading
from datetime import datetime
from flask import Flask, request, jsonify

#mininet> collector /home/gianni/.conda/envs/cn/bin/python collector.py > collector.log 2>&1 &
#mininet> sens01 python3 sensore.py sens01 -T 1 --max-invii 1
#mininet> collector curl http://10.0.0.10:5000/sensor/sens01
#mininet> collector curl http://10.0.0.10:5000/edificio/A

app = Flask(__name__)

CSV_FILE = 'dati_ricevuti.csv'
CSV_HEADERS = [
    'node_id',
    'edificio',
    'temperatura_C',
    'umidita_pct',
    'pressione_hPa',
    'timestamp_invio',
    'timestamp_ricezione'
]

# Lock file CSV con richieste concorrenti
file_lock = threading.Lock()


def init_csv(): # Crea dati_ricevuti.csv
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)


def leggi_dati(): #Legge tutte le righe salvate nel CSV
    if not os.path.exists(CSV_FILE):
        return []
    with file_lock:
        with open(CSV_FILE, mode='r', encoding='utf-8') as f:
            return list(csv.DictReader(f))


@app.route('/sensor/data', methods=['POST']) # ENDPOINT A
def ricevi_dato():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'errore': 'Payload JSON mancante o non valido'}), 400

    campi_richiesti = ['node_id', 'edificio', 'temperatura_C', 'umidita_pct', 'pressione_hPa']
    mancanti = [c for c in campi_richiesti if c not in data]
    if mancanti:
        return jsonify({'errore': f'Campi mancanti: {mancanti}'}), 400

    ts_ricezione = datetime.now().isoformat(timespec='milliseconds')
    riga = [
        str(data['node_id']).strip(),
        str(data['edificio']).strip().upper(),
        float(data['temperatura_C']),
        float(data['umidita_pct']),
        float(data['pressione_hPa']),
        data.get('timestamp_invio', ''),
        ts_ricezione
    ]

    with file_lock:
        with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(riga)

    return jsonify({'stato': 'ok', 'timestamp_ricezione': ts_ricezione}), 201


@app.route('/sensor/<node_id>', methods=['GET']) # ENDPOINT B
def get_sensore(node_id):
    limit = request.args.get('limit', default=10, type=int)
    righe = [r for r in leggi_dati() if r['node_id'] == node_id]

    if not righe:
        return jsonify({'errore': f'Nessuna misura trovata per {node_id}'}), 404

    ultime = righe[-limit:] if limit > 0 else righe
    risultato = []
    for r in ultime:
        risultato.append({
            'node_id': r['node_id'],
            'edificio': r['edificio'],
            'temperatura_C': float(r['temperatura_C']),
            'umidita_pct': float(r['umidita_pct']),
            'pressione_hPa': float(r['pressione_hPa']),
            'timestamp_invio': r['timestamp_invio'],
            'timestamp_ricezione': r['timestamp_ricezione']
        })

    return jsonify({
        'node_id': node_id,
        'totale_misure_salvate': len(righe),
        'misure_restituite': len(risultato),
        'dati': risultato
    }), 200


@app.route('/edificio/<nome>', methods=['GET']) # ENDPOINT C
def get_edificio(nome):
    edificio = nome.strip().upper()
    if edificio not in ('A', 'B', 'C'):
        return jsonify({'errore': 'Edificio non valido (A, B, C)'}), 400

    righe = [r for r in leggi_dati() if r['edificio'] == edificio]
    if not righe:
        return jsonify({'errore': f'Nessuna misura trovata per edificio {edificio}'}), 404

    temp = [float(r['temperatura_C']) for r in righe]
    umid = [float(r['umidita_pct']) for r in righe]
    pres = [float(r['pressione_hPa']) for r in righe]

    def stats(valori): # per fare media min max
        return {
            'min': round(min(valori), 2),
            'media': round(sum(valori) / len(valori), 2),
            'max': round(max(valori), 2)
        }

    return jsonify({
        'edificio': edificio,
        'numero_misure': len(righe),
        'temperatura_C': stats(temp),
        'umidita_pct': stats(umid),
        'pressione_hPa': stats(pres)
    }), 200


if __name__ == '__main__':
    init_csv()
    app.run(host='0.0.0.0', port=5000, threaded=True)