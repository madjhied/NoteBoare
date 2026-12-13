package com.pantauaman.app

import android.graphics.BitmapFactory
import android.media.MediaPlayer
import android.os.Bundle
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import java.io.File

class MediaViewerActivity : AppCompatActivity() {

    private var player: MediaPlayer? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val path = intent.getStringExtra("path") ?: ""
        val isAudio = intent.getBooleanExtra("audio", false)
        val file = File(path)

        val col = Ui.column(this)
        col.addView(Ui.title(this, if (isAudio) "Klip Audio" else "Gambar"))
        col.addView(Ui.body(this, file.name))

        if (!file.exists()) {
            col.addView(Ui.body(this, "Berkas tidak ditemukan."))
            setContentView(Ui.scroll(this, col))
            return
        }

        if (isAudio) {
            col.addView(Ui.button(this, "Putar") { playAudio(path) })
            col.addView(Ui.button(this, "Berhenti") { stopAudio() })
        } else {
            val iv = ImageView(this)
            iv.adjustViewBounds = true
            iv.scaleType = ImageView.ScaleType.FIT_CENTER
            iv.layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
            try {
                iv.setImageBitmap(BitmapFactory.decodeFile(path))
            } catch (_: Exception) {
                col.addView(Ui.body(this, "Gagal memuat gambar."))
            }
            col.addView(iv)
        }

        setContentView(Ui.scroll(this, col))
    }

    private fun playAudio(path: String) {
        stopAudio()
        try {
            player = MediaPlayer().apply {
                setDataSource(path)
                prepare()
                start()
            }
        } catch (_: Exception) {
            Toast.makeText(this, "Gagal memutar audio.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun stopAudio() {
        try {
            player?.release()
        } catch (_: Exception) {
        }
        player = null
    }

    override fun onDestroy() {
        super.onDestroy()
        stopAudio()
    }
}
