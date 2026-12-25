# Changelog

## 0.9.0

- Updates the public project description and README.

## 0.1.10

- Discloses the use of OpenAI Codex in the README.

## 0.1.9

- Adds the MIT License to the project.

## 0.1.8

- Labels new Bluetooth Activity entries with the subwoofer's device name.

## 0.1.7

- Adds a refresh interval in minutes per subwoofer, with a default of one minute. Commands are sent and read back without waiting for the scheduled refresh.

## 0.1.6

- Adds an optional preferred Bluetooth adapter at setup and in the integration options. Automatic selection is the default, and another adapter can take over if the preferred route is unavailable.

## 0.1.5

- Records Bluetooth connections and disconnections in the subwoofer's Home Assistant Activity and in the integration's debug logs.

## 0.1.4

- Displays integration controls and their options in English, including on Home Assistant profiles set to French.

## 0.1.3

- Credits CapnPicard as the lead contributor.

## 0.1.2

- Translates the GitHub documentation, repository description, and release notes into English.

## 0.1.1

- Prepares version tracking in the Home Assistant Marketplace through `hacs.json` and GitHub Releases.
- Documents polling and Bluetooth connection behavior.

## 0.1.0

- Automatically discovers and lets you select a nearby Defiance V10 without entering a MAC address.
- Adds volume, listening presets, tone sweep and hold frequency, ARC, phase, polarity, deep bass, and low-pass filter controls.
- Reads settings back to confirm changes and supports multiple subwoofers as separate devices.
- Includes English and French controls, an icon, and an archive for manual installation from the private repository.
