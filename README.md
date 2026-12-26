# Surveillance cardiaque à distance : réseau embarqué sécurisé

Simulation d'un patch ECG connecté qui envoie la fréquence cardiaque d'un patient à un serveur d'hôpital par MQTT.

Le projet compare deux versions du même système :

- **Scénario 1, sans sécurité** : les données circulent en clair et le serveur accepte tout.
- **Scénario 2, avec sécurité** : les messages sont chiffrés, authentifiés et protégés contre le rejeu.

On lance les mêmes attaques sur les deux versions (écoute, falsification, rejeu) et on compare les résultats.

> Projet pédagogique réalisé dans le cadre d'un TP sur les réseaux embarqués sécurisés. Ce n'est pas un dispositif médical et il ne doit pas être utilisé avec de vraies données de patients.

## Architecture

| Système réel | Dans la simulation |
|---|---|
| Patch ECG + smartphone | Un ESP32 simulé sur Wokwi (MicroPython) |
| Capteur de fréquence cardiaque | Potentiomètre (30 à 180 bpm) |
| Alarme du patch | LED rouge, allumée si bpm > 120 ou bpm < 50 |
| Serveur de l'hôpital | Broker public HiveMQ + script Python sur le PC |
| Attaquant | MQTT Explorer |

L'ESP32 publie une mesure toutes les 2 secondes sur le topic `tp6-amira2026/patch01/ecg`. La SpO2 est fixée à 97 dans le code.

Wokwi ne simule pas le BLE. Le lien entre le patch et le smartphone est donc remplacé par du Wi-Fi/MQTT.

### Branchements

| Composant | Broche ESP32 |
|---|---|
| Potentiomètre (signal) | GPIO 34 |
| LED + résistance 220 ohms | GPIO 2 |

## Structure du dépôt

```text
.
├── README.md
├── scenario1_sans_securite/
│   ├── main.py               # code ESP32, données en clair
│   ├── diagram.json          # schéma Wokwi
│   └── wokwi-project.txt
├── scenario2_avec_securite/
│   ├── main.py               # code ESP32, AES + HMAC + compteur
│   ├── diagram.json
│   └── wokwi-project.txt
└── server/
    ├── serveur_hopital.py    # serveur du scénario 1
    └── serveur_securise.py   # serveur du scénario 2
```

## Installation

Il faut Python 3 et un accès Internet. MQTT Explorer est nécessaire seulement pour tester les attaques.

```bash
pip install "paho-mqtt>=2.0" cryptography
```

La version 2 de `paho-mqtt` est obligatoire, car le code utilise `CallbackAPIVersion.VERSION2`.

## Lancer la simulation

Les deux scénarios utilisent le même topic : il faut les lancer l'un après l'autre, pas en même temps.

1. Démarrer le serveur du scénario choisi :

   ```bash
   # Scénario 1
   python server/serveur_hopital.py

   # Scénario 2
   python server/serveur_securise.py
   ```

2. Sur [Wokwi](https://wokwi.com), créer un projet MicroPython pour ESP32, puis y copier le `main.py` et le `diagram.json` du scénario.
3. Démarrer la simulation et tourner le potentiomètre pour changer le bpm.

Vérifier que l'ESP32 affiche `MQTT connecté à broker.hivemq.com`. S'il bascule sur le broker de secours `broker.emqx.io`, le serveur ne reçoit rien, car il écoute seulement HiveMQ.

Exemple de sortie du serveur :

```text
# Scénario 1
[15:42:18] Patient P001 : 132 bpm -> ACCEPTE

# Scénario 2
OK : {"bpm": 132, "spo2": 97}
```

## Sécurité du scénario 2

| Mécanisme | Rôle |
|---|---|
| AES-128-CBC, IV aléatoire | Confidentialité |
| HMAC-SHA256 | Intégrité et authenticité |
| Compteur sur 8 octets | Protection contre le rejeu |
| Deux clés distinctes | Séparation du chiffrement et de l'authentification |

Format d'un message, en hexadécimal :

```text
compteur:IV:texte_chiffré:tag
```

Le tag est calculé sur l'identifiant du patch, le compteur, l'IV et le texte chiffré. Le serveur vérifie dans cet ordre :

1. le tag HMAC (comparaison en temps constant) ;
2. le compteur, qui doit être supérieur au dernier reçu ;
3. puis il déchiffre.

## Tester les attaques

Dans MQTT Explorer, se connecter à `broker.hivemq.com` sur le port 1883 et ouvrir le topic `tp6-amira2026/patch01/ecg`.

- **Écoute** : lire les messages qui passent.
- **Injection** : publier `{"patient":"P001","bpm":10000,"spo2":300}`.
- **Modification** : copier un message, changer un caractère et le republier.
- **Rejeu** : republier un ancien message sans le modifier.

### Résultats

| Attaque | Sans sécurité | Avec sécurité |
|---|---|---|
| Écoute | Données lisibles | Hexadécimal illisible |
| Injection de fausses valeurs | Acceptée | `REJETÉ : message invalide` |
| Modification d'un message | Acceptée si le JSON reste valide | `REJETÉ : message falsifié (tag invalide)` |
| Rejeu | Accepté | `REJETÉ : rejeu détecté` |

La modification donne `tag invalide` si le caractère est remplacé par un autre caractère hexadécimal. Sinon, le format n'est plus correct et le serveur affiche `message invalide`.

L'alarme locale (LED) fonctionne dans les deux scénarios. Son déclenchement est calculé sur l'ESP32, sans attendre de réponse du serveur.

## Technologies

MicroPython, ESP32, Wokwi, MQTT (HiveMQ), Python 3, paho-mqtt, cryptography

## Auteur

**CHETOUH AMIRA NARIMENE**

Projet réalisé dans le cadre d'un TP sur les réseaux embarqués sécurisés.

Merci de consulter mon projet de surveillance cardiaque sécurisée !
