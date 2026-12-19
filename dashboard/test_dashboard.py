"""Run with python -m unittest dashboard.test_dashboard."""
import json
from datetime import date, timedelta
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

import irrigation
from .model import build, days, forecast, assess, SAMPLE
from . import __main__ as server


class DashboardTests(TestCase):
    def setUp(self):
        self.data = build()
        self.farms = self.data['farms']

    def test_dataset(self):
        self.assertEqual(build(), self.data)
        self.assertEqual(len(self.farms),42)
        self.assertEqual(len(set(f['id'] for f in self.farms)),42)
        self.assertEqual(len(self.data['past']),56)
        self.assertEqual(Counter(f['risk'] for f in self.farms),dict(clear=20,warning=16,critical=6))
        self.assertEqual(set(f['method'] for f in self.farms),set(irrigation.EFFICIENCY))
        for f in self.farms:
            self.assertTrue(23.13 < f['lat'] < 23.19 and 53.73 < f['lon'] < 53.79)
            self.assertTrue(all(0<x<1200 and 0<y<1100 for x,y in f['polygon']))
            self.assertFalse(set(f['replies']) & set(f['failed']))
            self.assertTrue(set(f['replies']) <= set(self.data['past']))
            self.assertEqual(len(f['history']),9)

    def test_plot_geometry(self):
        # Every marker is internal, even on plots with extra boundary points.
        # Check edge crossings as well as one parcel enclosing another.
        def edges(poly):
            return zip(poly,poly[1:]+poly[:1])

        def inside(point, poly):
            x,y=point
            return sum((b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b)
                       for (a,b),(c,d) in edges(poly))%2==1

        def side(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

        segments=[]
        for i,farm in enumerate(self.farms):
            p=farm['polygon']
            self.assertTrue(inside((farm['x'],farm['y']),p),farm['id'])
            for other in self.farms[:i]:
                q=other['polygon']
                self.assertFalse(inside(p[0],q) or inside(q[0],p),(farm['id'],other['id']))
            for a,b in edges(p):
                self.assertNotEqual(a,b)
                for c,d,name in segments:
                    self.assertFalse(side(a,b,c)*side(a,b,d)<0 and side(c,d,a)*side(c,d,b)<0,
                                     (farm['id'],name))
                segments.append((a,b,farm['id']))

    def test_calculator_and_schedule(self):
        for f in self.farms:
            farm = irrigation.Farm(f['lat'],f['lon'],f['palms'],f['ec'],f['method'],
                                    pump_l_per_min=f['flow'],usual_minutes_per_day=f['minutes'])
            result = irrigation.plan_week(farm,forecast(SAMPLE))
            self.assertEqual(f['need'],result['liters_whole_farm_period'])
            self.assertEqual(f['usual'],result['usual_liters_whole_farm_period'])
            self.assertLessEqual(abs(f['net']-result['saved_liters_whole_farm_period']),1)
            self.assertEqual(sum(s['litres'] for s in f['schedule']),f['need'])
            self.assertEqual(len(f['schedule']),7)
            for s in f['schedule']:
                if s['flush']:
                    self.assertEqual(date.fromisoformat(s['date']).weekday(),5)

    def test_totals(self):
        t=self.data['totals']
        self.assertEqual(t['net'],t['usual']-t['need'])
        self.assertEqual(t['gross']-t['deficit'],t['net'])
        self.assertEqual(t['pct'],round(t['net']/t['usual']*100,1))
        self.assertEqual(sum(f['net']<0 for f in self.farms),6)

    def test_thresholds(self):
        today=date.today()
        def status(ec, rise=0, gap=1, usual=100):
            readings=[((today-timedelta(days=30)).isoformat(),ec-rise),(today.isoformat(),ec)]
            return assess(readings,[(today-timedelta(days=gap)).isoformat()],today,usual,100)
        self.assertEqual(status(6.99,gap=6)['risk'],'clear')
        self.assertEqual(status(7)['risk'],'warning')
        self.assertEqual(status(15.99)['risk'],'warning')
        self.assertEqual(status(16)['risk'],'critical')
        self.assertEqual(status(6,rise=3)['risk'],'critical')
        self.assertEqual(status(6,gap=7)['risk'],'warning')
        self.assertEqual(status(6,usual=99)['risk'],'warning')
        combo=status(17,3,7,70)
        self.assertEqual(combo['risk'],'critical')
        self.assertEqual(len(combo['alerts']),4)
        self.assertEqual(assess([], [today.isoformat()],today,100,100)['risk'],'unknown')

    def test_reject_incomplete_or_stale_weather(self):
        for et in ([0]*8,[None]*8,[4]*7,[float('nan')]*8):
            with self.assertRaises(ValueError):
                forecast(dict(SAMPLE,et0_fao_evapotranspiration=et))
        with self.assertRaises(ValueError):
            forecast(SAMPLE,date(2026,1,1))

    def test_live_cache_fallback_and_stable_baselines(self):
        stamp=server.datetime.now(server.UAE).date()
        rows=list(zip(days(stamp,8),[8]*8,[40]*8))
        with TemporaryDirectory() as folder, mock.patch.object(server,'CACHE',Path(folder)/'cache.json'), \
                mock.patch.object(irrigation,'fetch_et0',return_value=rows) as fetch:
            live=build(*server.load_weather())
            self.assertEqual(live['source'],'live')
            self.assertEqual(server.load_weather()[1],'cached')
            self.assertEqual(fetch.call_count,1)
            self.assertEqual(live['totals']['usual'],self.data['totals']['usual'])
            self.assertLess(live['totals']['net'],0)
            server.CACHE.write_text(json.dumps({}))
            fetch.side_effect=OSError('offline')
            self.assertEqual(server.load_weather(),(SAMPLE,'snapshot'))

    def test_export(self):
        page=server.render(self.data,True)
        self.assertEqual(page.count(b'data:image/jpeg;base64,'),2)
        self.assertNotIn(b'/*DATA*/',page)
        self.assertNotIn(b'whatsapp:+',page)
        self.assertIn(b'Simulated farms',page)
