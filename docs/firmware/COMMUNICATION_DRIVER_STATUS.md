# Communication driver status

No modem and no W5500 was attached for this review.

## GSM (`firmware/esp32-hub/gsm.cpp`)

The portal field `gsm.modem` is stored in NVS with the rest of the settings. An unknown name becomes SIM800L and sets `gsmModemFault`. Data starts only when `gsmData` is on, the modem is registered, and `anyLink()` is false (LAN and Wi-Fi both down). The server socket on GSM is plain MQTT. TLS cloud plus GSM is not combined (`cloudEnsure` requires `!S.cloudTls` for the modem path).

| Modem | Selection | Attach sequence | Registration | Detach | Evidence |
|---|---|---|---|---|---|
| SIM800L | default, `gsmModem == 0` | `CGATT`, `CGDCONT`, `CSTT`, `CIICR`, `CIFSR` | `CREG` stat 1 or 5, CSQ 1–98 | `CIPSHUT` | Source only. This is the path the hub PCB was drawn for. |
| MC60 | `gsm.modem = mc60` | `QIFGCNT=0`, `QICSGP`, `QIREGAPP`, `QIACT` | Same `CREG` / CSQ as SIM800L | `QIDEACT=1` | AT text only. Pin map and supply are not confirmed. |
| EC200U | `gsm.modem = ec200u` | `QICSGP=1,1,"apn","","",1`, `QIACT=1`, `QIACT?` | `CREG`, and `CEREG` stat 1 or 5 if `CREG` is not up | `QIDEACT=1` | AT text only. LTE supply and pins are not confirmed. |

`at()` times out per call (default 2 s, longer for attach). A failed attach leaves `pdp` false and the next poll tries again. Status reported upward: `gsm_modem`, `gsm_fault`, CSQ, operator, millivolts.

There is no second driver that pretends a reply. If the modem does not answer, data stays down.

## W5500 and LAN (`firmware/esp32-hub/net.cpp`)

`ETH.begin(ETH_PHY_W5500, ...)` uses the pins in `config.h`. `netMode`: 0 LAN first, 1 Wi-Fi first, 2 LAN only, 3 Wi-Fi only. `anyLink()` is Ethernet address or Wi-Fi station up. The modem is not consulted here. MQTT and HTTP clients use whichever interface `setDefault` selected. Reconnect of the cloud client is PicoMQTT plus `reconnectDelayMs` (0–10 s, then doubling, cap 5 min, ±20 %).

Module boards: `HAS_LAN` defaults to 0. `net lan` on the output console is refused with `refused: no lan` when `HAS_LAN` is 0. The W5500 code on those boards is compiled only into a `HAS_LAN 1` image. This review did not build that image and did not change the default.

## Independence

`net.cpp` and `gsm.cpp` do not run scenes or writes. `broker.cpp` asks `anyLink()` and `gsmDataUp()` and then publishes. Control writes stay in `backend/control.py` on the server. The hub does not create a `WriteGrant`.
