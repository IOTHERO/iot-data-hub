"""IEC 62443 zones and conduits, as far as a hub config can express them.

A zone is a group of devices that share one trust level. A conduit is the path out of that
zone. This is not a certificate: it is the rule the config checker enforces.

Plaintext field buses (Modbus without TLS, RTU, S7, FINS, MC, EtherNet/IP, IEC 104 without
TLS, SNMPv2c, OPC UA security None, HTTP without TLS) may only sit in a zone that has no path
to the outside. The encrypted path off the site is the hub's own uplink (MQTT/TLS), which is a
different zone.

Wi-Fi and LAN (W5500) MQTT are the links the boards speak today. The names in FUTURE_LINKS are
reserved so a later board can register a driver without colliding with a protocol that already
ships. Nothing loads them.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from hub.models import (
    AnyDeviceModel,
    HttpDevice,
    Iec104Device,
    ModbusDevice,
    MqttDevice,
    OpcUaDevice,
    SecurityPolicy,
    SnmpDevice,
)

FUTURE_LINKS = ("snmp_trap", "tcp_json", "zigbee", "thread", "matter", "ble")

# Protocols whose bytes have no encryption, whatever the config says.
_ALWAYS_CLEAR = frozenset({"modbus_rtu", "s7", "fins", "mc", "enip"})


class Zone(BaseModel):
    model_config = {"extra": "forbid"}

    zone_id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,31}$")
    security_level: int = Field(ge=1, le=4, description="IEC 62443 security level, SL1 to SL4")
    external: bool = Field(
        default=False,
        description="this zone has a conduit that leaves the site",
    )
    encrypted: bool = Field(
        default=False,
        description="that conduit is encrypted (TLS). Ignored when external is false.",
    )


class ZonesFile(BaseModel):
    model_config = {"extra": "forbid"}
    zones: list[Zone] = Field(min_length=1)


# field: the plant buses. edge: the hub, whose uplink is TLS. platform: the server.
DEFAULT_ZONES: dict[str, Zone] = {
    "field": Zone(zone_id="field", security_level=1, external=False),
    "edge": Zone(zone_id="edge", security_level=2, external=True, encrypted=True),
    "platform": Zone(zone_id="platform", security_level=2, external=True, encrypted=True),
}


def speaks_cleartext(device: AnyDeviceModel, broker_tls: bool | None = None) -> bool:
    """True when this device's own packets are not encrypted."""
    if device.protocol in _ALWAYS_CLEAR:
        return True
    if isinstance(device, ModbusDevice):
        return not device.connection.tls
    if isinstance(device, Iec104Device):
        return not device.connection.tls
    if isinstance(device, SnmpDevice):
        security = device.connection.security
        return security.version != "3" or security.priv_protocol is None
    if isinstance(device, OpcUaDevice):
        return device.connection.security_policy is SecurityPolicy.NONE
    if isinstance(device, HttpDevice):
        return device.connection.base_url.startswith("http://")
    if isinstance(device, MqttDevice):
        return broker_tls is False
    return False


def zone_problem(device: AnyDeviceModel, zones: dict[str, Zone],
                 broker_tls: bool | None = None) -> str | None:
    """An error message when the device is not allowed in its zone, else None."""
    zone = zones.get(device.zone)
    if zone is None:
        return f"zone {device.zone!r} is not defined"
    if not zone.external:
        return None
    if not zone.encrypted:
        return (f"zone {zone.zone_id!r} has an unencrypted conduit to the outside "
                "(IEC 62443)")
    if speaks_cleartext(device, broker_tls):
        return (f"{device.protocol} sends plaintext, so it stays in a zone with no outside "
                f"conduit; {zone.zone_id!r} is not that zone")
    return None
