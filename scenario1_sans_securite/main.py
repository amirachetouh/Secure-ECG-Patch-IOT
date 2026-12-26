import network, time, json
from machine import Pin, ADC
from umqtt.simple import MQTTClient

TOPIC = b"tp6-amira2026/patch01/ecg"  

led = Pin(2, Pin.OUT)
adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)

# Connexion Wi-Fi (réseau Wokwi)
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(False)
    time.sleep(1)
    wlan.active(True)
    for essai in range(1, 6):                    # 5 essais
        print("Wi-Fi : essai", essai)
        wlan.connect("Wokwi-GUEST", "")
        for _ in range(30):                      # jusqu'à 15 s par essai
            if wlan.isconnected():
                print("Wi-Fi connecté :", wlan.ifconfig())
                return wlan
            time.sleep(0.5)
        wlan.disconnect()
    raise RuntimeError("Wi-Fi impossible")

def connect_mqtt():
    for broker in ("broker.hivemq.com", "broker.emqx.io"):   # 2 brokers de secours
        try:
            c = MQTTClient("patch01-tp6-amira2026", broker, 1883)
            c.connect()
            print("MQTT connecté à", broker)
            return c
        except OSError as e:
            print("MQTT échec", broker, e)
    raise RuntimeError("MQTT impossible")

wlan = connect_wifi()
client = connect_mqtt()

while True:
    raw = adc.read()          # 0 à 4095                 
    bpm = 30 + raw * (180 - 30) // 4095        # 30 à 180 bpm
    msg = json.dumps({"patient": "P001", "bpm": bpm, "spo2": 97})

    client.publish(TOPIC, msg)                 # données en clair
    led.value(1 if (bpm > 120 or bpm < 50) else 0)   # alarme locale
    print(msg)
    time.sleep(2)


    