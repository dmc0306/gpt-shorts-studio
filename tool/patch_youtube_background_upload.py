#!/usr/bin/env python3
"""Keep manually selected YouTube batch uploads alive on Home/screen lock."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os,re
src=Path("shorts-studio-source.zip")
tmp=src.with_suffix(".youtube-bg.tmp")
with ZipFile(src) as z: entries=[(i,z.read(i)) for i in z.infolist()]
files={i.filename:b for i,b in entries}
updates={}
def get(p): return updates.get(p,files[p]).decode().replace("\r\n","\n")
def put(p,s): updates[p]=s.encode()
def rep(p,a,b):
    s=get(p)
    if s.count(a)!=1: raise RuntimeError(f"{p}: anchor {a[:100]} count={s.count(a)}")
    put(p,s.replace(a,b,1))
p="native/android/BatchService.kt"
assert "class YouTubeUploadService" not in get(p)
put(p,get(p)+Path("tool/YouTubeUploadService.part.kt").read_text())
p="native/android/AndroidManifest.xml"
anchor='        <service android:name=".BatchService" android:exported="false" android:foregroundServiceType="dataSync|mediaProcessing" />'
rep(p,anchor,anchor+'\n        <service android:name=".YouTubeUploadService" android:exported="false" android:foregroundServiceType="dataSync" />')
p="native/android/MainActivity.kt"
rep(p,'            "batchStart" ->', '''            "youtubeBatchStart" -> {
                check(!batchAwake&&!AndroidDailyScheduler.queueActive()){
                    "다른 자동 제작·업로드 작업이 진행 중이에요."
                }
                val count=call.argument<Number>("total")?.toInt()?:0
                require(count in 1..20)
                YouTubeUploadService.prepare(count)
                try{startForegroundService(Intent(this,YouTubeUploadService::class.java))}
                catch(e:Exception){YouTubeUploadService.abortStart();throw e}
                r.success(null)
            }
            "youtubeBatchStatus" -> {
                YouTubeUploadService.update(call.argument<String>("status")?:"전송 중",
                    call.argument<Number>("sent")?.toInt()?:0);r.success(null)
            }
            "youtubeBatchShouldStop" -> r.success(YouTubeUploadService.stopRequested)
            "youtubeBatchBackground" -> r.success(moveTaskToBack(true))
            "youtubeBatchFinish" -> {
                stopService(Intent(this,YouTubeUploadService::class.java))
                YouTubeUploadService.complete(this,call.argument<String>("status")?:"전송 종료",
                    call.argument<Number>("sent")?.toInt()?:0)
                r.success(null)
            }
            "batchStart" ->''')
rep(p,'BatchService.onStop=null;stopService(Intent(this,BatchService::class.java));','BatchService.onStop=null;stopService(Intent(this,BatchService::class.java));if(YouTubeUploadService.requested){YouTubeUploadService.requestStop();stopService(Intent(this,YouTubeUploadService::class.java))};')
p="lib/youtube_batch_publish_screen.dart"
rep(p,"import 'package:flutter/material.dart';","import 'dart:async';\nimport 'package:flutter/material.dart';\nimport 'youtube_batch_background.dart';\nimport 'bridge.dart';")
rep(p,"/// Uploads finished MP4s while this screen remains active, creating YouTube\n/// server-side publishAt schedules. No claim of offline/background uploading.","/// Uploads selected MP4s with a user-started foreground service on Home/lock.")
rep(p,"  final youtube=YouTube.instance;","  final youtube=YouTube.instance;\n  final background=YouTubeBatchBackground();")
rep(p,"  bool loading=true,running=false,cancelRequested=false,needsReconnect=false;","  bool loading=true,running=false,cancelRequested=false,needsReconnect=false,preparing=false;")
rep(p,"    if(running||loading||picked.isEmpty||youtube.uploading)return;","    if(running||preparing||loading||picked.isEmpty||youtube.uploading)return;\n    setState(()=>preparing=true);\n    try{await _prepareBatch();}finally{if(mounted)setState(()=>preparing=false);}\n  }\n\n  Future<void> _prepareBatch()async{")
rep(p,"'전송이 끝나기 전에 앱을 닫으면 남은 영상은 업로드되지 않습니다.\\n\\n'","'홈으로 나가거나 화면을 잠가도 전송은 계속됩니다. '\n        '알림에서 중단할 수 있습니다. 앱 강제 종료 시에는 중단됩니다.\\n\\n'")
rep(p,"    for(final item in items){\n      if(cancelRequested)break;\n      if(!mounted)break;","    try{\n    await background.start(items.length,(){if(mounted)_cancel();});\n    for(final item in items){\n      if(cancelRequested||!mounted)break;\n      if(await background.shouldStop()){cancelRequested=true;break;}\n      if(cancelRequested||!mounted)break;")
rep(p,"      try{\n        final id=await youtube.uploadClip(item);","""      await background.status(message,succeeded);
      if(cancelRequested||!mounted)break;
      try{
        final id=await youtube.uploadClip(item,onProgress:(value){
          if(!mounted||!running||cancelRequested)return;
          setState(()=>message='전송 중: ${item.headline.isEmpty?item.name:item.headline} · ${(value*100).round()}%');
          unawaited(background.status(message,succeeded).catchError((Object _){}));
        });""")
rep(p,"    if(!mounted)return;\n    setState((){\n      active=null;\n      running=false;\n      message=youtubeBatchOutcomeMessage(\n        succeeded:succeeded,failed:failed,\n        unattempted:items.length-attempted,cancelled:cancelRequested)\n        +(lastFailure==null?'':'\\n오류: $lastFailure');\n    });","""    }catch(e){lastFailure=youtubeError(e);}
    finally{
      final summary=youtubeBatchOutcomeMessage(
        succeeded:succeeded,failed:failed,
        unattempted:items.length-attempted,cancelled:cancelRequested)
        +(lastFailure==null?'':'\\n오류: $lastFailure');
      try{await background.finish(summary,succeeded);}catch(_){}
      if(mounted)setState((){
        active=null;
        running=false;
        message=summary;
      });
    }""")
rep(p,"    if(!running)return;\n    setState((){\n      cancelRequested=true;","    if(!running||cancelRequested)return;\n    setState((){\n      cancelRequested=true;")
rep(p,"  @override Widget build(BuildContext context){","""  Future<void> _minimize()async{
    try{await Native.call<bool>('youtubeBatchBackground');}catch(_){}
  }

  @override void dispose(){
    if(running)youtube.cancelUpload();
    super.dispose();
  }

  @override Widget build(BuildContext context){""")
rep(p,"    return Scaffold(\n      appBar:AppBar(title:const Text('유튜브 공개·예약 업로드')),","""    return PopScope(
      canPop:!running,
      onPopInvokedWithResult:(didPop,_) {
        if(!didPop&&running)unawaited(_minimize());
      },
      child:Scaffold(
      appBar:AppBar(title:const Text('유튜브 공개·예약 업로드'),
        actions:[if(running)IconButton(
          tooltip:'백그라운드에서 계속 업로드',
          onPressed:_minimize,icon:const Icon(Icons.minimize))]),""")
rep(p,"'남은 파일을 앱이 꺼진 상태에서 새로 업로드하지는 않습니다.',","'홈으로 나가거나 화면을 잠가도 선택한 파일을 계속 전송합니다. '\n                '알림에서 중단할 수 있습니다. 앱 강제 종료 시에는 중단됩니다.',")
rep(p,"onPressed:running||picked.isEmpty||youtube.uploading?null:_uploadBatch,","onPressed:running||preparing||picked.isEmpty||youtube.uploading?null:_uploadBatch,")
rep(p,"          if(running)\n            OutlinedButton(onPressed:_cancel,child:const Text('전송 중단 · 남은 영상 유지')),","""          if(running)...[
            OutlinedButton(onPressed:cancelRequested?null:_cancel,
              child:const Text('전송 중단 · 남은 영상 유지')),
            TextButton(onPressed:_minimize,
              child:const Text('백그라운드에서 계속 업로드')),
          ],""")
rep(p,"        ]),\n    );\n  }\n}","        ]),\n    ));\n  }\n}")
s=get(p).replace("onPressed:running?null:()=>setState","onPressed:running||preparing?null:()=>setState").replace("onChanged:running?null:","onChanged:running||preparing?null:")
put(p,s)
updates["lib/youtube_batch_background.dart"]=Path("tool/youtube_batch_background.dart").read_bytes()
updates["test/youtube_batch_background_test.dart"]=Path("tool/youtube_batch_background_test.dart").read_bytes()
p="pubspec.yaml"
s=get(p)
m=re.search(r"(?m)^version: 0\.21\.(\d+)\+(\d+)[ \t]*$",s)
if not m: raise RuntimeError("Unknown app version")
version=f"version: 0.21.{int(m[1])+1}+{int(m[2])+1}"
put(p,s.replace(m[0],version,1))
with ZipFile(tmp,"w",compression=ZIP_DEFLATED) as z:
    for i,b in entries:z.writestr(i,updates.get(i.filename,b))
    for name,b in updates.items():
        if name not in files:z.writestr(name,b)
os.replace(tmp,src)
print("Packaged",version,"background YouTube batch upload")
