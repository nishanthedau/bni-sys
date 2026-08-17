"""Admin tracking & analytics: who logged in, from where, on what device.

IP -> ISP / city / country comes from the free ip-api.com endpoint (HTTP only).
Device / OS / browser are parsed from the User-Agent header; screen size,
timezone and language are volunteered by the browser via X-Client-* headers.
"""

import datetime
import ipaddress
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.db.base import Store

_UA_CACHE: dict[str, dict] = {}
_GEO_CACHE: dict[str, dict] = {}


@dataclass
class ClientContext:
    ip: str = ""
    user_agent: str = ""
    screen_size: str = ""
    timezone: str = ""
    language: str = ""
    isp: str = ""
    city: str = ""
    country: str = ""
    device: str = "desktop"
    os: str = "unknown"
    browser: str = "unknown"


def build_client_context(request) -> ClientContext:
    ctx = ClientContext(
        ip=request.client.host if request.client else "",
        user_agent=request.headers.get("user-agent", ""),
        screen_size=request.headers.get("x-client-screen", ""),
        timezone=request.headers.get("x-client-timezone", ""),
        language=request.headers.get("x-client-language", ""),
    )
    parsed = _parse_ua(ctx.user_agent)
    ctx.device, ctx.os, ctx.browser = parsed["device"], parsed["os"], parsed["browser"]
    geo = _lookup_geo(ctx.ip)
    ctx.isp, ctx.city, ctx.country = geo["isp"], geo["city"], geo["country"]
    return ctx


def _parse_ua(ua: str) -> dict:
    if ua in _UA_CACHE:
        return _UA_CACHE[ua]
    low = ua.lower()
    if "mobile" in low or "iphone" in low or "android" in low:
        device = "tablet" if ("ipad" in low or ("android" in low and "mobile" not in low)) else "mobile"
    else:
        device = "desktop"
    if "windows" in low:
        os_name = "Windows"
    elif "android" in low:
        os_name = "Android"
    elif "iphone" in low or "ipad" in low or "ipod" in low or "like mac os" in low:
        os_name = "iOS"
    elif "mac os" in low or "macintosh" in low:
        os_name = "macOS"
    elif "linux" in low:
        os_name = "Linux"
    else:
        os_name = "other"
    if "edg/" in low:
        browser = "Edge"
    elif "firefox/" in low:
        browser = "Firefox"
    elif "samsungbrowser" in low:
        browser = "Samsung Internet"
    elif "chrome/" in low:
        browser = "Chrome"
    elif "safari/" in low:
        browser = "Safari"
    else:
        browser = "other"
    result = {"device": device, "os": os_name, "browser": browser}
    _UA_CACHE[ua] = result
    return result


def _is_public_ip(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def _lookup_geo(ip: str) -> dict:
    empty = {"isp": "", "city": "", "country": ""}
    settings = get_settings()
    if not settings.ip_lookup_enabled or not _is_public_ip(ip):
        return empty
    if ip in _GEO_CACHE:
        return _GEO_CACHE[ip]
    try:
        resp = httpx.get(
            f"http://ip-api.com/json/{ip}",
            params={"fields": "status,isp,city,country"},
            timeout=2,
        )
        data = resp.json()
        result = (
            {"isp": data.get("isp", ""), "city": data.get("city", ""), "country": data.get("country", "")}
            if data.get("status") == "success"
            else empty
        )
    except (httpx.HTTPError, ValueError):
        result = empty
    _GEO_CACHE[ip] = result
    return result


def _now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def log_login(store: Store, member: dict, ctx: ClientContext) -> None:
    store.add(
        "Logins",
        {
            "member_number": member["member_number"],
            "ip": ctx.ip,
            "isp": ctx.isp,
            "city": ctx.city,
            "country": ctx.country,
            "device": ctx.device,
            "os": ctx.os,
            "browser": ctx.browser,
            "screen_size": ctx.screen_size,
            "timezone": ctx.timezone,
            "language": ctx.language,
            "user_agent": ctx.user_agent,
            "created_at": _now(),
        },
    )


def log_action(
    store: Store,
    member: dict,
    action: str,
    detail: str = "",
    ctx: ClientContext | None = None,
) -> None:
    store.add(
        "Activity",
        {
            "member_number": member["member_number"],
            "action": action,
            "detail": detail,
            "ip": ctx.ip if ctx else "",
            "device": ctx.device if ctx else "",
            "os": ctx.os if ctx else "",
            "browser": ctx.browser if ctx else "",
            "created_at": _now(),
        },
    )


def _safe_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def analytics(store: Store, days: int = 7) -> dict:
    """Admin dashboard numbers about logins, devices, places and activity."""
    members = store.read("Members")
    by_number = {m["member_number"]: m.get("name", m["member_number"]) for m in members}
    logins = store.read("Logins")
    activity = store.read("Activity")
    sessions = store.read("Sessions")

    now = datetime.datetime.now()
    cutoff = (now - datetime.timedelta(days=days)).isoformat(timespec="seconds")

    def count_by(key: str, rows: list[dict]) -> list[dict]:
        counts: dict[str, int] = {}
        for r in rows:
            v = (r.get(key) or "").strip() or "unknown"
            counts[v] = counts.get(v, 0) + 1
        return [{"value": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: -x[1])]

    recent_logins = [r for r in logins if r.get("created_at", "") >= cutoff]
    recent_activity = [r for r in activity if r.get("created_at", "") >= cutoff]
    failed_logins = [r for r in activity if r.get("action") == "failed_login"]

    daily_counts: dict[str, int] = {}
    for i in range(days):
        day = (now - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        daily_counts[day] = 0
    for r in recent_logins:
        day = (r.get("created_at") or "")[:10]
        if day in daily_counts:
            daily_counts[day] += 1

    login_counts: dict[str, int] = {}
    for r in logins:
        number = r.get("member_number", "?")
        login_counts[number] = login_counts.get(number, 0) + 1

    return {
        "days": days,
        "total_logins": len(logins),
        "unique_logins": len(login_counts),
        "logins_last_7_days": len(recent_logins),
        "logins_by_member": [
            {"member_number": k, "name": by_number.get(k, k), "count": v}
            for k, v in sorted(login_counts.items(), key=lambda x: -x[1])
        ],
        "logins_by_day": [{"date": k, "count": daily_counts[k]} for k in sorted(daily_counts)],
        "browsers": count_by("browser", logins),
        "os": count_by("os", logins),
        "devices": count_by("device", logins),
        "countries": count_by("country", logins),
        "cities": count_by("city", logins),
        "isps": count_by("isp", logins),
        "active_members_7d": len({r.get("member_number") for r in recent_activity}),
        "activity_count_7d": len(recent_activity),
        "failed_logins": len(failed_logins),
        "sessions_active": len([s for s in sessions if str(s.get("expires_at", "")) >= now.isoformat()]),
        "latest_logins": [
            {
                "member_number": r.get("member_number", ""),
                "name": by_number.get(r.get("member_number", ""), r.get("member_number", "")),
                "ip": r.get("ip", ""),
                "isp": r.get("isp", ""),
                "city": r.get("city", ""),
                "country": r.get("country", ""),
                "device": r.get("device", ""),
                "os": r.get("os", ""),
                "browser": r.get("browser", ""),
                "screen_size": r.get("screen_size", ""),
                "timezone": r.get("timezone", ""),
                "created_at": r.get("created_at", ""),
            }
            for r in sorted(logins, key=lambda x: str(x.get("created_at", "")), reverse=True)[:20]
        ],
    }
