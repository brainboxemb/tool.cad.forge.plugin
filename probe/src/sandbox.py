# Only fixed trusted probes. No actual OS file or network grants are requested.
# Operations must be unavailable or fail explicitly, never pretend success.
def denied(operation):
    try:
        operation()
    except (OSError, ImportError, NotImplementedError, RuntimeError):
        return
    raise AssertionError("unexpected host capability")

denied(lambda: open("/forge-probe-no-host-file", "rb"))
def entropy():
    import os
    os.urandom(16)
denied(entropy)
def process():
    import subprocess
    subprocess.run(["forge-probe-no-host-process"], check=True)
denied(process)
def network():
    import socket
    socket.socket()
denied(network)
result = "ok"
