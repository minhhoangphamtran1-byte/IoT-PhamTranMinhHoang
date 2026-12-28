import os

HOST = os.getenv("MQTT_HOST", "broker.hivemq.com")
PORT = 1883
# Đổi mã này nếu bị trùng với người khác trên broker công cộng
BASE = "smartlab/266ab343"
SENSORS = BASE + "/sensors"
COMMAND = BASE + "/command"
STATE = BASE + "/state"
