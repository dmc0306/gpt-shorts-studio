

// Independent foreground service for user-selected YouTube uploads.
class YouTubeUploadService : Service() {
    companion object {
        const val CHANNEL="shorts_youtube_upload"
        const val ID=506
        private var active:YouTubeUploadService?=null
        var requested=false
            private set
        var stopRequested=false
            private set
        private var total=1
        private var sent=0
        private var status="유튜브 업로드 준비 중"
        fun prepare(count:Int) {
            check(!requested){"유튜브 일괄 전송이 이미 진행 중이에요."}
            total=count.coerceAtLeast(1);sent=0;status="유튜브 업로드 준비 중"
            stopRequested=false;requested=true
        }
        fun abortStart(){requested=false;stopRequested=true}
        fun update(text:String,count:Int){
            status=text;sent=count.coerceIn(0,total);active?.refresh()
        }
        fun requestStop(){
            stopRequested=true
            status="전송 중단 요청 · 남은 영상 유지";active?.refresh()
        }
        private fun channel(context:android.content.Context):NotificationManager {
            val manager=context.getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(NotificationChannel(CHANNEL,
                "유튜브 백그라운드 업로드",NotificationManager.IMPORTANCE_LOW))
            return manager
        }
        private fun open(context:android.content.Context):PendingIntent=
            PendingIntent.getActivity(context,506,
                Intent(context,MainActivity::class.java).addFlags(
                    Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        fun complete(context:android.content.Context,text:String,count:Int){
            requested=false
            val manager=channel(context)
            val notice=Notification.Builder(context,CHANNEL)
                .setSmallIcon(android.R.drawable.stat_sys_upload_done)
                .setContentTitle("유튜브 업로드 종료 · $count/$total 개 확인")
                .setContentText(text).setStyle(Notification.BigTextStyle().bigText(text))
                .setContentIntent(open(context)).setAutoCancel(true).build()
            manager.notify(ID+1,notice)
        }
    }
    private var wake:PowerManager.WakeLock?=null
    private val handler=Handler(Looper.getMainLooper())
    private val deadline=Runnable{requestStop();stopSelf()}
    override fun onBind(intent:Intent?):IBinder?=null
    override fun onCreate(){
        super.onCreate();active=this
        channel(this).cancel(ID+1)
        startForeground(ID,notification(),ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC)
        wake=getSystemService(PowerManager::class.java)
            .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"ShortsStudio:YouTubeUpload")
            .apply{acquire(4*60*60*1000L)}
        handler.postDelayed(deadline,4*60*60*1000L)
    }
    override fun onStartCommand(intent:Intent?,flags:Int,startId:Int):Int{
        if(intent?.action=="STOP")requestStop()
        return START_NOT_STICKY
    }
    private fun notification():Notification{
        val stop=PendingIntent.getService(this,507,
            Intent(this,YouTubeUploadService::class.java).setAction("STOP"),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        return Notification.Builder(this,CHANNEL)
            .setSmallIcon(android.R.drawable.stat_sys_upload)
            .setContentTitle("유튜브 업로드 · $sent/$total 개 완료")
            .setContentText(status).setStyle(Notification.BigTextStyle().bigText(status))
            .setContentIntent(open(this)).setOnlyAlertOnce(true).setOngoing(true)
            .setProgress(total,sent,false)
            .addAction(Notification.Action.Builder(null,"중단",stop).build()).build()
    }
    private fun refresh(){
        getSystemService(NotificationManager::class.java).notify(ID,notification())
    }
    override fun onTimeout(startId:Int,fgsType:Int){requestStop();stopSelf()}
    override fun onTaskRemoved(rootIntent:Intent?){
        requestStop();stopSelf();super.onTaskRemoved(rootIntent)
    }
    override fun onDestroy(){
        handler.removeCallbacks(deadline)
        if(wake?.isHeld==true)wake?.release()
        wake=null;active=null;requested=false;stopRequested=true
        stopForeground(STOP_FOREGROUND_REMOVE);super.onDestroy()
    }
}
