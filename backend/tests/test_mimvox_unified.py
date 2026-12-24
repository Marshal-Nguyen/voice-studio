"""Unified Voice Studio (Voicebox + Mimvox) integration & security test suite."""

from __future__ import annotations

import io
import json
import math
import zipfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest
import soundfile as sf
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.backends import enabled_tts_engines, get_tts_backend_for_engine, get_tts_model_configs, reset_backends
from backend.backends.mimvox_backend import MimvoxTTSBackend
from backend.database import Base, VoiceProfile as DBVoiceProfile, get_db
from backend.routes.mimvox import router as mimvox_router
from backend.services.engine_capabilities import build_engine_capabilities
from backend.services.export_import import import_profile_from_zip
from backend.services.generation import release_generation_memory
from backend.utils.effects import MAX_EFFECTS_CHAIN_LEN, validate_effects_chain
from backend.utils.request_guard import configure_request_security, is_loopback_client, require_loopback_or_key


def _make_wav_bytes(sample_rate: int = 24000, duration_s: float = 0.25) -> bytes:
    t = np.linspace(0.0, duration_s, int(sample_rate * duration_s), endpoint=False, dtype=np.float32)
    wave = 0.2 * np.sin(2.0 * np.pi * 440.0 * t).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, wave, sample_rate, format="WAV")
    return buf.getvalue()


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def mimvox_test_client(db_session):
    reset_backends()
    app = FastAPI()
    app.include_router(mimvox_router)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        yield client
    reset_backends()


# ---------------------------------------------------------------------------
# 1. Registry & Engine Capabilities
# ---------------------------------------------------------------------------


def test_mimvox_registered_in_engines_and_capabilities():
    engines = enabled_tts_engines()
    assert "mimvox" in engines

    configs = [c for c in get_tts_model_configs() if c.engine == "mimvox"]
    assert len(configs) == 1
    assert configs[0].hf_repo_id == "local/mimvox-server"
    assert "vi" in configs[0].languages
    assert "en" in configs[0].languages

    caps = {c["engine"]: c for c in build_engine_capabilities()}
    assert "mimvox" in caps
    assert caps["mimvox"]["voice_types"] == ["preset"]
    assert "laugh" in caps["mimvox"]["paralinguistic_tags"]

    backend = get_tts_backend_for_engine("mimvox")
    assert isinstance(backend, MimvoxTTSBackend)
    assert backend._is_model_cached() is True


# ---------------------------------------------------------------------------
# 2. MimvoxTTSBackend Adapter
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mimvox_backend_load_and_generate_decodes_wav():
    wav_bytes = _make_wav_bytes(sample_rate=24000, duration_s=0.25)

    class _FakeResponse:
        def __init__(self, status_code=200, json_data=None, content=b""):
            self.status_code = status_code
            self._json = json_data
            self.content = content
            self.text = ""

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._json

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, headers=None):
            if url.endswith("/health"):
                return _FakeResponse(200, {"status": "ok", "engine": {"version": "0.1.0"}})
            if url.endswith("/v1/audio/voices"):
                return _FakeResponse(
                    200,
                    {
                        "voices": [
                            {"id": "rvc-narrator", "name": "Narrator", "trained": True, "trained_epochs": 150},
                            {"id": "raw-untrained", "name": "Raw", "trained": False},
                        ]
                    },
                )
            return _FakeResponse(404)

        async def post(self, url, headers=None, json=None):
            assert url.endswith("/v1/audio/speech")
            assert json["voice"] == "rvc-narrator"
            assert json["language"] == "vi"
            assert json["quality"] == "best"
            assert json["voice_match"] == 0.0
            assert json["expressiveness"] == 0.65
            assert json["speed"] == 1.04
            return _FakeResponse(200, content=wav_bytes)

    backend = MimvoxTTSBackend(base_url="http://127.0.0.1:8765")
    with patch("backend.backends.mimvox_backend.httpx.AsyncClient", _FakeAsyncClient):
        await backend.load_model()
        assert backend.is_loaded() is True
        audio, sr = await backend.generate(
            text="Xin chao Voice Studio",
            voice_prompt={"voice_type": "preset", "preset_voice_id": "rvc-narrator"},
            language="vi",
        )
        # When MIMVOX_REQUIRE_RVC=1 is explicitly enabled, untrained voice is refused
        with patch.dict("os.environ", {"MIMVOX_REQUIRE_RVC": "1"}):
            with pytest.raises(RuntimeError, match="has not been RVC-trained yet"):
                await backend.generate(
                    text="Should fail when strict RVC required",
                    voice_prompt={"voice_type": "preset", "preset_voice_id": "raw-untrained"},
                    language="vi",
                )

    assert sr == 24000
    assert audio.dtype == np.float32
    assert audio.ndim == 1
    assert len(audio) == 6000


# ---------------------------------------------------------------------------
# 3. Unified Bridge Routes (/mimvox/*)
# ---------------------------------------------------------------------------


def test_mimvox_bridge_health_voices_and_idempotent_sync(mimvox_test_client, db_session):
    fake_backend = MagicMock(spec=MimvoxTTSBackend)
    fake_backend.base_url = "http://127.0.0.1:8765"
    fake_backend.health = AsyncMock(return_value={"status": "ok", "engine": {"version": "1.0"}})
    fake_backend.list_voices = AsyncMock(
        return_value=[
            {"id": "voice-1", "name": "Minh", "trained": True, "trained_epochs": 150, "language": "vi"},
            {"id": "voice-2", "name": "Lan", "trained": False, "language": "en"},
        ]
    )
    fake_backend.rpc = AsyncMock(return_value={"ok": True, "job": "train-42"})

    with patch("backend.routes.mimvox._backend", return_value=fake_backend):
        r_health = mimvox_test_client.get("/mimvox/health")
        assert r_health.status_code == 200
        assert r_health.json()["connected"] is True

        r_voices = mimvox_test_client.get("/mimvox/voices")
        assert r_voices.status_code == 200
        assert len(r_voices.json()["voices"]) == 2

        # First sync creates 2 profiles
        r_sync1 = mimvox_test_client.post("/mimvox/sync-profiles")
        assert r_sync1.status_code == 200
        body1 = r_sync1.json()
        assert len(body1["created"]) == 2
        assert len(body1["updated"]) == 0
        assert db_session.query(DBVoiceProfile).count() == 2

        # Second sync is idempotent (updates instead of duplicating)
        r_sync2 = mimvox_test_client.post("/mimvox/sync-profiles")
        assert r_sync2.status_code == 200
        body2 = r_sync2.json()
        assert len(body2["created"]) == 0
        assert len(body2["updated"]) == 2
        assert db_session.query(DBVoiceProfile).count() == 2

        # RVC train & watermark check proxy through RPC
        r_train = mimvox_test_client.post("/mimvox/rvc/train", json={"voice_id": "voice-1", "epochs": 120})
        assert r_train.status_code == 200
        fake_backend.rpc.assert_any_await("train.start", {"voice_id": "voice-1", "epochs": 120, "restart": False})

        # RVC status endpoint
        r_status = mimvox_test_client.get("/mimvox/rvc/status/voice-1")
        assert r_status.status_code == 200
        assert r_status.json()["trained"] is True
        assert r_status.json()["trained_epochs"] == 150

        # Speech-to-Speech RVC voice conversion endpoint
        wav_bytes = _make_wav_bytes()
        fake_backend.convert_voice = AsyncMock(return_value=(wav_bytes, {"elapsed": 0.4, "voice_id": "voice-1"}))
        r_conv = mimvox_test_client.post(
            "/mimvox/voice-convert",
            data={"voice_id": "voice-1", "pitch": "0", "voice_match": "0.85"},
            files={"file": ("draft.wav", wav_bytes, "audio/wav")},
        )
        assert r_conv.status_code == 200
        assert r_conv.content[:4] == b"RIFF"

        # Path traversal voice_id rejected by Pydantic validator (422)
        r_bad_train = mimvox_test_client.post("/mimvox/rvc/train", json={"voice_id": "../evil", "epochs": 10})
        assert r_bad_train.status_code == 422

        r_wm = mimvox_test_client.post("/mimvox/watermark/check", json={"path": "/nonexistent/sample.wav"})
        assert r_wm.status_code == 202
        assert r_wm.json()["status"] == "queued"
        fake_backend.rpc.assert_any_await("watermark.read", {"path": "/nonexistent/sample.wav"})


# ---------------------------------------------------------------------------
# 4. Security & Reliability Hardening
# ---------------------------------------------------------------------------


def test_api_key_auth_middleware(monkeypatch):
    monkeypatch.setenv("VOICEBOX_API_KEY", "super-secret-studio-key")
    app = FastAPI()
    configure_request_security(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/protected")
    def protected():
        return {"ok": True}

    @app.post("/v1/audio/speech")
    def speech():
        return {"ok": True}

    client = TestClient(app, base_url="http://localhost:17493")
    # /health remains reachable without auth
    assert client.get("/health").status_code == 200
    # /protected rejected without key or with wrong key
    assert client.get("/protected").status_code == 401
    assert client.get("/protected", headers={"Authorization": "Bearer wrong"}).status_code == 401
    # OpenAI /v1/* emits OpenAI authentication_error envelope on 401
    r_v1 = client.post("/v1/audio/speech")
    assert r_v1.status_code == 401
    assert r_v1.json()["error"]["code"] == "invalid_api_key"
    # Valid Bearer token succeeds
    assert client.get("/protected", headers={"Authorization": "Bearer super-secret-studio-key"}).status_code == 200
    # Cross-site Sec-Fetch-Site blocked without auth when VOICEBOX_API_KEY is unset
    monkeypatch.delenv("VOICEBOX_API_KEY", raising=False)
    assert client.get("/protected", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.get("/protected", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200


def test_loopback_guard_rejects_remote_without_api_key(monkeypatch):
    monkeypatch.delenv("VOICEBOX_API_KEY", raising=False)
    remote_req = SimpleNamespace(client=SimpleNamespace(host="192.168.1.50"), headers={})
    local_req = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"), headers={})

    assert is_loopback_client(local_req) is True
    assert is_loopback_client(remote_req) is False
    # Proxy headers like X-Real-IP disqualify loopback
    proxied_req = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"), headers={"x-real-ip": "203.0.113.5"})
    assert is_loopback_client(proxied_req) is False

    # Loopback succeeds
    require_loopback_or_key(local_req, "Test action")

    # Remote without API key raises 403
    with pytest.raises(HTTPException) as exc_info:
        require_loopback_or_key(remote_req, "Test action")
    assert exc_info.value.status_code == 403

    # Remote WITH configured valid API key succeeds
    monkeypatch.setenv("VOICEBOX_API_KEY", "remote-ok-key")
    authed_remote = SimpleNamespace(
        client=SimpleNamespace(host="192.168.1.50"),
        headers={"authorization": "Bearer remote-ok-key"},
    )
    require_loopback_or_key(authed_remote, "Test action")


def test_effects_chain_validation_rejects_nan_bool_and_overflow():
    # Valid chain passes
    assert validate_effects_chain([{"type": "pitch_shift", "enabled": True, "params": {"semitones": 2.0}}]) is None

    # Bool param rejected (even though isinstance(True, int) is True in Python)
    err_bool = validate_effects_chain([{"type": "pitch_shift", "enabled": True, "params": {"semitones": True}}])
    assert err_bool is not None and "finite number" in err_bool

    # NaN / Inf rejected
    err_nan = validate_effects_chain([{"type": "pitch_shift", "enabled": True, "params": {"semitones": math.nan}}])
    assert err_nan is not None
    err_inf = validate_effects_chain([{"type": "pitch_shift", "enabled": True, "params": {"semitones": math.inf}}])
    assert err_inf is not None

    # Huge Python int must not raise OverflowError in math.isfinite
    err_huge = validate_effects_chain([{"type": "pitch_shift", "enabled": True, "params": {"semitones": 10**400}}])
    assert err_huge is not None and "finite number" in err_huge

    # Excessive chain length rejected
    too_long = [{"type": "pitch_shift", "enabled": True, "params": {"semitones": 0.0}}] * (MAX_EFFECTS_CHAIN_LEN + 1)
    err_len = validate_effects_chain(too_long)
    assert err_len is not None and "cannot exceed" in err_len


@pytest.mark.asyncio
async def test_import_profile_zip_blocks_path_traversal_and_entry_bomb(db_session):
    # Path traversal sample filename
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "manifest.json",
            json.dumps(
                {
                    "version": "1.0",
                    "profile": {"name": "EvilProfile", "language": "en"},
                }
            ),
        )
        zf.writestr("samples.json", json.dumps({"../../etc/passwd": "hi"}))
        zf.writestr("samples/../../etc/passwd", b"fake")
    with pytest.raises(ValueError, match="Invalid sample filename"):
        await import_profile_from_zip(buf.getvalue(), db_session)
    # Must NOT leave orphan DB rows behind when validation fails
    assert db_session.query(DBVoiceProfile).count() == 0

    # Entry count bomb (>200 files)
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"version": "1.0", "profile": {"name": "Bomb", "language": "en"}}))
        zf.writestr("samples.json", "{}")
        for i in range(205):
            zf.writestr(f"junk_{i}.txt", b"x")
    with pytest.raises(ValueError, match="exceeds maximum allowed entries"):
        await import_profile_from_zip(bomb.getvalue(), db_session)


def test_release_generation_memory_reads_underscore_device():
    class _PrivateDeviceBackend:
        _device = "cuda"

    called_with = []
    with patch("backend.backends.base.empty_device_cache", side_effect=lambda d: called_with.append(d)):
        release_generation_memory(_PrivateDeviceBackend())

    assert called_with == ["cuda"]


def test_acoustic_voice_match_corrects_pitch_and_tilt(tmp_path):
    from backend.utils.voice_match import match_voice_acoustics

    sr = 24000
    t = np.linspace(0.0, 1.5, int(sr * 1.5), endpoint=False, dtype=np.float32)
    # Reference: warm 120 Hz voice (strong fundamental + 2nd harmonic)
    ref = (0.30 * np.sin(2 * np.pi * 120.0 * t) + 0.12 * np.sin(2 * np.pi * 240.0 * t)).astype(np.float32)
    ref_path = tmp_path / "reference.wav"
    sf.write(ref_path, ref, sr)

    # Synthesized: drifted +2 semitones higher (135 Hz) and overly bright (strong 3 kHz)
    gen = (
        0.20 * np.sin(2 * np.pi * 135.0 * t)
        + 0.15 * np.sin(2 * np.pi * 270.0 * t)
        + 0.15 * np.sin(2 * np.pi * 3000.0 * t)
    ).astype(np.float32)

    # Default mode: LTAS tilt correction only (no formant-warping pitch shift)
    out, metrics = match_voice_acoustics(gen, sr, ref_path)
    assert metrics["applied"] is True
    assert metrics["pitch_shift_st"] == 0.0
    assert metrics["eq_min_db"] < -1.0  # tamed synthetic 3 kHz brightness
    assert out.shape == gen.shape
    assert np.all(np.isfinite(out))

    # Opt-in mode: bounded gentle pitch shift when explicitly enabled
    out_p, metrics_p = match_voice_acoustics(gen, sr, ref_path, enable_pitch_shift=True)
    assert metrics_p["applied"] is True
    assert -0.6 <= metrics_p["pitch_shift_st"] < -0.2
    assert out_p.shape == gen.shape


def test_split_mimvox_chunks_keeps_sentences_within_diffusion_sweet_spot():
    from backend.backends.mimvox_backend import split_mimvox_chunks

    script = (
        "Nhiều anh em mới làm dropship hay mắc một sai lầm cực kỳ tốn tiền, "
        "đó là thấy sản phẩm nào đang viral trên TikTok là vội vàng chạy quảng cáo ngay. "
        "Thực tế, muốn biết một sản phẩm có thật sự bán được quanh năm hay chỉ là trend nhất thời, "
        "anh em phải kiểm tra biểu đồ xu hướng trong năm năm và xem đối thủ đã chạy đều đặn được bao lâu rồi. "
        "Làm dropship thông minh không phải là đoán mò, mà là test nhanh với ngân sách nhỏ, "
        "sản phẩm nào ra đơn đều thì mới bắt đầu scale mạnh. "
        "Anh em nào muốn mình chia sẻ tiếp cách lọc sản phẩm win ít cạnh tranh thì bình luận bên dưới nhé!"
    )
    chunks = split_mimvox_chunks(script, max_chars=145)
    assert len(chunks) >= 4
    assert all(len(c) <= 145 for c in chunks)
    # Every sentence's words are preserved intact
    assert " ".join(chunks) == script


def test_select_best_raw_reference_prefers_clean_zero_bgm_recording(tmp_path):
    from backend.utils.voice_match import select_best_raw_reference

    sr = 24000
    rng = np.random.default_rng(42)

    def _make_speech_like(duration_s: float, base_f0: float, bgm_level: float) -> np.ndarray:
        n = int(sr * duration_s)
        t = np.linspace(0.0, duration_s, n, endpoint=False, dtype=np.float32)
        # Pitch modulation +/- 3.5 semitones (~7 st span)
        f_inst = base_f0 * (2.0 ** (0.28 * np.sin(2.0 * np.pi * 0.45 * t) / 12.0 * 12.0))
        phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
        voice = (0.35 * np.sin(phase) + 0.15 * np.sin(2.0 * phase)).astype(np.float32)
        # Natural pauses every ~2.5s (0.35s silence)
        env = np.ones(n, dtype=np.float32)
        for p in np.arange(2.2, duration_s - 0.5, 2.6):
            env[int(p * sr) : int((p + 0.35) * sr)] = 0.0
        noise = (bgm_level * rng.standard_normal(n)).astype(np.float32)
        return (voice * env + noise).astype(np.float32)

    noisy_path = tmp_path / "noisy_bgm.wav"
    clean_path = tmp_path / "clean_raw.wav"
    sf.write(noisy_path, _make_speech_like(18.0, 125.0, bgm_level=0.14), sr)
    sf.write(clean_path, _make_speech_like(18.0, 118.0, bgm_level=0.002), sr)

    out_ref = tmp_path / "selected_ref.wav"
    meta = select_best_raw_reference([noisy_path, clean_path], out_ref, target_sr=sr)
    assert out_ref.is_file()
    assert meta["source_file"] == "clean_raw.wav"
    assert 8.0 <= meta["duration_s"] <= 12.5
    assert meta["contrast_db"] > 20.0


def test_validate_media_url_blocks_ssrf_and_allows_public_https():
    from backend.utils.media_ingest import validate_media_url

    # Valid public URL (without DNS lookup in offline unit test)
    assert (
        validate_media_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ", resolve_dns=False)
        == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    )
    assert (
        validate_media_url("https://www.facebook.com/reel/123456789", resolve_dns=False)
        == "https://www.facebook.com/reel/123456789"
    )

    # Blocked schemes & SSRF targets
    for bad in [
        "file:///etc/passwd",
        "ftp://example.com/a.mp4",
        "http://localhost:8765/health",
        "http://127.0.0.1:17493/profiles",
        "http://169.254.169.254/latest/meta-data/",
        "http://192.168.1.1/admin",
        "http://10.0.0.5/internal",
        "http://service.internal/video.mp4",
    ]:
        with pytest.raises(ValueError):
            validate_media_url(bad, resolve_dns=False)


def test_clone_from_urls_endpoint_downloads_selects_raw_and_syncs(mimvox_test_client, db_session, tmp_path):
    sr = 24000
    t = np.linspace(0.0, 12.0, int(sr * 12.0), endpoint=False, dtype=np.float32)
    f_inst = 120.0 * (2.0 ** (0.25 * np.sin(2.0 * np.pi * 0.4 * t)))
    phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
    wave = (0.3 * np.sin(phase) + 0.1 * np.sin(2.0 * phase)).astype(np.float32)
    for p in (2.5, 5.5, 8.5):
        wave[int(p * sr) : int((p + 0.35) * sr)] = 0.0

    def _fake_download(url, out_dir, idx):
        out = out_dir / f"url_{idx:02d}.wav"
        sf.write(out, wave, sr)
        return out, {"url": url, "title": "Sample YT Clip", "platform": "Youtube", "size_bytes": out.stat().st_size}

    fake_backend = MagicMock(spec=MimvoxTTSBackend)
    fake_backend.base_url = "http://127.0.0.1:8765"
    fake_backend.list_voices = AsyncMock(
        side_effect=[
            [],
            [{"id": "yt-voice", "name": "YT Test", "language": "vi", "trained": False}],
        ]
    )
    fake_backend.rpc = AsyncMock(
        side_effect=[
            {"voice": {"id": "yt-voice", "name": "YT Test"}},
            {"part": {"duration_s": 12.0}},
        ]
    )
    fake_backend.upload_file = AsyncMock(return_value="/staged/candidate_001.wav")

    voice_dir = tmp_path / "voices" / "yt-voice"
    voice_dir.mkdir(parents=True)

    with (
        patch("backend.routes.mimvox._backend", return_value=fake_backend),
        patch("backend.utils.media_ingest.download_audio_from_url", side_effect=_fake_download),
        patch.dict("os.environ", {"MIMVOX_DATA": str(tmp_path)}),
    ):
        resp = mimvox_test_client.post(
            "/mimvox/voices/clone-from-urls",
            json={
                "name": "YT Test",
                "urls": ["https://www.youtube.com/watch?v=test1234567"],
                "language": "vi",
            },
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["voice_id"] == "yt-voice"
    assert body["profile_id"] is not None
    assert body["raw_reference"]["installed"] is True
    assert (voice_dir / "reference.wav").is_file()
    assert db_session.query(DBVoiceProfile).count() == 1


def test_timestamp_parsing_and_reference_preview_endpoints(mimvox_test_client, tmp_path):
    from backend.routes.mimvox import parse_timestamp_seconds, resolve_trim_window

    assert parse_timestamp_seconds("30") == 30.0
    assert parse_timestamp_seconds("00:42") == 42.0
    assert parse_timestamp_seconds("1:02:10") == 3730.0
    assert parse_timestamp_seconds("") is None

    assert resolve_trim_window("00:30", "00:42") == (30.0, 42.0)
    assert resolve_trim_window("00:30", None) == (30.0, 42.0)
    with pytest.raises(ValueError, match="lớn hơn"):
        resolve_trim_window("00:42", "00:30")
    with pytest.raises(ValueError, match="tối thiểu"):
        resolve_trim_window("00:30", "00:31")

    # Test GET reference-info & reference-audio endpoints
    voice_dir = tmp_path / "voices" / "sample-voice"
    voice_dir.mkdir(parents=True)
    sr = 24000
    t = np.linspace(0.0, 4.0, int(sr * 4.0), endpoint=False, dtype=np.float32)
    wave = (0.3 * np.sin(2.0 * np.pi * 135.0 * t)).astype(np.float32)
    sf.write(voice_dir / "reference.wav", wave, sr)
    (voice_dir / "reference.omnivoice.json").write_text(
        json.dumps({"text": "Xin chào cả nhà hôm nay"}), encoding="utf-8"
    )

    with patch.dict("os.environ", {"MIMVOX_DATA": str(tmp_path)}):
        r_info = mimvox_test_client.get("/mimvox/voices/sample-voice/reference-info")
        assert r_info.status_code == 200
        info = r_info.json()
        assert info["has_reference"] is True
        assert info["duration_s"] == 4.0
        assert info["transcript"] == "Xin chào cả nhà hôm nay"
        assert info["median_f0_hz"] is not None

        r_wav = mimvox_test_client.get("/mimvox/voices/sample-voice/reference-audio")
        assert r_wav.status_code == 200
        assert r_wav.content[:4] == b"RIFF"

        # Path traversal rejected
        assert mimvox_test_client.get("/mimvox/voices/..evil/reference-info").status_code == 400
