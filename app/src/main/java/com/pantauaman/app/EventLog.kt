package com.pantauaman.app

import android.content.Context
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Log aktivitas berbasis berkas (lokal). Satu baris per kejadian:
 *   epochMillis|TYPE|detail
 * Media (foto layar, audio, kamera) disimpan di folder khusus aplikasi.
 */
object EventLog {

    private fun logFile(c: Context) = File(c.filesDir, "events.log")

    fun mediaDir(c: Context, sub: String): File {
        val base = c.getExternalFilesDir(null) ?: c.filesDir
        val d = File(base, "media/$sub")
        if (!d.exists()) d.mkdirs()
        return d
    }

    @Synchronized
    fun add(c: Context, type: String, detail: String) {
        val safe = detail.replace("\n", " ").replace("|", "/")
        try {
            logFile(c).appendText("${System.currentTimeMillis()}|$type|$safe\n")
        } catch (_: Exception) {
        }
    }

    data class Entry(val time: Long, val type: String, val detail: String) {
        fun timeText(): String =
            SimpleDateFormat("dd/MM HH:mm:ss", Locale.getDefault()).format(Date(time))
    }

    /** Kejadian terbaru lebih dulu. */
    fun recent(c: Context, limit: Int = 500): List<Entry> {
        val f = logFile(c)
        if (!f.exists()) return emptyList()
        return try {
            f.readLines()
                .asReversed()
                .take(limit)
                .mapNotNull { line ->
                    val p = line.split("|", limit = 3)
                    if (p.size == 3) Entry(p[0].toLongOrNull() ?: 0L, p[1], p[2]) else null
                }
        } catch (_: Exception) {
            emptyList()
        }
    }

    fun clearAll(c: Context) {
        try {
            logFile(c).delete()
            val base = c.getExternalFilesDir(null) ?: c.filesDir
            File(base, "media").deleteRecursively()
        } catch (_: Exception) {
        }
    }

    /** Salin log ke berkas teks yang mudah dibaca, kembalikan path-nya. */
    fun export(c: Context): String {
        val out = File(c.getExternalFilesDir(null) ?: c.filesDir, "ekspor_log.txt")
        return try {
            val sb = StringBuilder("Ekspor Log PantauAman\n\n")
            recent(c, 5000).forEach { sb.append("${it.timeText()}  [${it.type}]  ${it.detail}\n") }
            out.writeText(sb.toString())
            out.absolutePath
        } catch (_: Exception) {
            "(gagal ekspor)"
        }
    }
}
