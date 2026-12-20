from flask import Flask, render_template, request, jsonify
import numpy as np

app = Flask(__name__)
puntos_mapa = []  # Lista de {x, y, angulo, distancia}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/escanear", methods=["POST"])
def escanear():
    data = request.get_json()
    angulo_deg = float(data.get("angulo", 0))
    
    # Por ahora simulamos una distancia (luego aquí va la correlación cruzada del audio)
    distancia = float(data.get("distancia_simulada", np.random.uniform(1.0, 3.5)))
    
    # Convertimos coordenadas polares (ángulo, distancia) a cartesianas (x, y)
    rad = np.radians(angulo_deg)
    x = round(distancia * np.cos(rad), 2)
    y = round(distancia * np.sin(rad), 2)
    
    punto = {"x": x, "y": y, "angulo": angulo_deg, "distancia": round(distancia, 2)}
    puntos_mapa.append(punto)
    
    return jsonify({"ok": True, "punto": punto, "total": len(puntos_mapa)})

@app.route("/mapa")
def mapa():
    return jsonify(puntos_mapa)

@app.route("/limpiar", methods=["POST"])
def limpiar():
    puntos_mapa.clear()
    return jsonify({"ok": True})

if __name__ == "__main__":
    # host="0.0.0.0" permite que tu teléfono entre desde la IP de tu laptop
    app.run(host="0.0.0.0", port=5000, debug=True)
