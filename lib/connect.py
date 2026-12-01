import os
from netmiko import ConnectHandler


def get_connection(device):
    params = {
        "device_type": device["device_type"],
        "host": device["host"],
        "username": os.environ["NET_USER"],
        "password": os.environ["NET_PASS"],
        "timeout": 20,
    }
    if "port" in device:
        params["port"] = device["port"]
    return ConnectHandler(**params)