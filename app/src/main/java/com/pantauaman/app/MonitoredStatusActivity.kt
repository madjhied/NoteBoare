package com.pantauaman.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

/** Halaman status yang selalu dapat dibuka oleh pengguna perangkat (transparansi). */
class MonitoredStatusActivity : AppCompatActivity() {

    private val permLauncher =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
            render()
        }

    private val projectionLauncher =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
            if (res.resultCode == RESULT_OK && res.data != null) {
                MonitorService.startProjection(this, res.resultCode, res.data!!)
                EventLog.add(this, "LAYAR", "Izin tangkap layar diberikan.")
                toast("Tangkap layar aktif.")
            } else {
                toast("Tangkap layar dibatalkan.")
            }
            render()
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!Prefs.isConfigured(this)) {
            startActivity(Intent(this, OnboardingActivity::class.java))
            finish()
            return
        }
        if (!Prefs.paused(this)) MonitorService.start(this)
        render()
    }

    override fun onResume() {
        super.onResume()
        if (Prefs.isConfigured(this)) render()
    }

    private fun render() {
        val col = Ui.column(this)
        val paused = Prefs.paused(this)

        col.addView(
            Ui.badge(
                this,
                if (paused) "PEMANTAUAN DIJEDA" else "PERANGKAT INI SEDANG DIPANTAU",
                if (paused) ContextCompat.getColor(this, R.color.warn)
                else ContextCompat.getColor(this, R.color.ok)
            )
        )

        col.addView(Ui.body(this, "\nData yang dikumpulkan saat aktif:"))
        col.addView(Ui.body(this, featureList()))
        col.addView(Ui.body(this, "Semua data tersimpan lokal di perangkat ini."))

        col.addView(Ui.button(this, "Beri izin (kamera, mikrofon, lokasi, notifikasi)") {
            requestCorePermissions()
        })
        col.addView(Ui.button(this, "Beri izin akses penggunaan aplikasi") {
            startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
        })
        col.addView(Ui.button(this, "Aktifkan tangkap layar") {
            val mpm = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            projectionLauncher.launch(mpm.createScreenCaptureIntent())
        })

        col.addView(Ui.button(this, if (paused) "Lanjutkan pemantauan" else "Jeda pemantauan") {
            val now = !Prefs.paused(this)
            Prefs.setPaused(this, now)
            if (now) {
                MonitorService.stop(this)
                EventLog.add(this, "SISTEM", "Pemantauan dijeda oleh pengguna.")
            } else {
                MonitorService.start(this)
                EventLog.add(this, "SISTEM", "Pemantauan dilanjutkan.")
            }
            render()
        })

        col.addView(Ui.button(this, "Cabut & hapus semua data") {
            AlertDialog.Builder(this)
                .setTitle("Cabut pemantauan?")
                .setMessage("Pemantauan dihentikan dan SEMUA data lokal dihapus. Lanjutkan?")
                .setPositiveButton("Ya, cabut") { _, _ ->
                    MonitorService.stop(this)
                    EventLog.clearAll(this)
                    Prefs.wipe(this)
                    startActivity(Intent(this, OnboardingActivity::class.java))
                    finish()
                }
                .setNegativeButton("Batal", null)
                .show()
        })

        col.addView(Ui.button(this, "Buka Dashboard peninjau (PIN)") {
            startActivity(Intent(this, PinActivity::class.java))
        })

        setContentView(Ui.scroll(this, col))
    }

    private fun featureList(): String {
        val b = StringBuilder()
        if (Prefs.feature(this, Prefs.FEAT_SCREEN)) b.append("• Tangkap layar berkala\n")
        if (Prefs.feature(this, Prefs.FEAT_AUDIO)) b.append("• Klip audio berkala\n")
        if (Prefs.feature(this, Prefs.FEAT_CAMERA)) b.append("• Foto kamera (atas permintaan)\n")
        if (Prefs.feature(this, Prefs.FEAT_LOCATION)) b.append("• Lokasi berkala\n")
        if (Prefs.feature(this, Prefs.FEAT_USAGE)) b.append("• Penggunaan aplikasi & batas layar\n")
        if (b.isEmpty()) b.append("• (tidak ada fitur aktif)\n")
        return b.toString()
    }

    private fun requestCorePermissions() {
        val perms = mutableListOf(
            Manifest.permission.CAMERA,
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.ACCESS_FINE_LOCATION,
            Manifest.permission.ACCESS_COARSE_LOCATION
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            perms.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        val missing = perms.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (missing.isEmpty()) toast("Semua izin inti sudah diberikan.")
        else permLauncher.launch(missing.toTypedArray())
    }

    private fun toast(m: String) = Toast.makeText(this, m, Toast.LENGTH_SHORT).show()
}
