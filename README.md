# STΔN studio. - ESP32 3D Printer Monitor and Autonomous Desk Companion

[![Release](https://img.shields.io/badge/Release-Phase%202%20Stable-10b981.svg?style=flat-square)]()
[![Tests](https://img.shields.io/badge/Tests-68%20Passed-brightgreen.svg?style=flat-square)]()
[![Mood Engine](https://img.shields.io/badge/Desk%20Pet-20%20Mood%20States-ec4899.svg?style=flat-square)](#desk-pet-emotional-states-and-timing)
[![PlatformIO](https://img.shields.io/badge/PlatformIO-ESP32%20Core%202.0.17-f58220.svg?style=flat-square&logo=platformio)](https://platformio.org/)
[![Graphics Engine](https://img.shields.io/badge/LovyanGFX-100%20FPS%20DMA-007acc.svg?style=flat-square)]()
[![Web Platform](https://img.shields.io/badge/PWA-visionOS%20Dark-6366f1.svg?style=flat-square)](https://web-tau-five-60.vercel.app/)
[![Cloud Backend](https://img.shields.io/badge/Render-FastAPI%20Gateway-46e3b7.svg?style=flat-square&logo=render)](https://dashboard.render.com/)
[![AI Cortex](https://img.shields.io/badge/AI%20Cortex-NVIDIA%20NIM%20%2B%20Dahl-76b900.svg?style=flat-square&logo=nvidia)](#autonomous-ai-cognitive-cortex-nvidia-nim)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg?style=flat-square&logo=python)](https://python.org)
[![FreeRTOS](https://img.shields.io/badge/FreeRTOS-Dual%20Core%20SMP-blue.svg?style=flat-square)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](#license)

An embedded firmware for ESP32 powering an autonomous desk companion, Bambu Lab 3D printer telemetry monitor, PC hardware HUD, and synchronized media visualizer with an ST7735 1.8-inch TFT display.

For the in-depth hardware, wiring, and driver troubleshooting manual, see [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md).

---

## Feature Status & Architecture Matrix

| Subsystem / Feature | Status | Core / Runtime | Protocol / Interface | Highlights |
|---|---|---|---|---|
| **LovyanGFX Vector Pipeline** | 🟢 Production | ESP32 Core 1 | Hardware VSPI (40 MHz DMA) | Double-buffered 160×128 rendering (100 FPS Desk Pet, 30 FPS UI, 10 FPS static image) |
| **Bambu Lab Telemetry Engine** | 🟢 Production | ESP32 Core 0 | MQTT over SSL/TLS (Port 8883) | Live nozzle/bed thermals, layer counts, print progress %, and fan status |
| **Autonomous Desk Pet** | 🟢 Production | ESP32 Core 1 | Parametric Squircle & Bezier Easing | 20 parametric emotional states with dynamic Disney eyelid easing & particles |
| **Beat & Genre Audio Engine** | 🟢 Production | Windows (WASAPI) | 44.1 kHz FFT & Autocorrelation | Real-time dance choreography & genre classification (Hip-Hop, EDM, Rock) |
| **PC Hardware Monitor HUD** | 🟢 Production | Windows Host | HTTP REST (`/api/pc/stats`) | CPU, GPU, RAM utilization, and thermals pushed every second |
| **AI Cognitive Cortex** | 🟢 Production | Host / Cloud | NVIDIA NIM & Dahl Global (`:8765`) | Zero-cold-start dual-provider inference, sentinels, ASCII display sanitizer & CLI |
| **Local Admin Server & Proxy** | 🟢 Production | Python 3.10+ | Port 3000, PNA/CORS reverse proxy | Auto-probes ESP32 IP and serves dashboard with zero browser blocks |
| **Web PWA & RLE Screen Stream** | 🟢 Production | Browser / Vercel | RLE delta compression over HTTP REST | visionOS dark UI, live screen mirror, RGB color wheel, D-Pad |
| **Spotify OAuth & Media Sync** | 🟢 Production | ESP32 Core 0 / Host | Spotify Web API & Windows GSMTC | Persistent OAuth pairing, 160×128 JPEG cover art cache (`/art.jpg`), & lyrics |
| **Custom Image & Asset Pipeline** | 🟢 Production | Python 3.10+ / ESP32 RAM | Direct RGB565/JPEG & PROGMEM tools | Push custom images (`test_push_image.py`) & sync `web_ui.h` / `pwa_assets.h` |
| **MicroSD FAT File Explorer** | 🟢 Production | ESP32 Core 0 | HSPI (GPIO 13/15/25/26) | Remote SD card file browser, asset management, and Web/ArduinoOTA updates |
| **Dual OTA Firmware Updates** | 🟢 Production | ESP32 Core 0 | HTTP `/api/system/update` & ArduinoOTA (:3232) | Live upload progress bar in Web UI plus `bambu-desk-monitor` network OTA |
| **Music Sync RGB LED Mode** | 🟢 Production | ESP32 Core 1 | Analog RGB Strip (GPIO 27/22/21) | Transient beat flash engine with white strobe accent and Core 1 flash guard |
| **Dynamic Printer IP Discovery** | 🟢 Production | ESP32 Core 0 | Subnet Port-8883 Scan & `/api/printer/ip` | Auto-discovers dynamic Bambu Lab LAN IP and avoids needless TLS handshakes |
| **Render Cloud Backend** | 🟢 Deployed | Render Cloud | Python 3.11 / FastAPI | 24/7 cloud fallback for AI inference and Spotify token refresh |
| **Automated Test Suite & QA** | 🟢 Production | Python 3.10+ | `unittest` (`run_tests.py`) | 68 unit tests covering backend APIs, shared `net_utils`, audio rules, asset pipelines, HTTP proxy/JSON guards, CLI validation & runner filters |
| **Private Network Access (PNA)** | 🟢 Production | Chrome / Edge | Chromium Security Flags / Script | Seamless cross-origin bypass for public Vercel PWA to private ESP32 IP |

---

## What is New in Phase 2

Phase 2 transitions the system from a passive 3D printer monitor into an active, multi-modal autonomous desktop companion.

| Feature Area | Phase 1 (Legacy Telemetry Monitor) | Phase 2 (Autonomous Desk Pet and Studio) |
|---|---|---|
| Primary Role | Dedicated Bambu Lab MQTT monitor | Dual-engine: Bambu telemetry plus autonomous companion |
| Display Pipeline | Standard Adafruit GFX canvas at 15-20 FPS | LovyanGFX double-buffered vector pipeline at 100 FPS |
| Desk Pet Engine | Not present | 20 parametric emotional states with Disney eyelid easing & mood particles |
| Music Visualization | Not present | WASAPI loopback audio beat analyzer and beat-pattern genre classifier with 100 FPS dance engine |
| AI Cognition | Not present | NVIDIA NIM Autonomous Cognitive Cortex with zero-cold-start inference and proactive sentinels |
| PC Telemetry | Not present | Real-time CPU, GPU, RAM, and thermals HUD |
| Sleep Progression | Fixed screen timeout | Dynamic daytime ladder (5m drowsy, 7m yawn, 8m sleep, 12m deep sleep) |
| Web Platform | Basic status text endpoint | visionOS-inspired mobile PWA with live RLE display mirror |
| Storage and OTA | Basic SD mount | Full FAT32 file manager, SD asset loading, and Web OTA |
| Audio Feedback | Single beep tones | Non-blocking PWM audio engine with state-specific chirps |

---

## Visual Overview

### Autonomous Desk Pet and Mood Engine
The desk companion runs at 100 FPS on FreeRTOS Core 1, rendering anti-aliased squircles and expressive parametric eyelids.

| Neutral State | Dance Vibe (Hip-Hop) | Cry Response |
|---|---|---|
| ![Neutral](docs/images/desk_pet_neutral.png) | ![Dancing](docs/images/desk_pet_dancing.png) | ![Crying](docs/images/desk_pet_crying.png) |

| Rage / Warning | Calm State |
|---|---|
| ![Angry](docs/images/desk_pet_angry.png) | ![Calm](docs/images/desk_pet_calm.png) |

### Telemetry and Media Integration

| Bambu 3D Printer Monitor | PC Hardware HUD | Spotify / Media Visualizer |
|---|---|---|
| ![Printer](docs/images/bambu_printer_telemetry.png) | ![PC HUD](docs/images/pc_hardware_hud.png) | ![Spotify](docs/images/spotify_media_sync.png) |

---

## System Architecture

```
+-------------------------------------------------------------------------+
|                               HOST PC / MOBILE                          |
|                                                                         |
|  +---------------------------+       +-------------------------------+  |
|  |   spotify_desk_sync.py    |       |   STΔN studio. Web PWA        |  |
|  |  (Windows Media + psutil) |       |  (Mobile Chrome / Safari)     |  |
|  +-------------+-------------+       +---------------+---------------+  |
+----------------|-------------------------------------|------------------+
                 | HTTP POST /api/spotify/now          | HTTP GET/POST
                 | HTTP POST /api/pc/stats             | HTTP / RLE Stream
                 v                                     v
+-------------------------------------------------------------------------+
|                                ESP32 FIRMWARE                           |
|                                                                         |
|  Core 0 (Networking and Services):                                      |
|    - FreeRTOS HTTP Server (REST API, RLE Screen Streamer, Web OTA)      |
|    - Bambu Lab MQTT Client (SSL/TLS, JSON payload parser)               |
|    - WiFi Station Manager and Reconnection Loop                         |
|                                                                         |
|  Core 1 (Graphics and Real-Time Interaction):                           |
|    - LovyanGFX 100 FPS Vector Rendering Pipeline                       |
|    - Autonomous Pet State Machine (20 Moods, Eyelid Blinks, Sleep)      |
|    - Genre-Aware Vibe Engine (Hip-Hop, Drill, Rock, EDM, Lo-Fi)         |
|    - Non-blocking PWM Tone Generator                                    |
|    - Hardware Debounced Button Interrupt Handlers                       |
+-------------------------------------------------------------------------+
                 | SPI (40 MHz)      | SPI (4 MHz)     | GPIO
                 v                   v                 v
          +-------------+     +-------------+   +---------------+
          | ST7735 LCD  |     | MicroSD FAT |   | RGB / Buzzer  |
          |  (160x128)  |     | File System |   | Menu / Select |
          +-------------+     +-------------+   +---------------+
```

---

## Hardware Pinout and Wiring

Target board: ESP32 DevKit v1 (30-pin, dual-core Tensilica Xtensa LX6 @ 240 MHz).

### ST7735 1.8-inch TFT Display (VSPI)
| Display Pin | ESP32 GPIO | Description |
|---|---|---|
| VCC | 3.3V or 5V | Power supply (matches module regulator) |
| GND | GND | Ground |
| CS | GPIO 5 | Chip Select (`PIN_TFT_CS`) |
| RESET | GPIO 18 | Hardware Reset (`PIN_TFT_RST`) |
| A0 / DC | GPIO 23 | Data / Command Control (`PIN_TFT_DC`) |
| SDA / MOSI | GPIO 17 | VSPI MOSI (`PIN_TFT_MOSI`) |
| SCK / SCLK | GPIO 14 | VSPI SCK @ 40 MHz (`PIN_TFT_SCLK`) |
| LED / BL | 3.3V | Hardwired backlight (`PIN_TFT_BL = -1`) |

### MicroSD Card Reader (HSPI)
| MicroSD Pin | ESP32 GPIO | Description |
|---|---|---|
| CS | GPIO 15 | HSPI Chip Select (`PIN_SD_CS`) |
| SCK | GPIO 25 | HSPI Clock @ 4 MHz (`PIN_SD_SCK`) |
| MOSI | GPIO 13 | Master Out Slave In (`PIN_SD_MOSI`) |
| MISO | GPIO 26 | Master In Slave Out (`PIN_SD_MISO`; probes `GPIO 12` fallback) |
| VCC | 3.3V / 5V | Power supply |
| GND | GND | Ground |

### Peripherals and Inputs
| Component | ESP32 GPIO | Configuration |
|---|---|---|
| Menu Button | GPIO 4 | Active LOW, internal `INPUT_PULLUP` (`PIN_BTN_MENU`) |
| Select Button | GPIO 16 | Internal `INPUT_PULLUP` (`PIN_BTN_SELECT`) |
| Analog RGB Strip | GPIO 27 (R), 22 (G), 21 (B) | 5V 5050 common-anode via MOSFETs, LEDC 5 kHz PWM (ch 2–4) |
| Buzzer | GPIO 19 | Passive PWM or Active DC buzzer via LEDC ch 1 (`PIN_BUZZER`) |

---

## Desk Pet Emotional States and Timing

The autonomous pet operates on an internal state machine driven by sensory triggers, incoming telemetry, and idle timers:

| Mood State | Trigger Condition | Visual Appearance |
|---|---|---|
| Neutral / Calm | Default idle state | Wide open squircle eyes with specular highlights |
| Happy / Excited | Print success / Good thermals | Inverted arc smiling eyes with bouncing cheeks & pink blush |
| Sad / Crying | Print failure / Low PC memory / Print cancel | Lowered gaze, frown, or crystal blue tint with falling tear drops |
| Angry / Frustrated | High CPU/GPU temp (>85C) / Sustained anger | Crimson tint, diagonal aggressive brows, and shudder motion |
| Surprised / Scared | Sudden telemetry delta / Shock alert | Enlarged or tiny wide pupils with raised brows or tremble |
| Thinking | AI Cognitive Cortex query active | Up-left drifting gaze with slow thoughtful breathing |
| Sick / Fever | Health state override (`pet_sick` 1 or 2) | Greenish or deep red tint, wavy mouth, and forehead sweat |
| Cold / Hot | Ambient thermal extremes | Blue shivering jitter or orange panting with sweat drop |
| Dancing | Active music playback (`pet_music_vibe`) | Genre-driven beat bounce with happy arcs (`breakup` forces ballad sway) |
| Wink | Button click confirmation | Asymmetric single eye wink with smirk |
| Sleepy | 5 minutes idle (300s) | Half-lidded drooping eyelids |
| Yawning | 7 minutes idle (420s) | Elliptical mouth expansion with eye squint |
| Sleeping | 8 minutes idle (480s) | Closed curved eye slots with slow breath cycle |
| Deep Sleep | 12 minutes idle (720s) | Pulsing Zzz indicator with minimal redraws |

Wakeup triggers: Any physical button press, incoming music packet, print state transition, or REST API call resets the idle timer immediately to 0.

---

## Music Dance and Beat Pattern Audio Analysis

The desk companion features a real-time Audio Beat Pattern Analyzer (`tools/audio_beat_analyzer.py`) and media sync daemon (`tools/spotify_desk_sync.py`). It captures Windows desktop audio loopback via WASAPI at 44.1 kHz, decomposes frequency bands via FFT, tracks kick onsets, estimates BPM via autocorrelation, and classifies beat patterns directly from acoustic energy:

- EDM / Party (Style 2): Detected via continuous 4-on-the-floor kick regularity at 120-138 BPM. Companion executes a 10.0px double-hop bounce, wide alert gaze, and happy upturned smile.
- Hip-Hop / Drill / Trap (Style 1): Detected via dominant 808 sub-bass drops (30-80 Hz) and half-time intervals (65-88 BPM). Companion executes an 11.0px deep head nod, cocked attitude brow, and swagger smirk.
- Rock / Metal (Style 3): Detected via sustained high-mid saturation (800-3500 Hz guitar overdrive) and driving 110-180 BPM tempo. Companion executes a 13.5px vertical headbang with sharp determined brow furrow.
- Lo-Fi / Chill (Style 4): Detected via warm low-mids, attenuated treble (>5 kHz rolloff), and mellow tempo (70-95 BPM). Companion executes a 4.5px gentle sinusoidal sway with relaxed eyelid curves.
- Acoustic / Ballad (Style 5): Detected via slow tempo (<68 BPM) and sparse acoustic transients. Companion executes a 2.5px slow breathing rhythm with steady gaze.
- Pop / Commercial (Style 0): Detected via balanced rhythmic transients at 95-125 BPM. Companion executes a joyful upbeat bounce.

The audio engine runs automatically inside `tools/spotify_desk_sync.py` or standalone via `python tools/audio_beat_analyzer.py` (supporting `--ip <esp32_ip>`, `--no-standalone`, `--no-dashboard`, and `--check-config`) with an interactive terminal HUD. `tools/spotify_desk_sync.py` also supports `--ip <esp32_ip>`, `--no-audio`, `--no-ai`, `--no-telemetry`, `--classify <artist> <title>`, and `--check-config`. Both tools normalize target hosts (stripping URL schemes/trailing slashes) and use silent, bounded ARP discovery.

---

## Autonomous AI Cognitive Cortex (NVIDIA NIM)

The desk pet incorporates an autonomous cognitive cortex (`tools/pet_ai_cortex.py`) powered by NVIDIA NIM inference microservices. The AI transforms the device from a passive display into an active desktop sentinel that observes hardware telemetry, diagnoses print errors, and responds interactively.

### Zero Cold-Start Architecture
Serverless LLM endpoints frequently suffer from cold-start latency (2 to 8 seconds) due to weight eviction and TLS handshakes. The cortex eliminates this through:
- Persistent Connection Pooling: HTTP keep-alive connection reuse eliminates repeated SSL/TLS negotiation overhead.
- Asynchronous Pre-Warm Ping: On startup, a micro-token is dispatched in a background thread, ensuring container weights are memory-resident before user queries or telemetry events fire.
- Autonomous Keep-Alive Pulse: A background heartbeat fires every 240 seconds during idle periods to prevent serverless pod shutdown.
- Dual-Model Cascade: Uses `nvidia/nemotron-3.5-bolt-e4b` for sub-400ms rapid reflexes, with automated fallback to `mistralai/mistral-large-4-1t-a52b` for complex multi-step diagnostics.

### Autonomous Cognitive Sentinels
The cortex runs three background sentinels that autonomously actuate the physical device:
1. 3D Print Sentinel:
   - Thermal Guard: Detects nozzle drops below 190C during active printing. Triggers warning tone, sets alarmed face, and displays diagnosis banner.
   - Progress Milestones: Evaluates layer completion at 25%, 50%, 75%, and 90%, formulating extrusion and cooling assessments.
   - Lifecycle Events: Triggers energetic celebration on print start/finish, or failure post-mortem on aborted prints.
2. PC Hardware Sentinel:
   - GPU Thermal Throttling Guard: Alerts with angry face if GPU exceeds 82C.
   - Late-Night Coding Watchdog: Triggers yawns and reminders to rest when intense compute occurs past 1:00 AM.
3. Music Critic:
   - Automatically formulates a 1-sentence critique matching the detected beat pattern whenever tracks change.

### Conversational Interface & Cortex CLI
Users can interact with the companion directly or manage the cognitive daemon via CLI:
- Quick Query: `python tools/talk_to_pet.py "How is my print doing?"` (supports `--url` validated as `http(s)://`, positive `--timeout`, `--json`, and `--no-fallback`) or double-click `tools/chat_with_stan.bat`.
- One-Shot Cortex Query: `python tools/pet_ai_cortex.py --ask How is my print doing?`
- Cortex Daemon & CLI Flags: `python tools/pet_ai_cortex.py` supports `--ip <esp32_ip>`, `--port` / `-p <port>` (default `8765`, validated `1–65535`), `--no-prewarm`, and `--check-config` (prints a sanitized JSON configuration summary without exposing API keys).
- Local Cortex HTTP API (`http://127.0.0.1:8765`): Exposes `GET /api/ai/status`, `GET`/`POST /api/ai/config`, `POST /api/ai/ask`, `POST /api/ai/test`, and `/esp/*` pass-through proxying with JSON/`Content-Length` validation and upstream HTTP status preservation.
- Physical Actuation: The AI morphs the companion face (`/api/pet/mood`), displays an ASCII-sanitized cyan banner on the 160x128 screen (`/api/notify`), and optionally speaks aloud via native Windows speech synthesis.

---

## REST API Reference

The ESP32 runs a multi-threaded HTTP server on port 80 with CORS and Private Network Access (`Access-Control-Allow-Private-Network: true`) headers enabled.

### Pet, Display Views, and Notifications
- `POST /api/pet/mood`: Force a mood or cure sickness.
  - Body: `{"mood": "happy", "seconds": 10}` or `{"mood": "treat"}` (Moods: `neutral`/`calm`/`idle`, `happy`, `wink`, `sleepy`, `sleeping`, `deep_sleep`, `yawn`, `surprised`, `angry`, `frustrated`, `sad`, `crying`, `sick`, `fever`, `cold`, `hot`, `excited`, `dancing`, `breakup`, `scared`, `thinking`, plus `treat`/`cure`)
- `GET /api/pet/mood`: Read live companion mood and sensory state.
  - Response: `{"mood": "neutral", "anger": 0, "music": false, "vibe": 1, "genre": "Auto", "vibe_style": 0, "sounds": 1, "night": false, "weather_c": 24.0, "sick": 0, "hour": "12:00"}`
- `GET` / `POST /api/screen` & `GET` / `POST /api/mode`: Query or switch active TFT view (`pet`, `printer`, `pc_hud`, `weather`, `ai`, `spotify`, `lyrics`, `image`, `clock`, `timer`, `menu`, `ledlist`, `about`), optionally persisting `default_screen` (`{"screen": "pet", "save_default": true}`).
- `POST /api/notify`: Show a timed banner overlay on the 160×128 TFT (`{"title": "Alert", "msg": "Print at 50%", "duration": 4000}`).

### Media, Album Art, and PC Telemetry
- `POST /api/spotify/now`: Push current playback metadata and beat vibe.
  - Body: `{"title": "Song Title", "artist": "Artist", "progress_ms": 42000, "duration_ms": 180000, "is_playing": true, "genre": "hip-hop", "bpm": 140, "vibe": 0.72}`
- `POST /api/spotify/cover`: Upload 160×128 JPEG cover art (cached to `/art.jpg` on MicroSD when mounted).
- `GET /api/spotify/token`, `POST /api/spotify/token`, `GET /api/spotify/login`, `GET` / `POST /api/spotify/callback`: Manage on-device Spotify OAuth pairing and persistent refresh tokens.
- `GET /api/spotify/testart?url=<image_url>`: Fetch and test on-device JPEG cover art decoding (`{"decoded": true|false}`).
- `POST /api/pc/stats` & `GET /api/pc/stats`: Push or inspect PC hardware monitor statistics and weather/beat context.
  - Body: `{"cpu": 24, "ram": 58, "ram_used": 9.3, "ram_total": 16.0, "disk": 64, "gpu": 42, "gpu_temp": 52.0, "net_down": 120.4, "net_up": 18.2, "temp": 26.5, "weather": "Clear", "city": "Kolkata", "vibe": 0.65, "bpm": 124, "beat": true, "genre": "EDM"}`

### Remote Display, Framebuffer, and Peripherals
- `GET /api/control/screen`: Fetch full 160×128 16-bit BMP framebuffer capture.
- `GET /api/control/screen_rle`: Stream run-length encoded (RLE) delta buffer for the web canvas mirror.
- `POST /api/control/button`: Inject virtual D-Pad / button events (`{"btn": "menu", "action": "click"}` — `btn`: `up`, `down`, `left`, `right`, `ok`/`select`, `back`, `home`, `menu`; `action`: `click`, `double`, `long`).
- `POST /api/display/image` & `POST /api/display/clear`: Push a custom JPEG/RGB565 image directly to RAM or clear back to telemetry.
- `POST /api/led/set`: Control Analog RGB LED mode (`"auto"`, `"off"`, `"rainbow"`, `"music"`, `"music_sync"`, or numeric `0–9`: `0=auto`, `1=off`, `2=rainbow`, `3=red`, `4=green`, `5=blue`, `6=white`, `7=amber`, `8=custom`, `9=music`), custom RGB (`{"r": 0, "g": 255, "b": 180}`), and `brightness` (10–100%, capped at `LED_MAX_BRIGHTNESS=200` PWM duty).
- `GET` / `POST /api/buzzer/mode` & `GET` / `POST /api/buzzer/test`: Configure buzzer mode (`0=Passive PWM`, `1=Active DC`, `2=Muted`) or trigger test patterns (`1`, `2`/`complete`, `click`, `alarm`/`siren`).

### System, Storage, and Settings
- `GET /api/status`: Return WiFi RSSI, IP, free heap, uptime, Bambu print state, thermals, LED/buzzer state, SD usage, `app_mode`, `theme_light`, `clock_12h`, `led_inverted`, `custom_image`, and `printer_ip`.
- `GET` / `POST /api/settings`: Read or update persisted device settings (`theme_light`, `clock_12h`, `buzzer_mode`, `brightness`, `led_override`, `led_inverted`, `siren_mode`, `pet_sounds`, `pet_music_vibe`, `pet_sick`, `pet_show_stats`, `pet_show_music`, `default_screen`; responses also include `current_screen` and `pc_hud_latched`).
- `GET` / `POST /api/ai/config`: Read or store NVIDIA NIM / Dahl Global model and endpoint settings in NVS.
- `GET /api/printer/ip` / `POST /api/printer/ip`: Query or override the discovered Bambu Lab printer LAN IP (`{"ip": "192.168.x.x"}`).
- `GET /api/fs/list`, `GET /api/fs/download`, `POST /api/fs/upload`, `POST /api/fs/delete`: Browse and manage MicroSD FAT32 files over HTTP (`POST /api/fs/upload` also streams `/art.jpg` and `/custom.jpg` directly into RAM even when no SD card is mounted).
- `POST /api/system/update` & `POST /api/system/reboot`: Multipart Web OTA flashing with live progress tracking (alongside `ArduinoOTA` on port `3232`) and remote reboot.

---

## Installation and Setup

For a full step-by-step wiring guide, display offset troubleshooting, and environment configuration, refer to the [Setup & Deployment Guide](docs/SETUP_GUIDE.md).

### 1. Build and Flash Firmware with PlatformIO
Clone the repository, create `src/secrets.h` from the example template, and compile the firmware:
```bash
git clone https://github.com/mxsourav/bambu-telemetry-dashboard.git
cd bambu-telemetry-dashboard
cp src/secrets.h.example src/secrets.h   # Windows CMD: copy src\secrets.h.example src\secrets.h
# Edit src/secrets.h with your 2.4 GHz Wi-Fi and Bambu printer LAN credentials
pio run
```
Connect your ESP32 via USB and flash:
```bash
pio run -t upload
```
*Note: To target a specific serial port, pass `--upload-port COM11`.*

### 2. Autonomous Companion Daemon (Zero-Command Master Launch)
Install host dependencies:
```bash
pip install winsdk psutil requests urllib3 soundcard numpy scipy pillow
```
Double-click `STAN_AUTONOMOUS_START.bat` in the repository root (or `start_all_autonomous.bat` to launch the silent background daemon without re-registering hotspot/autostart). This autonomously:
1. Verifies and turns on the Windows Mobile Hotspot (`192.168.137.1`).
2. Registers a silent Windows Startup task (`tools/start_sync_silent.vbs`) for boot persistence.
3. Launches the unified background daemon: WASAPI beat pattern analyzer, media sync, PC telemetry HUD, and NVIDIA AI Cortex.
4. Activates auto-sleep when you leave your desk (>5 min idle), and auto-wakes with a greeting upon return.

To chat with your desk companion at any time, run `TALK_TO_STAN.bat` or:
```bash
python tools/talk_to_pet.py "Your message here"
```
To stop all background processes:
```bash
STAN_STOP.bat
```
*(Or run `stop_all.bat` to terminate `pythonw.exe` background sync workers.)*

### 3. Localhost Admin Panel & Reverse Proxy
For a seamless, zero-config local dashboard experience without private network browser blocks:
```bash
START_ADMIN_PANEL.bat
```
This launches `tools/admin_server.py` (supporting `--port` `1–65535`, `--host`, `--ip`, `--candidates`, `--no-probe`, `--no-browser`, and `--no-pna`), which:
- Automatically probes and identifies the ESP32 IP on your subnet.
- Hosts the web dashboard at `http://localhost:3000/` and proxies `/esp/*` while preserving upstream HTTP status codes.
- Injects Private Network Access (PNA) and CORS headers so the browser can freely communicate with the ESP32.

### 4. Cloud Web PWA & Vercel Deployment
Deploy the visionOS web dashboard to Vercel:
```bash
npm i -g vercel
cd web
vercel --prod
```
When accessing the hosted app (`https://web-tau-five-60.vercel.app/`):
- Run `AUTO_SETUP_VERCEL.bat` to configure browser PNA policies and launch Chrome/Edge/Brave with `--unsafely-treat-insecure-origin-as-secure` flags (or run `python tools/setup_vercel_pna.py --ip 192.168.137.35`, supporting `--dry-run`, `--skip-ping`, and URL scheme normalization).
- Alternatively, open `chrome://flags` -> enable **Insecure origins treated as secure** -> add your ESP32 IP (`http://192.168.137.35`).

### 5. Render 24/7 Cloud Backend Gateway
Deploy the Python FastAPI backend to Render using Blueprint:
1. In [Render Dashboard](https://dashboard.render.com/), select **New +** -> **Blueprint**.
2. Connect `bambu-telemetry-dashboard` (Render reads `backend/render.yaml`).
3. Set environment variables: `NVIDIA_API_KEY`, `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` (optional overrides: `NVIDIA_MODEL`, `NVIDIA_BASE_URL`).
4. The service will be live at `https://stan-desk-station-backend.onrender.com` (or run locally with `uvicorn backend.main:app --reload`).

### 6. Spotify Integration & Token Pairing
To authenticate Spotify for permanent headless playback tracking:
```bash
Pair_Spotify_Permanent.bat
```
Follow the browser authorization prompt; OAuth credentials will be cached in `.spotify_cache.json`.

### 7. Automated Testing & Verification Suite
STΔN studio includes an automated verification runner to test backend API endpoints, music classification rules, asset generation pipelines, and CLI argument parsers:
```bash
# Install developer requirements
pip install -r requirements-dev.txt

# Run automated test suite (supports --list, -k/--filter, -p/--pattern, -f/--failfast, -q/--quiet)
python run_tests.py
python run_tests.py --list
python run_tests.py --filter talk_to_pet --failfast
```
This runs 68 unit tests (16 backend API tests and 52 developer tool tests) and validates that embedded headers (`src/web_ui.h` and `src/pwa_assets.h`) remain synchronized with source assets (`web/`).

---

## License

This project is open-source under the MIT License.
