# STΔN studio. — Comprehensive Setup & Deployment Guide

This guide walks through every step required to assemble, flash, configure, and operate the STΔN studio ESP32 3D Printer Monitor, Autonomous Desk Companion, and Web PWA platform.

- **Web PWA Reference**: [web/README.md](../web/README.md)
- **Cloud Backend Reference**: [backend/README.md](../backend/README.md)

---

## Table of Contents
1. [Hardware Specifications & Pinout](#1-hardware-specifications--pinout)
2. [Display Offsets & Tab Troubleshooting](#2-display-offsets--tab-troubleshooting)
3. [Firmware Compilation & Flashing](#3-firmware-compilation--flashing)
4. [Windows Autonomous Companion Setup](#4-windows-autonomous-companion-setup)
5. [Localhost Admin Panel & Reverse Proxy](#5-localhost-admin-panel--reverse-proxy)
6. [Vercel Cloud Deployment & PNA Configuration](#6-vercel-cloud-deployment--pna-configuration)
7. [Render Cloud Backend Deployment](#7-render-cloud-backend-deployment)
8. [Spotify Media Integration Setup](#8-spotify-media-integration-setup)
9. [Automated Test Suite & Quality Verification](#9-automated-test-suite--quality-verification)
10. [Troubleshooting & Diagnostics](#10-troubleshooting--diagnostics)

---

## 1. Hardware Specifications & Pinout

### Target Microcontroller
- **Board**: ESP32 DevKit v1 (30-pin)
- **SoC**: Dual-core Tensilica Xtensa LX6 @ 240 MHz
- **Memory**: 520 KB SRAM, 4 MB SPI Flash
- **Partition Scheme**: `min_spiffs.csv` (1.9 MB App, 1.9 MB OTA, 190 KB SPIFFS)

### ST7735 1.8-inch TFT LCD (VSPI)
| Screen Pin | ESP32 GPIO | Function / Notes |
|---|---|---|
| **VCC** | 3.3V or 5V | Input power (verify onboard regulator) |
| **GND** | GND | Common ground |
| **CS** | GPIO 5 | Chip Select (`PIN_TFT_CS`) |
| **RESET** | GPIO 18 | Hardware display reset (`PIN_TFT_RST`) |
| **A0 / DC** | GPIO 23 | Register select / Data-Command (`PIN_TFT_DC`) |
| **SDA / MOSI** | GPIO 17 | VSPI MOSI (`PIN_TFT_MOSI`) |
| **SCK / SCLK** | GPIO 14 | VSPI SCK (`PIN_TFT_SCLK`, SPI Clock up to 40 MHz) |
| **LED / BL** | 3.3V | Hardwired backlight (`PIN_TFT_BL = -1`, PWM disabled) |

### MicroSD Card SPI Reader (HSPI)
| MicroSD Pin | ESP32 GPIO | Function / Notes |
|---|---|---|
| **CS** | GPIO 15 | HSPI Chip Select (`PIN_SD_CS`) |
| **SCK** | GPIO 25 | HSPI Clock @ 4 MHz (`PIN_SD_SCK`) |
| **MOSI** | GPIO 13 | Master Out Slave In (`PIN_SD_MOSI`) |
| **MISO** | GPIO 26 | Master In Slave Out (`PIN_SD_MISO`; probes `GPIO 12` fallback at boot) |
| **VCC / GND** | 3.3V / GND | Regulated logic power and ground |

### Additional Peripherals
| Peripheral | Pin | Type | Notes |
|---|---|---|---|
| **Menu Button** | GPIO 4 | Input (`INPUT_PULLUP`) | Active LOW debounced button (`PIN_BTN_MENU`) |
| **Select Button** | GPIO 16 | Input (`INPUT_PULLUP`) | Debounced select button (`PIN_BTN_SELECT`) |
| **Buzzer** | GPIO 19 | PWM / DC Output | Passive PWM or Active DC via ESP32 LEDC ch 1 (`PIN_BUZZER`) |
| **Analog RGB Strip** | GPIO 27 (R), 22 (G), 21 (B) | LEDC PWM (5 kHz) | 5V 5050 common-anode strip via 3x N-channel MOSFETs (ch 2–4) |

---

## 2. Display Offsets & Tab Troubleshooting

ST7735 1.8" displays (128×160 or 160×128) are manufactured across various silicon revisions with differing Graphics RAM (GRAM) offsets. If your screen shows a 1–2 pixel static noise border along one edge:

- **Black Tab**: Uses 0-pixel offset.
- **Green Tab / Green Tab 2 / 3**: Expects a 1 to 2 pixel GRAM coordinate offset.
- **Red Tab**: Standard 0 or 1 pixel offset depending on revision.

In STΔN studio, the display driver is configured directly using `LovyanGFX` inside `src/ui.cpp` (`class LGFX`) for direct DMA transfers without external header conflicts. See [TFT_Display_Settings.txt](../TFT_Display_Settings.txt) in the repository root for additional ST7735 tab offset diagnostics.

---

## 3. Firmware Compilation & Flashing

### Prerequisites
- [PlatformIO Core](https://platformio.org/) or the PlatformIO VSCode extension.
- Python 3.10+ with `esptool`.

### Step-by-Step Build
1. Open the repository root directory in a terminal:
   ```bash
   cd bambu-telemetry-dashboard
   ```
2. Create `src/secrets.h` from the template and enter your 2.4 GHz Wi-Fi and Bambu Lab printer LAN credentials (`WIFI_SSID`, `WIFI_PASSWORD`, `PRINTER_IP`, `PRINTER_SN`, `PRINTER_LAN_CODE`):
   ```bash
   cp src/secrets.h.example src/secrets.h
   # Windows CMD / PowerShell:
   copy src\secrets.h.example src\secrets.h
   ```
3. Verify dependencies and compile the firmware (`platformio.ini` uses `espressif32@6.9.0`, `min_spiffs.csv`, and `-DMQTT_MAX_PACKET_SIZE=4096`):
   ```bash
   pio run
   ```
4. Connect your ESP32 to your PC via USB and upload:
   ```bash
   pio run -t upload
   ```
   *(Optional)* To specify the serial COM port manually:
   ```bash
   pio run -t upload --upload-port COM11
   ```
5. Monitor serial logs at 115200 baud:
   ```bash
   pio device monitor -b 115200
   ```
6. **Wireless OTA Updates (Dual OTA)**:
   - **Web OTA**: Upload compiled `.bin` firmware via the dashboard (`POST /api/system/update`) with live upload progress tracking.
   - **ArduinoOTA**: Flash over Wi-Fi on port `3232` targeting hostname `bambu-desk-monitor` (automatically pauses MQTT during flashing).

---

## 4. Windows Autonomous Companion Setup

The Windows host companion runs as a zero-maintenance background service that monitors PC hardware metrics, captures WASAPI desktop audio, and runs the NVIDIA NIM AI cognitive sentinels.

### Dependencies
Install the required Python packages:
```bash
pip install winsdk psutil requests urllib3 soundcard numpy scipy pillow
```

### One-Click Autonomous Launch
Double-click `STAN_AUTONOMOUS_START.bat` in the repository root (or `start_all_autonomous.bat` to start the silent background sync directly, or `Start_Spotify_Desk_Sync.bat` to run `tools/spotify_desk_sync.py` in a visible console). This script:
1. **Verifies Windows Mobile Hotspot**: Ensures your laptop's hotspot is enabled on `192.168.137.1` so the ESP32 can connect securely.
2. **Registers Startup Registry Entry**: Configures Windows to silently launch `tools/start_sync_silent.vbs` on boot.
3. **Spawns Daemons**: Launches `tools/spotify_desk_sync.py` and `tools/audio_beat_analyzer.py` in the background.
4. **Autonomous Sleep / Wake**: Puts the desk pet into drowsy/sleep mode after 5 minutes of PC inactivity and wakes it upon return.

To interact with the pet at any time:
```bash
TALK_TO_STAN.bat
# Or double-click tools\chat_with_stan.bat, or pass --url / --timeout / --json / --no-fallback options directly:
python tools/talk_to_pet.py --url http://127.0.0.1:8765/api/ai/ask --timeout 12 --json --no-fallback "How is my print doing?"
```
To run the standalone WASAPI beat analyzer with an ASCII terminal HUD:
```bash
python tools/audio_beat_analyzer.py --ip 192.168.137.35
# Optional flags: --no-standalone (analysis only), --no-dashboard (headless)
```
To terminate background tasks:
```bash
STAN_STOP.bat
# Or stop_all.bat for pythonw.exe background workers
```

### AI Cognitive Cortex CLI & Configuration
`tools/pet_ai_cortex.py` can also be run directly from the command line or queried over its local HTTP API (`http://127.0.0.1:8765`):
```bash
# Inspect sanitized config without exposing API keys
python tools/pet_ai_cortex.py --check-config

# Ask a single question and actuate the response on the ESP32
python tools/pet_ai_cortex.py --ask How is my print doing?

# Launch daemon on a custom ESP32 IP and HTTP port without LLM pre-warming
python tools/pet_ai_cortex.py --ip 192.168.137.35 --port 8765 --no-prewarm
```
Configure `NVIDIA_API_KEY` and/or `DAHL_API_KEY` via environment variables or `tools/nim_config.json` (gitignored); if neither key is present, the cortex falls back to deterministic local reflex responses.

---

## 5. Localhost Admin Panel & Reverse Proxy

For a local dashboard experience without internet dependencies:

1. Double-click `START_ADMIN_PANEL.bat` or run:
   ```bash
   python tools/admin_server.py
   ```
   Optional CLI flags: `--port <port>` (`1–65535`), `--host <addr>`, `--ip <esp32_ip>`, `--candidates <csv>`, `--no-probe`, `--no-browser`, and `--no-pna`.
2. What happens automatically:
   - Scans candidate IPs (`192.168.137.140`, `192.168.137.35`, `192.168.0.154`, `192.168.1.35`, etc.) to locate your active ESP32.
   - Spins up a multi-threaded reverse proxy on `http://localhost:3000/` exposing `/api/device/ip`, `/api/discover`, and `/esp/*` pass-through forwarding (preserving upstream HTTP error status codes and validating `Content-Length`).
   - Injects Private Network Access (PNA) and CORS headers.
   - Opens the visionOS web dashboard in your default browser.

---

## 6. Vercel Cloud Deployment & PNA Configuration

The frontend located in `web/` is a progressive web app (PWA) deployable to Vercel.

### Deploying to Vercel
```bash
npm i -g vercel
cd web
vercel --prod
```
Or import the GitHub repository in the Vercel dashboard with Root Directory set to `web`.

### Private Network Access (PNA) Bypass
Modern browsers block public HTTPS websites (such as `https://*.vercel.app`) from sending requests to local private IPs (`http://192.168.x.x`).

To enable seamless browser access:
1. Run `AUTO_SETUP_VERCEL.bat` or run:
   ```bash
   python tools/setup_vercel_pna.py --ip 192.168.137.35
   ```
   Pass `--dry-run` to preview policy targets without modifying the Windows Registry, or `--skip-ping` to skip the ESP32 `/api/status` check (`--ip` automatically strips `http://`/`https://` schemes and trailing slashes).
2. The helper writes HKCU `InsecureContentAllowedForUrls` and `InsecurePrivateNetworkRequestsAllowedForUrls` policies for Chrome, Edge, and Brave so `https://*.vercel.app` can reach your local ESP32 IP.
3. Alternatively, in Chrome or Edge navigate to `chrome://flags` and set **Insecure origins treated as secure** to your ESP32's IP address (`http://192.168.137.35`).

---

## 7. Render Cloud Backend Deployment

A 24/7 cloud API gateway is provided in `backend/` to provide AI intelligence and token refreshing when the host PC is turned off.

1. In the [Render Dashboard](https://dashboard.render.com/), choose **New +** -> **Blueprint**.
2. Select your `bambu-telemetry-dashboard` repository.
3. Render automatically picks up `backend/render.yaml`:
   - **Runtime**: Python `3.11.8` with FastAPI / Uvicorn (`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`).
   - **Environment Variables**:
     - `NVIDIA_API_KEY`: NVIDIA NIM API Key.
     - `NVIDIA_MODEL`: Model ID (defaults to `nvidia/nemotron-3.5-bolt-e4b`).
     - `NVIDIA_BASE_URL`: Optional OpenAI-compatible NIM base URL (defaults to `https://integrate.api.nvidia.com/v1`).
     - `SPOTIFY_CLIENT_ID`: Spotify Developer Client ID.
     - `SPOTIFY_CLIENT_SECRET`: Spotify Developer Client Secret.
4. Access the cloud gateway at `https://stan-desk-station-backend.onrender.com/api/status`, or test locally:
   ```bash
   uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
5. **Cloud Backend Endpoints (`backend/main.py`)**:
   - `GET /`: Service availability and endpoint list.
   - `GET /api/status`: Render health check, `ai_ready` flag, and active `primary_model`.
   - `POST /api/music/classify`: Rule-based + NIM genre classifier returning `genre`, `vibe_style`, and `source`.
   - `POST /api/ai/ask`: Cloud LLM completion endpoint (`prompt`, optional `system_prompt`, `temperature` validated in `0.0–2.0`, with `502` guard for malformed upstream payloads).
   - `GET /api/weather`: Open-Meteo current weather lookup (`lat` in `-90..90`, `lon` in `-180..180` provided together, optional `city`) with offline fallback.

---

## 8. Spotify Media Integration Setup

1. Create an application in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. Set Redirect URI to `http://localhost:8888/callback`.
3. Run the permanent authorization tool:
   ```bash
   Pair_Spotify_Permanent.bat
   ```
   or:
   ```bash
   python tools/spotify_auth.py
   ```
   Optional flags: `--ip <esp32_ip>`, `--redirect-uri <uri>`, `--code <auth_code_or_url>`, `--url-only`, and `--timeout <seconds>`.
4. Complete the authorization in your browser. Refresh tokens are saved to `.spotify_cache.json` for persistent unattended sync.

---

## 9. Automated Test Suite & Quality Verification

STΔN studio includes an automated test runner (`run_tests.py`) leveraging Python's built-in `unittest` framework to validate all backend services, music classifiers, asset generators, and developer CLI tools before deployment or firmware flashing.

### Installing Test Dependencies
Install the required testing packages:
```bash
pip install -r requirements-dev.txt
```

### Running the Test Suite
Run the full test suite (74 unit tests: 16 backend + 58 tools) and asset verification checks:
```bash
python run_tests.py
```
Filter, inspect, or fail fast during local iteration:
```bash
# List discovered tests without executing them
python run_tests.py --list

# Filter by substring/glob (-k / --filter), file pattern (-p / --pattern), or stop on first failure (-f / --failfast)
python run_tests.py -k talk_to_pet -f -q
```
Or run using standard Python `unittest` test discovery:
```bash
python -m unittest discover tests -v
```

### Coverage and Validation Scope
1. **Cloud Backend Endpoints (`tests/test_backend.py`)**:
   - `GET /`: Verifies root welcome response and service descriptor.
   - `GET /api/status`: Validates service availability, version string, and health metrics.
   - `POST /api/music/classify`: Ensures heuristic and mocked LLM genre classification map acoustic features to valid companion dance styles (EDM, Hip-Hop/Drill, Rock/Metal, Lo-Fi, Ballad, and Pop) and normalize unknown LLM labels to `Pop`.
   - `POST /api/ai/ask`: Validates payload schema, non-empty prompt and finite `0.0–2.0` temperature checks, mocked completion responses, malformed upstream `502` handling, and upstream HTTP status preservation.
   - `GET /api/weather`: Validates default/custom coordinate weather responses, `lat`/`lon` bounds and paired-parameter checks, WMO code mapping, and Open-Meteo fallback handling.

2. **Developer Tools & Firmware Assets (`tests/test_tools.py`)**:
   - `run_tests.py`: Verifies `--list` test discovery and `--filter` (`-k`) name matching.
   - `tools/net_utils.py`: Verifies shared host/IP normalization (including query/fragment stripping), TCP/UDP port (`1–65535`) and finite positive timeout validators, silent ARP device parsing, and Open-Meteo WMO weather code mapping (with non-integer/boolean fallback to `CLEAR`).
   - `tools/admin_server.py`: Checks default and custom CLI arguments (`--port`, `--ip`, `--candidates`, `--no-browser`), port range validation (`1–65535`), ESP32 IP probe fallback, `/api/device/ip` PNA headers, CORS header deduplication, `16 MiB` POST body limit (`413`), `/esp/*` upstream HTTP error preservation & 502 unreachable handling, and malformed `Content-Length` 400 guards.
   - `tools/audio_beat_analyzer.py`: Verifies audio sampling constants, CLI flags (`--ip`, `--no-standalone`, `--no-dashboard`, `--check-config`), IP normalization/validation, DSP frame energy/silence tracking, and tempo/genre estimation.
   - `tools/build_web_ui_header.py`: Verifies `--check`, `--dry-run`, empty-HTML rejection, and `-i`/`-o` CLI execution, ensuring `src/web_ui.h` stays synchronized with `web/index.html`.
   - `tools/create_delta_icons.py`: Validates isolated RGB icon generation, empty `--output-dir` rejection, and `--output-dir` (`-o`) CLI execution.
   - `tools/gen_pwa_header.py`: Verifies byte conversion, `--dry-run`, `--check` synchronization against `src/pwa_assets.h`, manifest JSON object schema validation, PNG signature validation, missing-file error exit codes, and header format for PWA icons.
   - `tools/pet_ai_cortex.py`: Verifies CLI flags (`--ip`, `--port` `1–65535`, `--ask`, `--no-prewarm`, `--check-config`), TFT display ASCII/emoji sanitization, JSON extraction, `dict` JSON / `Content-Length` / non-empty `prompt` 400 guards, `Content-Length` static headers, `/esp/*` proxy error forwarding, query-string routing, offline reflex and genre classification, and sanitized `--check-config` JSON output.
   - `tools/render_doc_images.py`: Tests documentation visual rendering into temporary output directories, repo-relative default `OUT_DIR`, and `--out-dir` / `--only` CLI flags.
   - `tools/setup_vercel_pna.py`: Verifies PNA URL pattern generation, IP scheme/slash normalization, CLI flags (`--ip`, `--dry-run`, `--skip-ping`), empty-IP exit code validation, and registry-safe dry-run behavior.
   - `tools/spotify_auth.py`: Verifies OAuth CLI flags (`--ip`, `--redirect-uri`, `--code`, `--url-only`, `--timeout` positive validation), authorization URL construction, HTTP error reporting, and redirect/raw code extraction.
   - `tools/spotify_desk_sync.py`: Verifies CLI flags (`--ip`, `--no-audio`, `--no-ai`, `--no-telemetry`, `--classify`, `--check-config`), track metadata cleanup, genre/LED mapping, invalid `genre_cache.json` fallback, media line parsing, and 160x128 smart album art fitting.
   - `tools/talk_to_pet.py`: Checks CLI argument parser defaults, positive `--timeout` and `http(s)://` `--url` validation, and custom `--json` / `--no-fallback` endpoint error handling.
   - `tools/test_push_image.py`: Tests RGB565 big-endian buffer generation, ASCII multipart boundary validation, CLI flags (`--ip`, `--port`, `--color`, `--timeout`, `--dry-run`), IP normalization, positive finite timeout checks, and OTA display payload construction.
   - `tools/update_web_ui.py`: Verifies idempotent PWA/SVG HTML transformations, `--dry-run` previews, and optional `--rebuild-header` synchronization of `src/web_ui.h`.

### Firmware Asset & Documentation Generators
Before compiling firmware with `pio run`, verify or regenerate embedded web assets and doc visuals as needed:
```bash
# Preview Web UI PWA/SVG updates without writing, or apply and rebuild src/web_ui.h
python tools/update_web_ui.py --dry-run
python tools/update_web_ui.py --rebuild-header

# Rebuild, dry-run validate, or check gzipped Web UI C header (src/web_ui.h)
python tools/build_web_ui_header.py --check
python tools/build_web_ui_header.py --dry-run

# Rebuild or check PWA icon C header (src/pwa_assets.h)
python tools/gen_pwa_header.py --check

# Regenerate STAN Delta SVG/PNG icons in web/
python tools/create_delta_icons.py --output-dir web

# Render documentation preview PNGs into docs/images/
python tools/render_doc_images.py --out-dir docs/images
```

### Available ESP32 Screen Views (`/api/screen` & `/api/mode`)
| View Name | Aliases | Description |
|---|---|---|
| `pet` | `desk_pet` | 100 FPS autonomous desk companion & mood engine |
| `printer` | `home` | Bambu Lab 3D printer telemetry dashboard |
| `pc_hud` | `stats`, `vitals` | Real-time CPU, GPU, RAM, disk, and network HUD |
| `weather` | — | Local weather and temperature screen |
| `ai` | `ai_stats`, `cortex` | AI Cognitive Cortex status view |
| `spotify` | — | Spotify now-playing metadata and album art |
| `lyrics` | `spotify_lyrics` | Synchronized lyric display view |
| `image` | `custom_image` | Custom pushed JPEG/RGB565 display image view |
| `clock` | — | Full-screen NTP clock view |
| `timer` | — | Countdown timer picker and active timer view |
| `menu` | `settings` | Device settings list menu |
| `ledlist` | `led` | Analog RGB LED preset and mode selector |
| `about` | — | Device firmware and hardware info view |

### Desk Pet Mood Overrides (`POST /api/pet/mood`)
The firmware exposes 20 parametric mood states (`PET_MOOD_*`) plus utility commands via `POST /api/pet/mood`:
- **Core & Sleep States**: `neutral` (`calm`, `idle`), `happy`, `wink`, `sleepy`, `yawn`, `sleeping`, `deep_sleep`
- **Expressive & Alert States**: `surprised`, `excited`, `dancing`, `breakup` (forces ballad sway), `scared`, `thinking`
- **Emotional & Thermal/Health States**: `angry`, `frustrated`, `sad`, `crying`, `sick`, `fever`, `cold`, `hot`, plus `treat` / `cure` (clears sickness)
- **Buzzer Modes (`GET` / `POST /api/buzzer/mode`)**: `0` (Passive PWM), `1` (Active DC), `2` (Muted)
- **SD / RAM Image Upload (`POST /api/fs/upload`)**: Uploading `/art.jpg` or `/custom.jpg` streams directly into ESP32 RAM even if no MicroSD card is inserted.

---

## 10. Troubleshooting & Diagnostics

| Symptom | Cause | Solution |
|---|---|---|
| Screen displays white screen | SPI wiring issue or inverted reset | Check GPIO 5 (CS), GPIO 18 (RESET), GPIO 23 (DC), GPIO 17 (MOSI), and GPIO 14 (SCK); verify 3.3V power |
| Edge static / noise line | GRAM coordinate offset mismatch | Set correct tab flag or adjust offset in `src/ui.cpp` |
| Web app fails to reach ESP32 | Browser PNA block or wrong IP | Run `AUTO_SETUP_VERCEL.bat` or use `START_ADMIN_PANEL.bat` on localhost |
| MQTT disconnects from Bambu | TLS certificate or password mismatch | Verify Bambu Lab printer IP, Access Code, and Serial Number in config |
| Audio beat analyzer high latency | Default audio device mismatch | Verify WASAPI loopback device in Windows Sound settings |
| Web UI header desync warning | `web/index.html` modified without rebuild | Run `python tools/build_web_ui_header.py` to synchronize `src/web_ui.h` |
| PWA header desync warning | `web/` PWA assets modified without rebuild | Run `python tools/gen_pwa_header.py` (or `--check` to verify) to synchronize `src/pwa_assets.h` |
| Test suite fails with ImportError | Dev dependencies missing | Run `pip install -r requirements-dev.txt` |
