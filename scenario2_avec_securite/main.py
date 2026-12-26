import network, time, json, os, hashlib
import ubinascii
from machine import Pin, ADC
from umqtt.simple import MQTTClient
try:
    from cryptolib import aes
except ImportError:
    from ucryptolib import aes

TOPIC = b"tp6-amira2026/patch01/ecg"    
DEV_ID = b"P001"

# Deux clés distinctes (en réel : élément sécurisé, jamais en dur)
KEY_ENC = ubinascii.unhexlify("603deb1015ca71be2b73aef0857d7781")
KEY_MAC = ubinascii.unhexlify("1f352c073b6108d72d9810a30914dff41f352c073b6108d72d9810a30914dff4")

counter = 0   # en réel : sauvegardé en mémoire non volatile

led = Pin(2, Pin.OUT)
adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)

def hmac_sha256(key, msg):
    if len(key) > 64:
        key = hashlib.sha256(key).digest()
    key = key + b"\x00" * (64 - len(key))
    o = bytes(b ^ 0x5c for b in key)
    i = bytes(b ^ 0x36 for b in key)
    return hashlib.sha256(o + hashlib.sha256(i + msg).digest()).digest()

def encrypt(plain):
    iv = os.urandom(16)
    pad = 16 - len(plain) % 16                 # bourrage PKCS7
    plain = plain + bytes([pad]) * pad
    ct = aes(KEY_ENC, 2, iv).encrypt(plain)    # mode 2 = CBC
    return iv, ct

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(False)
    time.sleep(1)
    wlan.active(True)
    for essai in range(1, 6):
        print("Wi-Fi : essai", essai)
        wlan.connect("Wokwi-GUEST", "")
        for _ in range(30):
            if wlan.isconnected():
                print("Wi-Fi connecté :", wlan.ifconfig())
                return wlan
            time.sleep(0.5)
        wlan.disconnect()
    raise RuntimeError("Wi-Fi impossible")

def connect_mqtt():
    for broker in ("broker.hivemq.com", "broker.emqx.io"):
        try:
            c = MQTTClient("patch01-tp6-amira2026-sec", broker, 1883)
            c.connect()
            print("MQTT connecté à", broker)
            return c
        except OSError as e:
            print("MQTT échec", broker, e)
    raise RuntimeError("MQTT impossible")

wlan = connect_wifi()
client = connect_mqtt()

while True:
    raw = adc.read()                           # 0 à 4095
    bpm = 30 + raw * (180 - 30) // 4095
    plain = json.dumps({"bpm": bpm, "spo2": 97}).encode()

    counter += 1
    cnt = counter.to_bytes(8, "big")
    iv, ct = encrypt(plain)
    tag = hmac_sha256(KEY_MAC, DEV_ID + cnt + iv + ct)   # intégrité + identité + compteur

    h = ubinascii.hexlify
    msg = b":".join([h(cnt), h(iv), h(ct), h(tag)])
    client.publish(TOPIC, msg)

    led.value(1 if (bpm > 120 or bpm < 50) else 0)   # l'alarme locale ne dépend pas du réseau
    print("bpm =", bpm, "->", msg.decode()[:60], "...")
    time.sleep(2)