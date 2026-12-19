"""Vercel entry point. No bot state, disk cache or background scheduler."""
from datetime import datetime
from http.server import BaseHTTPRequestHandler

from dashboard.__main__ import UAE, load_weather, render
from dashboard.model import build


def response():
    now = datetime.now(UAE)
    weather, source = load_weather(disk_cache=False)
    html = render(build(weather, source), hosted=True)
    # Limit live results to the current UAE date. Retry a snapshot sooner.
    remaining = 86400 - (now.hour * 3600 + now.minute * 60 + now.second)
    ttl = min(remaining, 3600 if source == 'live' else 60)
    return html, ttl


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        html, ttl = response()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', f'public, max-age=0, s-maxage={ttl}')
        self.send_header('Content-Length', str(len(html)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(html)

    do_HEAD = do_GET
