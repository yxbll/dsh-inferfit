"""Single-account SSH password login, with identity verification before authentication.

Paramiko is imported only when this transport is selected. The user supplies one
password per login, never in the profile, command line or remote job payload.
"""
import base64
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import hmac
import json
from pathlib import Path
import re
import shlex
import socket
import time

from .profile import NAME, require

PIN = re.compile(r"SHA256:[A-Za-z0-9+/]{43}")


class LoginError(ValueError):
    """Errors are codes; never print remote prompts or authentication data."""


class UnknownHost(LoginError):
    def __init__(self, fingerprint):
        super().__init__("ssh_unknown")
        self.fingerprint = fingerprint


@dataclass(frozen=True)
class Endpoint:
    host: str
    port: int
    user: str
    fingerprint: str = ""

    def __post_init__(self):
        for name, value in (("host", self.host), ("user", self.user)):
            require(isinstance(value, str) and re.fullmatch(NAME, value), "ssh."+name)
        require(not self.host.endswith(".invalid"), "ssh.host")
        require(type(self.port) is int and 1 <= self.port <= 65535, "ssh.port")
        require(isinstance(self.fingerprint, str) and
                (not self.fingerprint or PIN.fullmatch(self.fingerprint)), "ssh.fingerprint")

    @classmethod
    def from_ssh(cls, ssh):
        return cls(ssh.get("host",""), ssh.get("port",22), ssh.get("user",""),
                   ssh.get("fingerprint",""))

    @property
    def display(self):
        return f"{self.user}@{self.host}:{self.port}"

    def pinned(self, pin):
        return Endpoint(self.host,self.port,self.user,pin)

    def settings(self):
        return dict(host=self.host,port=self.port,user=self.user,
                    auth="password",fingerprint=self.fingerprint)


@dataclass(frozen=True)
class Login:
    endpoint: Endpoint
    password: str = field(repr=False)

    def __post_init__(self):
        if not isinstance(self.password,str) or not self.password:
            raise LoginError("ssh_password")


def backend():
    try:
        import paramiko
        return paramiko
    except ImportError:
        raise LoginError("ssh_dependency") from None


def host_id(endpoint):
    if endpoint.port==22:
        return endpoint.host
    return f"[{endpoint.host}]:{endpoint.port}"


def verify_key(endpoint, key, known):
    received="SHA256:"+base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")
    if endpoint.fingerprint and not hmac.compare_digest(received,endpoint.fingerprint):
        raise LoginError("ssh_changed")
    if known:
        if key.get_name() not in known or known[key.get_name()]!=key:
            raise LoginError("ssh_changed")
    elif not endpoint.fingerprint:
        raise UnknownHost(received)
    return received


@contextmanager
def connection(login):
    """Direct SSH, no key search, no agent, no keyboard-interactive fallback."""
    ssh=backend()
    node=login.endpoint
    transport=None
    sock=None
    try:
        keys=ssh.HostKeys()
        path=Path.home()/".ssh"/"known_hosts"
        if path.is_file():
            try:
                keys.load(str(path))
            except Exception:
                raise LoginError("ssh_hosts") from None
        known=keys.lookup(host_id(node))
        sock=socket.create_connection((node.host,node.port),timeout=10)
        transport=ssh.Transport(sock)
        transport.banner_timeout=12
        transport.auth_timeout=15
        if known:
            options=transport.get_security_options()
            compatible=tuple(alg for alg in options.key_types if
                             ("ssh-rsa" if alg.startswith("rsa-sha2-") else alg) in known)
            if not compatible:
                raise LoginError("ssh_changed")
            options.key_types=compatible
        transport.start_client(timeout=15)
        pin=verify_key(node,transport.get_remote_server_key(),known)
        pending=transport.auth_password(node.user,login.password,fallback=False)
        if pending or not transport.is_authenticated():
            raise LoginError("ssh_more_auth")
        transport.set_keepalive(20)
        yield transport,pin
    except LoginError:
        raise
    except ssh.BadAuthenticationType:
        raise LoginError("ssh_disabled") from None
    except ssh.AuthenticationException:
        raise LoginError("ssh_rejected") from None
    except (socket.timeout,TimeoutError):
        raise LoginError("ssh_timeout") from None
    except (ssh.SSHException,EOFError,OSError):
        raise LoginError("ssh_connection") from None
    finally:
        if transport is not None:
            transport.close()
        if sock is not None:
            sock.close()


def execute(login,command,payload=b"",*,stop=None,on_line=None,progress=None,
            timeout=60,maximum=256*1024*1024):
    """A binary-safe non-PTY channel. Drain both streams before checking status."""
    with connection(login) as (transport,pin):
        channel=transport.open_session(timeout=15)
        try:
            channel.settimeout(20)
            channel.exec_command(command)
            if payload:
                channel.sendall(payload)
            channel.shutdown_write()
            buf=bytearray()
            last=time.monotonic()
            while True:
                if stop and stop.is_set():
                    return pin,0,b""
                active=False
                if channel.recv_ready():
                    block=channel.recv(65536)
                    active=True
                    buf.extend(block)
                    if on_line:
                        while b"\n" in buf:
                            line,_,buf=buf.partition(b"\n")
                            if line.strip():
                                on_line(bytes(line))
                    if len(buf)>maximum:
                        raise LoginError("ssh_limit")
                if channel.recv_stderr_ready():
                    block=channel.recv_stderr(65536)
                    active=True
                    if progress:
                        progress(block)
                if active:
                    last=time.monotonic()
                elif channel.exit_status_ready() and not channel.recv_ready() and not channel.recv_stderr_ready():
                    break
                elif time.monotonic()-last>timeout:
                    raise LoginError("ssh_timeout")
                else:
                    time.sleep(.04)
            return pin,channel.recv_exit_status(),bytes(buf)
        finally:
            channel.close()


DISCOVER = """import json,os,platform,sys
from pathlib import Path
ids=sorted(os.sched_getaffinity(0))
cpu=next((s.partition(':')[2].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
          if s.startswith('model name')),'')
cores=set()
for i in ids:
    p=Path('/sys/devices/system/cpu/cpu%d/topology'%i)
    try:
        cores.add(tuple(int((p/k).read_text()) for k in ('physical_package_id','core_id')))
    except (ValueError,OSError):
        cores.clear()
        break
host=platform.node()
import re
# Reuse an existing InferFit dataset for this exact host, if present.
folder="InferFit"
if re.fullmatch(r"inferfit-[a-zA-Z0-9]+",host,re.I):
    candidate="InferFit-"+host.split("-")[-1].upper()
    if (Path.home()/candidate).is_dir():
        folder=candidate
print(json.dumps(dict(hostname=host,cpu=cpu,work_dir=folder,physical_cores=len(cores) or None,
                      logical_cpus=len(ids),version=list(sys.version_info[:3]))))
"""


def identify(login):
    pin,code,reply=execute(login,"python3 -c "+shlex.quote(DISCOVER),timeout=20,maximum=32768)
    if code:
        raise LoginError("ssh_linux")
    try:
        data=json.loads(reply)
        if (not re.fullmatch(NAME,data["hostname"]) or not isinstance(data["cpu"],str) or
            not data["cpu"] or not data["cpu"].isprintable() or
            not isinstance(data["logical_cpus"],int) or data["logical_cpus"]<1 or
            list(data["version"][:2])<[3,10]):
            raise ValueError()
    except (ValueError,TypeError,IndexError,KeyError,RecursionError):
        raise LoginError("ssh_linux") from None
    return pin,data
