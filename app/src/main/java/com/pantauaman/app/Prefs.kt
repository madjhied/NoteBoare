package com.pantauaman.app

import android.content.Context

/** Penyimpanan pengaturan sederhana. Semua tersimpan lokal di perangkat. */
object Prefs {
    private const val FILE = "pantauaman"

    const val FEAT_SCREEN = "feat_screen"
    const val FEAT_AUDIO = "feat_audio"
    const val FEAT_CAMERA = "feat_camera"
    const val FEAT_LOCATION = "feat_location"
    const val FEAT_USAGE = "feat_usage"

    private fun sp(c: Context) = c.getSharedPreferences(FILE, Context.MODE_PRIVATE)

    fun isConfigured(c: Context) = sp(c).getBoolean("configured", false)
    fun setConfigured(c: Context, v: Boolean) = sp(c).edit().putBoolean("configured", v).apply()

    fun consentGiven(c: Context) = sp(c).getBoolean("consent", false)
    fun setConsent(c: Context, v: Boolean) = sp(c).edit().putBoolean("consent", v).apply()

    fun pin(c: Context): String = sp(c).getString("pin", "") ?: ""
    fun setPin(c: Context, v: String) = sp(c).edit().putString("pin", v).apply()

    fun paused(c: Context) = sp(c).getBoolean("paused", false)
    fun setPaused(c: Context, v: Boolean) = sp(c).edit().putBoolean("paused", v).apply()

    fun feature(c: Context, key: String, def: Boolean = true) = sp(c).getBoolean(key, def)
    fun setFeature(c: Context, key: String, v: Boolean) = sp(c).edit().putBoolean(key, v).apply()

    fun screenLimitMinutes(c: Context) = sp(c).getInt("limit_min", 0) // 0 = tanpa batas
    fun setScreenLimitMinutes(c: Context, v: Int) = sp(c).edit().putInt("limit_min", v).apply()

    fun intervalSeconds(c: Context) = sp(c).getInt("interval_s", 60)
    fun setIntervalSeconds(c: Context, v: Int) = sp(c).edit().putInt("interval_s", v).apply()

    /** Hapus seluruh pengaturan dan tandai belum dikonfigurasi. */
    fun wipe(c: Context) = sp(c).edit().clear().apply()
}
