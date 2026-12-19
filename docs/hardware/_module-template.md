# <Module name> (module <n>)

> Copy this file to `docs/hardware/<module>.md`, then fill in every section. Write "none" in a
> section that does not apply. `tests/platform/test_hub_hardware.py` checks that each module page
> has these headings.

## 1. Role

What the module does and where it sits (standalone, behind the hub, on RS-485).

## 2. Hardware

MCU, flash layout, power, connectors. A pin table with the firmware constant for each pin.

## 3. Interfaces and ports

Each network port, bus and radio, with its direction, protocol and security.

## 4. Protocols and data flows

Messages up and down, the Modbus map, and what happens when a link is lost.

## 5. Place in the data model

Product template, tag keys, the `platform.devices.<id>.<tag>` path, and writable tags with their
limits.

## 6. Server-side components

Every file in this repository that handles the module, its simulator and its tests.

## 7. Security and the control-safety rule

Authentication, keys, default passwords, and how writes reach the module.

## 8. Limits

Fixed sizes and timings.

## 9. Integration status

What is done, what is open, and the hardware test result.

## 10. Commissioning and tests

The commands to rebuild, flash and test.
