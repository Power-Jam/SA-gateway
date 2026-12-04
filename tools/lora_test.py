import time, board, busio
from digitalio import DigitalInOut
import adafruit_rfm9x

CS = DigitalInOut(board.CE1)
RESET = DigitalInOut(board.D25)
spi = busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO)

try:
    rfm9x = adafruit_rfm9x.RFM9x(spi, CS, RESET, 868.0)
    print("RFM9x detected!")
except RuntimeError as e:
    print("Not found – check wiring:", e)
    raise SystemExit

rfm9x.tx_power = 14  # dBm; 14 is the EU 868 MHz limit for most sub-bands

while True:
    rfm9x.send(b"Hello from the Pi 5")
    print("Sent, listening...")
    packet = rfm9x.receive(timeout=5.0)
    if packet:
        print("Received:", packet, "RSSI:", rfm9x.last_rssi)
    time.sleep(10)  # stay polite on duty cycle
