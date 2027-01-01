#!/usr/bin/env python3
"""Live relay for The Bid Game's watch-along view. Python standard library only.

POST <prefix>/<channel>      store and pass on the newest encrypted game state
GET  <prefix>/<channel>/sse  stream it to watchers (server-sent events)
GET  <prefix>/health         liveness check

Holds only the newest message per channel, in memory, for 12 hours. It can't read them:
the key stays in the part of the link after #, which browsers never send to a server.
"""
import json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get('PORT', 8765))
PREFIX = os.environ.get('PREFIX', '/bidgame')
ORIGINS = set(os.environ.get('ORIGINS', 'https://themattulbrich.github.io').split())
MAX_BODY, MAX_CHANNELS, MAX_STREAMS, MAX_PER_CHANNEL = 8192, 300, 150, 40
TTL, HEARTBEAT, STREAM_LIFE = 12 * 3600, 20, 3600
BURST, REFILL = 20, 1.0                       # posts per channel: 20 at once, then one a second
ROUTE = re.compile(re.escape(PREFIX) + r'/(bidgame-[A-Za-z0-9_-]{16})(/sse)?')
BODY = re.compile(rb'[A-Za-z0-9_-]{20,}')

cond = threading.Condition()
channels = {}                                 # id -> dict(msg, seq, at, tokens, tick, streams)
streams = 0


def channel(cid, create):
    """Call with cond held."""
    now = time.monotonic()
    for k in [k for k, c in channels.items() if now - c['at'] > TTL and not c['streams']]:
        del channels[k]
    c = channels.get(cid)
    if c is None and create and len(channels) < MAX_CHANNELS:
        c = channels[cid] = dict(msg=None, seq=0, at=now, tokens=BURST, tick=now, streams=0)
    return c


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version, timeout = 'bidgame-relay', '', 'HTTP/1.1', 30

    def log_message(self, *a):
        pass

    def reply(self, code, body=b'', kind='text/plain'):
        self.send_response(code)
        self.cors()
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        if code >= 400:
            self.send_header('Connection', 'close')
            self.close_connection = True
        self.end_headers()
        self.wfile.write(body)

    def cors(self):
        o = self.headers.get('Origin')
        if o in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', o)
        self.send_header('Vary', 'Origin')

    def route(self, want_sse):
        m = ROUTE.fullmatch(self.path.split('?')[0])
        return m[1] if m and bool(m[2]) == want_sse else None

    def do_POST(self):
        cid = self.route(False)
        if not cid:
            return self.reply(404)
        if self.headers.get('Origin') not in ORIGINS:
            return self.reply(403)
        size = self.headers.get('Content-Length', '')
        if not size.isdigit() or int(size) > MAX_BODY:
            return self.reply(413)
        body = self.rfile.read(int(size))
        if not BODY.fullmatch(body):
            return self.reply(400)
        with cond:
            c = channel(cid, True)
            if c is None:
                code = 503
            else:
                now = time.monotonic()
                c['tokens'] = min(BURST, c['tokens'] + (now - c['tick']) * REFILL)
                c['tick'] = now
                code = 200 if c['tokens'] >= 1 else 429
            if code == 200:
                c['tokens'] -= 1
                c['msg'], c['at'], c['seq'] = body.decode(), now, c['seq'] + 1
                cond.notify_all()
        self.reply(code)

    def do_GET(self):
        global streams
        if self.path.split('?')[0] == PREFIX + '/health':
            return self.reply(200, b'ok')
        cid = self.route(True)
        if not cid:
            return self.reply(404)
        with cond:
            c = channel(cid, True) if streams < MAX_STREAMS else None
            if c is None or c['streams'] >= MAX_PER_CHANNEL:
                c = None
            else:
                c['streams'] += 1
                streams += 1
        if c is None:
            return self.reply(503)
        try:
            self.close_connection = True
            self.send_response(200)
            self.cors()
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache, no-transform')
            self.send_header('X-Accel-Buffering', 'no')
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(b'retry: 3000\n\n')
            self.wfile.flush()
            seen, end = 0, time.monotonic() + STREAM_LIFE
            while time.monotonic() < end:
                with cond:
                    cond.wait_for(lambda: c['seq'] != seen, HEARTBEAT)
                    msg, fresh, seen = c['msg'], c['seq'] != seen, c['seq']
                self.wfile.write(b'data: %s\n\n' % json.dumps({'message': msg}).encode() if fresh else b': still here\n\n')
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with cond:
                c['streams'] -= 1
                streams -= 1


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64


if __name__ == '__main__':
    Server(('127.0.0.1', PORT), Handler).serve_forever()
