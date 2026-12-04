# Single-channel LoRaWAN gateway: Raspberry Pi 5 + RFM9x → The Things Network

A Python packet forwarder (Semtech UDP protocol) that turns a Raspberry Pi 5 with an
Adafruit RFM9x (SX1276) into a single-channel LoRaWAN gateway for TTN (EU868), plus a small
web page that shows the received and sent packets.

- **Uplink:** CAD (Channel Activity Detection) scanning, then receive and forward to TTN.
- **Downlink:** join-accepts and data downlinks, transmitted at the exact time TTN asks for.
- **Efficient:** sleeps on the radio's DIO0 interrupt (about 4 % CPU on a Pi 5). Falls back to SPI polling if DIO0 isn't wired.
- **Device filter:** forwards only your own device(s). The DevAddr is learned automatically after each join.
- **Viewer:** `http://<pi-ip>:8080`, refreshes every 2 s.

> A single-channel gateway hears only one frequency/SF. Lock the end device to the same
> channel (default 868.3 MHz, SF7) and re-apply that lock after every downlink.

## Wiring (RFM9x → Pi 5)

| RFM9x | Pi pin | BCM |
|---|---|---|
| VIN | 1 (3.3V) | – |
| GND | 6 | – |
| G0 (DIO0) | 29 | GPIO5 |
| SCK | 23 | GPIO11 |
| MISO | 21 | GPIO9 |
| MOSI | 19 | GPIO10 |
| CS | 26 | GPIO7 / CE1 |
| RST | 22 | GPIO25 |

Antenna: 8.2 cm wire (quarter wave at 868 MHz).

## Pi setup

`/boot/firmware/config.txt`:
```
dtparam=spi=on
dtoverlay=nospi10
dtoverlay=spi0-0cs
```
Install Docker CE + the compose plugin (Docker's Debian repo), then reboot.

## Run

```bash
cp .env.example .env      # fill in GATEWAY_EUI and DEVEUIS
docker compose up -d --build
docker compose logs -f forwarder
```

TTN: register the gateway (UDP packet forwarder, frequency plan *Europe 863-870 MHz (SF9 for RX2)*)
with the same EUI as `GATEWAY_EUI`.

## Settings (.env)

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_EUI` | – | TTN gateway EUI |
| `DEVEUIS` | empty (all) | only forward these devices |
| `TTN_SERVER` | `eu1.cloud.thethings.network` | TTN cluster |
| `FREQS` | `868.3` | MHz, comma list (keep the CAD cycle under 12.5 ms: max ~3 channels at SF7) |
| `SFS` | `7` | spreading factors, comma list |
| `TX_OFFSET_US` | `-3000` | downlink timing fine-tune |

## Log lines

- `fwd N bytes @ F MHz SFx RSSI .. SNR ..`: uplink forwarded to TTN
- `downlink scheduled …` / `TX … (started X ms after target)`: downlink sent
- `ignored …`: packet from another device
- `stat: cad_hits .. rx_timeouts ..`: every 30 s. A CAD hit without a header is usually noise.

Times in the log and viewer are SAST (UTC+2). Times sent to TTN are UTC.

## Tools

- `tools/sniff.py`: find the frequency/SF a device transmits on (stop the forwarder first).
- `tools/lora_test.py`: radio smoke test.
