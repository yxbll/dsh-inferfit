"""Per-Host consent for selected Studio features. Grants never go to disk.

These checks add user friction to an already trusted owner action. They are
not a sandbox for malicious plugins running inside the host process.
"""
import secrets
import time


class NeedsConsent(Exception):
    def __init__(self, scopes, key):
        self.scopes = scopes
        self.key = key


class Consent:
    def __init__(self):
        self.granted = set()
        self.pending = {}

    def reset(self):
        self.granted.clear()
        self.pending.clear()

    def expire(self):
        now = time.monotonic()
        self.pending = {key: item for key, item in self.pending.items() if item[0] > now}

    def answer(self, args):
        self.expire()
        key = args.get("request")
        item = self.pending.pop(key, None)
        if not item:
            raise ValueError("consent_expired")
        if args.get("allow") is True:
            self.granted.update(item[1])
        return sorted(self.granted)

    def check(self, scopes):
        needed = sorted(set(scopes) - self.granted)
        if not needed:
            return
        self.expire()
        if len(self.pending) >= 8:
            self.pending.pop(next(iter(self.pending)))
        key = secrets.token_hex(12)
        self.pending[key] = (time.monotonic()+120, needed)
        raise NeedsConsent(needed,key)


def planned(scopes, mode, targets):
    if mode in ("tune","experts"):
        scopes.add("restart")
    if any(uid != "local" for uid in targets):
        scopes.add("ssh")
    if mode != "probe":
        scopes.add("compute")
    else:
        scopes.add("inspect")
    return scopes


def required(op, args, studio):
    if op == "monitor.start":
        return {"sensors"} | ({"ssh"} if studio.uid != "local" else set())
    if op in {"server.verify","server.unlock"} or (op=="server.save" and args.get("auth")=="password"):
        return {"ssh"}
    if op == "models.scan":
        return {"files":{"files"},"services":{"loopback"},"all":{"files","loopback"}}.get(args.get("mode"),set())
    if op == "models.paths" or op == "models.capacity" and args.get("file"):
        return {"files"}
    if op == "provider.models":
        return {"provider"}
    if op == "provider.chat":
        return {"provider","chat"}
    if op == "api.start":
        return {"bridge","forward","provider","chat"} if args.get("inference") is True else {"bridge"}
    if op == "prepare":
        mode = args.get("mode")
        ids = args.get("targets",[]) if mode in ("probe","compare") else [args.get("target")]
        return planned(set(),mode,ids)
    if op == "execute" and studio.jobs.ticket:
        _,_,specs,_,summary,_ = studio.jobs.ticket
        return planned(set(),summary["mode"],[s["id"] for s in specs])
    return set()
