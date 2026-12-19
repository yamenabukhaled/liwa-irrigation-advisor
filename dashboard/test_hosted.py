"""Check the Vercel route independently of the local server and the bots."""
from datetime import datetime
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest import TestCase, mock

from api import outlook
from dashboard import __main__ as server
from dashboard.model import days


class HostedTests(TestCase):
    def request(self, method, weather):
        with HTTPServer(('127.0.0.1', 0), outlook.handler) as httpd, \
                mock.patch.object(server, 'CACHE', None), \
                mock.patch.object(server.irrigation, 'fetch_et0', side_effect=weather):
            worker = Thread(target=httpd.handle_request, daemon=True)
            worker.start()
            conn = HTTPConnection(*httpd.server_address, timeout=5)
            try:
                conn.request(method, '/api/outlook')
                res = conn.getresponse()
                self.assertEqual(res.status, 200)
                return res.read(), int(res.getheader('Cache-Control').split('s-maxage=')[1])
            finally:
                conn.close()
                worker.join(timeout=2)

    def test_live(self):
        today = datetime.now(server.UAE).date()
        rows = list(zip(days(today, 8), [4.1]*8, [25]*8))
        html, ttl = self.request('GET', [rows])
        self.assertIn(b'"source":"live"', html)
        self.assertIn(b'api.fontshare.com', html)
        self.assertIn(b'src="/liwa.jpg"', html)
        self.assertNotIn(b'/*DATA*/', html)
        self.assertNotIn(b'data:image/jpeg', html)
        self.assertTrue(0 < ttl <= 3600)
        self.assertEqual(self.request('HEAD', [rows])[0], b'')

    def test_fallback(self):
        for fault in (OSError('offline'), [[]]):
            html, ttl = self.request('GET', fault)
            self.assertIn(b'"source":"snapshot"', html)
            self.assertTrue(0 < ttl <= 60)
