"""Optional access control.

With APP_USERS unset (the demo) everything is open and a typed name is recorded as unverified.
With APP_USERS="name:role:key,..." an action needs that person's key in the X-Access-Key header.
This is a shared-key scheme for a prototype, not single sign-on."""
import os
import secrets

from fastapi import HTTPException, Request

ROLES = ("viewer", "analyst", "approver", "admin")


def users() -> list[tuple[str, str, str]]:
    out = []
    for entry in os.environ.get("APP_USERS", "").split(","):
        parts = entry.strip().split(":", 2)
        if len(parts) == 3 and parts[1] in ROLES and parts[2]:
            out.append(tuple(parts))
    return out


def configured() -> bool:
    return bool(os.environ.get("APP_USERS", "").strip())


def identify(request: Request) -> tuple[str, str] | None:
    """(name, role) for a valid key, else None."""
    given = request.headers.get("x-access-key", "").encode()
    found = None
    for name, role, key in users():
        if secrets.compare_digest(given, key.encode()):
            found = (name, role)
    return found


def require(request: Request, role: str, typed_name: str = "") -> tuple[str, bool]:
    """(who, verified) for someone allowed to act as `role`; 401 or 403 otherwise."""
    if not configured():
        return typed_name, False
    who = identify(request)
    if not who:
        raise HTTPException(401, "enter your access key in Settings")
    if ROLES.index(who[1]) < ROLES.index(role):
        raise HTTPException(403, f"this needs the {role} role; yours is {who[1]}")
    return who[0], True
