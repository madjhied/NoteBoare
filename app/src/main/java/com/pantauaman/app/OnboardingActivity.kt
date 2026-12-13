package com.pantauaman.app

import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity

/**
 * Layar pertama: penjelasan jujur + PERSETUJUAN eksplisit dari orang yang akan dipantau,
 * pemilihan fitur, dan penetapan PIN untuk membuka Dashboard peninjau.
 */
class OnboardingActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        if (Prefs.isConfigured(this)) {
            startActivity(Intent(this, MonitoredStatusActivity::class.java))
            finish()
            return
        }

        val col = Ui.column(this)
        col.addView(Ui.title(this, "PantauAman — Pemantauan Transparan"))

        col.addView(
            Ui.body(
                this,
                "Aplikasi ini memantau perangkat ini SECARA TERBUKA. Selama aktif:\n" +
                    "• Notifikasi tetap menandakan perangkat sedang dipantau.\n" +
                    "• Indikator kamera/mikrofon bawaan Android akan menyala.\n" +
                    "• Halaman status bisa dibuka kapan saja oleh pengguna perangkat.\n" +
                    "• Pemantauan bisa DIJEDA atau DICABUT kapan saja dari perangkat ini.\n\n" +
                    "Semua data disimpan LOKAL di perangkat ini (tidak dikirim ke server).\n\n" +
                    "Hukum: memantau orang dewasa tanpa persetujuannya dapat melanggar hukum. " +
                    "Hanya lanjutkan jika pengguna perangkat ini mengetahui dan menyetujuinya."
            )
        )

        col.addView(Ui.body(this, "\nData yang ingin dikumpulkan (bisa diubah nanti):"))
        val cScreen = Ui.check(this, "Tangkap layar berkala", true)
        val cAudio = Ui.check(this, "Rekam klip audio berkala", true)
        val cCamera = Ui.check(this, "Foto kamera depan/belakang (atas permintaan)", true)
        val cLoc = Ui.check(this, "Lokasi berkala", true)
        val cUsage = Ui.check(this, "Penggunaan aplikasi & batas waktu layar", true)
        col.addView(cScreen); col.addView(cAudio); col.addView(cCamera); col.addView(cLoc); col.addView(cUsage)

        col.addView(Ui.body(this, "\nPIN untuk membuka Dashboard peninjau (min. 4 digit):"))
        val pin = EditText(this)
        pin.inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
        pin.hint = "PIN"
        col.addView(pin)

        val pin2 = EditText(this)
        pin2.inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
        pin2.hint = "Ulangi PIN"
        col.addView(pin2)

        val consent = Ui.check(
            this,
            "Saya pengguna perangkat ini / wali yang sah, dan saya MENYETUJUI pemantauan di atas.",
            false
        )
        col.addView(consent)

        col.addView(Ui.button(this, "Setuju & Aktifkan Pemantauan") {
            val p = pin.text.toString().trim()
            when {
                !consent.isChecked ->
                    toast("Anda harus menyetujui pemantauan untuk melanjutkan.")
                p.length < 4 ->
                    toast("PIN minimal 4 digit.")
                p != pin2.text.toString().trim() ->
                    toast("PIN tidak sama.")
                else -> {
                    Prefs.setFeature(this, Prefs.FEAT_SCREEN, cScreen.isChecked)
                    Prefs.setFeature(this, Prefs.FEAT_AUDIO, cAudio.isChecked)
                    Prefs.setFeature(this, Prefs.FEAT_CAMERA, cCamera.isChecked)
                    Prefs.setFeature(this, Prefs.FEAT_LOCATION, cLoc.isChecked)
                    Prefs.setFeature(this, Prefs.FEAT_USAGE, cUsage.isChecked)
                    Prefs.setPin(this, p)
                    Prefs.setConsent(this, true)
                    Prefs.setPaused(this, false)
                    Prefs.setConfigured(this, true)
                    EventLog.add(this, "SISTEM", "Pemantauan diaktifkan dengan persetujuan pengguna.")
                    startActivity(Intent(this, MonitoredStatusActivity::class.java))
                    finish()
                }
            }
        })

        setContentView(Ui.scroll(this, col))
    }

    private fun toast(m: String) = Toast.makeText(this, m, Toast.LENGTH_LONG).show()
}
