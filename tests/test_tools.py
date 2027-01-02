"""
Unit tests for STΔN studio developer tools and utility scripts.
"""

import os
import sys
import tempfile
import unittest

# Ensure tools directory is accessible
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from admin_server import build_parser as build_admin_parser, probe_esp_ip
from build_web_ui_header import build_web_ui_header
from gen_pwa_header import generate_pwa_header
from create_delta_icons import generate_icons
from test_push_image import create_rgb565_buffer, build_multipart_payload
from pet_ai_cortex import load_config, DEFAULT_CONFIG
from audio_beat_analyzer import SAMPLE_RATE, BLOCK_SIZE, HOP_SIZE
from render_doc_images import render_all


class ToolsTestCase(unittest.TestCase):
    def test_admin_server_parser_defaults(self):
        parser = build_admin_parser()
        args = parser.parse_args([])
        self.assertEqual(args.port, 3000)
        self.assertEqual(args.host, "0.0.0.0")
        self.assertIsNone(args.ip)
        self.assertFalse(args.no_browser)
        self.assertFalse(args.no_pna)

    def test_admin_server_parser_custom_args(self):
        parser = build_admin_parser()
        args = parser.parse_args(["--port", "8080", "--ip", "192.168.1.100", "--no-browser", "--no-pna"])
        self.assertEqual(args.port, 8080)
        self.assertEqual(args.ip, "192.168.1.100")
        self.assertTrue(args.no_browser)
        self.assertTrue(args.no_pna)

    def test_build_web_ui_header_check(self):
        # Checks that the current src/web_ui.h matches web/index.html
        is_synced = build_web_ui_header(check_only=True)
        self.assertTrue(is_synced, "src/web_ui.h should be synced with web/index.html")

    def test_gen_pwa_header_dry_run(self):
        # Validates PWA assets in web/ without overwriting src/pwa_assets.h
        res = generate_pwa_header(dry_run=True)
        self.assertTrue(res)

    def test_gen_pwa_header_check_mode(self):
        from gen_pwa_header import main as gen_pwa_main

        self.assertTrue(generate_pwa_header(check_only=True))
        self.assertEqual(gen_pwa_main(["--check"]), 0)

        with tempfile.NamedTemporaryFile("w", suffix=".h", delete=False, encoding="utf-8") as tf:
            tf.write("// stale header\n")
            stale_path = tf.name
        try:
            self.assertFalse(generate_pwa_header(output_path=stale_path, check_only=True))
            self.assertEqual(gen_pwa_main(["--check", "--output", stale_path]), 1)
        finally:
            if os.path.exists(stale_path):
                os.unlink(stale_path)

    def test_create_delta_icons_temporary(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            generated_files = generate_icons(output_dir=tmp_dir)
            self.assertEqual(len(generated_files), 6)
            for fpath in generated_files:
                self.assertTrue(os.path.isfile(fpath), f"File {fpath} was not created")
                self.assertGreater(os.path.getsize(fpath), 0)

    def test_rgb565_buffer_dimensions_and_colors(self):
        # 160 x 128 at 2 bytes per pixel = 40,960 bytes
        expected_len = 160 * 128 * 2

        red_buf = create_rgb565_buffer("red")
        self.assertEqual(len(red_buf), expected_len)
        self.assertEqual(red_buf[0], 0xF8)
        self.assertEqual(red_buf[1], 0x00)

        green_buf = create_rgb565_buffer("green")
        self.assertEqual(len(green_buf), expected_len)
        self.assertEqual(green_buf[0], 0x07)
        self.assertEqual(green_buf[1], 0xE0)

        blue_buf = create_rgb565_buffer("blue")
        self.assertEqual(len(blue_buf), expected_len)
        self.assertEqual(blue_buf[0], 0x00)
        self.assertEqual(blue_buf[1], 0x1F)

        grad_buf = create_rgb565_buffer("gradient")
        self.assertEqual(len(grad_buf), expected_len)

        for color_name, expected_pair in [
            ("white", (0xFF, 0xFF)),
            ("black", (0x00, 0x00)),
            ("cyan", (0x07, 0xFF)),
            ("yellow", (0xFF, 0xE0)),
            ("magenta", (0xF8, 0x1F)),
        ]:
            buf = create_rgb565_buffer(color_name)
            self.assertEqual(len(buf), expected_len)
            self.assertEqual((buf[0], buf[1]), expected_pair)

        with self.assertRaises(ValueError):
            create_rgb565_buffer("unknown_color")
        with self.assertRaises(ValueError):
            create_rgb565_buffer("red", width=0, height=128)

    def test_multipart_payload_structure(self):
        buf = bytearray(32)
        default_payload, default_boundary = build_multipart_payload(buf)
        default_boundary.encode("ascii")
        self.assertIn(default_boundary.encode("ascii"), default_payload)

        payload, boundary = build_multipart_payload(buf, boundary="TEST_BOUNDARY_XYZ")
        self.assertIn(b"--TEST_BOUNDARY_XYZ", payload)
        self.assertIn(b'name="file"; filename="screen.bin"', payload)
        self.assertIn(b"Content-Type: application/octet-stream", payload)
        self.assertTrue(payload.endswith(b"--TEST_BOUNDARY_XYZ--\r\n"))

        with self.assertRaises(ValueError):
            build_multipart_payload(buf, boundary="non-ascii-\u0394")
        with self.assertRaises(ValueError):
            build_multipart_payload(buf, boundary="")

    def test_test_push_image_parser_and_dry_run_cli(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from tools.test_push_image import build_parser, main as push_image_main, DEFAULT_IP

        defaults = build_parser().parse_args([])
        self.assertEqual(defaults.ip, DEFAULT_IP)
        self.assertEqual(defaults.port, 80)
        self.assertEqual(defaults.color, "gradient")
        self.assertEqual(defaults.timeout, 5.0)
        self.assertFalse(defaults.dry_run)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = push_image_main(["--ip", "127.0.0.1", "--port", "8080", "--color", "cyan", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("http://127.0.0.1:8080/api/display/image", buf.getvalue())
        self.assertIn("--dry-run active", buf.getvalue())

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_err = push_image_main(["--port", "70000", "--dry-run"])
        self.assertEqual(rc_err, 2)
        self.assertIn("Port must be between 1 and 65535", err_buf.getvalue())

    def test_admin_server_probe_esp_ip_fallback(self):
        ip = probe_esp_ip(candidates=["127.0.0.1:9999", "10.255.255.1"])
        self.assertIsInstance(ip, str)
        self.assertEqual(len(ip.split(".")), 4)

    def test_pet_ai_cortex_config_structure(self):
        cfg = load_config()
        self.assertIn("nvidia_base_url", cfg)
        self.assertIn("primary_reflex_model", cfg)
        self.assertIn("idle_sleep_seconds", cfg)
        self.assertIn("thought_interval_seconds", cfg)
        self.assertGreater(cfg["idle_sleep_seconds"], 0)

    def test_audio_beat_analyzer_constants(self):
        self.assertEqual(SAMPLE_RATE, 44100)
        self.assertEqual(BLOCK_SIZE, 2048)
        self.assertEqual(HOP_SIZE, 1024)
        self.assertGreater(BLOCK_SIZE, HOP_SIZE)

    def test_render_doc_images_temporary_dir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            render_all(out_dir=tmp_dir)
            expected_images = [
                "bambu_printer_telemetry.png",
                "desk_pet_crying.png",
                "desk_pet_dancing.png",
                "desk_pet_neutral.png",
                "desk_pet_angry.png",
                "desk_pet_calm.png",
                "pc_hardware_hud.png",
                "spotify_media_sync.png"
            ]
            for img_name in expected_images:
                fpath = os.path.join(tmp_dir, img_name)
                self.assertTrue(os.path.isfile(fpath), f"{img_name} should exist in output dir")
                self.assertGreater(os.path.getsize(fpath), 0)

    def test_talk_to_pet_parser_defaults(self):
        from tools.talk_to_pet import build_parser, DEFAULT_API_URL, DEFAULT_TIMEOUT
        args = build_parser().parse_args([])
        self.assertEqual(args.prompt, [])
        self.assertEqual(args.url, DEFAULT_API_URL)
        self.assertEqual(args.timeout, DEFAULT_TIMEOUT)

    def test_talk_to_pet_parser_custom_args(self):
        from tools.talk_to_pet import build_parser
        args = build_parser().parse_args(["--url", "http://127.0.0.1:9000/ask", "--timeout", "5.5", "hello", "stan"])
        self.assertEqual(args.prompt, ["hello", "stan"])
        self.assertEqual(args.url, "http://127.0.0.1:9000/ask")
        self.assertEqual(args.timeout, 5.5)

    def test_setup_vercel_pna_parser_and_patterns(self):
        from tools.setup_vercel_pna import build_parser, build_patterns, DEFAULT_TARGET_IP
        args = build_parser().parse_args(["--ip", "192.168.1.42", "--dry-run", "--skip-ping"])
        self.assertEqual(args.ip, "192.168.1.42")
        self.assertTrue(args.dry_run)
        self.assertTrue(args.skip_ping)
        patterns = build_patterns(args.ip)
        self.assertIn("http://192.168.1.42", patterns)
        self.assertIn("http://192.168.1.42:80", patterns)
        self.assertIn("http://" + DEFAULT_TARGET_IP, build_patterns())

    def test_setup_vercel_pna_dry_run_no_registry_writes(self):
        from tools.setup_vercel_pna import apply_browser_policies
        self.assertEqual(apply_browser_policies(target_ip="192.168.1.42", dry_run=True), 0)

    def test_spotify_auth_parser_defaults_and_custom_args(self):
        from tools.spotify_auth import build_parser, DEFAULT_DEVICE_IP, REDIRECT_URI, DEFAULT_TIMEOUT
        defaults = build_parser().parse_args([])
        self.assertEqual(defaults.ip, DEFAULT_DEVICE_IP)
        self.assertEqual(defaults.redirect_uri, REDIRECT_URI)
        self.assertEqual(defaults.timeout, DEFAULT_TIMEOUT)
        self.assertFalse(defaults.url_only)
        self.assertIsNone(defaults.code)

        custom = build_parser().parse_args([
            "--ip", "192.168.137.35",
            "--redirect-uri", "http://127.0.0.1:8888/callback",
            "--code", "AQ_TEST_CODE",
            "--url-only",
            "--timeout", "7.5",
        ])
        self.assertEqual(custom.ip, "192.168.137.35")
        self.assertEqual(custom.redirect_uri, "http://127.0.0.1:8888/callback")
        self.assertEqual(custom.code, "AQ_TEST_CODE")
        self.assertTrue(custom.url_only)
        self.assertEqual(custom.timeout, 7.5)

    def test_spotify_auth_build_url_and_extract_code(self):
        from tools.spotify_auth import build_auth_url, extract_auth_code
        url = build_auth_url(client_id="cid123", redirect_uri="https://example.com/cb", scopes="scope1 scope2")
        self.assertIn("https://accounts.spotify.com/authorize?", url)
        self.assertIn("client_id=cid123", url)
        self.assertIn("response_type=code", url)

        self.assertEqual(
            extract_auth_code("https://web-tau-five-60.vercel.app/?code=AQ123_xyz&state=abc"),
            "AQ123_xyz",
        )
        self.assertEqual(extract_auth_code("  AQ_RAW_CODE  "), "AQ_RAW_CODE")
        self.assertIsNone(extract_auth_code("https://web-tau-five-60.vercel.app/?error=access_denied"))
        self.assertIsNone(extract_auth_code("   "))

    def test_spotify_auth_url_only_cli(self):
        import io
        from contextlib import redirect_stdout
        from tools.spotify_auth import main as spotify_auth_main

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = spotify_auth_main(["--url-only", "--redirect-uri", "http://127.0.0.1:8888/callback"])
        self.assertEqual(rc, 0)
        self.assertIn("https://accounts.spotify.com/authorize?", buf.getvalue())
        self.assertIn("127.0.0.1%3A8888%2Fcallback", buf.getvalue())

    def test_audio_beat_analyzer_parser_defaults_and_custom_args(self):
        from tools.audio_beat_analyzer import build_parser

        defaults = build_parser().parse_args([])
        self.assertIsNone(defaults.target_ip)
        self.assertIsNone(defaults.ip_flag)
        self.assertFalse(defaults.no_standalone)
        self.assertFalse(defaults.no_dashboard)

        custom = build_parser().parse_args(["--ip", "192.168.137.140", "--no-standalone", "--no-dashboard"])
        self.assertEqual(custom.ip_flag, "192.168.137.140")
        self.assertTrue(custom.no_standalone)
        self.assertTrue(custom.no_dashboard)

    def test_audio_beat_analyzer_process_frame_silence_and_sub_bass(self):
        import numpy as np
        from tools.audio_beat_analyzer import BeatPatternAnalyzer, SAMPLE_RATE, BLOCK_SIZE

        analyzer = BeatPatternAnalyzer(esp_ip="127.0.0.1", standalone=False)
        silence = np.zeros(BLOCK_SIZE, dtype=np.float32)
        analyzer.process_frame(silence)
        analyzer.last_active_time = 0.0
        analyzer.process_frame(silence)
        self.assertFalse(analyzer.is_playing)
        self.assertEqual(analyzer.current_energy, 0.0)

        t = np.arange(BLOCK_SIZE, dtype=np.float32) / SAMPLE_RATE
        sub_bass_wave = 0.6 * np.sin(2.0 * np.pi * 60.0 * t)
        analyzer.process_frame(sub_bass_wave)
        self.assertTrue(analyzer.is_playing)
        self.assertGreater(analyzer.current_energy, 0.2)
        self.assertGreater(analyzer.sub_bass_ratio, 1.0)

    def test_audio_beat_analyzer_estimate_tempo_and_genre_active(self):
        import numpy as np
        from tools.audio_beat_analyzer import BeatPatternAnalyzer, SAMPLE_RATE, BLOCK_SIZE, HOP_SIZE

        analyzer = BeatPatternAnalyzer(esp_ip="127.0.0.1", standalone=False)
        t = np.arange(BLOCK_SIZE, dtype=np.float32) / SAMPLE_RATE
        kick = 0.7 * np.sin(2.0 * np.pi * 65.0 * t)
        quiet_pad = 0.02 * np.sin(2.0 * np.pi * 300.0 * t)
        # ~125 BPM at ~43.066 fps -> beat every ~21 hop frames
        for frame_idx in range(analyzer.history_len):
            frame = kick if (frame_idx % 21 == 0) else quiet_pad
            analyzer.process_frame(frame)
        analyzer.estimate_tempo_and_genre()
        self.assertGreater(analyzer.detected_bpm, 0.0)
        self.assertIn(analyzer.vibe_style, (0, 1, 2, 3, 4, 5))

    def test_pet_ai_cortex_parser_defaults_and_custom_args(self):
        from tools.pet_ai_cortex import build_parser, DEFAULT_HTTP_PORT

        defaults = build_parser().parse_args([])
        self.assertIsNone(defaults.ip)
        self.assertEqual(defaults.port, DEFAULT_HTTP_PORT)
        self.assertIsNone(defaults.ask)
        self.assertFalse(defaults.no_prewarm)
        self.assertFalse(defaults.check_config)

        custom = build_parser().parse_args([
            "--ip", "192.168.137.42",
            "--port", "8877",
            "--no-prewarm",
            "--check-config",
            "--ask", "check", "printer", "status",
        ])
        self.assertEqual(custom.ip, "192.168.137.42")
        self.assertEqual(custom.port, 8877)
        self.assertTrue(custom.no_prewarm)
        self.assertTrue(custom.check_config)
        self.assertEqual(custom.ask, ["check", "printer", "status"])

    def test_pet_ai_cortex_sanitize_and_extract_json(self):
        from tools.pet_ai_cortex import sanitize_display_text, extract_json_object

        cleaned = sanitize_display_text("  STAN \u2014 Online \u2605 \U0001f680  ")
        self.assertEqual(cleaned, "STAN - Online")
        self.assertEqual(sanitize_display_text("A \u2013 B"), "A - B")

        parsed = extract_json_object('```json\n{"mood": "happy", "reply": "All good"}\n```')
        self.assertEqual(parsed, {"mood": "happy", "reply": "All good"})
        self.assertIsNone(extract_json_object("no json here"))
        self.assertIsNone(extract_json_object(""))

    def test_pet_ai_cortex_offline_reflex_genre_and_check_config(self):
        import io
        import json
        from contextlib import redirect_stdout
        from tools.pet_ai_cortex import PetAICortex, main as cortex_main

        cortex = PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        cortex.cfg["nvidia_api_key"] = ""
        cortex.cfg["dahl_api_key"] = ""

        resp = cortex.generate_response("How is the print?")
        self.assertEqual(resp["_provider"], "local_reflex")
        self.assertEqual(resp["mood"], "calm")
        self.assertEqual(cortex.classify_song_genre("Aleemrk", "Cold Hours"), "Ballad")
        self.assertEqual(cortex.classify_song_genre("Aleemrk", "Advice"), "Hip-Hop/Rap")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cortex_main(["--check-config", "--ip", "127.0.0.1", "--port", "9090"])
        self.assertEqual(rc, 0)
        summary = json.loads(buf.getvalue())
        self.assertEqual(summary["esp_ip"], "127.0.0.1")
        self.assertEqual(summary["port"], 9090)
        self.assertNotIn("nvidia_api_key", summary)
        self.assertIn("nvidia_key_configured", summary)

    def test_spotify_desk_sync_parser_defaults_and_custom_args(self):
        from tools.spotify_desk_sync import build_parser

        defaults = build_parser().parse_args([])
        self.assertIsNone(defaults.ip)
        self.assertFalse(defaults.no_audio)
        self.assertFalse(defaults.no_ai)
        self.assertFalse(defaults.no_telemetry)
        self.assertIsNone(defaults.classify)
        self.assertFalse(defaults.check_config)

        custom = build_parser().parse_args([
            "--ip", "192.168.137.55",
            "--no-audio",
            "--no-ai",
            "--no-telemetry",
            "--check-config",
            "--classify", "Aleemrk", "Cold Hours",
        ])
        self.assertEqual(custom.ip, "192.168.137.55")
        self.assertTrue(custom.no_audio)
        self.assertTrue(custom.no_ai)
        self.assertTrue(custom.no_telemetry)
        self.assertTrue(custom.check_config)
        self.assertEqual(custom.classify, ["Aleemrk", "Cold Hours"])

    def test_spotify_desk_sync_classify_clean_and_led_colors(self):
        from tools.spotify_desk_sync import (
            clean_music_meta,
            classify_track_genre,
            get_genre_led_color,
            track_energy,
        )

        self.assertEqual(clean_music_meta("Spotify", "Waiting for music..."), ("", "", ""))

        artist, title, genre = clean_music_meta("YouTube", "Linkin Park - Numb (Official Video) | Warner Records")
        self.assertEqual(artist, "Linkin Park")
        self.assertEqual(title, "Numb")
        self.assertEqual(genre, "Rock")

        self.assertEqual(classify_track_genre("Aleemrk", "Cold Hours"), "Ballad")
        self.assertEqual(classify_track_genre("Aleemrk", "Advice"), "Hip-Hop/Rap")
        self.assertEqual(classify_track_genre("DJ Snake", "Taki Taki (Remix)"), "EDM")
        self.assertEqual(classify_track_genre("Lofi Girl", "Study Beats"), "Lofi")

        self.assertEqual(get_genre_led_color("Ballad"), (20, 70, 255))
        self.assertEqual(get_genre_led_color("Rock"), (255, 20, 20))
        self.assertEqual(get_genre_led_color("EDM"), (240, 30, 200))
        self.assertEqual(get_genre_led_color("Hip-Hop/Rap"), (140, 30, 255))
        self.assertEqual(get_genre_led_color("Lofi"), (255, 120, 35))
        self.assertEqual(get_genre_led_color("Pop"), (255, 180, 35))

        energy = track_energy("Linkin Park", "Numb")
        self.assertGreaterEqual(energy, 0.3)
        self.assertLessEqual(energy, 0.9)

    def test_spotify_desk_sync_parse_media_line_and_smart_art(self):
        from PIL import Image
        from tools.spotify_desk_sync import parse_media_line, process_smart_art, extract_vibrant_rgb

        self.assertIsNone(parse_media_line(""))
        self.assertIsNone(parse_media_line("IDLE"))
        self.assertIsNone(parse_media_line("MALFORMED"))

        parsed = parse_media_line("THUMB::PLAY::MC Stan::::Ek Din Pyaar::::12500.4::::180000")
        self.assertEqual(parsed, {
            "has_thumb": True,
            "is_playing": True,
            "raw_artist": "MC Stan",
            "raw_title": "Ek Din Pyaar",
            "pos_ms": 12500,
            "dur_ms": 180000,
        })

        paused = parse_media_line("NONE::PAUSE::Adele::::Hello::::bad_pos::bad_dur")
        self.assertFalse(paused["has_thumb"])
        self.assertFalse(paused["is_playing"])
        self.assertEqual(paused["pos_ms"], 0)
        self.assertEqual(paused["dur_ms"], 0)

        for size in [(320, 180), (200, 200), (120, 240)]:
            img = Image.new("RGB", size, (40, 180, 220))
            fitted = process_smart_art(img)
            self.assertEqual(fitted.size, (160, 128))

        rgb = extract_vibrant_rgb(Image.new("RGB", (64, 64), (220, 40, 60)))
        self.assertEqual(len(rgb), 3)

    def test_spotify_desk_sync_cli_check_config_and_classify(self):
        import io
        import json
        from contextlib import redirect_stdout
        from tools.spotify_desk_sync import main as desk_sync_main

        cfg_buf = io.StringIO()
        with redirect_stdout(cfg_buf):
            rc = desk_sync_main(["--check-config", "--ip", "127.0.0.1", "--no-audio", "--no-ai", "--no-telemetry"])
        self.assertEqual(rc, 0)
        cfg = json.loads(cfg_buf.getvalue())
        self.assertEqual(cfg["device_ip"], "127.0.0.1")
        self.assertFalse(cfg["audio_enabled"])
        self.assertFalse(cfg["ai_enabled"])
        self.assertFalse(cfg["telemetry_enabled"])
        self.assertTrue(cfg["ps_script_exists"])

        cls_buf = io.StringIO()
        with redirect_stdout(cls_buf):
            rc = desk_sync_main(["--classify", "Aleemrk", "Cold Hours (Official Audio)"])
        self.assertEqual(rc, 0)
        cls = json.loads(cls_buf.getvalue())
        self.assertEqual(cls["artist"], "Aleemrk")
        self.assertEqual(cls["title"], "Cold Hours")
        self.assertEqual(cls["genre"], "Ballad")
        self.assertEqual(cls["led_rgb"], [20, 70, 255])

    def test_admin_server_http_endpoints_and_proxy_guards(self):
        import json
        import threading
        import http.client
        import admin_server

        orig_ip = admin_server.g_target_ip
        admin_server.g_target_ip = "127.0.0.1:1"

        class QuietHandler(admin_server.AdminRequestHandler):
            def log_message(self, format, *args):
                pass

        srv = admin_server.ThreadedHTTPServer(("127.0.0.1", 0), QuietHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            port = srv.server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)

            conn.request("GET", "/api/device/ip")
            r1 = conn.getresponse()
            body1 = json.loads(r1.read().decode("utf-8"))
            self.assertEqual(r1.status, 200)
            self.assertEqual(r1.getheader("Access-Control-Allow-Private-Network"), "true")
            self.assertEqual(body1["device_ip"], "127.0.0.1:1")
            self.assertEqual(body1["status"], "online")

            conn.request("GET", "/esp/api/status")
            r2 = conn.getresponse()
            body2 = json.loads(r2.read().decode("utf-8"))
            self.assertEqual(r2.status, 502)
            self.assertIn("ESP32 unreachable", body2["error"])

            conn.request("POST", "/esp/api/pet/mood", body=b"", headers={"Content-Length": "bad"})
            r3 = conn.getresponse()
            body3 = json.loads(r3.read().decode("utf-8"))
            self.assertEqual(r3.status, 400)
            self.assertIn("Invalid Content-Length", body3["error"])
            conn.close()
        finally:
            admin_server.g_target_ip = orig_ip
            srv.shutdown()
            srv.server_close()
            t.join(timeout=2.0)

    def test_admin_server_proxy_preserves_http_error_and_port_validation(self):
        import io
        import json
        import threading
        import http.client
        from contextlib import redirect_stderr
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import admin_server

        class _UpstreamErrorHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({"error": "bad mood param"}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                pass

        class _QuietAdminHandler(admin_server.AdminRequestHandler):
            def log_message(self, format, *args):
                pass

        upstream = HTTPServer(("127.0.0.1", 0), _UpstreamErrorHandler)
        up_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        up_thread.start()

        orig_ip = admin_server.g_target_ip
        admin_server.g_target_ip = f"127.0.0.1:{upstream.server_address[1]}"
        srv = admin_server.ThreadedHTTPServer(("127.0.0.1", 0), _QuietAdminHandler)
        srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
        srv_thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            conn.request("GET", "/esp/api/pet/mood?bad=1")
            resp = conn.getresponse()
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(resp.status, 400)
            self.assertEqual(data, {"error": "bad mood param"})
            conn.close()
        finally:
            admin_server.g_target_ip = orig_ip
            srv.shutdown()
            srv.server_close()
            srv_thread.join(timeout=2.0)
            upstream.shutdown()
            upstream.server_close()
            up_thread.join(timeout=2.0)

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = admin_server.main(["--port", "70000", "--no-probe", "--no-browser", "--no-pna"])
        self.assertEqual(rc, 2)
        self.assertIn("Port must be between 1 and 65535", err_buf.getvalue())

    def test_pet_ai_cortex_http_api_guards_and_port_validation(self):
        import io
        import json
        import http.client
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import patch
        from tools.pet_ai_cortex import PetAICortex, main as cortex_main

        cortex = PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        with redirect_stdout(io.StringIO()):
            srv = cortex.start_http_api(port=0)
        try:
            port = srv.server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)

            conn.request("GET", "/api/ai/status")
            r_status = conn.getresponse()
            status_body = json.loads(r_status.read().decode("utf-8"))
            self.assertEqual(r_status.status, 200)
            self.assertEqual(status_body["status"], "online")

            conn.request("POST", "/api/ai/ask", body=b"{}", headers={"Content-Length": "nope"})
            r_bad_len = conn.getresponse()
            self.assertEqual(r_bad_len.status, 400)
            self.assertIn("Invalid Content-Length", json.loads(r_bad_len.read().decode("utf-8"))["error"])

            conn.request("POST", "/api/ai/ask", body=b"{not json", headers={"Content-Type": "application/json"})
            r_bad_json = conn.getresponse()
            self.assertEqual(r_bad_json.status, 400)
            self.assertIn("Invalid JSON", json.loads(r_bad_json.read().decode("utf-8"))["error"])

            with patch.object(cortex, "generate_response", return_value={"reply": "Nominal", "display_msg": "OK", "mood": "happy"}), \
                 patch.object(cortex, "actuate"):
                payload = json.dumps({"prompt": "Status?"}).encode("utf-8")
                conn.request("POST", "/api/ai/ask", body=payload, headers={"Content-Type": "application/json"})
                r_ok = conn.getresponse()
                self.assertEqual(r_ok.status, 200)
                self.assertEqual(json.loads(r_ok.read().decode("utf-8"))["reply"], "Nominal")

            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = cortex_main(["--port", "0", "--check-config"])
        self.assertEqual(rc, 2)
        self.assertIn("Port must be between 1 and 65535", err_buf.getvalue())

    def test_gen_pwa_header_dry_run_and_error_handling(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        import gen_pwa_header

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = gen_pwa_header.main(["--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("[DRY-RUN] Verified", buf.getvalue())

        err_missing = io.StringIO()
        with redirect_stderr(err_missing):
            rc_missing = gen_pwa_header.main(["--web-dir", os.path.join(REPO_ROOT, "does_not_exist")])
        self.assertEqual(rc_missing, 1)
        self.assertIn("Required PWA asset not found", err_missing.getvalue())

        with tempfile.TemporaryDirectory() as tmp_dir:
            for fname, content in [
                ("manifest.json", "{bad json"),
                ("sw.js", "self.addEventListener('fetch', () => {});"),
                ("icon.svg", "<svg/>"),
                ("icon-192.png", "png"),
                ("icon-512.png", "png"),
            ]:
                with open(os.path.join(tmp_dir, fname), "w", encoding="utf-8") as f:
                    f.write(content)
            err_json = io.StringIO()
            with redirect_stderr(err_json):
                rc_json = gen_pwa_header.main(["--web-dir", tmp_dir, "--dry-run"])
            self.assertEqual(rc_json, 2)
            self.assertIn("Invalid JSON in manifest", err_json.getvalue())

    def test_spotify_auth_timeout_validation_and_http_error(self):
        import io
        import urllib.error
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import patch
        from tools import spotify_auth

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = spotify_auth.main(["--timeout", "0", "--url-only"])
        self.assertEqual(rc, 2)
        self.assertIn("Timeout must be positive", err_buf.getvalue())

        http_err = urllib.error.HTTPError(
            "https://accounts.spotify.com/api/token",
            400,
            "Bad Request",
            None,
            io.BytesIO(b'{"error":"invalid_grant"}'),
        )
        out_buf = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=http_err):
            with redirect_stdout(out_buf):
                ok = spotify_auth.exchange_code("bad_code")
        self.assertFalse(ok)
        self.assertIn("HTTP 400", out_buf.getvalue())
        self.assertIn("invalid_grant", out_buf.getvalue())

    def test_setup_vercel_pna_cli_exit_codes(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from tools import setup_vercel_pna

        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            rc_ok = setup_vercel_pna.main(["--ip", "192.168.1.42", "--dry-run", "--skip-ping"])
        self.assertEqual(rc_ok, 0)
        self.assertIn("192.168.1.42", out_buf.getvalue())

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_bad = setup_vercel_pna.main(["--ip", "   ", "--dry-run", "--skip-ping"])
        self.assertEqual(rc_bad, 2)
        self.assertIn("Target IP address must be non-empty", err_buf.getvalue())

    def test_render_doc_images_cli_and_repo_out_dir(self):
        import io
        from contextlib import redirect_stdout
        import render_doc_images

        expected_out = os.path.join(REPO_ROOT, "docs", "images")
        self.assertEqual(os.path.normpath(render_doc_images.OUT_DIR), os.path.normpath(expected_out))

        with tempfile.TemporaryDirectory() as tmp_dir:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = render_doc_images.main(["--out-dir", tmp_dir, "--only", "bambu", "spotify"])
            self.assertEqual(rc, 0)
            self.assertEqual(sorted(os.listdir(tmp_dir)), [
                "bambu_printer_telemetry.png",
                "spotify_media_sync.png",
            ])
            self.assertIn("All 2 documentation visuals generated", buf.getvalue())

        with self.assertRaises(ValueError):
            render_doc_images.render_all(out_dir=tempfile.gettempdir(), only=["unknown_card"])

    def test_build_web_ui_header_cli_generate_check_and_dry_run(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        import build_web_ui_header as builder

        with tempfile.TemporaryDirectory() as tmp_dir:
            html_path = os.path.join(tmp_dir, "index.html")
            header_path = os.path.join(tmp_dir, "web_ui.h")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write("<html><body><h1>STAN</h1></body></html>")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_dry = builder.main(["--input", html_path, "--output", header_path, "--dry-run"])
            self.assertEqual(rc_dry, 0)
            self.assertFalse(os.path.exists(header_path))
            self.assertIn("[DRY-RUN]", buf.getvalue())

            with redirect_stdout(io.StringIO()):
                rc_gen = builder.main(["--input", html_path, "--output", header_path])
            self.assertEqual(rc_gen, 0)
            self.assertTrue(os.path.isfile(header_path))
            with open(header_path, "r", encoding="utf-8") as f:
                generated = f.read()
            self.assertIn("WEB_UI_GZ[] PROGMEM", generated)

            with redirect_stdout(io.StringIO()):
                self.assertEqual(builder.main(["--input", html_path, "--output", header_path, "--check"]), 0)

            with open(header_path, "w", encoding="utf-8") as f:
                f.write("// stale\n")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(builder.main(["--input", html_path, "--output", header_path, "--check"]), 1)

            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc_missing = builder.main(["--input", os.path.join(tmp_dir, "missing.html")])
            self.assertEqual(rc_missing, 1)
            self.assertIn("Input HTML file not found", err_buf.getvalue())

    def test_create_delta_icons_cli_main(self):
        import io
        from contextlib import redirect_stdout
        import create_delta_icons

        args = create_delta_icons.build_parser().parse_args([])
        self.assertEqual(os.path.normpath(args.output_dir), os.path.normpath(create_delta_icons.DEFAULT_WEB_DIR))

        with tempfile.TemporaryDirectory() as tmp_dir:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = create_delta_icons.main(["--output-dir", tmp_dir])
            self.assertEqual(rc, 0)
            self.assertIn("icon-delta.svg", os.listdir(tmp_dir))
            self.assertIn("icon-512.png", os.listdir(tmp_dir))

    def test_update_web_ui_import_safe_idempotent_and_dry_run(self):
        import io
        from contextlib import redirect_stdout
        import tools.update_web_ui as uwi

        sample = (
            '<!DOCTYPE html><html><head>'
            '<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">'
            '</head><body>\n'
            '  <!-- Header -->\n'
            '  <div class="header">\n'
            '    <div class="brand">STΔN <span>studio.</span></div>\n'
            '    <div class="badge" onclick="openIpModal()">\n'
            '      <div class="dot" id="cDot"></div>\n'
            '      <span id="cIp">192.168.0.154</span>\n'
            '    </div>\n'
            '  </div>\n'
            '<button>🚨 Siren</button><button>🤒 Sick</button>\n'
            '<script>\npollStatus();\n</script></body></html>'
        )
        once = uwi.transform_web_ui_html(sample)
        twice = uwi.transform_web_ui_html(once)
        self.assertEqual(once, twice)
        self.assertIn('id="pwaInstallBtn"', once)
        self.assertIn("navigator.serviceWorker.register", once)
        self.assertNotIn("🚨", once)
        self.assertNotIn("🤒", once)

        with tempfile.TemporaryDirectory() as tmp_dir:
            html_path = os.path.join(tmp_dir, "index.html")
            hdr_path = os.path.join(tmp_dir, "web_ui.h")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(sample)

            with redirect_stdout(io.StringIO()):
                rc_dry = uwi.main(["--input", html_path, "--output-header", hdr_path, "--rebuild-header", "--dry-run"])
            self.assertEqual(rc_dry, 0)
            with open(html_path, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), sample)
            self.assertFalse(os.path.exists(hdr_path))

            with redirect_stdout(io.StringIO()):
                rc_apply = uwi.main(["--input", html_path, "--output-header", hdr_path, "--rebuild-header"])
            self.assertEqual(rc_apply, 0)
            with open(html_path, "r", encoding="utf-8") as f:
                self.assertIn('id="pwaInstallBtn"', f.read())
            self.assertTrue(os.path.isfile(hdr_path))

    def test_talk_to_pet_query_and_cli_json_no_fallback(self):
        import io
        import json
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import patch
        from tools import talk_to_pet

        class _FakeResp:
            def __init__(self, payload):
                self._payload = payload

            def read(self):
                return json.dumps(self._payload).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        with patch("urllib.request.urlopen", return_value=_FakeResp({"reply": "All nominal", "display_msg": "OK", "mood": "happy"})):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = talk_to_pet.main(["--json", "status", "check"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["reply"], "All nominal")
            self.assertEqual(parsed["mood"], "happy")

        with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc_fail = talk_to_pet.main(["--no-fallback", "--url", "http://127.0.0.1:9/ask", "hello"])
            self.assertEqual(rc_fail, 1)
            self.assertIn("Failed to reach Pet AI Cortex", err_buf.getvalue())

    def test_run_tests_cli_list_and_filter(self):
        import io
        from contextlib import redirect_stdout
        import run_tests

        args = run_tests.build_parser().parse_args(["-k", "admin_server", "--list", "-q", "-f"])
        self.assertEqual(args.name_patterns, ["admin_server"])
        self.assertTrue(args.list)
        self.assertTrue(args.quiet)
        self.assertTrue(args.failfast)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = run_tests.main(["--list", "-k", "test_root_endpoint"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("test_root_endpoint", out)
        self.assertIn("Total discovered tests: 1", out)

    def test_audio_beat_analyzer_cli_check_config_and_validation(self):
        import io
        import json
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import patch
        from tools import audio_beat_analyzer

        with patch.object(audio_beat_analyzer.BeatPatternAnalyzer, "discover_esp_ip") as discover_mock:
            analyzer = audio_beat_analyzer.BeatPatternAnalyzer(esp_ip=None, standalone=False)
            discover_mock.assert_not_called()
            self.assertIsNone(analyzer.esp_ip)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = audio_beat_analyzer.main(["--check-config", "--ip", "http://192.168.137.35/", "--no-standalone"])
        self.assertEqual(rc, 0)
        summary = json.loads(buf.getvalue())
        self.assertEqual(summary["esp_ip"], "192.168.137.35")
        self.assertFalse(summary["standalone"])
        self.assertEqual(summary["sample_rate"], audio_beat_analyzer.SAMPLE_RATE)

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_err = audio_beat_analyzer.main(["--ip", "   ", "--check-config"])
        self.assertEqual(rc_err, 2)
        self.assertIn("Target IP address must be non-empty", err_buf.getvalue())

    def test_cli_ip_and_url_validation_across_tools(self):
        import io
        from contextlib import redirect_stderr
        import admin_server
        from tools import spotify_desk_sync, talk_to_pet

        err_sync = io.StringIO()
        with redirect_stderr(err_sync):
            rc_sync = spotify_desk_sync.main(["--ip", "   ", "--check-config"])
        self.assertEqual(rc_sync, 2)
        self.assertIn("Target --ip must be non-empty", err_sync.getvalue())

        neg_parsed = spotify_desk_sync.parse_media_line("NONE::PLAY::Artist::::Song::::-50::-10")
        self.assertEqual(neg_parsed["pos_ms"], 0)
        self.assertEqual(neg_parsed["dur_ms"], 0)

        err_admin = io.StringIO()
        with redirect_stderr(err_admin):
            rc_admin = admin_server.main(["--ip", "   ", "--no-browser", "--no-pna"])
        self.assertEqual(rc_admin, 2)
        self.assertIn("Target --ip must be non-empty", err_admin.getvalue())

        err_talk_timeout = io.StringIO()
        with redirect_stderr(err_talk_timeout):
            rc_talk1 = talk_to_pet.main(["--timeout", "0", "hello"])
        self.assertEqual(rc_talk1, 2)
        self.assertIn("Timeout must be positive", err_talk_timeout.getvalue())

        err_talk_url = io.StringIO()
        with redirect_stderr(err_talk_url):
            rc_talk2 = talk_to_pet.main(["--url", "ftp://localhost/ask", "hello"])
        self.assertEqual(rc_talk2, 2)
        self.assertIn("URL must start with http:// or https://", err_talk_url.getvalue())

    def test_push_image_pna_and_manifest_object_validation(self):
        import io
        import shutil
        import tempfile
        from contextlib import redirect_stdout, redirect_stderr
        from tools import gen_pwa_header, setup_vercel_pna, test_push_image

        out_push = io.StringIO()
        with redirect_stdout(out_push):
            rc_push = test_push_image.main(["--ip", "http://192.168.137.42/", "--color", "red", "--dry-run"])
        self.assertEqual(rc_push, 0)
        self.assertIn("http://192.168.137.42:80/api/display/image", out_push.getvalue())

        for bad_args in (
            ["--ip", "https:///", "--dry-run"],
            ["--ip", "192.168.137.42", "--timeout", "nan", "--dry-run"],
            ["--ip", "192.168.137.42", "--timeout", "inf", "--dry-run"],
        ):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                self.assertEqual(test_push_image.main(bad_args), 2)

        patterns = setup_vercel_pna.build_patterns("https://192.168.1.42/")
        self.assertIn("http://192.168.1.42", patterns)
        self.assertNotIn("http://https://192.168.1.42/", patterns)
        err_pna = io.StringIO()
        with redirect_stderr(err_pna):
            self.assertEqual(setup_vercel_pna.main(["--ip", "http:///", "--dry-run", "--skip-ping"]), 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            shutil.copy(os.path.join(gen_pwa_header.DEFAULT_WEB_DIR, "sw.js"), tmpdir)
            shutil.copy(os.path.join(gen_pwa_header.DEFAULT_WEB_DIR, "icon.svg"), tmpdir)
            shutil.copy(os.path.join(gen_pwa_header.DEFAULT_WEB_DIR, "icon-192.png"), tmpdir)
            shutil.copy(os.path.join(gen_pwa_header.DEFAULT_WEB_DIR, "icon-512.png"), tmpdir)
            with open(os.path.join(tmpdir, "manifest.json"), "w", encoding="utf-8") as mf:
                mf.write("[]")
            err_manifest = io.StringIO()
            with redirect_stderr(err_manifest):
                rc_manifest = gen_pwa_header.main(["--web-dir", tmpdir, "--dry-run"])
            self.assertEqual(rc_manifest, 2)
            self.assertIn("must be a JSON object", err_manifest.getvalue())

    def test_pet_ai_cortex_ip_normalization_ask_validation_and_silent_arp(self):
        import io
        import json
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import MagicMock, patch
        from tools import pet_ai_cortex

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = pet_ai_cortex.main(["--check-config", "--ip", "http://192.168.137.42/"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["esp_ip"], "192.168.137.42")

        for bad_ip in ("   ", "https:///"):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                self.assertEqual(pet_ai_cortex.main(["--ip", bad_ip, "--check-config"]), 2)
            self.assertIn("Target --ip must be non-empty", err_buf.getvalue())

        err_ask = io.StringIO()
        with redirect_stderr(err_ask):
            rc_ask = pet_ai_cortex.main(["--ip", "127.0.0.1", "--no-prewarm", "--ask", "   "])
        self.assertEqual(rc_ask, 2)
        self.assertIn("--ask prompt must be non-empty", err_ask.getvalue())

        cortex = pet_ai_cortex.PetAICortex(esp_ip="http://192.168.137.88/", prewarm=False)
        self.assertEqual(cortex.esp_ip, "192.168.137.88")

        fake_resp = MagicMock()
        fake_resp.status = 200
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.__exit__.return_value = False
        with patch("subprocess.check_output", return_value=b"  192.168.137.99  b0-cb-d8-0a-a9-54  dynamic\n") as arp_mock, \
             patch("urllib.request.urlopen", return_value=fake_resp):
            discovered = cortex.discover_esp_ip()
        self.assertEqual(discovered, "192.168.137.35")
        self.assertEqual(arp_mock.call_args.args[0], ["arp", "-a"])
        self.assertFalse(arp_mock.call_args.kwargs.get("shell", False))
        self.assertEqual(arp_mock.call_args.kwargs.get("timeout"), 2)

    def test_spotify_auth_and_talk_to_pet_finite_timeout_and_ip_guards(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import MagicMock, patch
        from tools import setup_vercel_pna, spotify_auth, talk_to_pet

        for bad_timeout in ("nan", "inf", "-1"):
            err_sp = io.StringIO()
            with redirect_stderr(err_sp):
                self.assertEqual(spotify_auth.main(["--timeout", bad_timeout, "--url-only"]), 2)
            self.assertIn("Timeout must be positive", err_sp.getvalue())

            err_talk = io.StringIO()
            with redirect_stderr(err_talk):
                self.assertEqual(talk_to_pet.main(["--timeout", bad_timeout, "hello"]), 2)
            self.assertIn("Timeout must be positive", err_talk.getvalue())

        for bad_ip in ("   ", "http:///"):
            err_ip = io.StringIO()
            with redirect_stderr(err_ip):
                self.assertEqual(spotify_auth.main(["--ip", bad_ip, "--url-only"]), 2)
            self.assertIn("Target --ip must be non-empty", err_ip.getvalue())

        err_redir = io.StringIO()
        with redirect_stderr(err_redir):
            self.assertEqual(spotify_auth.main(["--redirect-uri", "ftp://example.com/cb", "--url-only"]), 2)
        self.assertIn("Redirect URI must start with http:// or https://", err_redir.getvalue())

        fake_resp = MagicMock()
        fake_resp.read.return_value = b'{"ok":true}'
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.__exit__.return_value = False
        with patch("urllib.request.urlopen", return_value=fake_resp) as url_mock, \
             redirect_stdout(io.StringIO()):
            self.assertTrue(spotify_auth.save_to_esp32("tok_123", device_ip="http://192.168.137.35/"))
        self.assertEqual(url_mock.call_args.args[0].full_url, "http://192.168.137.35/api/spotify/token")

        with redirect_stderr(io.StringIO()):
            self.assertFalse(spotify_auth.save_to_esp32("tok_123", device_ip="   "))

        pna_resp = MagicMock()
        pna_resp.read.return_value = b'{"heap_free":1234,"uptime_s":10,"app_mode":"pet"}'
        pna_resp.__enter__.return_value = pna_resp
        pna_resp.__exit__.return_value = False
        with patch("urllib.request.urlopen", return_value=pna_resp) as pna_mock, \
             redirect_stdout(io.StringIO()):
            self.assertTrue(setup_vercel_pna.test_esp_connectivity("http://192.168.1.42/"))
        self.assertEqual(pna_mock.call_args.args[0].full_url, "http://192.168.1.42/api/status")
        with self.assertRaises(ValueError):
            setup_vercel_pna.test_esp_connectivity("   ")

    def test_admin_server_candidates_validation_and_pna_target_forwarding(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import MagicMock, patch
        import admin_server
        import setup_vercel_pna

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = admin_server.main(["--candidates", " , http:/// ", "--no-browser", "--no-pna"])
        self.assertEqual(rc, 2)
        self.assertIn("--candidates must include at least one non-empty IP", err_buf.getvalue())

        fake_server = MagicMock()
        fake_server.serve_forever.side_effect = KeyboardInterrupt()
        orig_ip = admin_server.g_target_ip
        try:
            with patch.object(admin_server, "ThreadedHTTPServer", return_value=fake_server), \
                 patch.object(setup_vercel_pna, "apply_browser_policies", return_value=0) as pna_mock, \
                 redirect_stdout(io.StringIO()):
                rc_ok = admin_server.main(["--ip", "http://192.168.137.77/", "--no-browser"])
            self.assertEqual(rc_ok, 0)
            pna_mock.assert_called_once_with(target_ip="192.168.137.77")
        finally:
            admin_server.g_target_ip = orig_ip

    def test_net_utils_normalization_arp_validation_and_wmo_mapping(self):
        from tools import net_utils

        self.assertEqual(net_utils.normalize_target_ip("  http://192.168.137.42/api/status  "), "192.168.137.42")
        self.assertEqual(net_utils.normalize_target_ip("HTTPS://192.168.1.10:8080/"), "192.168.1.10:8080")
        self.assertEqual(net_utils.normalize_target_ip("http://192.168.1.10?foo=bar#frag"), "192.168.1.10")
        self.assertEqual(net_utils.normalize_target_ip("https:///"), "")

        self.assertTrue(net_utils.is_valid_port(80))
        self.assertFalse(net_utils.is_valid_port(True))
        self.assertFalse(net_utils.is_valid_port(0))
        self.assertFalse(net_utils.is_valid_port(70000))

        self.assertTrue(net_utils.is_positive_timeout(1.5))
        self.assertFalse(net_utils.is_positive_timeout(False))
        self.assertFalse(net_utils.is_positive_timeout(float("nan")))
        self.assertFalse(net_utils.is_positive_timeout(float("inf")))

        arp_sample = (
            "  192.168.137.35   b0-cb-d8-0a-a9-54   dynamic\n"
            "  192.168.137.171  80-45-6b-33-57-14   dynamic\n"
        )
        self.assertEqual(net_utils.parse_arp_devices(arp_sample), ("192.168.137.35", "192.168.137.171"))
        self.assertEqual(net_utils.map_wmo_weather_code(0), "CLEAR")
        self.assertEqual(net_utils.map_wmo_weather_code(2), "CLOUDY")
        self.assertEqual(net_utils.map_wmo_weather_code(48), "FOG")
        self.assertEqual(net_utils.map_wmo_weather_code(63), "RAIN")
        self.assertEqual(net_utils.map_wmo_weather_code(75), "SNOW")
        self.assertEqual(net_utils.map_wmo_weather_code(95), "STORM")

    def test_admin_server_deduplicates_cors_headers_and_guards_large_post(self):
        import json
        import threading
        import http.client
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import admin_server

        class _CorsUpstreamHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'{"ok":true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "max-age=60")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                pass

        class _QuietAdminHandler(admin_server.AdminRequestHandler):
            def log_message(self, format, *args):
                pass

        upstream = HTTPServer(("127.0.0.1", 0), _CorsUpstreamHandler)
        up_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        up_thread.start()

        orig_ip = admin_server.g_target_ip
        admin_server.g_target_ip = f"127.0.0.1:{upstream.server_address[1]}"
        srv = admin_server.ThreadedHTTPServer(("127.0.0.1", 0), _QuietAdminHandler)
        srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
        srv_thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            conn.request("GET", "/esp/api/status")
            resp = conn.getresponse()
            resp.read()
            self.assertEqual(resp.status, 200)
            self.assertEqual(len(resp.headers.get_all("Access-Control-Allow-Origin")), 1)
            self.assertEqual(resp.getheader("Cache-Control"), "no-cache, no-store, must-revalidate")

            huge_len = str(admin_server.MAX_PROXY_BODY_BYTES + 1)
            conn.request("POST", "/esp/api/pet/mood", body=b"", headers={"Content-Length": huge_len})
            r_big = conn.getresponse()
            big_body = json.loads(r_big.read().decode("utf-8"))
            self.assertEqual(r_big.status, 413)
            self.assertIn("too large", big_body["error"])
            conn.close()
        finally:
            admin_server.g_target_ip = orig_ip
            srv.shutdown()
            srv.server_close()
            srv_thread.join(timeout=2.0)
            upstream.shutdown()
            upstream.server_close()
            up_thread.join(timeout=2.0)

    def test_pet_ai_cortex_http_query_string_and_payload_validation(self):
        import io
        import json
        import http.client
        from contextlib import redirect_stdout
        from tools.pet_ai_cortex import PetAICortex

        cortex = PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        with redirect_stdout(io.StringIO()):
            srv = cortex.start_http_api(port=0)
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)

            conn.request("GET", "/api/ai/status?ts=12345")
            r_status = conn.getresponse()
            self.assertEqual(r_status.status, 200)
            self.assertEqual(json.loads(r_status.read().decode("utf-8"))["status"], "online")

            conn.request("POST", "/api/ai/ask", body=b"[]", headers={"Content-Type": "application/json"})
            r_non_obj = conn.getresponse()
            self.assertEqual(r_non_obj.status, 400)
            self.assertIn("must be an object", json.loads(r_non_obj.read().decode("utf-8"))["error"])

            conn.request("POST", "/api/ai/ask", body=b'{"prompt": "   "}', headers={"Content-Type": "application/json"})
            r_empty = conn.getresponse()
            self.assertEqual(r_empty.status, 400)
            self.assertIn("must not be empty", json.loads(r_empty.read().decode("utf-8"))["error"])
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_spotify_desk_sync_load_genre_cache_handles_invalid_json(self):
        from tools.spotify_desk_sync import load_genre_cache

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            tf.write('["not", "a", "dict"]')
            bad_cache_path = tf.name
        try:
            self.assertEqual(load_genre_cache(bad_cache_path), {})
        finally:
            if os.path.exists(bad_cache_path):
                os.unlink(bad_cache_path)

    def test_gen_pwa_header_rejects_rawliteral_delimiter(self):
        import io
        import shutil
        from contextlib import redirect_stderr
        from tools import gen_pwa_header

        with tempfile.TemporaryDirectory() as tmpdir:
            for name in ("manifest.json", "icon.svg", "icon-192.png", "icon-512.png"):
                shutil.copy(os.path.join(gen_pwa_header.DEFAULT_WEB_DIR, name), tmpdir)
            with open(os.path.join(tmpdir, "sw.js"), "w", encoding="utf-8") as sf:
                sf.write('const bad = ")rawliteral"";')
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = gen_pwa_header.main(["--web-dir", tmpdir, "--dry-run"])
            self.assertEqual(rc, 2)
            self.assertIn("rawliteral delimiter", err_buf.getvalue())

    def test_net_utils_read_arp_table_sanitizes_invalid_timeout(self):
        from unittest.mock import patch
        from tools import net_utils

        with patch("subprocess.check_output", return_value=b"") as arp_mock:
            net_utils.read_arp_table(timeout=float("nan"))
        self.assertEqual(arp_mock.call_args.kwargs.get("timeout"), 2)

    def test_net_utils_map_wmo_weather_code_rejects_non_int(self):
        from tools import net_utils

        for bad_code in (None, True, False, "95", 63.0):
            self.assertEqual(net_utils.map_wmo_weather_code(bad_code), "CLEAR")

    def test_build_web_ui_header_rejects_empty_html(self):
        import tempfile
        from tools import build_web_ui_header

        with tempfile.TemporaryDirectory() as tmp:
            empty_html = os.path.join(tmp, "empty.html")
            out_h = os.path.join(tmp, "web_ui.h")
            with open(empty_html, "w", encoding="utf-8") as f:
                f.write("   \n\t ")
            with self.assertRaises(ValueError):
                build_web_ui_header.build_web_ui_header(empty_html, out_h, dry_run=True)
            self.assertEqual(build_web_ui_header.main(["--input", empty_html, "--output", out_h, "--dry-run"]), 1)

    def test_gen_pwa_header_rejects_invalid_png_signature(self):
        import tempfile
        from tools import gen_pwa_header

        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as f:
                f.write('{"name":"STAN"}')
            with open(os.path.join(tmp, "sw.js"), "w", encoding="utf-8") as f:
                f.write("// sw")
            with open(os.path.join(tmp, "icon.svg"), "w", encoding="utf-8") as f:
                f.write("<svg></svg>")
            with open(os.path.join(tmp, "icon-192.png"), "wb") as f:
                f.write(b"not-a-png")
            with open(os.path.join(tmp, "icon-512.png"), "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\nfake")
            out_h = os.path.join(tmp, "pwa_assets.h")
            with self.assertRaises(ValueError):
                gen_pwa_header.generate_pwa_header(web_dir=tmp, output_path=out_h, dry_run=True)
            self.assertEqual(gen_pwa_header.main(["--web-dir", tmp, "--output", out_h, "--dry-run"]), 2)

    def test_create_delta_icons_rejects_empty_output_dir(self):
        from tools import create_delta_icons

        with self.assertRaises(ValueError):
            create_delta_icons.generate_icons("   ")
        self.assertEqual(create_delta_icons.main(["--output-dir", "   "]), 1)

    def test_pet_ai_cortex_guards_oversized_post(self):
        import io
        import json
        import http.client
        from contextlib import redirect_stdout
        from tools import pet_ai_cortex

        cortex = pet_ai_cortex.PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        with redirect_stdout(io.StringIO()):
            srv = cortex.start_http_api(port=0)
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            huge_len = str(pet_ai_cortex.MAX_HTTP_BODY_BYTES + 1)
            for path in ("/api/ai/ask", "/esp/api/status"):
                conn.request("POST", path, body=b"", headers={"Content-Length": huge_len})
                resp = conn.getresponse()
                body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(resp.status, 413)
                self.assertIn("too large", body["error"])
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_audio_beat_analyzer_normalizes_direct_esp_ip(self):
        from tools.audio_beat_analyzer import BeatPatternAnalyzer

        analyzer = BeatPatternAnalyzer(esp_ip="http://192.168.1.50/api/status", standalone=False)
        self.assertEqual(analyzer.esp_ip, "192.168.1.50")

        blank = BeatPatternAnalyzer(esp_ip="   ", standalone=False)
        self.assertIsNone(blank.esp_ip)

    def test_render_doc_images_rejects_empty_out_dir(self):
        import io
        from contextlib import redirect_stderr
        from tools import render_doc_images

        with self.assertRaises(ValueError):
            render_doc_images.render_all("   ")
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = render_doc_images.main(["--out-dir", "   "])
        self.assertEqual(rc, 1)
        self.assertIn("Output directory must not be empty", err_buf.getvalue())

    def test_update_web_ui_rejects_empty_html(self):
        import io
        from contextlib import redirect_stderr
        from tools import update_web_ui

        with tempfile.TemporaryDirectory() as tmp:
            empty_html = os.path.join(tmp, "empty.html")
            with open(empty_html, "w", encoding="utf-8") as f:
                f.write("   \n\t ")
            with self.assertRaises(ValueError):
                update_web_ui.update_web_ui(html_path=empty_html, dry_run=True)
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = update_web_ui.main(["--input", empty_html, "--dry-run"])
            self.assertEqual(rc, 1)
            self.assertIn("HTML file is empty", err_buf.getvalue())

    def test_net_utils_is_valid_http_url_and_cli_hostless_url_guards(self):
        import io
        from contextlib import redirect_stderr
        from tools import net_utils, spotify_auth, talk_to_pet

        self.assertTrue(net_utils.is_valid_http_url("http://127.0.0.1:8765/api/ai/ask"))
        self.assertTrue(net_utils.is_valid_http_url("https://web-tau-five-60.vercel.app/"))
        for bad_url in ("", "   ", "http:///", "https://", "http://:8080", "ftp://example.com", "http://bad host/api"):
            self.assertFalse(net_utils.is_valid_http_url(bad_url), f"Expected invalid URL: {bad_url!r}")

        err_sp = io.StringIO()
        with redirect_stderr(err_sp):
            self.assertEqual(spotify_auth.main(["--redirect-uri", "http:///", "--url-only"]), 2)
        self.assertIn("Redirect URI must start with http:// or https://", err_sp.getvalue())

        err_talk = io.StringIO()
        with redirect_stderr(err_talk):
            self.assertEqual(talk_to_pet.main(["--url", "https://", "hello"]), 2)
        self.assertIn("URL must start with http:// or https://", err_talk.getvalue())

    def test_admin_server_host_port_clamp_and_proxy_slash_normalization(self):
        import io
        import json
        import threading
        import http.client
        from contextlib import redirect_stderr, redirect_stdout
        from http.server import BaseHTTPRequestHandler, HTTPServer
        from unittest.mock import patch
        import admin_server

        err_host = io.StringIO()
        with redirect_stderr(err_host):
            rc_host = admin_server.main(["--host", "   ", "--no-probe", "--no-browser", "--no-pna"])
        self.assertEqual(rc_host, 2)
        self.assertIn("--host", err_host.getvalue())

        err_port = io.StringIO()
        with patch.object(admin_server, "ThreadedHTTPServer", side_effect=OSError("busy")) as srv_mock, \
             redirect_stdout(io.StringIO()), redirect_stderr(err_port):
            rc_port = admin_server.main(["--port", "65534", "--no-probe", "--no-browser", "--no-pna"])
        self.assertEqual(rc_port, 1)
        attempted_ports = [call.args[0][1] for call in srv_mock.call_args_list]
        self.assertEqual(attempted_ports, [65534, 65535])

        captured_paths = []

        class _PathHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                captured_paths.append(self.path)
                body = json.dumps({"path": self.path}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                pass

        class _QuietAdminHandler(admin_server.AdminRequestHandler):
            def log_message(self, format, *args):
                pass

        upstream = HTTPServer(("127.0.0.1", 0), _PathHandler)
        up_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        up_thread.start()

        orig_ip = admin_server.g_target_ip
        admin_server.g_target_ip = f"127.0.0.1:{upstream.server_address[1]}"
        srv = admin_server.ThreadedHTTPServer(("127.0.0.1", 0), _QuietAdminHandler)
        srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
        srv_thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            conn.request("GET", "/esp//api/status")
            resp = conn.getresponse()
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(resp.status, 200)
            self.assertEqual(data["path"], "/api/status")
            conn.close()
        finally:
            admin_server.g_target_ip = orig_ip
            srv.shutdown()
            srv.server_close()
            srv_thread.join(timeout=2.0)
            upstream.shutdown()
            upstream.server_close()
            up_thread.join(timeout=2.0)

    def test_pet_ai_cortex_config_url_guard_and_spotify_sync_cache_roundtrip(self):
        import io
        import json
        import http.client
        from contextlib import redirect_stdout
        from tools import pet_ai_cortex, spotify_desk_sync

        cortex = pet_ai_cortex.PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        with redirect_stdout(io.StringIO()):
            srv = cortex.start_http_api(port=0)
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            conn.request(
                "POST",
                "/api/ai/config",
                body=json.dumps({"nvidia_base_url": "ftp://invalid-host/v1"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            resp = conn.getresponse()
            body = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(resp.status, 400)
            self.assertIn("valid http(s) URL", body["error"])
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

        parsed_no_artist = spotify_desk_sync.parse_media_line("THUMB::PLAY::::Mystery Track::::0::::1000")
        self.assertEqual(parsed_no_artist["raw_artist"], "")
        self.assertEqual(parsed_no_artist["raw_title"], "Mystery Track")

        with tempfile.TemporaryDirectory() as tmp:
            cache_file = os.path.join(tmp, "genre_cache.json")
            self.assertTrue(spotify_desk_sync.save_genre_cache(cache_file, {"artist - track": "Lofi"}))
            self.assertEqual(spotify_desk_sync.load_genre_cache(cache_file), {"artist - track": "Lofi"})
            self.assertFalse(os.path.exists(cache_file + ".tmp"))

    def test_header_builders_and_audio_nan_sanitization(self):
        import numpy as np
        from tools import audio_beat_analyzer, build_web_ui_header, gen_pwa_header

        with self.assertRaises(ValueError):
            build_web_ui_header.build_web_ui_header(output_path="   ", dry_run=True)
        with self.assertRaises(ValueError):
            gen_pwa_header.generate_pwa_header(output_path="   ", dry_run=True)

        analyzer = audio_beat_analyzer.BeatPatternAnalyzer(esp_ip="127.0.0.1", standalone=False)
        bad_samples = np.full(audio_beat_analyzer.BLOCK_SIZE, np.nan, dtype=np.float32)
        bad_samples[0] = np.inf
        analyzer.process_frame(bad_samples)
        self.assertTrue(np.isfinite(analyzer.current_rms))
        self.assertTrue(np.isfinite(analyzer.current_energy))
        self.assertEqual(analyzer.current_rms, 0.0)

    def test_net_utils_url_ports_and_arp_candidate_builder(self):
        from tools import net_utils

        self.assertEqual(net_utils.normalize_target_ip(None), "")
        self.assertEqual(net_utils.normalize_target_ip(12345), "")
        self.assertFalse(net_utils.is_valid_http_url("http://127.0.0.1:99999/api"))
        self.assertFalse(net_utils.is_valid_http_url("http://127.0.0.1:0/api"))
        self.assertFalse(net_utils.is_valid_http_url("http://127.0.0.1:abc/api"))

        arp_sample = (
            "  192.168.137.99   b0:cb:d8:0a:a9:54   dynamic\n"
            "  192.168.137.171  80-45-6b-33-57-14   dynamic\n"
        )
        candidates = net_utils.build_esp_probe_candidates(
            ["http://192.168.137.35/", "192.168.0.154", "192.168.137.35"],
            arp_output=arp_sample,
        )
        self.assertEqual(candidates[0], "192.168.137.35")
        self.assertEqual(candidates[1], "192.168.0.154")
        self.assertIn("192.168.137.99", candidates)
        self.assertIn("192.168.137.171", candidates)
        self.assertEqual(len(candidates), len(set(candidates)))

    def test_pet_ai_cortex_config_isolation_null_prompt_and_test_connection_guards(self):
        import io
        import json
        import http.client
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from tools import pet_ai_cortex

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            tf.write('["invalid", "list"]')
            bad_cfg_path = tf.name
        try:
            cfg = pet_ai_cortex.load_config(bad_cfg_path)
            self.assertIsInstance(cfg, dict)
            cfg["idle_sleep_seconds"] = 999
            self.assertNotEqual(pet_ai_cortex.DEFAULT_CONFIG["idle_sleep_seconds"], 999)
        finally:
            if os.path.exists(bad_cfg_path):
                os.unlink(bad_cfg_path)

        cortex = pet_ai_cortex.PetAICortex(esp_ip="127.0.0.1", prewarm=False)
        cortex.cfg["nvidia_api_key"] = ""
        cortex.cfg["dahl_api_key"] = ""
        with patch("urllib.request.urlopen") as urlopen_mock:
            res_missing = cortex.test_connection(provider="all")
            res_bad_url = cortex.test_connection(
                provider="nvidia",
                custom_keys={"nvidia_api_key": "k", "nvidia_base_url": "file:///etc/passwd"},
            )
        urlopen_mock.assert_not_called()
        self.assertEqual(res_missing["nvidia"]["error"], "API key not configured")
        self.assertEqual(res_missing["dahl"]["error"], "API key not configured")
        self.assertEqual(res_bad_url["nvidia"]["error"], "Invalid nvidia_base_url")

        with redirect_stdout(io.StringIO()):
            srv = cortex.start_http_api(port=0)
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=3.0)
            for bad_body in (b'{"prompt": null}', b'{"prompt": 123}'):
                conn.request("POST", "/api/ai/ask", body=bad_body, headers={"Content-Type": "application/json"})
                resp = conn.getresponse()
                body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(resp.status, 400)
                self.assertIn("must not be empty", body["error"])
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_spotify_sync_whitespace_title_weather_guards_and_audio_rms_precision(self):
        import io
        import math
        import numpy as np
        from unittest.mock import MagicMock, patch
        from tools import audio_beat_analyzer, spotify_desk_sync, test_push_image

        self.assertEqual(spotify_desk_sync.clean_music_meta("  Artist  ", "   \t  "), ("Artist", "", ""))

        loc_resp = MagicMock()
        loc_resp.read.return_value = b'{"lat": null, "lon": null, "city": "   "}'
        loc_resp.__enter__.return_value = loc_resp
        loc_resp.__exit__.return_value = False

        weather_resp = MagicMock()
        weather_resp.read.return_value = b'{"current_weather": {"temperature": 25.0, "weathercode": 0}}'
        weather_resp.__enter__.return_value = weather_resp
        weather_resp.__exit__.return_value = False

        with patch("urllib.request.urlopen", side_effect=[loc_resp, weather_resp]) as url_mock:
            weather = spotify_desk_sync.get_weather()
        self.assertEqual(weather, {"city": "Delhi", "temp": 25.0, "weather": "CLEAR"})
        self.assertIn("latitude=28.6139&longitude=77.209", url_mock.call_args_list[1].args[0].full_url)

        analyzer = audio_beat_analyzer.BeatPatternAnalyzer(esp_ip="127.0.0.1", standalone=False)
        large_samples = np.full(audio_beat_analyzer.BLOCK_SIZE, 1e25, dtype=np.float32)
        analyzer.process_frame(large_samples)
        self.assertTrue(math.isfinite(analyzer.current_rms))

        with self.assertRaises(ValueError):
            test_push_image.create_rgb565_buffer("red", width=True, height=128)
        with self.assertRaises(ValueError):
            test_push_image.create_rgb565_buffer(None)


if __name__ == "__main__":
    unittest.main()
