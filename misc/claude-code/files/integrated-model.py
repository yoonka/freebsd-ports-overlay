"""FreeBSD /model PTY smoke test. Uses a new empty workspace and dummy credentials."""
import fcntl
import os
from pathlib import Path
import pty
import re
import resource
import select
import struct
import tempfile
import termios
import time

root = Path.cwd()
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def exercise(home):
    env = dict(PATH='/bin:/usr/bin:/usr/local/bin', HOME=home, TMPDIR=home,
               TERM='xterm-256color', LANG='en_US.UTF-8', FREEBSD_AOT_SEGMENTER='1',
               BUN_CRASH_REPORT_URL='', BUN_ENABLE_CRASH_REPORTING='0', DISABLE_AUTOUPDATER='1',
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1', BUN_FEATURE_FLAG_INTERNAL_FOR_TESTING='1',
               BUN_JSC_crashIfInterpreterIsUsed='1', JSC_SIGNAL_FOR_GC='65',
               ANTHROPIC_BASE_URL='http://127.0.0.1:1', ANTHROPIC_API_KEY='local-dummy',
               HTTPS_PROXY='http://127.0.0.1:1', HTTP_PROXY='http://127.0.0.1:1')
    pid, fd = pty.fork()
    if not pid:
        os.chdir(home)
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 42, 115, 0, 0))
        os.execve('/usr/bin/timeout', ['timeout', '-k', '1', '40', str(root/'bun-int'),
                  '--aot-program-file='+str(root/'trial.graph'), '--aot-program-argv0=claude',
                  '--bare'], env)

    def step(key, expected):
        if key:
            os.write(fd, key)
        data = bytearray()
        end = time.monotonic()+5
        while time.monotonic() < end and select.select([fd], [], [], 0.35 if data else 2)[0]:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            data.extend(chunk)
        plain = re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]|\s+', b'', data)
        if expected.encode() not in plain:
            raise RuntimeError('Missing UI marker '+expected)
    try:
        step(b'', 'tonavigate')
        step(b'\r', 'local-dummy')
        step(b'\033[A', '❯Yes')
        step(b'\r', 'Securitynotes')
        step(b'\r', 'Itrustthisfolder')
        step(b'\033[B', '❯Yes,Itrustthisfolder')
        step(b'\r', '❯')
        for _ in range(3):
            step(b'/model', '/model')
            step(b'\r', 'entertosave')
            step(b'\033[B', '❯Opus')
            step(b'\033', '❯')
            print('picker opened, navigated and dismissed')
        step(b'\x03', 'again')
        os.write(fd, b'\x03')
        time.sleep(0.6)
    finally:
        os.close(fd)
        status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if status:
        raise RuntimeError('unexpected exit '+str(status))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='model-test.', dir='/tmp') as home:
        exercise(home)
