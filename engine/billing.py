"""Integrate measured intervals. Keep daily aggregates separate from the raw timeline."""
from dataclasses import dataclass
from collections import defaultdict
import csv
import math
import sqlite3
import time
from datetime import datetime, date, timedelta
from pathlib import Path

DEFAULT_RATE=0.6

def valid(value, ceiling):
    return type(value) in (int,float) and 0<=value<=ceiling and math.isfinite(value)

def tariff(value):
    return value if valid(value,9999) else DEFAULT_RATE

@dataclass
class Totals:
    seconds:float=0
    kwh:float=0
    cost:float=0
    peak:float=0
    intervals:int=0

    def include(self,d):
        self.seconds+=d.seconds
        self.kwh+=d.kwh
        self.cost+=d.cost
        self.peak=max(self.peak,d.peak)
        self.intervals+=d.intervals

    @property
    def average_w(self):
        return self.kwh*3600000/self.seconds if self.seconds else None

    def daily_projection(self,price):
        return self.average_w*0.024*tariff(price) if self.seconds else None

class Ledger:
    def __init__(self,root):
        self.path=Path(root)/"electricity.sqlite3"
        self.days=defaultdict(Totals)
        self.current=defaultdict(Totals)
        self.previous=None
        self.changed=set()
        self.saved=time.monotonic()
        self.error=False
        self.writable=True
        try:
            if self.path.exists():
                with self.connection() as db:
                    for row in db.execute("SELECT target,source,day,secs,kwh,cost,peak,intervals FROM usage"):
                        self.days[row[:3]]=Totals(*row[3:])
        except sqlite3.Error:
            self.writable=False
            self.error=True

    def connection(self):
        from contextlib import closing
        return closing(sqlite3.connect(self.path,timeout=.5))

    def flush(self):
        if not self.changed or not self.writable:
            return
        self.saved=time.monotonic()
        try:
            with self.connection() as db,db:
                db.execute("CREATE TABLE IF NOT EXISTS usage (target TEXT, source TEXT, day TEXT, secs REAL, kwh REAL, cost REAL, peak REAL, intervals INTEGER, PRIMARY KEY (target,source,day))")
                for key in self.changed:
                    row=self.days[key]
                    db.execute("INSERT OR REPLACE INTO usage VALUES (?,?,?,?,?,?,?,?)",
                               (*key,row.seconds,row.kwh,row.cost,row.peak,row.intervals))
            self.error=False
            self.changed.clear()
        except sqlite3.Error:
            self.error=True

    def pause(self):
        self.previous=None
        self.flush()

    def feed(self,uid,row,interval=2,rate=DEFAULT_RATE,fixed=0):
        estimated=valid(fixed,100000) and fixed>0
        power=fixed if estimated else row.get("power_w")
        channel=(uid,"fixed" if estimated else "gpu")
        stream=(channel, fixed if estimated else row.get("gpu_index"))
        last=self.previous
        self.previous=None
        if not valid(power,100000):
            return
        try:
            stamp=datetime.fromisoformat(row["at"].replace("Z","+00:00"))
            if stamp.tzinfo is None:
                return
            now=stamp.timestamp()
            date.fromtimestamp(now)
        except (ValueError,KeyError,TypeError,AttributeError,OSError,OverflowError):
            return
        if last and last[0]==stream and now<=last[1]:
            self.previous=last
            return
        self.previous=(stream,now,power)
        if not last or last[0]!=stream or now-last[1]>max(3*interval,interval+2):
            return
        _,start,initial=last
        slope=(power-initial)/(now-start)
        pos=start
        while pos<now:
            day=date.fromtimestamp(pos)
            boundary=datetime.combine(day+timedelta(days=1),datetime.min.time()).timestamp()
            end=min(boundary,now) if boundary>pos else now
            left=initial+(pos-start)*slope
            right=initial+(end-start)*slope
            kwh=(end-pos)*(left+right)/7200000
            delta=Totals(end-pos,kwh,kwh*tariff(rate),max(left,right),1)
            key=(*channel,day.isoformat())
            self.current[channel].include(delta)
            self.days[key].include(delta)
            self.changed.add(key)
            pos=end
        if time.monotonic()-self.saved>20:
            self.flush()

    def stats(self,uid,source,period="session",today=None):
        if period=="session":
            return self.current[uid,source]
        day=(today or date.today()).isoformat()
        prefix={"day":day,"month":day[:7],"all":""}[period]
        totals=Totals()
        for (target,channel,stamp),row in self.days.items():
            if target==uid and channel==source and stamp.startswith(prefix):
                totals.include(row)
        return totals

    def export(self,uid,path):
        with Path(path).open("w",encoding="utf-8-sig",newline="") as stream:
            csvout=csv.writer(stream)
            csvout.writerow("date_local source covered_seconds kwh cost_cny average_w peak_w effective_cny_per_kwh intervals".split())
            for (key,source,day),v in sorted(self.days.items(),key=lambda item:item[0][2]):
                if key==uid:
                    csvout.writerow([day,source,round(v.seconds,3),round(v.kwh,10),round(v.cost,10),
                                     v.average_w,v.peak,v.cost/v.kwh if v.kwh else None,v.intervals])
