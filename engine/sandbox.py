"""Single-file, black-box JSON probes. Only the host knows the expected result."""
import json
import os
from pathlib import Path
import re
import secrets
import selectors
import shutil
import subprocess
import tempfile
import time

IMAGE = re.compile(r"(?:[a-z0-9._-]+/)*python@sha256:[0-9a-f]{64}")
BOOT = """import json,sys,io
request=json.load(sys.stdin)
sys.stdin=io.StringIO(json.dumps(request["input"])+"\\n")
exec(compile(request["source"],"candidate.py","exec"),{"__name__":"__main__"})
"""


class Unavailable(Exception):
    pass


def command(docker, socket, name, image):
    return [docker, "--host", "unix://" + str(socket), "run", "--rm", "--name", name,
            "--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--pids-limit=32", "--memory=128m",
            "--cpus=0.5", "--user=65534:65534", "--log-driver=none", "--interactive",
            "--entrypoint=python3", image, "-I", "-S", "-B", "-c", BOOT]


def run(check, source):
    docker = shutil.which("docker")
    socket = next((p for p in (Path("/var/run/docker.sock"), Path.home() / ".docker/run/docker.sock")
                   if p.is_socket()), None)
    if not docker or not os.path.isabs(docker) or not socket:
        raise Unavailable("local Docker unavailable")
    if not IMAGE.fullmatch(check["image"]):
        raise Unavailable("invalid image")
    name = "aek-" + secrets.token_hex(12)
    args = command(docker, socket, name, check["image"])
    env = {"PATH": os.defpath}
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as data:
        env["HOME"] = tmp
        data.write(json.dumps({"source": source.decode(), "input": check["input"]}).encode())
        data.seek(0)
        p = subprocess.Popen(args, cwd=tmp, env=env, stdin=data, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        output = bytearray()
        deadline = time.monotonic() + 20
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(p.stdout, selectors.EVENT_READ)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not sel.select(remaining):
                        raise Unavailable("sandbox timeout")
                    chunk = os.read(p.stdout.fileno(), 8192)
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > 65536:
                        raise Unavailable("output limit")
            code = p.wait(timeout=max(0, deadline - time.monotonic()))
            if code:
                raise Unavailable(f"runner exit {code}, cause unverified")
            return bytes(output)
        except OSError as exc:
            raise Unavailable("runner I/O error") from exc
        except subprocess.TimeoutExpired as exc:
            raise Unavailable("sandbox timeout") from exc
        finally:
            p.stdout.close()
            if p.poll() is None:
                p.kill()
                p.wait()
                try:
                    subprocess.run([*args[:3], "rm", "-f", name], cwd=tmp, env=env, timeout=5, check=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except (OSError, subprocess.SubprocessError):
                    raise Unavailable("check local container " + name) from None
