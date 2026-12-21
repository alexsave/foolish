# Live view of the renders: python3 live.py FOLDER... writes list.js beside live.html with the newest pictures, every 2 seconds.
# Open live.html in a browser; it reloads list.js by itself. Stop it with Ctrl-C.
import os,subprocess,time,re,json,sys
R=sys.argv[1:] or ["/Users/alex/Dev/foolish-bench-history-raw/movie3d-long"]; D=os.path.dirname(os.path.abspath(__file__))
last=[]; age="-1"
while True:
    t0=time.time()
    o=subprocess.run(["find",*R,"(","-name","handoff","-o","-name","pick","-o","-name","tex","-o","-name","live","-o","-name","hud","-o","-name","h",")","-prune","-o","-type","f","(","-name","[0-9]*.png","-o","-name","[0-9]*.jpg",")","-size","+40k","-mmin","-3","-print"],capture_output=True,text=True).stdout
    new=[]
    for f in o.splitlines():
        m=re.search(r"([A-Z]\d\d)/(\d{5})\.(png|jpg)$",f)
        if m and ".part" not in f:
            try: new.append((os.path.getmtime(f),f,m.group(1),int(m.group(2))))
            except OSError: pass
    known={x[1]:x for x in last}; known.update({x[1]:x for x in new}); last=sorted((x for x in known.values() if os.path.exists(x[1])),reverse=True)[:200]
    dirs,big=set(),[]                           # the newest picture of the two newest jobs, then a strip of the rest
    for x in last:
        d=os.path.dirname(x[1])
        if d not in dirs and len(big)<2: dirs.add(d); big.append(x)
    strip,seen=[],{x[1] for x in big}
    for x in last:
        if x[1] in seen or any(y[2]==x[2] and abs(y[3]-x[3])<30 for y in strip): continue
        strip.append(x)
        if len(strip)==12: break
    n=subprocess.run("ps -axo comm | grep -c 'MacOS/Blender$'",shell=True,capture_output=True,text=True).stdout.strip()
    tmp=D+"/list.tmp"; open(tmp,"w").write("show("+json.dumps(dict(now=time.time(),blenders=n,big=big,strip=strip))+")"); os.replace(tmp,D+"/list.js")
    time.sleep(max(.5,2-(time.time()-t0)))
