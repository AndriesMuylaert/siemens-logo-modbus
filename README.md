# Siemens Logo Modbus – Home Assistant Integration

[![Open your Home Assistant instance and add this repository to HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=AndriesMuylaert&repository=siemens-logo-modbus&category=integration)

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge&logo=homeassistantcommunitystore&logoColor=white)](https://hacs.xyz/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-blue.svg?style=for-the-badge&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-Andries%20Muylaert-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/AndriesMuylaert)

> **This integration was made possible with the help of [Claude](https://claude.ai) from Anthropic.**

A HACS custom integration for **Siemens LOGO! 8.4** PLCs using Modbus TCP.

> *Siemens*, *LOGO!* and *LOGO!Soft Comfort* are trademarks or registered trademarks of Siemens AG. This integration is an independent project and is not affiliated with or endorsed by Siemens. Use it at your own risk.

## Features

| Address Type | HA Platform | Direction | Unit | Description |
|---|---|---|---|---|
| **I** – Digital Inputs | `binary_sensor` | R | bit | Physical inputs (I1–I*n*, default 20) |
| **Q** – Digital Outputs | `switch` | R/W | bit | Physical outputs (Q1–Q*n*, default 16) |
| **M** – Memory Coils | `switch` | R/W | bit | Internal memory bits (M1–M64, default 16) |
| **V** – Flag Bits | `switch` | R/W | bit | Variable memory bits (V0.0–V850.7, default off) |
| **AI** – Analog Inputs | `sensor` | R | word | Analog input values (AI1–AI8, default off) |
| **AQ** – Analog Outputs | `number` | R/W | word | Analog outputs (AQ1–AQ8, default off) |
| **VW** – Analog Memory | `number` | R/W | word | Variable word registers (VW0–VW848, even byte addresses, default off) |
| **AM** – Analog Memory 2 | `number` | R/W | word | Analog memory registers (AM1–AM64, default off) |

### Special Features

The idea behind this is to use two Siemens LOGO! units in master-slave mode, where the master LOGO! contains all the logic and controls the second LOGO!; the second LOGO! itself contains no logic (=slave). It is fairly easy to control the first LOGO!, but there are few commands available for the slaves; suggestions on this are always welcome.

As the best workaround for this, I therefore set the digital status of the second LOGO!’s outputs to two analog outputs, AQ1 and AQ2 (D/A conversion, 16 bits); conversely, I store a value in memory (M10–M14) to control the second LOGO!’s outputs (all logic is in the master). The master LOGO! contains a 5-bit-to-32 converter, which allows you to control up to 31 outputs (values 1–31; 0 is the resting state); this could potentially be expanded with additional M bits.

To make it easier and more readable to control the memory bits, a Decimal Selector is provided: enter a number, and the M10–M14 (LSB–MSB) bits are set for 1 second (one-shot). In my setup, 1 will control the first digital output (NQ1) of the slave LOGO!, 2 > NQ2, 3 > NQ3, and so on. This logic can also be used for other purposes.

#### NQ Virtual Outputs (NQ1–NQ16)
When enabled, AQ1 and AQ2 are treated as byte values where each bit represents a virtual digital output:
- **AQ1** (8 bits) → **NQ1–NQ8**
- **AQ2** (8 bits) → **NQ9–NQ16**

Each NQ entity is exposed as a `switch` in Home Assistant. Writing to an NQ switch performs a read-modify-write on the underlying AQ register. Requires **AQ count ≥ 2**.

#### M10–M14 Decimal Selector
When enabled, a single `number` entity (range 0–31) is exposed. Setting a value writes bits M10–M14 as individual Modbus coils — useful for sending a 5-bit command to a slave LOGO! in the background.

The value **automatically resets to 0 after 1 second**, making it a one-shot trigger.

**Bit order: M10 is the least significant bit (LSB), M14 is the most significant bit (MSB).**

| Decimal | M10 | M11 | M12 | M13 | M14 |
|---------|:---:|:---:|:---:|:---:|:---:|
| 0  | 0 | 0 | 0 | 0 | 0 |
| 1  | 1 | 0 | 0 | 0 | 0 |
| 2  | 0 | 1 | 0 | 0 | 0 |
| 3  | 1 | 1 | 0 | 0 | 0 |
| 16 | 0 | 0 | 0 | 0 | 1 |
| 19 | 1 | 1 | 0 | 0 | 1 |
| 31 | 1 | 1 | 1 | 1 | 1 |

Example: decimal **19** = binary **10011** → M14=**1**, M13=**0**, M12=**0**, M11=**1**, M10=**1**

**Tip:** You can convert the 5 digital bits in the LOGO! 8.3 software (or later) to up to 32 decimal values by filtering them with AND blocks; see the example below. You can then use values 1–31 to control lights (or anything else) in your home.

![LOGO! software example: memory bits M10 to M14 filtered with AND blocks into separate outputs 1, 2 and 3](docs/m10-m14-and-blocks.png)

## Requirements

- Home Assistant **Core 2026.3+**
- Siemens LOGO! **8.4** with Modbus TCP enabled
- Python package: `pymodbus>=3.6.9` (installed automatically)

## Installation via HACS

### One-click installation

Click the button below:

[![Open your Home Assistant instance and add this repository to HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=AndriesMuylaert&repository=siemens-logo-modbus&category=integration)

Then install **Siemens Logo Modbus** from HACS and restart Home Assistant.

### Manual HACS installation

1. Open HACS → **Integrations** → ⋮ menu → *Custom repositories*
2. Add `https://github.com/AndriesMuylaert/siemens-logo-modbus` as **Integration**
3. Search for *Siemens Logo Modbus* and install
4. Restart Home Assistant

## Configuration

Go to **Settings → Devices & Services → Add Integration** and search for *Siemens Logo Modbus*.

| Setting | Default | Range | Description |
|---|---|---|---|
| Modbus IP Address | *(empty)* | any IPv4 | IP of the LOGO! |
| Modbus Port | `510` | 1–65535 | TCP port (LOGO! default: 510) |
| Refresh Interval | `2` s | 1–10 s | Poll frequency |
| Digital Inputs – I | `20` | 1–24 | Number of wired inputs |
| Digital Outputs – Q | `16` | 1–20 | Number of wired outputs |
| Memory Coils – M | `16` | 0–64 | Internal memory coils (0 = off) |
| Flag Bits – V | `0` (off) | 0–6808 | Variable flag bits |
| Analog Inputs – AI | `0` (off) | 0–8 | Analog inputs |
| Analog Outputs – AQ | `0` (off) | 0–8 | Analog outputs |
| Analog Memory – VW | `0` (off) | 0–425 | Analog memory words |
| Analog Memory 2 – AM | `0` (off) | 0–64 | Analog memory 2 |
| Enable NQ outputs | off | on/off | AQ1/AQ2 bit-to-switch mapping |
| Enable M10–M14 selector | off | on/off | 5-bit one-shot command trigger |

All settings can be changed later via **Configure** in the integration card.

## Modbus Address Space Reference

| Type | Range | Modbus Address | Direction | Unit |
|---|---|---|---|---|
| I | 1–24 | Discrete Input (DI) 1–24 | R | bit |
| Q | 1–20 | Coil 8193–8212 | R/W | bit |
| M | 1–64 | Coil 8257–8320 | R/W | bit |
| V | 0.0–850.7 | Coil 1–6808 | R/W | bit |
| AI | 1–8 | Input Register (IR) 1–8 | R | word |
| AQ | 1–8 | Holding Register (HR) 513–520 | R/W | word |
| VW | 0–848 (even) | Holding Register (HR) 1–425 (HR n = VW 2n−2) | R/W | word |
| AM | 1–64 | Holding Register (HR) 529–592 | R/W | word |

## LOGO! Modbus Setup

1. In LOGO!Soft Comfort or the web interface: **Ethernet → Connections → Server** – enable Modbus TCP
2. Note the IP address and port (default **510**)
3. Slave/Unit ID is fixed at **1**

## HACS Icon Note

The icon displayed in HACS is fetched directly from GitHub. It will appear once the repository is pushed to GitHub — local installations will show "icon not available" in HACS until then.

## Credits

**Author:** [Andries Muylaert](https://github.com/AndriesMuylaert)

This integration was made possible with the help of **[Claude](https://claude.ai)** from [Anthropic](https://www.anthropic.com).

## Support

Do you enjoy this project? You can support me by buying me a coffee ☕ Scan the QR code or click it. Thank you!

[![QR code to buy Andries Muylaert a coffee](docs/buymeacoffee-qr.png)](https://www.buymeacoffee.com/AndriesMuylaert)

---

*© Andries Muylaert – MIT License*
