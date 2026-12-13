package com.pantauaman.app

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.MediaRecorder
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import androidx.core.content.ContextCompat
import com.google.android.gms.location.LocationServices
import java.io.File
import java.io.FileOutputStream
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Service latar depan yang menjalankan pemantauan yang telah disetujui.
 * Menampilkan notifikasi tetap (transparansi) dan menyimpan semua data secara lokal.
 */
class MonitorService : Service() {

    private lateinit var worker: HandlerThread
    private lateinit var handler: Handler

    private var projection: MediaProjection? = null
    private var imageReader: ImageReader? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var screenW = 0
    private var screenH = 0
    private var screenDpi = 0

    private var recording = false
    private var lastAudio = 0L
    private var limitNotified = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        worker = HandlerThread("pantau-worker")
        worker.start()
        handler = Handler(worker.looper)

        val dm = resources.displayMetrics
        screenW = dm.widthPixels
        screenH = dm.heightPixels
        screenDpi = dm.densityDpi

        startForeground(NOTIF_ID, buildNotification())
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_PROJECTION -> {
                val code = intent.getIntExtra("code", 0)
                val data = intent.getParcelableExtra<Intent>("data")
                if (data != null) setupProjection(code, data)
            }
            ACTION_AUDIO_NOW -> handler.post { recordAudioClip() }
            ACTION_SCREEN_NOW -> handler.post { captureScreen() }
        }
        // Mulai / mulai ulang loop berkala
        handler.removeCallbacks(tick)
        handler.post(tick)
        return START_STICKY
    }

    private val tick = object : Runnable {
        override fun run() {
            try {
                if (!Prefs.paused(this@MonitorService)) doPeriodicWork()
            } catch (_: Exception) {
            }
            val sec = Prefs.intervalSeconds(this@MonitorService).coerceAtLeast(15)
            handler.postDelayed(this, sec * 1000L)
        }
    }

    private fun doPeriodicWork() {
        val c = this
        if (Prefs.feature(c, Prefs.FEAT_SCREEN) && projection != null) captureScreen()
        if (Prefs.feature(c, Prefs.FEAT_LOCATION)) captureLocation()

        if (Prefs.feature(c, Prefs.FEAT_AUDIO)) {
            val now = System.currentTimeMillis()
            if (now - lastAudio >= 5 * 60 * 1000L) {
                lastAudio = now
                recordAudioClip()
            }
        }

        if (Prefs.feature(c, Prefs.FEAT_USAGE)) checkScreenLimit()
    }

    // ---------- Tangkap layar ----------
    private fun setupProjection(code: Int, data: Intent) {
        try {
            val mpm = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            projection = mpm.getMediaProjection(code, data)
            projection?.registerCallback(object : MediaProjection.Callback() {
                override fun onStop() {
                    releaseProjection()
                }
            }, handler)

            imageReader = ImageReader.newInstance(screenW, screenH, PixelFormat.RGBA_8888, 2)
            virtualDisplay = projection?.createVirtualDisplay(
                "pantau-cap",
                screenW, screenH, screenDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
                imageReader?.surface, null, handler
            )
        } catch (e: Exception) {
            EventLog.add(this, "SISTEM", "Tangkap layar gagal disiapkan: ${e.message}")
            releaseProjection()
        }
    }

    private fun captureScreen() {
        val reader = imageReader ?: return
        handler.postDelayed({
            try {
                val image = reader.acquireLatestImage() ?: return@postDelayed
                val plane = image.planes[0]
                val buffer = plane.buffer
                val pixelStride = plane.pixelStride
                val rowStride = plane.rowStride
                val rowPadding = rowStride - pixelStride * screenW
                val bmp = Bitmap.createBitmap(
                    screenW + rowPadding / pixelStride,
                    screenH,
                    Bitmap.Config.ARGB_8888
                )
                bmp.copyPixelsFromBuffer(buffer)
                image.close()
                val cropped = Bitmap.createBitmap(bmp, 0, 0, screenW, screenH)

                val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(Date())
                val file = File(EventLog.mediaDir(this, "screen"), "layar_$stamp.png")
                FileOutputStream(file).use { out ->
                    cropped.compress(Bitmap.CompressFormat.PNG, 80, out)
                }
                EventLog.add(this, "LAYAR", file.absolutePath)
            } catch (e: Exception) {
                EventLog.add(this, "SISTEM", "Screenshot gagal: ${e.message}")
            }
        }, 250)
    }

    private fun releaseProjection() {
        try {
            virtualDisplay?.release()
            imageReader?.close()
            projection?.stop()
        } catch (_: Exception) {
        }
        virtualDisplay = null
        imageReader = null
        projection = null
    }

    // ---------- Audio ----------
    private fun recordAudioClip() {
        if (recording) return
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
            != PackageManager.PERMISSION_GRANTED
        ) {
            EventLog.add(this, "SISTEM", "Audio dilewati: izin mikrofon belum diberikan.")
            return
        }
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(Date())
        val file = File(EventLog.mediaDir(this, "audio"), "audio_$stamp.m4a")
        val rec = try {
            @Suppress("DEPRECATION")
            val r = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this)
            else MediaRecorder()
            r.setAudioSource(MediaRecorder.AudioSource.MIC)
            r.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
            r.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
            r.setOutputFile(file.absolutePath)
            r.prepare()
            r.start()
            r
        } catch (e: Exception) {
            EventLog.add(this, "SISTEM", "Rekam audio gagal: ${e.message}")
            return
        }
        recording = true
        handler.postDelayed({
            try {
                rec.stop()
                rec.release()
                EventLog.add(this, "AUDIO", file.absolutePath)
            } catch (e: Exception) {
                EventLog.add(this, "SISTEM", "Audio berhenti gagal: ${e.message}")
            }
            recording = false
        }, 10_000)
    }

    // ---------- Lokasi ----------
    private fun captureLocation() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION)
            != PackageManager.PERMISSION_GRANTED &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION)
            != PackageManager.PERMISSION_GRANTED
        ) return
        try {
            val client = LocationServices.getFusedLocationProviderClient(this)
            client.lastLocation.addOnSuccessListener { loc ->
                if (loc != null) {
                    EventLog.add(
                        this,
                        "LOKASI",
                        "${loc.latitude}, ${loc.longitude} (±${loc.accuracy}m)"
                    )
                }
            }
        } catch (_: SecurityException) {
        } catch (_: Exception) {
        }
    }

    // ---------- Batas waktu layar ----------
    private fun checkScreenLimit() {
        val limit = Prefs.screenLimitMinutes(this)
        if (limit <= 0 || !Usage.hasAccess(this)) return
        val used = Usage.totalMinutesToday(this)
        if (used > limit && !limitNotified) {
            limitNotified = true
            EventLog.add(this, "BATAS", "Batas layar terlampaui: $used/$limit menit.")
            notifyLimit(used, limit)
        }
    }

    private fun notifyLimit(used: Int, limit: Int) {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        val n = Notification.Builder(this, CHANNEL_ID)
            .setContentTitle("Batas waktu layar terlampaui")
            .setContentText("Pemakaian hari ini $used menit (batas $limit).")
            .setSmallIcon(R.drawable.ic_notif)
            .build()
        nm.notify(NOTIF_ID + 1, n)
    }

    // ---------- Notifikasi tetap ----------
    private fun buildNotification(): Notification {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(
                CHANNEL_ID, "Status Pemantauan", NotificationManager.IMPORTANCE_LOW
            )
            ch.description = "Menandakan perangkat sedang dipantau."
            nm.createNotificationChannel(ch)
        }
        val open = PendingIntent.getActivity(
            this, 0,
            Intent(this, MonitoredStatusActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return Notification.Builder(this, CHANNEL_ID)
            .setContentTitle("Perangkat ini sedang dipantau")
            .setContentText("Ketuk untuk melihat detail atau menjeda.")
            .setSmallIcon(R.drawable.ic_notif)
            .setOngoing(true)
            .setContentIntent(open)
            .build()
    }

    override fun onDestroy() {
        super.onDestroy()
        handler.removeCallbacks(tick)
        releaseProjection()
        worker.quitSafely()
    }

    companion object {
        private const val CHANNEL_ID = "pantau"
        private const val NOTIF_ID = 1001

        private const val ACTION_PROJECTION = "proj"
        private const val ACTION_AUDIO_NOW = "audio_now"
        private const val ACTION_SCREEN_NOW = "screen_now"

        private fun send(c: Context, i: Intent) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) c.startForegroundService(i)
            else c.startService(i)
        }

        fun start(c: Context) {
            send(c, Intent(c, MonitorService::class.java))
        }

        fun stop(c: Context) {
            c.stopService(Intent(c, MonitorService::class.java))
        }

        fun startProjection(c: Context, code: Int, data: Intent) {
            val i = Intent(c, MonitorService::class.java)
            i.action = ACTION_PROJECTION
            i.putExtra("code", code)
            i.putExtra("data", data)
            send(c, i)
        }

        fun recordAudioNow(c: Context) {
            val i = Intent(c, MonitorService::class.java)
            i.action = ACTION_AUDIO_NOW
            send(c, i)
        }

        fun captureScreenNow(c: Context) {
            val i = Intent(c, MonitorService::class.java)
            i.action = ACTION_SCREEN_NOW
            send(c, i)
        }
    }
}
