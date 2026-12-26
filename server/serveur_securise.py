import hmac, hashlib
import paho.mqtt.client as mqtt
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

KEY_ENC = bytes.fromhex("603deb1015ca71be2b73aef0857d7781")
KEY_MAC = bytes.fromhex("1f352c073b6108d72d9810a30914dff41f352c073b6108d72d9810a30914dff4")
DEV_ID = b"P001"
last_counter = 0

def on_connect(client, userdata, flags, rc, props=None):
    print("Serveur connecté, en attente de messages...")
    client.subscribe("tp6-amira2026/patch01/ecg")

def on_message(client, userdata, m):
    global last_counter
    try:
        cnt_h, iv_h, ct_h, tag_h = m.payload.decode().split(":")
        cnt, iv, ct, tag = map(bytes.fromhex, (cnt_h, iv_h, ct_h, tag_h))

        # 1. Intégrité avant tout
        expected = hmac.new(KEY_MAC, DEV_ID + cnt + iv + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, tag):
            print("REJETÉ : message falsifié (tag invalide)"); return

        # 2. Anti-rejeu
        counter = int.from_bytes(cnt, "big")
        if counter <= last_counter:
            print("REJETÉ : rejeu détecté (compteur", counter, ")"); return
        last_counter = counter

        # 3. Déchiffrement
        dec = Cipher(algorithms.AES(KEY_ENC), modes.CBC(iv)).decryptor()
        padded = dec.update(ct) + dec.finalize()
        unpad = padding.PKCS7(128).unpadder()
        print("OK :", (unpad.update(padded) + unpad.finalize()).decode())
    except Exception:
        print("REJETÉ : message invalide")

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)   # paho-mqtt 2.x
c.on_connect = on_connect
c.on_message = on_message
c.connect("broker.hivemq.com", 1883)
c.loop_forever()