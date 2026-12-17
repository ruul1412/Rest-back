
import socket
import time

IP = "192.168.0.53"
PORT = 9100

for i in range(3):
    start = time.perf_counter()

    try:
        with socket.create_connection((IP, PORT), timeout=10):
            elapsed = time.perf_counter() - start
            print(f"Prueba {i + 1}: conexión OK - {elapsed:.3f} segundos")

    except Exception as e:
        elapsed = time.perf_counter() - start
        print(f"Prueba {i + 1}: ERROR - {e} ({elapsed:.3f} segundos)")

    time.sleep(2)
