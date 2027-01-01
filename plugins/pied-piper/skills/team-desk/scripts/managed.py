"""Export macOS managed preferences and read only the forced device assignment."""
import ctypes as c
import json
import plistlib
import sys
import uuid

DOMAIN = "io.github.solanki-aman.piedpiper"
KEY = "TeamAssignment"
LIMIT = 128 * 1024


def forced_value():
    if sys.platform != "darwin":
        return None
    cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    ptr = c.c_void_p
    utf8 = 0x08000100

    def bind(name, result, *args):
        fn = getattr(cf, name)
        fn.argtypes = args
        fn.restype = result
        return fn

    string = bind("CFStringCreateWithCString", ptr, ptr, c.c_char_p, c.c_uint32)
    forced = bind("CFPreferencesAppValueIsForced", c.c_ubyte, ptr, ptr)
    read = bind("CFPreferencesCopyAppValue", ptr, ptr, ptr)
    kind = bind("CFGetTypeID", c.c_ulong, ptr)
    extract = bind("CFStringGetCString", c.c_ubyte, ptr, c.c_char_p, c.c_long, c.c_uint32)
    length = bind("CFStringGetLength", c.c_long, ptr)
    release = bind("CFRelease", None, ptr)
    key = string(None, KEY.encode(), utf8)
    domain = string(None, DOMAIN.encode(), utf8)
    value = None
    try:
        if not key or not domain:
            raise ValueError("Cannot initialize managed preferences")
        if not forced(key, domain):
            return None
        value = read(key, domain)
        buf = c.create_string_buffer(LIMIT + 1)
        if (not value or kind(value) != kind(key) or not extract(value, buf, len(buf), utf8)
                or len(buf.value.decode().encode("utf-16-le")) != 2 * length(value)):
            raise ValueError("Check the managed TeamAssignment string with IT")
        return buf.value.decode()
    finally:
        for item in (value, domain, key):
            if item:
                release(item)


def assignment():
    raw = forced_value()
    if raw is None:
        return None
    data = json.loads(raw)
    if (not isinstance(data, dict) or set(data) != {"version", "organization", "team"}
            or type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("Unsupported managed assignment. Contact IT.")
    return data


def profile(organization, team):
    if team.get("enterprise") != organization["organization"]:
        raise ValueError("Team and enterprise names do not match")
    raw = json.dumps(dict(version=1, organization=organization, team=team),
                     ensure_ascii=False, separators=(",", ":"))
    if len(raw.encode()) > LIMIT:
        raise ValueError("Reduce managed settings to 128 KiB or less")

    def payload(identifier, kind, content):
        return dict(PayloadType=kind, PayloadVersion=1, PayloadIdentifier=identifier,
                    PayloadUUID=str(uuid.uuid5(uuid.NAMESPACE_DNS, identifier)).upper(),
                    PayloadDisplayName="Pied Piper · " + team["team"], PayloadContent=content)

    settings = {DOMAIN: {"Forced": [{"mcx_preference_settings": {KEY: raw}}]}}
    inner = payload(DOMAIN + ".preferences", "com.apple.ManagedClient.preferences", settings)
    outer = payload(DOMAIN + ".assignment", "Configuration", [inner])
    outer["PayloadScope"] = "System"
    return plistlib.dumps(outer)
