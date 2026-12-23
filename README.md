# ParadigmSub Control

> [!WARNING]
> **Do not install. This integration is still in development and is not ready for regular use.** The current release is for development testing.

<img src="custom_components/paradigm_sub_control/brand/icon.png" width="88" height="88" alt="ParadigmSub Control icon">

An independent Home Assistant integration for local Bluetooth control of **Paradigm Defiance and XR subwoofers**, with related **MartinLogan Dynamo and Abyss** models also in scope. Home Assistant discovers supported subwoofers nearby so you can select one by name without entering a MAC address.

The **Paradigm Defiance V10** is the only model implemented in the current release and tested on physical hardware. The other identified models are planned for future releases.

## Models in scope

| Family | Models | Status |
| --- | --- | --- |
| Paradigm Defiance V | V10 | Implemented. Bluetooth reads verified on hardware. |
| Paradigm Defiance V and X | V12, X10, X12, X15 | Planned |
| Paradigm Defiance S | S10, S12 | Planned |
| Paradigm XR | XR 11, XR 13 | Planned |
| MartinLogan Dynamo | 600X, 800X, 1100X, 1600X, 10, 12 | Planned |
| MartinLogan Abyss | 8, 10 | Planned |

The XR 15 also appears in the app code. Its compatibility is still unconfirmed.

## Controls in the current release

| Setting | Home Assistant controls |
| --- | --- |
| Volume | Level in dB |
| Listening presets | Music, Movie, and Night |
| Tone sweep | Off, sweep, or hold at a selected frequency |
| Anthem Room Correction | Turn the saved correction on or off |
| Phase and polarity | Phase in degrees, with normal or inverted polarity |
| Deep bass | Level in dB |
| Low-pass filter | On or off, cutoff frequency, and filter order |

Home Assistant adds each subwoofer as a separate device and reads its settings about every 60 seconds. After a change, it reads back the affected setting and any related settings. The integration opens the Bluetooth connection for the exchange and closes it as soon as it finishes. Each read request waits up to two seconds for a response.

## Testing status

The **Defiance V10** is the test model. All eleven settings were read from a physical V10 running firmware `0.2.7268`. Writes and discovery were tested with simulated Bluetooth. End-to-end validation on a live Home Assistant installation is pending.

Each model addition gets its own version and a [changelog](CHANGELOG.md) entry.

[Paradigm Defiance V10 documentation](https://www.paradigm.com/en/ported/defiance-v10) · [Bluetooth in Home Assistant](https://www.home-assistant.io/integrations/bluetooth/)

## Contributors

[CapnPicard](https://github.com/CapnPicard) — Lead contributor.
