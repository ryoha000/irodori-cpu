"""Compare two local, preloaded servers with the same model, named voice and thread count."""

import argparse
import hashlib
import json
from statistics import median
import time
from urllib.request import Request, urlopen


def measure(port, payload):
    req = Request(f"http://127.0.0.1:{port}/v1/audio/speech", data=payload,
                  headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urlopen(req, timeout=120) as res:
        head = res.read(2)
        first = time.perf_counter()
        data = head + res.read()
        end = time.perf_counter()
        if res.headers.get("X-Sample-Rate") != "48000" or not data or len(data) % 2:
            raise ValueError(f"Invalid 48 kHz PCM from port {port}")
    return (first - start) * 1000, (end - start) * 1000, len(data) / 96000, hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ports", type=int, nargs=2)
    parser.add_argument("--voice", required=True)
    parser.add_argument("--rounds", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--instructions", default="")
    parser.add_argument("--text", action="append")
    parser.add_argument("--decoder", default="original")
    args = parser.parse_args()
    if args.rounds < 1 or len(set(args.ports)) != 2:
        parser.error("Use two different ports and at least one round.")
    texts = args.text or ["おはよう。", "明日の午後は晴れるかな？", "風が気持ちいいね。少し遠回りして帰ろうか。"]
    mismatch = False
    for text in texts:
        payload = json.dumps(dict(input=text, voice=args.voice, seed=args.seed, instructions=args.instructions,
                                  codec_decoder=args.decoder, response_format="pcm", sample_rate=48000)).encode()
        results = {port: [] for port in args.ports}
        for i in range(args.rounds + 1):
            for port in args.ports[::1 if i % 2 else -1]:
                row = measure(port, payload)
                if i:  # Discard one warm-up per server and text.
                    results[port].append(row)
        print(text)
        for port, rows in results.items():
            first, full, seconds, hashes = zip(*rows)
            print(f"  {port}  first {median(first):.1f} ms  full {median(full):.1f} ms  "
                  f"audio {median(seconds):.2f} s  SHA256 {', '.join(sorted(set(hashes)))}")
        if len({row[3] for rows in results.values() for row in rows}) != 1:
            print("  PCM mismatch")
            mismatch = True
    return int(mismatch)


if __name__ == "__main__":
    raise SystemExit(main())
