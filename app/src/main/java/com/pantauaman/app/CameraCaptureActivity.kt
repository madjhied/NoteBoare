package com.pantauaman.app

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Aktivitas transparan: ambil 1 foto dari kamera depan/belakang lalu selesai. */
class CameraCaptureActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA)
            != PackageManager.PERMISSION_GRANTED
        ) {
            toast("Izin kamera belum diberikan.")
            finish()
            return
        }

        val front = intent.getBooleanExtra("front", true)
        val future = ProcessCameraProvider.getInstance(this)
        future.addListener({
            try {
                val provider = future.get()
                val selector =
                    if (front) CameraSelector.DEFAULT_FRONT_CAMERA
                    else CameraSelector.DEFAULT_BACK_CAMERA
                val capture = ImageCapture.Builder().build()
                provider.unbindAll()
                provider.bindToLifecycle(this, selector, capture)
                takePhoto(capture, front, provider)
            } catch (e: Exception) {
                EventLog.add(this, "SISTEM", "Kamera gagal: ${e.message}")
                finish()
            }
        }, ContextCompat.getMainExecutor(this))
    }

    private fun takePhoto(capture: ImageCapture, front: Boolean, provider: ProcessCameraProvider) {
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(Date())
        val name = if (front) "depan_$stamp.jpg" else "belakang_$stamp.jpg"
        val file = File(EventLog.mediaDir(this, "camera"), name)
        val options = ImageCapture.OutputFileOptions.Builder(file).build()

        capture.takePicture(
            options,
            ContextCompat.getMainExecutor(this),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(results: ImageCapture.OutputFileResults) {
                    EventLog.add(
                        this@CameraCaptureActivity,
                        if (front) "KAMERA_DEPAN" else "KAMERA_BELAKANG",
                        file.absolutePath
                    )
                    cleanup(provider)
                }

                override fun onError(exc: ImageCaptureException) {
                    EventLog.add(this@CameraCaptureActivity, "SISTEM", "Foto gagal: ${exc.message}")
                    cleanup(provider)
                }
            }
        )
    }

    private fun cleanup(provider: ProcessCameraProvider) {
        try {
            provider.unbindAll()
        } catch (_: Exception) {
        }
        finish()
    }

    private fun toast(m: String) = Toast.makeText(this, m, Toast.LENGTH_SHORT).show()
}
