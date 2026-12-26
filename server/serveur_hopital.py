
import paho.mqtt.client as mqtt
import json
import time

def on_connect(c, u, f, rc, p=None):
    print("Serveur hopital (SANS securite) en attente...")
    c.subscribe("tp6-amira2026/patch01/ecg")

def on_message(c, u, m):
    try:
        data = json.loads(m.payload.decode())
        heure = time.strftime("%H:%M:%S")
        print(
            f"[{heure}] Patient {data['patient']} : "
            f"{data['bpm']} bpm -> ACCEPTE"
        )
    except Exception as e:
        print("Erreur :", e)

c = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="serveur-hopital-tp6-01"
)

c.on_connect = on_connect
c.on_message = on_message

c.connect("broker.hivemq.com", 1883)
c.loop_forever()
