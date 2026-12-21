"""Exercise the Windows entry point, paths, worker and HTTP server with one local PDD4 model."""

import base64
import contextlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import wave


def main(binary, model):
    api = runpy.run_path(str(Path(__file__).with_name("serve-check.py")))
    env = {**os.environ, "IRODORI_CPU_API_KEY": api["KEY"]}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "日本語 音声"
        root.mkdir()
        wav, voice = root / "録音.wav", root / "音声.voice.gguf"
        wav.write_bytes(base64.b64decode(api["WAVE"]))
        subprocess.run([binary, "voice", "--model", model, "--threads", "4", wav, voice], check=True)
        text, seed = "明日の天気はどうかな？", 42
        output = root / "出力.wav"
        flags = ["--threads", "4"]
        subprocess.run([binary, "say", model, *flags, "--voice", voice, "--seed", str(seed), "--text", text, "-o", output], check=True)
        with wave.open(str(output)) as f:
            assert (f.getnchannels(), f.getframerate(), f.getsampwidth()) == (1, 48000, 2)
            expected = f.readframes(f.getnframes())
        assert len(expected) > 1000 and any(expected)

        body = {"seed": seed, "voice": "test"}
        command = [binary, "worker", model, *flags, "--add-voice", "test=" + str(voice)]
        message = json.dumps(dict(body, type="synthesize", id="1", text=text), ensure_ascii=False)
        answers = subprocess.check_output(command, input=(message + "\n").encode()).splitlines()
        answers = [json.loads(a) for a in answers]
        assert answers[0]["type"] == "ready" and answers[-1]["type"] == "end"
        assert b"".join(base64.b64decode(a["pcm"]) for a in answers[1:-1]) == expected

        command = [binary, "serve", model, *flags, "--port", "0", "--voices-dir", root, "--add-voice", "test=" + str(voice)]
        with api["server"](command, env) as port:
            api["protocol"](port)
            with contextlib.closing(api["connect"](port)) as conn:
                request, success = api["request"], api["success"]
                api["error"](request(conn, "/health", headers={}), 401, "invalid_api_key")
                assert success(request(conn, "/health"))["status"] == "ok"
                for name in ["test", voice.name]:
                    data = dict(body, voice=name, input=text, response_format="pcm", sample_rate=48000)
                    assert success(request(conn, body=data), "audio/pcm") == expected
                options = json.loads(subprocess.check_output([binary, "options", model, "--json"]))["options"]
                if any(o["name"] == "codec_decoder" and "fast-24k" in o["choices"] for o in options):
                    fast = dict(data, codec_decoder="fast-24k")
                    converted = success(request(conn, body=fast), "audio/pcm")
                    assert len(converted) == len(expected) and converted != expected
                    native = success(request(conn, body=dict(fast, sample_rate=24000)), "audio/pcm")
                    assert native == memoryview(converted).cast("h")[::2].tobytes()
                    print("Fast Decoder returned matching 24 and 48 kHz PCM")
                del data["sample_rate"]
                data["response_format"] = "wav"
                assert api["pcm"](success(request(conn, body=data), "audio/wav")) == expected
        api["pdd_models"](binary, [model], env)
        print("UTF-8 paths, voice, say, worker, HTTP and identical 48 kHz PCM passed")


if __name__ == "__main__":
    main(*sys.argv[1:])
