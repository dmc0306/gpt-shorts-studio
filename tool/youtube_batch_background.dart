import 'dart:async';
import 'bridge.dart';

/// Keeps UI-owned transfers alive on Home/lock, without replay after death.
class YouTubeBatchBackground {
  Timer? _poll;
  bool _started=false,_checking=false;
  Future<void> start(int total,void Function() onStop) async {
    if(_started)throw StateError('업로드 작업이 이미 실행 중입니다.');
    await Native.call<bool>('batchNotifications');
    await Native.call('youtubeBatchStart',{'total':total});
    _started=true;
    _poll=Timer.periodic(const Duration(seconds:1),(_)async{
      if(!_started||_checking)return;
      _checking=true;
      try{if(await shouldStop()&&_started)onStop();}
      catch(_){}finally{_checking=false;}
    });
  }
  Future<bool> shouldStop() async =>
    _started&&(await Native.call<bool>('youtubeBatchShouldStop')??false);
  Future<void> status(String text,int sent) async {
    if(_started)await Native.call('youtubeBatchStatus',{'status':text,'sent':sent});
  }
  Future<void> finish(String text,int sent) async {
    _poll?.cancel();_poll=null;
    if(!_started)return;
    _started=false;
    await Native.call('youtubeBatchFinish',{'status':text,'sent':sent});
  }
}
