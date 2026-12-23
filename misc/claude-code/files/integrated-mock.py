"""Check native Claude CLI against an isolated loopback Messages fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import resource
import subprocess
import tempfile
import threading


class Messages(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path.split('?')[0] != '/v1/messages':
            self.send_error(404)
            return
        request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if not request.get('stream') or self.headers.get('x-api-key') != 'local-dummy':
            self.send_error(400)
            return
        test = self.server
        test.calls += 1
        if test.calls > 2:
            self.send_error(400)
            return
        tool_call = test.tool and test.calls == 1
        if test.calls == 2:
            last = request['messages'][-1]
            test.verified = any(item.get('type') == 'tool_result'
                                and item.get('tool_use_id') == 'toolu_test'
                                and not item.get('is_error')
                                and test.expected in json.dumps(item.get('content'))
                                for item in last['content'])
        message = dict(id='msg_fixture', type='message', role='assistant',
                       model=request['model'], content=[], stop_reason=None,
                       stop_sequence=None, usage=dict(input_tokens=5, output_tokens=1))
        block = dict(type='text', text='')
        delta = dict(type='text_delta', text='FreeBSD local reply')
        if tool_call:
            block = dict(type='tool_use', id='toolu_test', name=test.tool, input={})
            delta = dict(type='input_json_delta', partial_json=json.dumps(test.params))
        events = [
            dict(type='message_start', message=message),
            dict(type='content_block_start', index=0, content_block=block),
            dict(type='content_block_delta', index=0, delta=delta),
            dict(type='content_block_stop', index=0),
            dict(type='message_delta', delta=dict(stop_reason='tool_use' if tool_call else 'end_turn',
                                                 stop_sequence=None), usage=dict(output_tokens=4)),
            dict(type='message_stop')]
        body = ''.join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def check(tool, command='uname -s', expected='FreeBSD'):
    path = "/bin:/usr/bin:/usr/local/bin"
    root = Path.cwd()
    with tempfile.TemporaryDirectory(dir=root) as home, ThreadingHTTPServer(('127.0.0.1', 0), Messages) as server:
        server.calls = 0
        server.verified = False
        server.tool = tool
        fixture = Path(home)/'fixture.txt'
        fixture.write_text('native-fixture-3789')
        server.params = dict(command=command) if tool == 'Bash' else dict(file_path=str(fixture))
        server.expected = expected if tool == 'Bash' else fixture.read_text()
        env = dict(BUN_JSC_crashIfInterpreterIsUsed='1', JSC_SIGNAL_FOR_GC='65', PATH=path,
                   HOME=home, TMPDIR=home, LANG='en_US.UTF-8', BUN_ENABLE_CRASH_REPORTING='0',
                   BUN_CRASH_REPORT_URL='', FREEBSD_AOT_SEGMENTER='1',
                   BUN_FEATURE_FLAG_INTERNAL_FOR_TESTING='1', DISABLE_AUTOUPDATER='1',
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1', ANTHROPIC_API_KEY='local-dummy',
                   ANTHROPIC_BASE_URL=f'http://127.0.0.1:{server.server_port}',
                   HTTPS_PROXY='http://127.0.0.1:1', HTTP_PROXY='http://127.0.0.1:1',
                   NO_PROXY='127.0.0.1,localhost')
        prompt = {'Read':'Read fixture.txt', 'Bash':'Run '+command, '':'Say hello'}[tool]
        cmd = [str(root/'bun-int'), '--aot-program-file='+str(root/'trial.graph'),
               '--aot-program-argv0=claude', '--bare', '-p', '--no-session-persistence',
               prompt, '--tools', tool]
        if tool:
            cmd += ['--allowedTools', f'Bash({command})' if tool == 'Bash' else 'Read']
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run(cmd, cwd=home, env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=25)
        finally:
            server.shutdown()
        if (result.returncode or result.stdout.strip() != b'FreeBSD local reply'
                or server.calls != (2 if tool else 1) or (tool and not server.verified)):
            raise RuntimeError((tool, server.calls, result.returncode, result.stderr[:450]))
        print(command if tool == 'Bash' else tool or 'stream', 'passed', server.calls, 'requests')


if __name__ == '__main__':
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    for case in ('', 'Read', 'Bash'):
        check(case)
    check('Bash', 'git --version', 'git version ')
