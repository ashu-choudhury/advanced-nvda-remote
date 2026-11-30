# Advanced NVDA Remote

**Advanced NVDA Remote** is a fast, feature-rich upgrade for the standard NVDA Remote access tool. By establishing direct peer-to-peer (P2P) connections via WebRTC, it provides a significantly more responsive remote control experience, crystal-clear voice communication with acoustic echo cancellation, and direct clipboard file transfer.

---

## Why Use Advanced NVDA Remote?

* **Eliminate Lag:** Standard NVDA Remote routes actions through a central relay server far from users, which introduces notable latency (typically 200–500ms). This add-on establishes a direct P2P connection, bringing lag down to 50 milliseconds or less.
* **Direct Connections:** Remote control inputs, speech, and braille are sent directly between devices, making remote screen reader navigation feel near-instant.
* **Automatic Fallback:** If a direct P2P connection cannot be established due to symmetric NATs or firewall restrictions, the add-on seamlessly continues using the standard relay server so you never lose connection.

---

## Key Features

* **Direct Peer-to-Peer Remote Control:** Offers near-instant keypress responses and smooth screen reader navigation.
* **Built-in Voice Chat:** Speak with the remote user directly within the session with hardware-accelerated Opus encoding and Sonora echo cancellation / noise suppression.
* **Fast File Transfer:** Easily copy and paste files of any size directly through the clipboard with stream compression and flow control.
* **Seamless Self-Updates:** Automatically checks GitHub releases for updates without conflicting with NVDA's native Add-on Store or Add-on Updater. You can also manually check anytime via **NVDA Menu (NVDA + N) -> Tools -> Check for Advanced NVDA Remote update...**.

---

## Keyboard Shortcuts

These shortcuts can be used during an active P2P remote session (customizable in NVDA's **Input Gestures** dialog under **Advanced NVDA Remote**):

* **Toggle Microphone (`NVDA + Alt + M`):** Mutes or unmutes your microphone.
* **Cancel File Transfer (`NVDA + Alt + C`):** Cancels the active file transfer.
* **Ping Peer (`NVDA + Alt + P`):** Measures the round-trip network latency (ping) directly between devices and announces the result.

---

## Installation & Usage

### Installation
1. Ensure the base **NVDA Remote** add-on is installed.
2. Download `advanced-nvda-remote.nvda-addon`.
3. Open the file to install it in NVDA.
4. Restart NVDA.

### How to Use
1. Open the NVDA menu (**NVDA + N**), go to **Tools -> Remote -> Connect**.
2. Enter your connection details as usual and connect.
3. The add-on will automatically establish the direct P2P link and activate the voice and file transfer features.

---

## Development

If you want to build the add-on from source, you need Rust and Python 3.10+.
Windows builds use the existing MSVC targets with full WebRTC audio support. Linux builds produce a standalone `.so` with zero external audio/ALSA dependencies (the audio feature is disabled on Linux to ensure compatibility across all distributions without import errors).

Run the build script from the root directory:
* **Build and package for your PC:** `python build.py`
* **Build all architectures for the current platform:** `python build.py --all`
* **Compile native libraries only:** `python build.py --compile-only`
* **Package existing libraries without compiling:** `python build.py --package-only`
* **Target a specific platform:** `python build.py --platform [windows|linux]`
* **Run test suite (Python and Rust):** `python build.py --test`

In GitHub Actions, Windows and Linux builds run on their respective host runners in parallel, and are automatically assembled into a single unified multi-platform `.nvda-addon` package containing both Windows (`.pyd`) and Linux (`.so`) native modules.

---

## License

This project is licensed under the GNU General Public License (GPL) version 2. See the [LICENSE](LICENSE) file for details.
