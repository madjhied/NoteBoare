package com.pantauaman.app

import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/** Helper UI programatik agar tidak bergantung pada banyak berkas layout XML. */
object Ui {
    fun dp(c: Context, v: Int): Int = (v * c.resources.displayMetrics.density).toInt()

    fun column(c: Context, pad: Int = 20): LinearLayout {
        val ll = LinearLayout(c)
        ll.orientation = LinearLayout.VERTICAL
        val p = dp(c, pad)
        ll.setPadding(p, p, p, p)
        return ll
    }

    fun scroll(c: Context, child: View): ScrollView {
        val s = ScrollView(c)
        s.addView(
            child,
            ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        )
        return s
    }

    fun title(c: Context, text: String): TextView {
        val t = TextView(c)
        t.text = text
        t.textSize = 22f
        t.setTypeface(null, Typeface.BOLD)
        t.setPadding(0, dp(c, 4), 0, dp(c, 12))
        return t
    }

    fun body(c: Context, text: String): TextView {
        val t = TextView(c)
        t.text = text
        t.textSize = 15f
        t.setPadding(0, dp(c, 4), 0, dp(c, 4))
        return t
    }

    fun badge(c: Context, text: String, bg: Int): TextView {
        val t = TextView(c)
        t.text = text
        t.setTextColor(Color.WHITE)
        t.setTypeface(null, Typeface.BOLD)
        t.gravity = Gravity.CENTER
        t.textSize = 16f
        val p = dp(c, 12)
        t.setPadding(p, p, p, p)
        t.setBackgroundColor(bg)
        return t
    }

    fun button(c: Context, text: String, onClick: () -> Unit): Button {
        val b = Button(c)
        b.text = text
        b.isAllCaps = false
        val lp = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        )
        lp.topMargin = dp(c, 8)
        b.layoutParams = lp
        b.setOnClickListener { onClick() }
        return b
    }

    fun check(c: Context, text: String, checked: Boolean): CheckBox {
        val cb = CheckBox(c)
        cb.text = text
        cb.isChecked = checked
        cb.setPadding(0, dp(c, 6), 0, dp(c, 6))
        return cb
    }
}
