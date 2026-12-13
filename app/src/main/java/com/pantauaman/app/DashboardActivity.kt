package com.pantauaman.app

import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import java.io.File

class DashboardActivity : AppCompatActivity() {

    private lateinit var adapter: LogAdapter

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val col = Ui.column(this)
        col.addView(Ui.title(this, "Dashboard Peninjau"))

        if (Prefs.feature(this, Prefs.FEAT_CAMERA)) {
            col.addView(Ui.button(this, "Foto kamera depan sekarang") { capture(true) })
            col.addView(Ui.button(this, "Foto kamera belakang sekarang") { capture(false) })
        }
        if (Prefs.feature(this, Prefs.FEAT_AUDIO)) {
            col.addView(Ui.button(this, "Rekam audio 10 detik sekarang") {
                MonitorService.recordAudioNow(this)
                toast("Merekam audio...")
            })
        }
        if (Prefs.feature(this, Prefs.FEAT_SCREEN)) {
            col.addView(Ui.button(this, "Tangkap layar sekarang") {
                MonitorService.captureScreenNow(this)
                toast("Jika tangkap layar aktif, screenshot diambil.")
            })
        }

        if (Prefs.feature(this, Prefs.FEAT_USAGE)) {
            col.addView(Ui.body(this, "\nBatas waktu layar (menit, 0 = tanpa batas):"))
            val limit = EditText(this)
            limit.inputType = InputType.TYPE_CLASS_NUMBER
            limit.setText(Prefs.screenLimitMinutes(this).toString())
            col.addView(limit)
            col.addView(Ui.button(this, "Simpan batas") {
                val v = limit.text.toString().toIntOrNull() ?: 0
                Prefs.setScreenLimitMinutes(this, v)
                toast("Batas disimpan: $v menit")
            })
            col.addView(Ui.button(this, "Lihat laporan penggunaan aplikasi") {
                showScrollDialog("Penggunaan aplikasi hari ini", Usage.topReport(this))
            })
        }

        col.addView(Ui.body(this, "\nInterval tangkapan berkala (detik):"))
        val interval = EditText(this)
        interval.inputType = InputType.TYPE_CLASS_NUMBER
        interval.setText(Prefs.intervalSeconds(this).toString())
        col.addView(interval)
        col.addView(Ui.button(this, "Simpan interval") {
            val v = (interval.text.toString().toIntOrNull() ?: 60).coerceAtLeast(15)
            Prefs.setIntervalSeconds(this, v)
            MonitorService.start(this) // terapkan ulang
            toast("Interval disimpan: $v detik")
        })

        col.addView(Ui.button(this, "Ekspor log ke berkas teks") {
            val path = EventLog.export(this)
            showScrollDialog("Ekspor selesai", "Tersimpan di:\n$path")
        })

        col.addView(Ui.body(this, "\nRiwayat aktivitas (ketuk item media untuk membuka):"))

        val rv = RecyclerView(this)
        rv.layoutManager = LinearLayoutManager(this)
        val lp = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            Ui.dp(this, 320)
        )
        rv.layoutParams = lp
        adapter = LogAdapter(EventLog.recent(this)) { entry -> onEntryClick(entry) }
        rv.adapter = adapter
        col.addView(rv)

        col.addView(Ui.button(this, "Segarkan riwayat") { refresh() })

        setContentView(Ui.scroll(this, col))
    }

    override fun onResume() {
        super.onResume()
        if (::adapter.isInitialized) refresh()
    }

    private fun refresh() {
        adapter.update(EventLog.recent(this))
    }

    private fun capture(front: Boolean) {
        val i = Intent(this, CameraCaptureActivity::class.java)
        i.putExtra("front", front)
        startActivity(i)
    }

    private fun onEntryClick(e: EventLog.Entry) {
        val isMedia = e.type == "LAYAR" || e.type == "AUDIO" ||
            e.type == "KAMERA_DEPAN" || e.type == "KAMERA_BELAKANG"
        if (isMedia && File(e.detail).exists()) {
            val i = Intent(this, MediaViewerActivity::class.java)
            i.putExtra("path", e.detail)
            i.putExtra("audio", e.type == "AUDIO")
            startActivity(i)
        } else {
            showScrollDialog(e.type, "${e.timeText()}\n\n${e.detail}")
        }
    }

    private fun showScrollDialog(title: String, msg: String) {
        AlertDialog.Builder(this).setTitle(title).setMessage(msg)
            .setPositiveButton("Tutup", null).show()
    }

    private fun toast(m: String) = Toast.makeText(this, m, Toast.LENGTH_SHORT).show()

    // -------- Adapter sederhana --------
    private class LogAdapter(
        private var items: List<EventLog.Entry>,
        private val onClick: (EventLog.Entry) -> Unit
    ) : RecyclerView.Adapter<LogAdapter.VH>() {

        class VH(val tv: TextView) : RecyclerView.ViewHolder(tv)

        fun update(newItems: List<EventLog.Entry>) {
            items = newItems
            notifyDataSetChanged()
        }

        override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): VH {
            val tv = TextView(parent.context)
            val p = Ui.dp(parent.context, 12)
            tv.setPadding(p, p, p, p)
            tv.textSize = 14f
            tv.layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
            return VH(tv)
        }

        override fun onBindViewHolder(holder: VH, position: Int) {
            val e = items[position]
            val shortDetail =
                if (e.detail.contains("/")) e.detail.substringAfterLast("/") else e.detail
            holder.tv.text = "${e.timeText()}  [${e.type}]\n$shortDetail"
            holder.tv.setOnClickListener { onClick(e) }
        }

        override fun getItemCount() = items.size
    }
}
