# STΔN studio. Web PWA Control Platform

[![PWA](https://img.shields.io/badge/PWA-visionOS%20Dark-6366f1.svg?style=flat-square)](https://web-tau-five-60.vercel.app/)
[![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000.svg?style=flat-square&logo=vercel)](https://vercel.com/)

A visionOS-inspired dark mode Progressive Web App (PWA) for controlling the ESP32 STΔN studio Desk Companion, Bambu Lab 3D Printer Monitor, PC Hardware HUD, Spotify Visualizer, and AI Cognitive Cortex.

## Dashboard Tabs & Features
- **Remote**:
  - **1.8" ST7735 Live Display Mirror**: 160×128 pixel-by-pixel canvas mirror streamed with lightweight RLE delta compression (`/api/control/screen_rle`).
  - **Virtual D-Pad & Navigation**: Menu, Select/OK, Back, Home, and directional controls mirrored in the browser.
  - **Display Screen Tool Switcher**: Switch between `pet`, `printer`, `pc_hud`, `weather`, `ai`, `spotify`, `lyrics`, `image`, `clock`, `timer`, and `about` (`/api/screen`).
  - **Desk Pet Controls**: Toggle `pet_sounds`, `pet_music_vibe`, and health state (`Healthy`, `Sick`, `Fever`), or trigger mood overrides (`yawn`, `sleeping`, `deep_sleep`, `angry`, `sad`, `crying`, `dancing`, `excited`, `treat`).
- **Lighting**:
  - **Interactive Color Wheel & RGB Sliders**: Mouse and touch-draggable hue/saturation wheel with live crosshairs and brightness control.
  - **LED Presets & Music Sync**: Instant toggle for Auto, Rainbow, Red, Green, Blue, White, Amber, Music Sync beat mode, and OFF (`/api/led/set`).
- **Spotify**:
  - **On-Device OAuth Pairing**: Pair Spotify directly on the ESP32 (`/api/spotify/login`, `/api/spotify/callback`) or paste a persistent refresh token (`/api/spotify/token`).
- **Storage**:
  - **MicroSD FAT File Explorer**: Browse, download, delete, and upload files over Wi-Fi (`/api/fs/*`).
  - **Custom Screen Image Pusher**: Upload and crop images to 160×128 and push directly to RAM or SD (`/api/display/image`).
- **Firmware**:
  - **Wireless Web OTA Flasher**: Flash compiled `.bin` firmware builds over the air with live progress percentage (`/api/system/update`).
- **AI Brain**:
  - **Cortex Configuration**: Configure NVIDIA NIM and Dahl Global API keys, models, and endpoints stored in ESP32 NVS (`/api/ai/config`).

## Deploying to Vercel

### Option 1: Vercel CLI
```bash
npm i -g vercel
cd web
vercel
```

### Option 2: GitHub
1. Push this repository to GitHub.
2. In Vercel, click **Add New Project** and select this repo.
3. Set the **Root Directory** to `web`.
4. Click **Deploy**.

## Linking to your ESP32 & PNA Setup
- **Local Reverse Proxy (Zero Browser Blocks)**: Run `START_ADMIN_PANEL.bat` (or `python tools/admin_server.py`) from the repository root to serve the UI on `http://localhost:3000/` with automatic ESP32 IP probing and Private Network Access (PNA) headers.
- **Vercel PNA Browser Setup**: When using the HTTPS deployment on `*.vercel.app`, run `AUTO_SETUP_VERCEL.bat` (or `python tools/setup_vercel_pna.py --ip <esp32_ip>`) to permit private network requests in Chrome, Edge, and Brave.
- **Default IP**: Auto-fills to `192.168.137.140` (with candidate probing across `192.168.137.35`, `192.168.0.154`, and localhost Admin Server auto-discovery).
- **Query Parameter**: Open `https://your-app.vercel.app/?ip=192.168.x.x` to connect directly to any ESP32 IP.
- **Manual Change**: Click the connection pill in the top right to change the target IP at any time (persists in `localStorage`).
- **Embedded Firmware Sync**: After editing `web/index.html` or PWA icons, run `python tools/build_web_ui_header.py` and `python tools/gen_pwa_header.py` to keep `src/web_ui.h` and `src/pwa_assets.h` synchronized.
