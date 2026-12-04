"""
Debug sniffer: find out on which frequency / spreading factor the end device transmits.
Cycles through FREQS x SFS (dwell seconds each) and prints every LoRaWAN packet it hears.
Stop the forwarder container first (only one process can own the radio).

  docker compose run --rm -v ./tools/sniff.py:/app/sniff.py forwarder python -u sniff.py
  env: FREQS="868.1,868.3,868.5"  SFS="7,8,9,10,11,12"  DWELL=10
"""
import datetime, os, time
import board, busio
from digitalio import DigitalInOut
import adafruit_rfm9x

FREQS = [float(f) for f in os.getenv("FREQS", "868.1,868.3,868.5").split(",")]
SFS = [int(s) for s in os.getenv("SFS", "7,8,9,10,11,12").split(",")]
DWELL = float(os.getenv("DWELL", "10"))

rfm = adafruit_rfm9x.RFM9x(
    busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO),
    DigitalInOut(board.CE1), DigitalInOut(board.D25), FREQS[0])

MTYPES = {0: "JoinRequest", 1: "JoinAccept", 2: "UnconfDataUp", 3: "UnconfDataDown",
          4: "ConfDataUp", 5: "ConfDataDown", 6: "RejoinRequest", 7: "Proprietary"}


def listen(freq, sf):
    rfm.idle()
    rfm.frequency_mhz = freq
    rfm.spreading_factor = sf
    rfm.signal_bandwidth = 125000
    rfm.coding_rate = 5
    rfm.enable_crc = True
    rfm._write_u8(0x39, 0x34)                                  # LoRaWAN public sync word
    rfm._write_u8(0x33, (rfm._read_u8(0x33) & 0xBE) | 0x01)    # normal IQ (uplinks)
    rfm._write_u8(0x3B, 0x1D)
    cfg3 = rfm._read_u8(0x26) & ~0x08
    if sf >= 11:
        cfg3 |= 0x08                                           # low data rate optimize
    rfm._write_u8(0x26, cfg3)
    rfm._write_u8(0x12, 0xFF)
    rfm.listen()


def describe(pkt):
    if not pkt:
        return "empty"
    mtype = MTYPES[pkt[0] >> 5]
    if mtype in ("JoinRequest", "RejoinRequest") and len(pkt) == 23:
        joineui = pkt[1:9][::-1].hex().upper()
        deveui = pkt[9:17][::-1].hex().upper()
        nonce = int.from_bytes(pkt[17:19], "little")
        return f"{mtype} DevEUI {deveui} JoinEUI {joineui} DevNonce {nonce}"
    if mtype.endswith("DataUp") and len(pkt) >= 12:
        devaddr = pkt[1:5][::-1].hex().upper()
        fcnt = int.from_bytes(pkt[6:8], "little")
        return f"{mtype} DevAddr {devaddr} FCnt {fcnt}"
    return f"{mtype} (len {len(pkt)})"


print(f"sniffing {FREQS} MHz x SF{SFS}, {DWELL}s each", flush=True)
while True:
    for freq in FREQS:
        for sf in SFS:
            listen(freq, sf)
            end = time.monotonic() + DWELL
            while time.monotonic() < end:
                if not rfm.rx_done():
                    time.sleep(0.002)
                    continue
                flags = rfm._read_u8(0x12)
                rfm._write_u8(0x12, 0xFF)
                n = rfm._read_u8(0x13)
                rfm._write_u8(0x0D, rfm._read_u8(0x10))
                buf = bytearray(n)
                rfm._read_into(0x00, buf)
                rssi = -157 + rfm._read_u8(0x1A)
                raw = rfm._read_u8(0x19)
                snr = (raw - 256 if raw > 127 else raw) / 4.0
                crc = "CRC-ERR " if flags & 0x20 else ""
                ts = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
                print(f"{ts} {freq} MHz SF{sf} RSSI {rssi} SNR {snr} {crc}"
                      f"{describe(bytes(buf))}  raw={bytes(buf).hex()}", flush=True)
