from __future__ import annotations

import base64
import ctypes
import ipaddress
import re
import sys
from typing import Iterable
from urllib.parse import urlparse

DPAPI_PREFIX = "dpapi:v1:"

_BLOCKED_HOSTS = {
    "169.254.169.254",
    "metadata.google.internal",
    "metadata.goog",
    "100.100.100.200",
}

_LOCAL_HTTP_HOSTS = {"localhost", "127.0.0.1", "::1"}

_TOKEN_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+=/]{8,}", re.IGNORECASE),
    re.compile(r"\b(?:sk|tvly|ghp|gsk|xai)-[A-Za-z0-9._\-]{8,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{16,}\b"),
]


# ------------------------------------------------------------------
# Windows DPAPI At-Rest Secret Encryption (Current User Scope)
# ------------------------------------------------------------------
if sys.platform == "win32":
    from ctypes import wintypes

    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    _CRYPTPROTECT_UI_FORBIDDEN = 0x01


def encrypt_secret(plaintext: str) -> str:
    """Encrypt secret at rest with Windows DPAPI (current user scope)."""
    s = plaintext.strip()
    if not s:
        return ""
    if s.startswith(DPAPI_PREFIX):
        return s
    if sys.platform != "win32":
        return s

    raw = s.encode("utf-8")
    in_buf = ctypes.create_string_buffer(raw, len(raw))
    blob_in = _DATA_BLOB(len(raw), in_buf)
    blob_out = _DATA_BLOB()

    ok = _crypt32.CryptProtectData(
        ctypes.byref(blob_in),
        "AlphaSightAPIKey",
        None,
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    )
    if not ok:
        raise RuntimeError("Windows DPAPI encryption failed")
    try:
        encrypted_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return DPAPI_PREFIX + base64.b64encode(encrypted_bytes).decode("ascii")
    finally:
        _kernel32.LocalFree(blob_out.pbData)


def decrypt_secret(stored: str) -> str:
    """Decrypt DPAPI-protected secret, transparently reading legacy plaintext values."""
    s = (stored or "").strip()
    if not s:
        return ""
    if not s.startswith(DPAPI_PREFIX):
        return s
    if sys.platform != "win32":
        return ""

    try:
        raw = base64.b64decode(s[len(DPAPI_PREFIX) :])
    except Exception:
        return ""

    in_buf = ctypes.create_string_buffer(raw, len(raw))
    blob_in = _DATA_BLOB(len(raw), in_buf)
    blob_out = _DATA_BLOB()

    ok = _crypt32.CryptUnprotectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    )
    if not ok:
        return ""
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData).decode("utf-8", errors="ignore")
    finally:
        _kernel32.LocalFree(blob_out.pbData)


def is_encrypted_secret(stored: str) -> bool:
    return bool(stored) and stored.startswith(DPAPI_PREFIX)


# ------------------------------------------------------------------
# URL Validation & Origin Comparison (Anti-SSRF / Anti-Exfiltration)
# ------------------------------------------------------------------
def validate_llm_base_url(url: str) -> str:
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("Base URL 不能为空")
    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()

    if scheme not in ("https", "http"):
        raise ValueError("Base URL 仅支持 https://（本机 Ollama 允许 http://localhost 或 127.0.0.1）")
    if not host:
        raise ValueError("Base URL 缺少有效主机名")
    if parsed.username or parsed.password:
        raise ValueError("Base URL 不允许内嵌用户名或密码")
    if host in _BLOCKED_HOSTS:
        raise ValueError("出于安全限制，不允许访问该目标主机地址")

    # Block link-local IP ranges (cloud metadata endpoints)
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise ValueError("出于安全限制，不允许访问链路本地或保留 IP 地址")
    except ValueError as exc:
        if "安全限制" in str(exc):
            raise

    if scheme == "http" and host not in _LOCAL_HTTP_HOSTS:
        raise ValueError(
            "远程大模型网关必须使用 https:// 加密传输（仅本机 localhost / 127.0.0.1 允许 http://）"
        )

    return cleaned


def same_endpoint_origin(url_a: str, url_b: str) -> bool:
    pa = urlparse(url_a.strip())
    pb = urlparse(url_b.strip())
    return (
        pa.scheme.lower() == pb.scheme.lower()
        and (pa.hostname or "").lower() == (pb.hostname or "").lower()
        and pa.port == pb.port
    )


# ------------------------------------------------------------------
# Secret Redaction for Errors & Logs
# ------------------------------------------------------------------
def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    if not text:
        return ""
    out = str(text)
    for secret in secrets:
        s = (secret or "").strip()
        if len(s) >= 6 and s in out:
            out = out.replace(s, "[REDACTED]")
    for pat in _TOKEN_PATTERNS:
        if pat.groups >= 1:
            out = pat.sub(r"\1[REDACTED]", out)
        else:
            out = pat.sub("[REDACTED]", out)
    return out
