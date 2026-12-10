import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shorts_studio/bridge.dart';
import 'package:shorts_studio/youtube_batch_background.dart';

void main(){
  TestWidgetsFlutterBinding.ensureInitialized();
  final calls=<MethodCall>[];
  bool stopped=false,failStart=false;
  final messenger=TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
  setUp((){
    calls.clear();stopped=false;failStart=false;
    messenger.setMockMethodCallHandler(Native.channel,(call)async{
      calls.add(call);
      if(call.method=='batchNotifications')return false;
      if(call.method=='youtubeBatchShouldStop')return stopped;
      if(call.method=='youtubeBatchStart'&&failStart){
        throw PlatformException(code:'STUDIO',message:'Cannot start foreground service');
      }
      return null;
    });
  });
  tearDown(()=>messenger.setMockMethodCallHandler(Native.channel,null));
  test('service starts before transfer and finishes only once',()async{
    final task=YouTubeBatchBackground();
    try{
      await task.start(20,(){});
      expect(calls.map((c)=>c.method),['batchNotifications','youtubeBatchStart']);
      expect(calls.last.arguments,{'total':20});
      await task.status('전송 중',1);
      expect(calls.last.arguments,{'status':'전송 중','sent':1});
      expect(await task.shouldStop(),isFalse);
      stopped=true;
      expect(await task.shouldStop(),isTrue);
    }finally{await task.finish('중단',1);}
    await task.finish('중단',1);
    expect(calls.where((c)=>c.method=='youtubeBatchFinish').length,1);
  });
  test('service start failure does not claim background upload',()async{
    final task=YouTubeBatchBackground();
    failStart=true;
    await expectLater(task.start(1,(){}),throwsA(isA<PlatformException>()));
    expect(await task.shouldStop(),isFalse);
    await task.finish('실패',0);
    expect(calls.any((c)=>c.method=='youtubeBatchFinish'),isFalse);
  });
}
