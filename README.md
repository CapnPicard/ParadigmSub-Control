# ParadigmSub Control

> [!WARNING]
> **Do not install. This integration is still in development and is not ready for regular use.** The current release is for development testing.

**AI disclosure** — This integration was developed with OpenAI Codex, an AI coding assistant, under the direction of CapnPicard.

<img src="custom_components/paradigm_sub_control/brand/icon.png" width="88" height="88" alt="ParadigmSub Control icon">

An independent Home Assistant integration for local Bluetooth control of **Paradigm Defiance and XR subwoofers**, with related **MartinLogan Dynamo and Abyss** models also in scope. Home Assistant discovers supported subwoofers nearby so you can select one by name without entering a MAC address.

Hardware testing so far has been done on the **Paradigm Defiance V10**. The other identified models still need to be tested.

## Models in scope

| Family | Models | Status |
| --- | --- | --- |
| Paradigm Defiance V | V10 | Bluetooth reads verified on hardware |
| Paradigm Defiance V and X | V12, X10, X12, X15 | Testing pending |
| Paradigm Defiance S | S10, S12 | Testing pending |
| Paradigm XR | XR 11, XR 13 | Testing pending |
| MartinLogan Dynamo | 600X, 800X, 1100X, 1600X, 10, 12 | Testing pending |
| MartinLogan Abyss | 8, 10 | Testing pending |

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

Home Assistant adds each subwoofer as a separate device and reads its settings about once a minute by default. You can set the refresh interval in minutes in each subwoofer's integration options. A command starts as soon as the Bluetooth connection is available and reads back the affected setting and related settings before it finishes. The integration closes the Bluetooth connection after each exchange. Each read request waits up to two seconds for a response.

Bluetooth connections and disconnections appear in the subwoofer's Activity and in the integration's debug logs.

Home Assistant selects the Bluetooth adapter automatically by default. If multiple adapters or proxies can reach the subwoofer during setup, you can select a preferred one. You can change this in the integration options. Another adapter can take over if the preferred connection is unavailable.

## Testing status

The **Defiance V10** is the test model. All eleven settings were read from a physical V10 running firmware `0.2.7268`. Writes and discovery were tested with simulated Bluetooth. End-to-end validation on a live Home Assistant installation is pending.

Each model addition gets its own version and a [changelog](CHANGELOG.md) entry.

[Paradigm Defiance V10 documentation](https://www.paradigm.com/en/ported/defiance-v10) · [Bluetooth in Home Assistant](https://www.home-assistant.io/integrations/bluetooth/)

## Contributors

[CapnPicard](https://github.com/CapnPicard) — Lead contributor.

## License

This project is licensed under the [MIT License](LICENSE).
