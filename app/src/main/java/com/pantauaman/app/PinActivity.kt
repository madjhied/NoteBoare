package com.pantauaman.app

import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity

class PinActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val col = Ui.column(this)
        col.addView(Ui.title(this, "Masukkan PIN"))
        col.addView(Ui.body(this, "Dashboard berisi data yang terkumpul. Hanya untuk peninjau yang sah."))

        val pin = EditText(this)
        pin.inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
        pin.hint = "PIN"
        col.addView(pin)

        col.addView(Ui.button(this, "Buka") {
            if (pin.text.toString().trim() == Prefs.pin(this) && Prefs.pin(this).isNotEmpty()) {
                startActivity(Intent(this, DashboardActivity::class.java))
                finish()
            } else {
                Toast.makeText(this, "PIN salah.", Toast.LENGTH_SHORT).show()
            }
        })

        setContentView(Ui.scroll(this, col))
    }
}
