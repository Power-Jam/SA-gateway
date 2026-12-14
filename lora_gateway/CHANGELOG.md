# Changelog

## 1.1.5
- Dashboard: shows **Joined** as soon as the join accept is sent and the device has not asked to join
  again, instead of waiting for its first data message. Green "joined" zone on the signal graph.

## 1.1.4
- Dashboard: connection status badge (connected / joined / not connected), shaded connected and joining
  periods on the signal graph, join requests drawn as diamonds, a marker for every join accept
  ("joined" or "lost").

## 1.1.3
- Everything shown on the dashboard and in the packet table says ChirpStack instead of The Things Network.
- Uplinks are logged as "forwarded to ChirpStack".

## 1.1.2 and earlier
- Single-channel LoRaWAN gateway as a Home Assistant add-on (moved from the Docker Compose setup):
  CAD scanning, DIO0 interrupt, downlinks with exact timing, device filter with DevAddr learning,
  live dashboard and raw packet table in the Home Assistant sidebar.
- DevAddr learning accepts ChirpStack's default NetID (DevAddr starting with 00/01) as well as TTN's (26/27).
