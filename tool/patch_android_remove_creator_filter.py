#!/usr/bin/env python3
"""Remove TikTok account allowlist from the Android automatic production modes.
Keep explicit rights confirmation, canonical URL/duplicate/quality checks and queue safeguards.
"""
from pathlib import Path
from zipfile import ZipFile
import os,re
src=Path("shorts-studio-source.zip")
tmp=src.with_suffix(".unfiltered.tmp")
with ZipFile(src) as z: entries=[(i,z.read(i)) for i in z.infolist()]
files={i.filename:b for i,b in entries}
updates={}
def get(p):return updates.get(p,files[p]).decode().replace("\r\n","\n")
def put(p,s):updates[p]=s.encode()
def rep(p,a,b):
    s=get(p)
    if s.count(a)!=1:raise RuntimeError(f"{p}: unexpected anchor {a[:120]} count={s.count(a)}")
    put(p,s.replace(a,b,1))
p="lib/daily_local_settings.dart"
rep(p,"  final creatorText=TextEditingController();\n","")
rep(p,"        creatorText.text=data['creators'] as String? ?? '';\n","")
rep(p,"  @override void dispose(){\n    creatorText.dispose();\n    super.dispose();\n  }\n","")
rep(p,"        if(!rights||creatorText.text.trim().isEmpty){\n          throw StateError('재게시 허가된 제작자 계정과 권리 확인이 필요합니다.');","        if(!rights){\n          throw StateError('영상 수정·재게시 권한 확인이 필요합니다.');")
rep(p,"'creators':creatorText.text.trim(),'rights':rights,'queueMode':queueMode,","'rights':rights,'queueMode':queueMode,")
s=get(p);start=s.index("              TextField(controller:creatorText,");end=s.index("              CheckboxListTile(",start)
put(p,s[:start]+s[end:])
rep(p,"위 계정의 영상 수정·재게시 권한이 있습니다","검색 대상 영상의 수정·재게시 권한을 확인했습니다")
p="native/android/AndroidDailyScheduler.kt"
s=get(p);start=s.index("        val handles=creators.split");end=s.index("        val prefs=",start)
put(p,s[:start]+'''        if(enabled)require(rights){
            "영상 수정·재게시 권한 확인이 필요합니다."
        }
'''+s[end:])
rep(p,'.putString(CREATORS,handles.joinToString(","))','.remove(CREATORS)')
s=get(p);start=s.index("    fun creatorList(");end=s.index("    fun record(",start)
put(p,s[:start]+'''    fun rightsConfirmed(context:Context):Boolean=
        context.getSharedPreferences(PREF_NAME,Context.MODE_PRIVATE).getBoolean(RIGHTS,false)

'''+s[end:])
rep(p,"        val handles=AndroidDailyScheduler.creatorList(applicationContext)\n        if(handles.isNotEmpty()){","        if(AndroidDailyScheduler.rightsConfirmed(applicationContext)){")
rep(p,"applicationContext,handles,queue","applicationContext,queue")
rep(p,"실패: 재게시 허가 계정이 등록되지 않았어요.","실패: 영상 재게시 권한 확인이 필요합니다.")
rep(p,'            "creators" to (prefs.getString(CREATORS,"") ?: ""),\n',"")
rep(p,"creators:String, rights:Boolean, queueMode:Boolean=false","rights:Boolean, queueMode:Boolean=false")
p="native/android/MainActivity.kt"
rep(p,'                    call.argument<String>("creators")?:"",\n',"")
p="native/android/AndroidHeadlessDailyRunner.kt"
rep(p,"        allowedCreators:List<String>,\n","")
rep(p,"        require(allowedCreators.isNotEmpty())\n","        require(AndroidDailyScheduler.rightsConfirmed(context))\n")
rep(p,'"creators" to allowedCreators,','"rightsConfirmed" to AndroidDailyScheduler.rightsConfirmed(context),')
p="lib/daily_headless_runner.dart"
s=get(p);start=s.index("      final creators=(raw['creators']");end=s.index("      await step(",start)
put(p,s[:start]+'''      if(raw['rightsConfirmed']!=true)throw StateError('영상 수정·재게시 권한 확인이 필요합니다.');
'''+s[end:])
rep(p,"      final searches=creators.toList()..sort();\n","")
rep(p,"      for(final handle in searches){\n        if(uploaded>=target||examined>=maxCandidates)break;\n        for(final topic in topics){","      for(final topic in topics){")
rep(p,"await step('@$handle · $topic 새 영상 검색');","await step('$topic · 전체 TikTok 새 영상 검색');")
rep(p,"query:'site:tiktok.com/@$handle/video/ $topic',","query:'site:tiktok.com $topic',")
rep(p,"if(matched==null||matched.group(1)!.toLowerCase()!=handle)continue;","if(matched==null)continue;")
rep(p,"      }\n      success=uploaded>0;","      success=uploaded>0;")
# Inactive legacy UI-triggered daily route does not filter the worker;
# remove outdated account wording in the current settings page.
p="lib/youtube_settings.dart"
s=get(p)
s=s.replace("허가된 TikTok 영상 검색","TikTok 전체 영상 검색")
put(p,s)
p="pubspec.yaml"
s=get(p)
m=re.search(r"(?m)^version: 0\.21\.(\d+)\+(\d+)[ \t]*$",s)
if not m:raise RuntimeError("Unknown app version")
version=f"version: 0.21.{int(m[1])+1}+{int(m[2])+1}"
put(p,s.replace(m[0],version,1))
# Guard the deployed automation path against accidental reintroduction of account matching.
runner=get("lib/daily_headless_runner.dart")
assert "site:tiktok.com $topic" in runner
assert "!=handle" not in runner and "creators.toList()" not in runner
assert "rightsConfirmed" in runner and "hasScheduledQueue()" in runner
assert "verifyScheduledQueue(videoId)" in runner and "reserveDailySource" in runner
assert "OriginalTextPolicy.hasOverlay" in runner
assert "creatorText" not in get("lib/daily_local_settings.dart")
with ZipFile(tmp,"w") as z:
    for i,b in entries:z.writestr(i,updates.get(i.filename,b))
os.replace(tmp,src)
print("Packaged",version,"Android unrestricted TikTok account search")
