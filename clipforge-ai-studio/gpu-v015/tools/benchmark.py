#!/usr/bin/env python3
"""Collect Android diagnostics via authorized USB adb. No root required."""
import argparse, csv, datetime, pathlib, re, subprocess, time
p=argparse.ArgumentParser()
p.add_argument("--package",required=True)
p.add_argument("--seconds",type=int,default=300)
p.add_argument("--interval",type=float,default=5)
p.add_argument("--out",default="gpu-benchmark")
a=p.parse_args()
if not re.fullmatch(r"[A-Za-z0-9_.]+",a.package) or a.seconds<1 or a.interval<1: p.error("invalid arguments")
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
def adb(*args):
    try:
        r=subprocess.run(["adb",*args],capture_output=True,text=True,timeout=20)
        return r.stdout if r.returncode==0 else "ERROR: "+r.stderr
    except subprocess.TimeoutExpired: return "ERROR: timeout"
def save(name,*args): (out/name).write_text(adb(*args),encoding="utf-8")
save("device.txt","shell","getprop")
save("thermal-before.txt","shell","dumpsys","thermalservice")
save("battery-before.txt","shell","dumpsys","battery")
save("gfx-before.txt","shell","dumpsys","gfxinfo",a.package,"reset")
start=time.monotonic();i=0
with (out/"samples.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(["elapsed_s","total_pss_kb","battery_temp_tenths_c","thermal_status"])
    while time.monotonic()-start<a.seconds:
        mem=adb("shell","dumpsys","meminfo",a.package)
        bat=adb("shell","dumpsys","battery")
        thermal=adb("shell","dumpsys","thermalservice")
        (out/("thermal-%04d.txt"%i)).write_text(thermal,encoding="utf-8")
        def match(pattern,s):
            m=re.search(pattern,s,re.I|re.M);return m.group(1) if m else ""
        w.writerow([round(time.monotonic()-start,2),match(r"TOTAL PSS:\\s*(\\d+)",mem) or match(r"^\\s*TOTAL\\s+(\\d+)",mem),match(r"temperature:\\s*(\\d+)",bat),match(r"mStatus=(\\d+)",thermal)])
        f.flush();i+=1
        time.sleep(max(0,min(a.interval,a.seconds-(time.monotonic()-start))))
save("gfx-after.txt","shell","dumpsys","gfxinfo",a.package,"framestats")
save("mem-after.txt","shell","dumpsys","meminfo",a.package)
save("battery-after.txt","shell","dumpsys","battery")
save("thermal-after.txt","shell","dumpsys","thermalservice")
print("Saved",out)
