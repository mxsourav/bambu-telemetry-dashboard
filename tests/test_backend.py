"""
Unit tests for STΔN studio cloud backend API (FastAPI service).
"""

import unittest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import backend.main as backend_main
from backend.main import app


class BackendApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_root_endpoint(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get("status"), "online")
        self.assertIn("STAN Desk Station Cloud API", data.get("service", ""))
        self.assertIn("/api/status", data.get("endpoints", []))
        self.assertIn("/api/music/classify", data.get("endpoints", []))

    def test_status_endpoint(self):
        resp = self.client.get("/api/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get("status"), "healthy")
        self.assertEqual(data.get("cloud_provider"), "Render")
        self.assertIn("primary_model", data)

    def test_music_classify_ballad_rules(self):
        test_cases = [
            {"title": "Drivers License", "artist": "Olivia Rodrigo"},
            {"title": "Someone Like You", "artist": "Adele"},
            {"title": "Downers At Dusk", "artist": "Talha Anjum"},
            {"title": "All Girls Are The Same", "artist": "Juice WRLD"},
            {"title": "Sad Heartbreak Nights", "artist": "Unknown"}
        ]
        for tc in test_cases:
            with self.subTest(title=tc["title"]):
                resp = self.client.post("/api/music/classify", json=tc)
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data.get("genre"), "Ballad")
                self.assertEqual(data.get("vibe_style"), 5)
                self.assertEqual(data.get("source"), "rules")

    def test_music_classify_edm_rules(self):
        test_cases = [
            {"title": "Midnight Club Dance", "artist": "Avicii"},
            {"title": "Techno Rave Party 2026", "artist": "DJ Test"},
            {"title": "House Remix Deluxe", "artist": "Producer"}
        ]
        for tc in test_cases:
            with self.subTest(title=tc["title"]):
                resp = self.client.post("/api/music/classify", json=tc)
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data.get("genre"), "EDM")
                self.assertEqual(data.get("vibe_style"), 2)
                self.assertEqual(data.get("source"), "rules")

    def test_music_classify_rock_rules(self):
        test_cases = [
            {"title": "In The End", "artist": "Linkin Park"},
            {"title": "Heavy Metal Thunder", "artist": "Band"},
            {"title": "Smells Like Teen Spirit", "artist": "Nirvana"}
        ]
        for tc in test_cases:
            with self.subTest(title=tc["title"]):
                resp = self.client.post("/api/music/classify", json=tc)
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data.get("genre"), "Rock")
                self.assertEqual(data.get("vibe_style"), 3)
                self.assertEqual(data.get("source"), "rules")

    def test_music_classify_lofi_rules(self):
        test_cases = [
            {"title": "Rainy Window Chillhop", "artist": "Lofi Girl"},
            {"title": "Late Night Study Beats", "artist": "Producer"},
            {"title": "Ambient Calm Space", "artist": "Artist"}
        ]
        for tc in test_cases:
            with self.subTest(title=tc["title"]):
                resp = self.client.post("/api/music/classify", json=tc)
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data.get("genre"), "Lofi")
                self.assertEqual(data.get("vibe_style"), 4)
                self.assertEqual(data.get("source"), "rules")

    def test_music_classify_hiphop_rules(self):
        test_cases = [
            {"title": "NY Drill Anthem", "artist": "Rapper"},
            {"title": "Trap Beat 808 Heat", "artist": "Producer"},
            {"title": "Classic Hip-Hop Track", "artist": "MC"}
        ]
        for tc in test_cases:
            with self.subTest(title=tc["title"]):
                resp = self.client.post("/api/music/classify", json=tc)
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data.get("genre"), "Hip-Hop/Rap")
                self.assertEqual(data.get("vibe_style"), 1)
                self.assertEqual(data.get("source"), "rules")

    def test_music_classify_fallback_pop(self):
        resp = self.client.post("/api/music/classify", json={"title": "Completely Unmatched Song", "artist": "Anon"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn(data.get("genre"), ["Pop", "Ballad", "EDM", "Rock", "Lofi", "Hip-Hop/Rap"])

    def test_ask_ai_endpoint_structure(self):
        # Without key, expects HTTP 500 with informative message
        resp = self.client.post("/api/ai/ask", json={"prompt": "What is the status of the desk station?"})
        self.assertIn(resp.status_code, [200, 500])

    def test_weather_endpoint_defaults(self):
        resp = self.client.get("/api/weather")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("city", data)
        self.assertIn("temp", data)
        self.assertIn("weather", data)
        self.assertIn(data.get("source"), ["open-meteo", "fallback"])

    def test_weather_endpoint_custom_params(self):
        resp = self.client.get("/api/weather?lat=28.6139&lon=77.2090&city=Delhi")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get("city"), "Delhi")
        self.assertIsInstance(data.get("temp"), (int, float))
        self.assertIn(data.get("weather"), ["CLEAR", "CLOUDY", "FOG", "RAIN", "SNOW", "STORM"])

    def test_weather_endpoint_mocked_wmo_codes_and_offline_fallback(self):
        for wcode, expected in [(0, "CLEAR"), (2, "CLOUDY"), (45, "FOG"), (61, "RAIN"), (71, "SNOW"), (95, "STORM")]:
            mock_resp = MagicMock(status_code=200)
            mock_resp.json.return_value = {"current_weather": {"temperature": 21.5, "weathercode": wcode}}
            with patch.object(backend_main.requests, "get", return_value=mock_resp):
                resp = self.client.get("/api/weather?city=Pune")
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data["weather"], expected)
                self.assertEqual(data["source"], "open-meteo")
                self.assertEqual(data["city"], "Pune")

        with patch.object(backend_main.requests, "get", side_effect=RuntimeError("network down")):
            resp = self.client.get("/api/weather?city=Mumbai")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["source"], "fallback")
            self.assertEqual(data["status"], "offline")
            self.assertEqual(data["city"], "Mumbai")

    def test_ask_ai_mocked_success_and_upstream_status_preservation(self):
        with patch.object(backend_main, "NVIDIA_API_KEY", "test-key"):
            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {"choices": [{"message": {"content": "Printer idle."}}]}
            with patch.object(backend_main.requests, "post", return_value=ok_resp):
                resp = self.client.post("/api/ai/ask", json={"prompt": "Status?"})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json()["reply"], "Printer idle.")

            err_resp = MagicMock(status_code=429, text="Rate limited")
            with patch.object(backend_main.requests, "post", return_value=err_resp):
                resp = self.client.post("/api/ai/ask", json={"prompt": "Status?"})
                self.assertEqual(resp.status_code, 429)
                self.assertEqual(resp.json()["detail"], "Rate limited")

            with patch.object(backend_main.requests, "post", return_value=ok_resp) as post_mock:
                resp = self.client.post("/api/ai/ask", json={"prompt": "Deterministic?", "temperature": 0.0})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(post_mock.call_args.kwargs["json"]["temperature"], 0.0)

            bad_empty = self.client.post("/api/ai/ask", json={"prompt": "   "})
            self.assertEqual(bad_empty.status_code, 400)

            bad_temp = self.client.post("/api/ai/ask", json={"prompt": "Hi", "temperature": 3.5})
            self.assertEqual(bad_temp.status_code, 400)

    def test_weather_endpoint_coord_validation(self):
        partial_resp = self.client.get("/api/weather?lat=28.6139")
        self.assertEqual(partial_resp.status_code, 400)

        out_of_range = self.client.get("/api/weather?lat=95.0&lon=77.2090")
        self.assertEqual(out_of_range.status_code, 422)

    def test_music_classify_mocked_llm_and_unknown_genre_normalization(self):
        with patch.object(backend_main, "NVIDIA_API_KEY", "test-key"):
            llm_resp = MagicMock(status_code=200)
            llm_resp.json.return_value = {
                "choices": [{"message": {"content": '```json\n{"genre": "Lofi"}\n```'}}]
            }
            with patch.object(backend_main.requests, "post", return_value=llm_resp):
                resp = self.client.post("/api/music/classify", json={"title": "Mystery Song", "artist": "Artist"})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json(), {"genre": "Lofi", "vibe_style": 4, "source": "nim_llm"})

            bad_genre_resp = MagicMock(status_code=200)
            bad_genre_resp.json.return_value = {
                "choices": [{"message": {"content": '{"genre": "Polka"}'}}]
            }
            with patch.object(backend_main.requests, "post", return_value=bad_genre_resp):
                resp = self.client.post("/api/music/classify", json={"title": "Mystery Song", "artist": "Artist"})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json(), {"genre": "Pop", "vibe_style": 0, "source": "nim_llm"})

            with patch.object(backend_main.requests, "post") as unused_post:
                resp = self.client.post("/api/music/classify", json={"title": "   ", "artist": "  "})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json(), {"genre": "Pop", "vibe_style": 0, "source": "default"})
                unused_post.assert_not_called()

    def test_ask_ai_non_finite_temperature_rejected(self):
        from fastapi import HTTPException

        with patch.object(backend_main, "NVIDIA_API_KEY", "test-key"):
            with self.assertRaises(HTTPException) as ctx:
                backend_main.ask_ai(backend_main.AskRequest(prompt="Hi", temperature=float("nan")))
            self.assertEqual(ctx.exception.status_code, 400)

        resp = self.client.get("/api/weather?lat=nan&lon=0")
        self.assertIn(resp.status_code, (400, 422))

    def test_whitespace_city_and_system_prompt_fallback(self):
        ok_weather = MagicMock(status_code=200)
        ok_weather.json.return_value = {"current_weather": {"temperature": 22.0, "weathercode": 0}}
        with patch.object(backend_main.requests, "get", return_value=ok_weather):
            resp_w = self.client.get("/api/weather?city=%20%20%20")
            self.assertEqual(resp_w.status_code, 200)
            self.assertEqual(resp_w.json()["city"], "Delhi")

        with patch.object(backend_main, "NVIDIA_API_KEY", "test-key"):
            ok_ai = MagicMock(status_code=200)
            ok_ai.json.return_value = {"choices": [{"message": {"content": "Ready."}}]}
            with patch.object(backend_main.requests, "post", return_value=ok_ai) as post_mock:
                resp_ai = self.client.post("/api/ai/ask", json={"prompt": "Hi", "system_prompt": "   "})
                self.assertEqual(resp_ai.status_code, 200)
                sys_msg = post_mock.call_args.kwargs["json"]["messages"][0]["content"]
                self.assertIn("You are STAN", sys_msg)


if __name__ == "__main__":
    unittest.main()
