from flask import Flask, render_template, request, jsonify
import numpy as np

app = Flask(__name__)

VELOCIDAD_SONIDO = 343.0  # m/s

def generar_chirp_referencia(sr=48000, duracion=0.015, f0=10000, f1=18000):
    """Genera el mismo chirp lineal que emitirá el navegador para compararlo con el eco."""
    t = np.linspace(0, duracion, int(sr * duracion), endpoint=False)
    # Barrido de frecuencia lineal (chirp)
    k = (f1 - f0) / duracion
    fase = 2 * np.pi * (f0 * t + 0.5 * k * t**2)
    chirp = np.sin(fase)
    # Ventana Hann para evitar "clics" molestos al inicio y final
    ventana = np.hanning(len(chirp))
    return chirp * ventana

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/ping", methods=["POST"])
def procesar_ping():
    data = request.get_json()
    if not data or "samples" not in data:
        return jsonify({"error": "No llegaron muestras de audio"}), 400

    samples = np.array(data["samples"], dtype=np.float64)
    sr = int(data.get("sampleRate", 48000))
    angle = float(data.get("angle", 0.0))

    # Quitamos cualquier offset DC
    samples = samples - np.mean(samples)

    # Generamos el chirp exacto de referencia
    ref = generar_chirp_referencia(sr=sr, duracion=0.015, f0=10000, f1=18000)

    # Correlación cruzada: busca dónde "encaja" el chirp dentro de la grabación
    corr = np.abs(np.correlate(samples, ref, mode="valid"))

    # 1. El pico MÁS fuerte en los primeros ~40 ms es el sonido directo del parlante al micrófono ("tiempo cero")
    ventana_directo = min(int(sr * 0.04), len(corr) // 2)
    idx_directo = int(np.argmax(corr[:ventana_directo]))

    # 2. Buscamos el eco DESPUÉS de una zona muerta (ej. 35 cm = ~2 ms después del directo)
    # para no confundirlo con el propio parlante vibrando
    muestras_muertas = int(sr * 0.0025)
    # Rango máximo: ~4.5 metros (ida y vuelta = 9 m / 343 m/s ≈ 0.026 s)
    muestras_max = int(sr * 0.026)

    inicio_eco = idx_directo + muestras_muertas
    fin_eco = min(len(corr), idx_directo + muestras_max)

    if fin_eco <= inicio_eco:
        return jsonify({"distance": None, "angle": angle, "error": "Grabación demasiado corta"})

    segmento_eco = corr[inicio_eco:fin_eco]
    idx_eco_rel = int(np.argmax(segmento_eco))
    idx_eco = inicio_eco + idx_eco_rel

    # Calculamos el tiempo de ida y vuelta en segundos y lo convertimos a distancia
    delta_muestras = idx_eco - idx_directo
    tiempo_vuelo = delta_muestras / sr
    distancia = (VELOCIDAD_SONIDO * tiempo_vuelo) / 2.0

    # Confianza simple: qué tanto sobresale el pico del eco respecto al promedio de ruido
    ruido_medio = np.mean(segmento_eco) + 1e-9
    pico_eco = segmento_eco[idx_eco_rel]
    confianza = float(pico_eco / ruido_medio)

    return jsonify({
        "distance": round(float(distancia), 2),
        "angle": round(angle, 1),
        "confidence": round(confianza, 2)
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
