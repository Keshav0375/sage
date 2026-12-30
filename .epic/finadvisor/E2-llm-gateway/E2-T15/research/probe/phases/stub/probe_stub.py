"""Probe only: tests/kong/stub_openai.py plus modes chosen by X-Stub-Mode. Records the bytes it sends."""

from __future__ import annotations

import base64
import gzip
import http.client
import json
import random
import sys
import time
from http.server import ThreadingHTTPServer
from typing import Any

sys.path.insert(0, "/stub")
import stub_openai as stub  # noqa: E402

http.client._MAXHEADERS = 5000
REPLY_MARK = "MARKER_REPLY_9c2b"


class Handler(stub.StubHandler):
    def do_POST(self) -> None:
        raw = self._read_body()
        mode = set((self.headers.get("X-Stub-Mode") or "").split(","))
        record: dict[str, Any] = {
            "path": self.path,
            "headers": [[k, v] for k, v in self.headers.items()],
            "body_len": len(raw),
            "sent_b64": "",
        }
        stub.RECORDS.append(record)
        try:
            body = json.loads(raw)
        except ValueError:
            body = None
        if not isinstance(body, dict):
            self.reply(record, mode, 400, {"error": {"message": "bad body " + REPLY_MARK}})
        elif "close" in mode:
            self.close_connection = True
        elif "err500" in mode:
            self.reply(record, mode, 500, {"error": {"message": "stub 500 " + REPLY_MARK}})
        elif self.path == "/v1/embeddings":
            self.reply(record, mode, 200, embeddings(body, mode))
        elif body.get("stream") is True:
            self.sse(record, mode, body)
        else:
            payload = stub.chat_reply(body)
            payload["choices"][0]["message"]["content"] = "say " + REPLY_MARK + ' "usage":{"prompt_tokens":1}'
            payload["usage"]["prompt_tokens_details"] = {"cached_tokens": 11}
            payload["system_fingerprint"] = "fp_stub"
            self.reply(record, mode, 200, payload)

    def reply(self, record: dict[str, Any], mode: set[str], status: int, payload: Any) -> None:
        data = json.dumps(payload).encode()
        asked = "gzip" in self.headers.get("Accept-Encoding", "")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if "gzip-always" in mode or ("never-gzip" not in mode and asked):
            data = gzip.compress(data, compresslevel=9)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        record["sent_b64"] = base64.b64encode(data).decode()
        self.wfile.write(data)

    def sse(self, record: dict[str, Any], mode: set[str], body: dict[str, Any]) -> None:
        events = stub.chat_stream_events(body)
        parsed = [json.loads(e) for e in events[:-1]]
        for event in parsed:
            if event["choices"]:
                event["choices"][0]["delta"]["content"] += REPLY_MARK + ' "usage":{"prompt_tokens":1} '
                if "null-usage" in mode:
                    event["usage"] = None
            if event.get("usage"):
                event["usage"]["prompt_tokens_details"] = {"cached_tokens": 11}
        if "null-usage" in mode:
            parsed.append({"choices": [], "usage": None})
        lines = [json.dumps(e, separators=(",", ":")) for e in parsed] + ["[DONE]"]
        eol = "\r\n" if "crlf" in mode else "\n"
        frames = [("data: " + line + eol + eol).encode() for line in lines]
        if "nonl" in mode:  # ends on the usage line: no [DONE], no newline
            frames = frames[:-1]
            frames[-1] = frames[-1].rstrip(b"\r\n")
        pieces: list[bytes] = []
        for frame in frames:
            if "split" in mode and b'"usage":{"' in frame[:2000]:
                cut = [frame[i : i + 17] for i in range(0, len(frame), 17)]
                pieces.extend(cut)
            else:
                pieces.append(frame)
        if "slow-first" in mode:
            time.sleep(0.5)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Transfer-Encoding", "chunked")
        gz = "gzip-always" in mode
        if gz:
            self.send_header("Content-Encoding", "gzip")
            pieces = [gzip.compress(b"".join(pieces))]
        self.end_headers()
        if "slow-first" in mode:
            time.sleep(0.5)
        sent = b""
        try:
            for piece in pieces:
                self._chunk(piece)
                sent += piece
                record["sent_b64"] = base64.b64encode(sent).decode()
                time.sleep(0.3 if ("slow-first" in mode or "slow" in mode) else 0.02)
            self.wfile.write(b"0\r\n\r\n")
            record["finished"] = True
        except OSError:
            record["finished"] = False
            self.close_connection = True


def embeddings(body: dict[str, Any], mode: set[str]) -> dict[str, Any]:
    if "full64" not in mode:
        return stub.embeddings_reply(body)
    rng = random.Random(7)
    data = [
        {"object": "embedding", "index": i, "embedding": [rng.uniform(-1, 1) for _ in range(1024)]}
        for i in range(64)
    ]
    return {"object": "list", "model": body.get("model"), "data": data,
            "usage": {"prompt_tokens": 30000, "total_tokens": 30000}}


ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
