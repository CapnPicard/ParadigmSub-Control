# ParadigmSub Control

> [!WARNING]
> **Do not install. This integration is still in development and is not ready for regular use.** The current release is for development testing.

<img src="custom_components/paradigm_sub_control/brand/icon.png" width="88" height="88" alt="ParadigmSub Control icon">

An independent Home Assistant integration for local Bluetooth control of the **Paradigm Defiance V10** subwoofer. Home Assistant discovers nearby subwoofers so you can select one by name without entering a MAC address.

## Distribution and updates

Distribution is configured for the **Home Assistant Marketplace** (Core 2026.11 or later). Once the integration is ready, you will be able to add this repository by URL under **Settings → Marketplace → Add from link**.

The Marketplace creates an update entity for each repository it installs. New versions published in [GitHub Releases](https://github.com/CapnPicard/ParadigmSub-Control/releases) appear under **Settings → Updates** after the Marketplace checks for them. Restart Home Assistant to apply an update. Installations copied manually sit outside Marketplace update tracking. [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/#keeping-installations-up-to-date)

To publish a new version, bump the version in `manifest.json`, update `CHANGELOG.md`, and publish a GitHub release with the matching tag, such as `v0.1.2`. The Marketplace retrieves `custom_components/paradigm_sub_control` from the published version.

## V10 controls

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

## Compatibility

The **Defiance V10** is the test model. All eleven settings were read from a physical V10 running firmware `0.2.7268`. Writes and discovery were tested with simulated Bluetooth. End-to-end validation on a live Home Assistant installation is pending.

The model profiles allow for future support of the Defiance V12, X10, X12, X15, S10, S12, XR 11, and XR 13 as each model is validated. MartinLogan Dynamo and Abyss profiles identified in the app library are additional compatibility targets. Each addition gets its own version and a [changelog](CHANGELOG.md) entry.

[Paradigm Defiance V10 documentation](https://www.paradigm.com/en/ported/defiance-v10) · [Bluetooth in Home Assistant](https://www.home-assistant.io/integrations/bluetooth/)

## Contributors

[CapnPicard](https://github.com/CapnPicard) — Lead contributor.
