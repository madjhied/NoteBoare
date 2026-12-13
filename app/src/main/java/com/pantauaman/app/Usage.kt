package com.pantauaman.app

import android.app.AppOpsManager
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Build
import android.os.Process
import java.util.Calendar

object Usage {

    fun hasAccess(c: Context): Boolean {
        return try {
            val appOps = c.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                appOps.unsafeCheckOpNoThrow(
                    AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(),
                    c.packageName
                )
            } else {
                @Suppress("DEPRECATION")
                appOps.checkOpNoThrow(
                    AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(),
                    c.packageName
                )
            }
            mode == AppOpsManager.MODE_ALLOWED
        } catch (_: Exception) {
            false
        }
    }

    private fun startOfToday(): Long {
        val cal = Calendar.getInstance()
        cal.set(Calendar.HOUR_OF_DAY, 0)
        cal.set(Calendar.MINUTE, 0)
        cal.set(Calendar.SECOND, 0)
        cal.set(Calendar.MILLISECOND, 0)
        return cal.timeInMillis
    }

    /** Map paket -> total milidetik foreground hari ini. */
    fun todayUsage(c: Context): Map<String, Long> {
        return try {
            val usm = c.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
            val now = System.currentTimeMillis()
            val stats = usm.queryUsageStats(
                UsageStatsManager.INTERVAL_DAILY, startOfToday(), now
            ) ?: return emptyMap()
            val map = HashMap<String, Long>()
            for (s in stats) {
                if (s.totalTimeInForeground > 0) {
                    map[s.packageName] = (map[s.packageName] ?: 0L) + s.totalTimeInForeground
                }
            }
            map
        } catch (_: Exception) {
            emptyMap()
        }
    }

    fun totalMinutesToday(c: Context): Int {
        val total = todayUsage(c).values.sum()
        return (total / 60000L).toInt()
    }

    fun topReport(c: Context, limit: Int = 12): String {
        val map = todayUsage(c)
        if (map.isEmpty()) return "(tidak ada data — pastikan izin akses penggunaan sudah diberikan)"
        val sb = StringBuilder("Total layar hari ini: ${totalMinutesToday(c)} menit\n\n")
        map.entries.sortedByDescending { it.value }.take(limit).forEach {
            val min = (it.value / 60000L).toInt()
            sb.append("$min mnt  —  ${it.key}\n")
        }
        return sb.toString()
    }
}
