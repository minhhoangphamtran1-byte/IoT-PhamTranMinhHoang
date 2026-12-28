"""Giả lập thiết bị IoT: gửi số liệu cảm biến và thực hiện lệnh từ giao diện."""
import json
import random
import time

import paho.mqtt.client as mqtt

import config

state = {"lamp": False, "fan": False, "speed": 1}


def on_connect(client, userdata, flags, reason, properties):
    client.subscribe(config.COMMAND)
    print("Thiết bị giả lập đã kết nối:", config.BASE)


def on_message(client, userdata, msg):
    try:
        command = json.loads(msg.payload)
        state.update({k: v for k, v in command.items() if k in state})
    except (ValueError, AttributeError):
        return
    client.publish(config.STATE, json.dumps(state))
    print("Nhận lệnh:", command)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(config.HOST, config.PORT)
client.loop_start()

temp, hum = 29.0, 65.0
try:
    while True:
        cooling = 0.15 * state["speed"] if state["fan"] else -0.15
        temp = min(36, max(24, temp - cooling + random.uniform(-0.1, 0.1)))
        hum = min(85, max(45, hum + random.uniform(-1, 1)))
        light = random.randint(300, 340) + (250 if state["lamp"] else 0)
        data = {"temp": round(temp, 1), "hum": round(hum), "light": light,
                "gas": random.randint(150, 250)}
        client.publish(config.SENSORS, json.dumps(data))
        client.publish(config.STATE, json.dumps(state))
        time.sleep(1)
except KeyboardInterrupt:
    client.disconnect()
