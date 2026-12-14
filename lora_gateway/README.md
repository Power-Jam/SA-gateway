# SCB-5000 LoRa Gateway: the Home Assistant add-on

> This folder is the **Home Assistant** version of the gateway. The files in the main folder of this
> repository are the older stand-alone **Docker Compose** version for Raspberry Pi OS.

A **single-channel LoRaWAN gateway** that runs as an add-on ("app") inside Home Assistant on a
Raspberry Pi 5 with an **Adafruit RFM9x** LoRa radio. It carries the messages of the **SCB-5000 sensor
suitcase** to a **ChirpStack** network server, sends ChirpStack's replies back to the suitcase, and
shows everything live on a dashboard in the Home Assistant sidebar.

```
 SCB-5000 suitcase  ── radio, 868.3 MHz SF7 ──►  Raspberry Pi 5 + RFM9x         ── internet, UDP 1700 ──►  ChirpStack
 (LoRaWAN device)   ◄── replies (downlinks) ───  Home Assistant + this add-on   ◄───────────────────────   (decrypts the data)
                                                  └─ dashboard in the HA sidebar
```

A normal LoRaWAN gateway listens on 8 channels at once with a special chip. This one uses a cheap
RFM9x (SX1276) module that can only listen on **one frequency and spreading factor at a time**, so the
device has to send on that same frequency. The SCB-5000 firmware is set up for that (868.3 MHz, SF7).

---

## Contents of this repository

```
repository.yaml           (main folder) tells Home Assistant this repo contains an add-on
lora_gateway/             (this folder)
  config.yaml             add-on settings: name, version, hardware access, options, sidebar panel
  Dockerfile              builds the container: Python 3.11 + radio/GPIO libraries
  start.sh                entry point: reads the options, starts the dashboard web server and the forwarder
  forwarder.py            the gateway itself (radio <-> ChirpStack)
  devaddrs.json           empty starting state for the device filter (copied to /data on first start)
  web/index.html          the live dashboard ("LoRa Mission Control")
  web/packets.html        raw packet table
  README.md               this explanation
  DOCS.md                 short manual, shown in the add-on's Documentation tab
  CHANGELOG.md            what changed in each version
```

---

## 1. Hardware

- Raspberry Pi 5 running **Home Assistant OS**
- Adafruit RFM9x LoRa breakout, **868 MHz** version (SX1276)
- Antenna for 868 MHz (an 8.2 cm wire works). **Never transmit without an antenna attached.**

### Wiring (power the Pi off first)

| RFM9x | Pi pin | BCM GPIO |
|---|---|---|
| VIN | 1 (3.3 V) | – |
| GND | 6 | – |
| G0 (DIO0) | 29 | GPIO5 |
| SCK | 23 | GPIO11 |
| MISO | 21 | GPIO9 |
| MOSI | 19 | GPIO10 |
| CS | 26 | GPIO7 (CE1) |
| RST | 22 | GPIO25 |

### Turn on SPI in Home Assistant OS

The radio talks over SPI, which is off by default. Put the Home Assistant SD card or SSD into another
computer, open the boot partition (called `hassos-boot`), and edit `config.txt`:

1. Make sure this line is there and **not** commented out:
   ```
   dtparam=spi=on
   ```
2. At the end of the file, add:
   ```
   [pi5]
   dtoverlay=nospi10

   [all]
   dtoverlay=spi0-0cs
   ```
   `spi0-0cs` turns on SPI0 **without** letting the kernel control the chip-select pins: `forwarder.py`
   drives CS (GPIO7) itself.

Put the card back and start the Pi. `/dev/spidev0.0` and `/dev/gpiochip0` should now exist.

---

## 2. Install the add-on

**From GitHub (recommended):**
1. In Home Assistant go to **Settings → Apps (Add-ons) → App store → ⋮ → Repositories**, and add
   `https://github.com/Power-Jam/SA-gateway`. To install from another branch than `main`, add
   `#branch-name` to the URL, e.g. `https://github.com/Power-Jam/SA-gateway#home-assistant-addon`.
   The repository is private, so Home Assistant can only read it if it is made public, or with access
   set up for it.
2. Find **LoRa Gateway** in the store, click **Install**. Home Assistant builds the container on the
   Pi itself, which takes a few minutes the first time.

**Or locally (no GitHub):** copy the `lora_gateway` folder to the add-on folder on the Pi (on this
Home Assistant version: `/local_apps/lora_gateway`). Then reload the store and install it from
**Local apps**. After changing files: `ha apps rebuild local_lora_gateway`.

Then open the **Configuration** tab (next section), and **Start**. Turn on **Watchdog** so Home
Assistant restarts it if it crashes, and **Show in sidebar** for the dashboard.

---

## 3. Configuration

| Option | Example | Meaning |
|---|---|---|
| `gateway_eui` | `88A29EFFFE8C08D1` | The gateway's ID (16 hex characters). Use the same ID when you add the gateway in ChirpStack. |
| `ttn_server` | `192.168.1.20` | Address of the **ChirpStack** server (UDP port 1700, the ChirpStack Gateway Bridge). The option is still called `ttn_server` because the gateway started on The Things Network; renaming it would wipe the saved value on installs that already exist. |
| `freqs` | `868.3` | Frequency the gateway listens on, in MHz. Several: `868.1,868.3,868.5` (slower to catch each packet). |
| `sfs` | `7` | Spreading factor(s) it listens for. |
| `tx_offset_us` | `-3000` | Shifts every downlink by this many microseconds. -3000 = 3 ms earlier, so the device's receive window catches the start of the reply. |
| `deveuis` | `70B3D57ED0079BC7` | Only forward these devices. Empty = everything it hears. |

### What ChirpStack needs

- Add a **gateway** with the same Gateway ID as `gateway_eui`.
- Region **EU868**. In `region_eu868.toml` set `rx_window=1`, so replies go out in RX1, on the same
  frequency the device used. The gateway can only send where the device listens: the RX2 replies on
  869.525 MHz SF12 never reached the SCB-5000.
- The device profile and keys (DevEUI, AppKey, NwkKey) of the SCB-5000. LoRaWAN 1.1, OTAA.

---

## 4. How the code works

### `config.yaml`: the add-on description
Name, version, and what the container may access: `full_access`, `gpio`, and the two device files the
radio needs (`/dev/spidev0.0` for SPI, `/dev/gpiochip0` for the interrupt pin). `ingress: true` with
port 8080 puts the dashboard in the Home Assistant sidebar. `options` and `schema` define the settings
from section 3.

### `Dockerfile`: the container
Two stages. The first compiles the Python packages that need a C compiler (`gpiod`, `spidev`,
Adafruit Blinka, `adafruit-circuitpython-rfm9x`). The second copies only the finished packages into a
clean Python 3.11 image, so the image stays small. Then it copies the code and the dashboard into `/app`.

### `start.sh`: the entry point
1. Reads the options Home Assistant saved in `/data/options.json` and turns them into environment
   variables (`GATEWAY_EUI`, `TTN_SERVER`, `FREQS`, ...) for `forwarder.py`.
2. Tells Blinka it is on a Pi 5 (`BLINKA_FORCEBOARD`), because Home Assistant hides the device tree from
   add-ons, so Blinka can't detect the board by itself.
3. Uses `/data` for everything that must survive a restart or update: the device filter state and the
   packet history for the dashboard.
4. Starts a small web server on port 8080 for the dashboard.
5. Runs `forwarder.py` in a loop: if it exits (for example because the radio stopped answering), it is
   started again after 3 seconds. When Home Assistant stops the add-on it stops both processes cleanly.

### `forwarder.py`: the gateway
It talks to the radio directly through its registers, and to ChirpStack with the **Semtech UDP
packet forwarder protocol** (the standard protocol between simple gateways and a network server).

**Listening for uplinks (device → ChirpStack)**
- **CAD scanning:** the radio repeatedly runs *Channel Activity Detection*: a ~2 ms check whether a
  LoRa signal is present on the frequency and SF. With several frequencies or SFs it cycles through them
  ("hops"); with one, it simply checks over and over.
- **DIO0 interrupt:** the radio's DIO0 pin (GPIO5) signals "CAD done", "packet received" and
  "transmission done". The program sleeps until that pin changes instead of constantly asking the radio
  over SPI. That cut CPU use from about 51% to 4%. If DIO0 doesn't respond at start, it falls back to
  polling over SPI.
- **Receiving:** after a CAD hit it switches to receive mode. If no valid packet header arrives in time
  it was noise (`rx_timeouts` in the stats). Packets with a CRC error are logged but not forwarded.
- **Timestamp:** every packet gets a microsecond timestamp of the moment reception ended (`tmst`), taken
  from the kernel's interrupt time. ChirpStack uses it to say *when* to send the reply.
- **Forwarding:** the packet goes to ChirpStack as `PUSH_DATA` with frequency, SF, RSSI and SNR.
- **Fast SPI:** register access goes through `spidev` directly (about 31 µs per register) instead of
  through Blinka (about 300 µs), so the radio can be read and switched quickly enough.

**Sending downlinks (ChirpStack → device)**
- Every 5 seconds the gateway sends `PULL_DATA` so ChirpStack can reach it through firewalls and NAT.
- ChirpStack sends a reply as `PULL_RESP` with the exact time to send it (`tmst`, normally 1 s after an
  uplink, or 5 s after a join request). The gateway confirms with `TX_ACK`, or `TOO_LATE` if that moment
  has already passed.
- Just before the moment, it loads the packet into the radio, sleeps, spins the last 2 ms, and starts
  the transmission at the exact microsecond (shifted by `tx_offset_us`). The log line
  `started 0.00 ms after target` shows how precise it was.
- Downlinks use **inverted IQ** and no payload CRC, as LoRaWAN requires. For SF11/12 it also turns on
  *LowDataRateOptimize*, otherwise SF12 replies arrive corrupted.
- Power: what ChirpStack asks for, limited by `TX_POWER_MAX` (default 20 dBm, see "Legal limits" below).

**Device filter (`deveuis`)**
The gateway only forwards your own devices, so neighbours' LoRa traffic doesn't end up in your ChirpStack.
- A join request contains the DevEUI, so it is easy to check.
- Data messages only contain the short **DevAddr** that the network hands out at every join. So after
  the gateway has sent a join accept it goes into *learning* mode: the next data message with a
  ChirpStack (`00`/`01`...) or TTN (`26`/`27`...) address is from our device, and that DevAddr is saved in
  `/data/devaddrs.json`.
- Anything else is skipped and logged as `ignored`.

**Logs and statistics**
- Every 30 s: a status message to ChirpStack (so it shows the gateway as online) and a `stat:` line in
  the log: `cad_hits` (activity seen), `rx_timeouts` (false alarms), `crc_errs`, `rx_ok` (forwarded),
  `ignored` (other people's devices).
- Every packet (up and down) is written to `packets.json` for the dashboard: the last 200 events.
- If the radio stops answering (all registers read `0xFF`), the program exits and `start.sh` restarts it
  with a fresh radio setup.

Times in the log and on the dashboard are South African time (UTC+2). Times sent to ChirpStack are UTC.

### `web/index.html`: the dashboard ("LoRa Mission Control")
A single HTML file with no external libraries. Every 2 seconds it reads `packets.json` and shows:
- an **animation** of each packet travelling suitcase → gateway → ChirpStack, and replies coming back;
- **tiles:** when the suitcase was last heard, signal strength, number of packets up/down, and how precisely
  the replies were timed;
- a **connection status:** 🟢 *Connected* (data received after the join), 🟢 *Joined* (join accept sent and
  the suitcase hasn't asked again), 🟣 *Not connected* (it is asking to join);
- a **signal graph** of every uplink, with green (connected) and purple (joining) periods, and a marker for
  every join accept: *joined ✓* or *lost ✗* (the suitcase asked to join again);
- **"What happened"**: every event in plain language.

The data itself is encrypted, so the dashboard shows the traffic, not the sensor values. Those are in
ChirpStack and Grafana. Device names are set at the top of the `<script>` block (`NAMES`, `DEFAULT_NAME`).

### `web/packets.html`: raw packet table
Every packet with its time, direction, status, frequency, SF, RSSI/SNR, type, DevAddr/DevEUI and raw bytes.

---

## 5. Legal limits (South Africa, 868 MHz)

The 868.0–868.6 MHz band (868.1 / 868.3 / 868.5) is licence-exempt in South Africa (ICASA, Annexure B):
**25 mW e.r.p. (about 16 dBm EIRP including antenna gain)** and, through the standards it refers to
(SANS 300 220 / ERC REC 70-03), a **duty cycle of at most 1%** (36 s of transmitting per hour).

- Duty cycle: the SCB-5000 limits itself to 10 s of airtime per hour. Because the gateway only replies
  after the device sends something, the gateway stays well under 1% for this one device.
- Power: set ChirpStack's `downlink_tx_power` (in `region_eu868.toml`) to about 10 dBm. Planned: a
  duty-cycle limiter and power cap in the gateway itself.

---

## 6. Troubleshooting

| Symptom | Check |
|---|---|
| Add-on won't start, SPI "not permitted" | SPI turned on in `config.txt` (section 1)? `/dev/spidev0.0` exists? |
| `RADIO NOT RESPONDING` | Wiring, 3.3 V, the RST and CS pins. |
| `DIO0 did not fire` | G0 → GPIO5 wire. It still works without it, but uses more CPU. |
| Gateway offline in ChirpStack | `ttn_server` address and Gateway ID correct? Port 1700/UDP reachable? |
| Join request forwarded, but the device keeps asking to join | `rx_window=1` in ChirpStack, `tx_offset_us`, the device's RF switch settings, and the keys on both sides. Watch the 🟢/🟣 status on the dashboard. |
| `ignored ...` for your own device | `deveuis` correct? After a new join the DevAddr is learned again from the next data message. |
| `forwarder exited with code 137` | The Pi ran out of memory and Linux killed the program (`ha host logs | grep -i oom`). The add-on restarts it. |
