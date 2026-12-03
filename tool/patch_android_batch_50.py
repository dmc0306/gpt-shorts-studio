#!/usr/bin/env python3
"""Increase Android batch/preview/refill target from 5 to 50; keep one-at-a-time processing."""
from pathlib import Path
from zipfile import ZipFile
import os,re
src=Path("shorts-studio-source.zip")
tmp=src.with_suffix(".batch50.tmp")
with ZipFile(src) as z: entries=[(i,z.read(i)) for i in z.infolist()]
files={i.filename:b for i,b in entries}
updates={}
def get(p):return updates.get(p,files[p]).decode().replace("\r\n","\n")
def put(p,s):updates[p]=s.encode()
def rep(p,a,b,n=1):
    s=get(p)
    if s.count(a)!=n:raise RuntimeError(f"{p}: anchor {a[:120]} count={s.count(a)} expected={n}")
    put(p,s.replace(a,b))

p="lib/auto_batch.dart"
rep(p,"clamp(0,5).toInt()","clamp(0,50).toInt()")
rep(p,"saved<(widget.dailyTriggered?1:5)&&(!previewOnly||previewCount<5)&&!stopping&&!fatal&&processed<60","saved<(widget.dailyTriggered?1:50)&&(!previewOnly||previewCount<50)&&!stopping&&!fatal&&processed<600")
rep(p,"searchRound<9","searchRound<90")
rep(p,"searchRound>=9","searchRound>=90",2)
rep(p,"processed>=60","processed>=600")
rep(p,"후보 처리 60개 제한","후보 처리 600개 제한")
rep(p,"검색 9회 완료","검색 90회 완료")
rep(p,"/9 ·","/90 ·")
rep(p,"/9회","/90회")
rep(p,"widget.dailyTriggered?1:5}","widget.dailyTriggered?1:50}")
rep(p,"/(widget.dailyTriggered?1:5)","/(widget.dailyTriggered?1:50)")
rep(p,"saved==5?","saved==(widget.dailyTriggered?1:50)?")
rep(p,"savedCount==5?","savedCount==(widget.dailyTriggered?1:50)?")
rep(p,"savedCount<5&&","savedCount<(widget.dailyTriggered?1:50)&&")
s=get(p)
s=s.replace("$saved/5","$saved/50").replace("${saved}/5","${saved}/50").replace("$previewCount/5","$previewCount/50")
s=s.replace("혼합 주제 영상 5개","혼합 주제 영상 50개").replace("혼합 영상 5개 저장 완료","혼합 영상 50개 저장 완료").replace("한 번에 5개","한 번에 50개").replace("후보 5개 먼저 보기","후보 50개 먼저 보기").replace("영상 5개 자동 제작","영상 50개 자동 제작")
put(p,s)
# Preserve a usable resume button after the search budget or a shortage, including empty candidate queue.
s=get(p)
s=s.replace("if(savedCount<(widget.dailyTriggered?1:50)&&(store.queue.isNotEmpty||reports.any((r)=>['실패','중단','교체 대상'].contains(r['state']))))","if(savedCount<(widget.dailyTriggered?1:50)&&(savedCount>0||store.queue.isNotEmpty||reports.any((r)=>['실패','중단','교체 대상'].contains(r['state']))))")
# The new Gemini error includes the model name for every HTTP failure. Do not
# treat the model diagnostic itself as a fatal unsupported-model error.
s=s.replace("e.message.contains('모델')||", "e.message.contains('[GEMINI_HTTP_404]')||")
put(p,s)
p="lib/main.dart"
rep(p,"혼합 영상 5개 자동 제작","혼합 영상 50개 자동 제작")
p="native/android/BatchService.kt"
rep(p,"/5개 저장","/50개 저장",2)
rep(p,"saved.coerceIn(0,5)","saved.coerceIn(0,50)",2)
rep(p,"setProgress(5,","setProgress(50,")
rep(p,"acquire(60*60*1000L)","acquire(4*60*60*1000L)")
p="lib/daily_local_settings.dart"
rep(p,"최대 5개","최대 50개",3)
p="lib/daily_headless_runner.dart"
rep(p,"static const maxCandidates=20;","static const dailyMaxCandidates=20;\n  static const refillMaxCandidates=600;")
rep(p,"target=queueMode?5:1;","target=queueMode?50:1;")
rep(p,"      int examined=0;\n      final topics=MixedDiscovery.topics;","""      int examined=0;
      final maxCandidates=queueMode?refillMaxCandidates:dailyMaxCandidates;
      final topics=MixedDiscovery.topics;""")
rep(p,"      for(final topic in topics){","""      // Rotate through existing search phrases instead of asking the same
      // eight broad queries repeatedly. Daily mode retains its old queries.
      final searches=<({String topic,String query})>[
        if(queueMode)
          for(var round=0;round<12;round++)
            for(var i=0;i<topics.length;i++)
              if(round<MixedDiscovery.queries[i].length)
                (topic:topics[i],query:MixedDiscovery.queries[i][round])
        else
          for(final topic in topics)(topic:topic,query:topic),
      ];
      for(final search in searches.take(90)){
          final topic=search.topic;""")
rep(p,"query:'site:tiktok.com $topic',","query:search.query,")
# Keep existing daily 42-minute limit, extend only the queue job. Android may
# still terminate long-running foreground service work earlier.
p="native/android/AndroidHeadlessDailyRunner.kt"
rep(p,"withTimeoutOrNull(42*60*1000L)","withTimeoutOrNull((if(queueMode)180L else 42L)*60*1000L)")
# UI tests target actual changed labels, not unrelated per-request 5s limits.
for p in ["test/auto_batch_ui_test.dart","test/youtube_integration_ui_test.dart"]:
    s=get(p).replace("영상 5개 자동 제작","영상 50개 자동 제작").replace("후보 5개 먼저 보기","후보 50개 먼저 보기")
    put(p,s)
# Exercise the actual 50-item stopping condition with sufficient cached
# fixtures; the preview tests must never need a real search request.
p="test/auto_batch_ui_test.dart"
rep(p,"only exports the missing fifth video","only exports the missing fiftieth video")
rep(p,"'saved':4,'items':[for(var i=0;i<4;i++)","'saved':49,'items':[for(var i=0;i<49;i++)")
rep(p,"expect(latest?['saved'],5);","expect(latest?['saved'],50);")
rep(p,"preview prepares five originals","preview prepares fifty originals")
rep(p,"for(var i=0;i<5;i++)Clip(id:'p$i'","for(var i=0;i<50;i++)Clip(id:'p$i'")
rep(p,"for(var i=0;i<10;i++)Clip(id:'cute$i'","for(var i=0;i<55;i++)Clip(id:'cute$i'")
rep(p,"for(var i=0;i<10;i++)VideoCandidate(clips[i].url,i<5?","for(var i=0;i<55;i++)VideoCandidate(clips[i].url,i<50?")
rep(p,"expect(latest?['previewCount'],5,","expect(latest?['previewCount'],50,",2)
rep(p,"expect(scans,5);","expect(scans,50);")
rep(p,"find.text('1 / 5개')","find.text('1 / 50개')")
rep(p,"i<250;i++","i<500;i++",3)
# Guard the target, search/processing budget and unchanged daily mode.
s=get("lib/auto_batch.dart")
assert "processed<600" in s and "searchRound<90" in s and "previewCount<50" in s
assert "saved<(widget.dailyTriggered?1:50)" in s
assert "target=queueMode?50:1" in get("lib/daily_headless_runner.dart")
assert "verifyScheduledQueue(videoId)" in get("lib/daily_headless_runner.dart")
p="pubspec.yaml"
s=get(p)
m=re.search(r"(?m)^version: 0\.21\.(\d+)\+(\d+)[ \t]*$",s)
if not m:raise RuntimeError("Unknown app version")
version=f"version: 0.21.{int(m[1])+1}+{int(m[2])+1}"
put(p,s.replace(m[0],version,1))
with ZipFile(tmp,"w") as z:
    for i,b in entries:z.writestr(i,updates.get(i.filename,b))
os.replace(tmp,src)
print("Packaged",version,"50-video batch target")
