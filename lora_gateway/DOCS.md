# LoRa Gateway

Single-channel LoRaWAN gateway for an Adafruit RFM9x radio on the Raspberry Pi running Home Assistant.
It forwards the SCB-5000 sensor suitcase's messages to a ChirpStack network server and sends
ChirpStack's replies back to the suitcase. A live dashboard appears in the Home Assistant sidebar
("LoRa Gateway").

Full explanation of the hardware, setup and code: see the README in the GitHub repository.

## Configuration

| Option | Example | Meaning |
|---|---|---|
| `gateway_eui` | `88A29EFFFE8C08D1` | The gateway's ID (16 hex characters). Must match the gateway you created in ChirpStack. |
| `ttn_server` | `192.168.1.20` | Address of the **ChirpStack** server (its Gateway Bridge, UDP port 1700). The name is left over from when the gateway used The Things Network. |
| `freqs` | `868.3` | Frequency (MHz) the gateway listens on. More than one: comma-separated, e.g. `868.1,868.3,868.5` (each extra one makes it a little slower to catch packets). |
| `sfs` | `7` | Spreading factor(s) it listens for, comma-separated. |
| `tx_offset_us` | `-3000` | Fine-tunes when downlinks are sent, in microseconds. Negative = earlier. |
| `deveuis` | `70B3D57ED0079BC7` | Only forward these devices (DevEUIs, comma-separated). Empty = forward every device it hears. |

After changing an option, restart the add-on.

## Where things are

- Dashboard: the **LoRa Gateway** item in the sidebar, or `http://<home-assistant-ip>:8080`.
- Raw packet table: the "raw packet table" link on the dashboard.
- Logs: the add-on's **Log** tab. A line every 30 s (`stat: ...`) shows it is alive.
