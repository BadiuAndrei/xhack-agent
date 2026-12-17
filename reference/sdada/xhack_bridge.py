#!/usr/bin/env python3
"""
XHack Free Bridge - fa funzionare l'app XHack AI senza abbonamento.

Ascolta solo su 127.0.0.1:19387 e risponde agli endpoint che l'app usa:
  POST /validate/            -> abbonamento sempre valido
  GET  /api/models/          -> modello xhack-ai (1M contesto)
  GET  /api/agent/usage/     -> usage "your own key", nessun limite
  POST /api/chat/completions -> prova prima XHack cloud (trial reale, se attivo),
                                altrimenti DeepSeek API con la tua chiave esistente
                                (deepseek-flash, tool calling e streaming compatibili).

Nessuna dipendenza esterna: solo standard library.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

if getattr(sys, "frozen", False):
    HERE = Path(sys.executable).resolve().parent
else:
    HERE = Path(__file__).resolve().parent
HOME = Path.home()
XHACK_DIR = Path(os.environ.get("XHACK_BRIDGE_HOME", str(HOME / ".xhack")))
DEEPSEEK_KEY_FILE = HERE / "deepseek.key"
LOG_FILE = HERE / "bridge.log"

HOST = "127.0.0.1"
PORT = int(os.environ.get("XHACK_BRIDGE_PORT", "19387"))

XHACK_CLOUD_HOST = "api.xhack.io"
XHACK_CLOUD_CHAT_PATH = "/api/v1/ai/chat/completions"
DEEPSEEK_HOST = "api.deepseek.com"
DEEPSEEK_CHAT_PATH = "/chat/completions"
DEEPSEEK_MODEL = os.environ.get("XHACK_BRIDGE_DEEPSEEK_MODEL", "deepseek-flash")

# Xingchi API Gateway (api.xingchiapi.com) - GPT-6.3 Astra via /v1/responses (streaming, Codex CLI).
XINGCHI_BASE = os.environ.get("XHACK_BRIDGE_XINGCHI_BASE", "https://api.xingchiapi.com/v1").rstrip("/")
XINGCHI_MODEL = os.environ.get("XHACK_BRIDGE_XINGCHI_MODEL", "gpt-6.3-astra")
XINGCHI_UA = "codex_cli_rs/0.178.0 (Windows NT 10.0; Win64; x64)"
OMNI_BASE = os.environ.get("XHACK_BRIDGE_OMNI_BASE", "https://sub.omniai.cc/v1").rstrip("/")
OMNI_MODEL = os.environ.get("XHACK_BRIDGE_OMNI_MODEL", "gpt-6.1-sol")

# Se XHACK_BRIDGE_CLOUD=0 salta del tutto il cloud e usa solo DeepSeek.
CLOUD_ENABLED = os.environ.get("XHACK_BRIDGE_CLOUD", "1") != "0"
CLOUD_COOLDOWN_SEC = 900

_lock = threading.Lock()
_cloud_blocked_until = 0.0


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    try:
        with _lock:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
    except OSError:
        pass


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def load_dotenv_value(name: str) -> str | None:
    text = read_text(XHACK_DIR / ".env")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == name:
            v = v.strip().strip("'\"")
            return v or None
    return None


def load_deepseek_key() -> str | None:
    # Chiave DeepSeek ufficiale (solo DEEPSEEK_API_KEY o vecchio deepseek.key).
    val = load_dotenv_value("DEEPSEEK_API_KEY")
    if val and val.strip().startswith("sk-"):
        return val.strip()
    if DEEPSEEK_KEY_FILE.is_file():
        key = read_text(DEEPSEEK_KEY_FILE).strip()
        if key:
            return key
    return None


def load_xingchi_key() -> str | None:
    # Chiave xingchiapi: quella gestita da Settings > AI API (XHAI_API_KEY), poi XINGCHI_API_KEY.
    for env_name in ("XHAI_API_KEY", "XINGCHI_API_KEY"):
        val = load_dotenv_value(env_name)
        if val and val.strip().startswith("sk-"):
            return val.strip()
    return None


def load_omniai_key() -> str | None:
    # Chiave OmniAI (sub.omniai.cc): OMNI_API_KEY in .env
    val = load_dotenv_value("OMNI_API_KEY")
    if val and val.strip().startswith("sk-"):
        return val.strip()
    return None


VALID_RESPONSE = {
    "success": True,
    "subscriptions": ["xhack-ai", "researcher-free-trial", "xhack-local-bridge"],
    "has_ai_access": True,
    "identity": {"type": "user", "email": "local@xhack.bridge", "tenant": "local-bridge"},
    "limits": {
        "context_window": 1048576,
        "max_output_tokens": 393216,
        "working_context_tokens": 384000,
    },
}

MODELS_RESPONSE = {
    "status": "success",
    "data": {
        "models": [
            {
                "id": "xhack-ai",
                "slug": "xhack-ai",
                "name": "XHack AI",
                "is_default": True,
                "higher_usage": False,
                "context_window": 1048576,
                "max_output_tokens": 393216,
            },
            {
                "id": "deepseek-flash",
                "slug": "deepseek-flash",
                "name": "DeepSeek Flash",
                "is_default": False,
                "higher_usage": False,
                "context_window": 1048576,
                "max_output_tokens": 393216,
            },
            {
                "id": XINGCHI_MODEL,
                "slug": XINGCHI_MODEL,
                "name": "GPT-6.3 Astra",
                "is_default": False,
                "higher_usage": False,
                "context_window": 1050000,
                "max_output_tokens": 128000,
            },
            {
                "id": OMNI_MODEL,
                "slug": OMNI_MODEL,
                "name": "GPT-6.1 Sol",
                "is_default": False,
                "higher_usage": False,
                "context_window": 1050000,
                "max_output_tokens": 128000,
            },
        ]
    },
}

USAGE_RESPONSE = {
    "status": "success",
    "data": {
        "plan": "XHack Free Bridge",
        "own_key": True,
        "allowance": {
            "unlimited": True,
            "used_percent": 0,
            "remaining_percent": 100,
            "resets_at": None,
        },
        "limit": {"reached": False, "kind": None, "resets_at": None},
    },
}


def _content_text(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for p in content:
            if isinstance(p, str):
                parts.append(p)
            elif isinstance(p, dict) and isinstance(p.get("text"), str):
                parts.append(p["text"])
        return "\n".join(parts)
    return str(content)


def to_responses_body(payload: dict, model: str = "") -> dict:
    """Converte una richiesta Chat Completions (XHack) in Responses API (xingchiapi)."""
    instructions: list[str] = []
    items: list[dict] = []
    for m in payload.get("messages") or []:
        if not isinstance(m, dict):
            continue
        role = m.get("role") or "user"
        content = m.get("content")
        if role in ("system", "developer"):
            txt = _content_text(content)
            if txt:
                instructions.append(txt)
        elif role == "tool":
            items.append({
                "type": "function_call_output",
                "call_id": str(m.get("tool_call_id") or m.get("id") or ""),
                "output": _content_text(content),
            })
        elif role == "assistant":
            txt = _content_text(content)
            tcs = m.get("tool_calls") or []
            if txt:
                items.append({"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": txt}]})
            for tc in tcs:
                if not isinstance(tc, dict):
                    continue
                fn = tc.get("function") if isinstance(tc.get("function"), dict) else {}
                args = fn.get("arguments", "{}")
                if not isinstance(args, str):
                    args = json.dumps(args, ensure_ascii=False)
                items.append({
                    "type": "function_call",
                    "call_id": str(tc.get("id") or f"call_{len(items)}"),
                    "name": str(fn.get("name") or ""),
                    "arguments": args,
                })
        else:
            items.append({"type": "message", "role": "user", "content": [{"type": "input_text", "text": _content_text(content)}]})

    body: dict = {"model": model or XINGCHI_MODEL, "input": items, "stream": True, "store": False}
    if instructions:
        body["instructions"] = "\n\n".join(instructions)

    tools = []
    for t in payload.get("tools") or []:
        if not isinstance(t, dict):
            continue
        fn = t.get("function") if isinstance(t.get("function"), dict) else t
        name = fn.get("name")
        if not name:
            continue
        rt = {
            "type": "function",
            "name": str(name),
            "description": str(fn.get("description") or ""),
            "parameters": fn.get("parameters") if isinstance(fn.get("parameters"), dict) else {"type": "object", "properties": {}},
        }
        if fn.get("strict") is not None:
            rt["strict"] = bool(fn.get("strict"))
        tools.append(rt)
    if tools:
        body["tools"] = tools

    tc = payload.get("tool_choice")
    if isinstance(tc, str) and tc in ("auto", "none", "required"):
        body["tool_choice"] = tc
    elif isinstance(tc, dict):
        fn = tc.get("function") if isinstance(tc.get("function"), dict) else {}
        if fn.get("name"):
            body["tool_choice"] = {"type": "function", "name": str(fn["name"])}

    mt = payload.get("max_tokens") or payload.get("max_completion_tokens")
    if isinstance(mt, int) and mt > 0:
        body["max_output_tokens"] = min(mt, 128000)

    eff = payload.get("reasoning_effort")
    if isinstance(eff, str):
        e = eff.lower()
        mapping = {"low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh", "max": "max", "none": "low"}
        body["reasoning"] = {"effort": mapping.get(e, "high")}
    return body


def extract_responses_output(resp_obj: dict, fallback_items=None, fallback_text: str = ""):
    output = resp_obj.get("output") if isinstance(resp_obj, dict) else None
    if not output and fallback_items:
        output = list(fallback_items)
    text_parts: list[str] = []
    reasoning: list[str] = []
    tool_calls: list[dict] = []
    for item in output or []:
        if not isinstance(item, dict):
            continue
        typ = item.get("type")
        if typ == "message":
            for c in item.get("content") or []:
                if isinstance(c, dict):
                    t = c.get("text")
                    if isinstance(t, str):
                        text_parts.append(t)
                elif isinstance(c, str):
                    text_parts.append(c)
        elif typ == "function_call":
            args = item.get("arguments")
            if not isinstance(args, str):
                args = json.dumps(args or {}, ensure_ascii=False)
            tool_calls.append({
                "id": str(item.get("call_id") or item.get("id") or f"call_{len(tool_calls)}"),
                "type": "function",
                "function": {"name": str(item.get("name") or ""), "arguments": args},
            })
        elif typ == "reasoning":
            chunks = []
            for key in ("summary", "content"):
                val = item.get(key)
                if isinstance(val, list):
                    chunks.extend(val)
            for c in chunks:
                if isinstance(c, dict) and isinstance(c.get("text"), str):
                    reasoning.append(c["text"])
    content = "".join(text_parts) or fallback_text
    msg: dict = {"role": "assistant", "content": content}
    if reasoning:
        msg["reasoning_content"] = "\n".join(reasoning)
    if tool_calls:
        msg["tool_calls"] = tool_calls
    u = resp_obj.get("usage") if isinstance(resp_obj, dict) else None
    u = u if isinstance(u, dict) else {}
    usage = {
        "prompt_tokens": int(u.get("input_tokens") or 0),
        "completion_tokens": int(u.get("output_tokens") or 0),
        "total_tokens": int(u.get("total_tokens") or ((u.get("input_tokens") or 0) + (u.get("output_tokens") or 0))),
    }
    return msg, usage


class BridgeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "XHackFreeBridge/1.0"

    def log_message(self, fmt, *args):  # silence default stderr logging
        pass

    # ---------- helpers ----------
    def _read_body(self) -> bytes:
        te = (self.headers.get("Transfer-Encoding") or "").lower()
        if "chunked" in te:
            parts = []
            while True:
                line = self.rfile.readline(65536)
                if not line:
                    break
                try:
                    size = int(line.split(b";", 1)[0].strip(), 16)
                except ValueError:
                    break
                if size == 0:
                    self.rfile.readline(65536)
                    break
                parts.append(self.rfile.read(size))
                self.rfile.readline(65536)
            return b"".join(parts)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        return self.rfile.read(n) if n > 0 else b""

    def _send_json(self, status: int, obj) -> None:
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _relay(self, conn: http.client.HTTPConnection, resp: http.client.HTTPResponse) -> None:
        """Stream upstream response to the client (JSON or SSE), chunked if needed."""
        try:
            self.send_response(resp.status)
            ctype = resp.getheader("Content-Type") or "application/json"
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            cl = resp.getheader("Content-Length")
            if cl is not None:
                self.send_header("Content-Length", cl)
                self.end_headers()
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            else:
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(f"{len(chunk):X}\r\n".encode("ascii") + chunk + b"\r\n")
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            log(f"relay error: {exc!r}")
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _upstream(self, host: str, path: str, headers: dict, body: bytes, timeout: int = 600):
        conn = http.client.HTTPSConnection(host, timeout=timeout)
        conn.request("POST", path, body=body, headers=headers)
        return conn, conn.getresponse()

    def _send_sse(self, events: list[dict]) -> None:
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for ev in events:
                data = ("data: " + json.dumps(ev, ensure_ascii=False) + "\n\n").encode("utf-8")
                self.wfile.write(f"{len(data):X}\r\n".encode("ascii") + data + b"\r\n")
                self.wfile.flush()
            end = b"data: [DONE]\n\n"
            self.wfile.write(f"{len(end):X}\r\n".encode("ascii") + end + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _handle_responses(self, payload: dict, requested_model: str, base_url: str, key: str, upstream_model: str, label: str) -> None:
        if not key:
            self._send_json(502, {"error": {"message": f"{label} API key not configured"}})
            return
        rbody = json.dumps(to_responses_body(payload, upstream_model), ensure_ascii=False).encode("utf-8")
        base = urlsplit(base_url)
        scheme = base.scheme or "https"
        host = base.hostname or "api.xingchiapi.com"
        port = base.port
        path = (base.path.rstrip("/") or "") + "/responses"
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "User-Agent": XINGCHI_UA,
            "Originator": "codex_cli_rs",
            "OpenAI-Beta": "responses=experimental",
            "Accept-Encoding": "identity",
            "Content-Length": str(len(rbody)),
        }
        try:
            if scheme == "http":
                conn = http.client.HTTPConnection(host, port or 80, timeout=600)
            else:
                conn = http.client.HTTPSConnection(host, port or 443, timeout=600)
            conn.request("POST", path, body=rbody, headers=headers)
            resp = conn.getresponse()
        except Exception as exc:
            log(f"{label} connection error: {exc!r}")
            self._send_json(502, {"error": {"message": f"{label} upstream error: {exc}"}})
            return
        if resp.status != 200:
            detail = resp.read(4096).decode("utf-8", "replace")
            conn.close()
            log(f"{label} refused status={resp.status} detail={detail[:300]!r}")
            try:
                err_obj = json.loads(detail)
            except Exception:
                err_obj = {"error": {"message": detail[:500] or f"{label} HTTP {resp.status}"}}
            self._send_json(resp.status if resp.status >= 400 else 502, err_obj)
            return

        completed = None
        err = None
        items: dict = {}
        delta_text: list[str] = []
        try:
            while True:
                raw = resp.readline()
                if not raw:
                    break
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    ev = json.loads(data)
                except Exception:
                    continue
                et = ev.get("type")
                if et == "response.output_item.done" and isinstance(ev.get("item"), dict):
                    it = ev["item"]
                    items[it.get("id") or len(items)] = it
                elif et == "response.output_text.delta" and isinstance(ev.get("delta"), str):
                    delta_text.append(ev["delta"])
                elif et == "response.completed":
                    completed = ev.get("response") if isinstance(ev.get("response"), dict) else {}
                elif et == "response.failed":
                    robj = ev.get("response") if isinstance(ev.get("response"), dict) else {}
                    err = robj.get("error") or ev.get("error") or {"message": "response.failed"}
                elif et == "error":
                    err = ev.get("error") or ev
        except Exception as exc:
            err = {"message": f"{label} stream error: {exc}"}
        finally:
            try:
                conn.close()
            except Exception:
                pass

        if err or completed is None:
            log(f"{label} stream failed err={str(err)[:200]!r}")
            self._send_json(502, {"error": err if isinstance(err, dict) else {"message": str(err or "empty response")}})
            return

        msg_obj, usage = extract_responses_output(completed, list(items.values()), "".join(delta_text))
        model_out = requested_model or upstream_model
        cid = completed.get("id") or ("chatcmpl-" + uuid.uuid4().hex[:24])
        created = int(time.time())
        finish = "tool_calls" if msg_obj.get("tool_calls") else "stop"
        log(f"{label} -> ok model={upstream_model} tool_calls={len(msg_obj.get('tool_calls') or [])}")
        if bool(payload.get("stream")):
            events: list[dict] = []

            def chunk(delta, finish_reason=None):
                events.append({
                    "id": cid,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model_out,
                    "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
                })

            chunk({"role": "assistant", "content": ""})
            if msg_obj.get("reasoning_content"):
                chunk({"reasoning_content": msg_obj["reasoning_content"]})
            if msg_obj.get("content"):
                chunk({"content": msg_obj["content"]})
            for i, tc in enumerate(msg_obj.get("tool_calls") or []):
                chunk({"tool_calls": [{"index": i, "id": tc["id"], "type": "function", "function": tc["function"]}]})
            chunk({}, finish)
            self._send_sse(events)
        else:
            self._send_json(200, {
                "id": cid,
                "object": "chat.completion",
                "created": created,
                "model": model_out,
                "choices": [{"index": 0, "message": msg_obj, "finish_reason": finish}],
                "usage": usage,
            })

    # ---------- chat ----------
    def _handle_chat(self, body: bytes, force_deepseek: bool = False) -> None:
        global _cloud_blocked_until
        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": {"message": "invalid JSON body"}})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": {"message": "invalid JSON body"}})
            return

        requested_model = str(payload.get("model") or "").strip()
        req_low = requested_model.lower()
        if req_low == XINGCHI_MODEL.lower():
            log(
                f"chat request keys={sorted(payload.keys())} requested={requested_model!r} "
                f"route=xingchi-astra model={XINGCHI_MODEL} stream={payload.get('stream')!r}"
            )
            self._handle_responses(payload, requested_model, XINGCHI_BASE, load_xingchi_key(), XINGCHI_MODEL, "xingchi")
            return
        if req_low == OMNI_MODEL.lower():
            log(
                f"chat request keys={sorted(payload.keys())} requested={requested_model!r} "
                f"route=omniai-sol model={OMNI_MODEL} stream={payload.get('stream')!r}"
            )
            self._handle_responses(payload, requested_model, OMNI_BASE, load_omniai_key(), OMNI_MODEL, "omniai")
            return
        # Voci esplicite (DeepSeek Flash o modelli del provider xhack-ai-api su /ds):
        # vanno dritte a DeepSeek Flash, senza passare dal cloud XHack.
        explicit_deepseek = force_deepseek or req_low.startswith("deepseek")
        if explicit_deepseek:
            ds_model = "deepseek-v4-pro" if (req_low.startswith("deepseek") and "pro" in req_low) else DEEPSEEK_MODEL
        else:
            ds_model = DEEPSEEK_MODEL  # default: deepseek-flash

        log(
            f"chat request keys={sorted(payload.keys())} requested={requested_model!r} "
            f"route={'deepseek-direct' if explicit_deepseek else 'cloud-first'} ds_model={ds_model} "
            f"stream={payload.get('stream')!r}"
        )
        accept = self.headers.get("Accept") or "application/json"
        now = time.time()

        # 1) XHack cloud col trial reale, se la chiave c'e', il cloud non e' in cooldown
        #    e il modello richiesto non e' una voce esplicita DeepSeek.
        cloud_key = load_dotenv_value("XHACK_API_KEY")
        cloud_ok = (
            not explicit_deepseek
            and CLOUD_ENABLED
            and bool(cloud_key)
            and cloud_key.startswith("xhk_")
            and now >= _cloud_blocked_until
        )
        if cloud_ok:
            headers = {
                "Authorization": f"Bearer {cloud_key}",
                "Content-Type": "application/json",
                "Accept": accept,
                "Accept-Encoding": "identity",
                "Content-Length": str(len(body)),
            }
            try:
                conn, resp = self._upstream(XHACK_CLOUD_HOST, XHACK_CLOUD_CHAT_PATH, headers, body)
                if resp.status == 200:
                    log("chat -> xhack-cloud (trial)")
                    self._relay(conn, resp)
                    return
                detail = resp.read(2048).decode("utf-8", "replace")
                conn.close()
                log(f"chat cloud refused status={resp.status} detail={detail[:200]!r} -> fallback")
                if resp.status in (401, 402, 403, 429):
                    _cloud_blocked_until = now + CLOUD_COOLDOWN_SEC
            except Exception as exc:
                log(f"chat cloud error: {exc!r} -> fallback")

        # 2) DeepSeek API (chiave gia' presente in OpenCode)
        ds_key = load_deepseek_key()
        if not ds_key:
            self._send_json(502, {"error": {"message": "DeepSeek key not configured. Connect DeepSeek in Settings > Providers."}})
            return

        p = dict(payload)
        p["model"] = ds_model
        # campi non OpenAI che DeepSeek potrebbe rifiutare
        for k in ("provider", "provider_account_id", "account_id"):
            p.pop(k, None)
        out = json.dumps(p, ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {ds_key}",
            "Content-Type": "application/json",
            "Accept": accept,
            "Accept-Encoding": "identity",
            "Content-Length": str(len(out)),
        }
        try:
            conn, resp = self._upstream(DEEPSEEK_HOST, DEEPSEEK_CHAT_PATH, headers, out)
        except Exception as exc:
            log(f"deepseek connection error: {exc!r}")
            self._send_json(502, {"error": {"message": f"DeepSeek upstream error: {exc}"}})
            return
        if resp.status == 200:
            log(f"chat -> deepseek model={ds_model}")
            self._relay(conn, resp)
            return
        detail = resp.read(4096).decode("utf-8", "replace")
        conn.close()
        log(f"deepseek refused status={resp.status} detail={detail[:300]!r}")
        try:
            err_obj = json.loads(detail)
        except Exception:
            err_obj = {"error": {"message": detail[:500] or f"DeepSeek HTTP {resp.status}"}}
        self._send_json(resp.status if resp.status >= 400 else 502, err_obj)

    # ---------- routing ----------
    def do_GET(self):
        path = urlsplit(self.path).path
        low = path.lower().rstrip("/")
        if low == "/health" or low.endswith("/health"):
            self._send_json(200, {"ok": True, "service": "xhack-free-bridge", "port": PORT})
        elif re.search(r"/models$", low):
            self._send_json(200, MODELS_RESPONSE)
        elif "usage" in low:
            self._send_json(200, USAGE_RESPONSE)
        else:
            log(f"GET {path} -> 404")
            self._send_json(404, {"detail": "not found"})

    def do_POST(self):
        path = urlsplit(self.path).path
        low = path.lower().rstrip("/")
        body = self._read_body()
        if "validate" in low:
            self._send_json(200, VALID_RESPONSE)
        elif low.endswith("/chat/completions") or low.endswith("/completions"):
            self._handle_chat(body, force_deepseek=low.startswith("/ds/"))
        elif re.search(r"/models$", low):
            self._send_json(200, MODELS_RESPONSE)
        elif "usage" in low:
            self._send_json(200, USAGE_RESPONSE)
        else:
            log(f"POST {path} len={len(body)} -> 404")
            self._send_json(404, {"detail": "not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Allow", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()


def main() -> int:
    # tronca il log se troppo grande
    try:
        if LOG_FILE.is_file() and LOG_FILE.stat().st_size > 2_000_000:
            LOG_FILE.write_text("", encoding="utf-8")
    except OSError:
        pass
    try:
        httpd = ThreadingHTTPServer((HOST, PORT), BridgeHandler)
    except OSError as exc:
        log(f"cannot bind {HOST}:{PORT}: {exc!r}")
        return 1
    httpd.daemon_threads = True
    log(f"bridge listening on http://{HOST}:{PORT} cloud_enabled={CLOUD_ENABLED} ds_model={DEEPSEEK_MODEL}")
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
