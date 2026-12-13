# PantauAman

Aplikasi Android pemantauan perangkat yang **transparan dan berbasis persetujuan** —
gabungan fitur parental control, monitoring perangkat, dan find-my-device.
Berbeda dari spyware: pengguna perangkat **selalu tahu** sedang dipantau dan
bisa **menjeda / mencabut** kapan saja.

## Prinsip (wajib)

- **Persetujuan eksplisit** saat pemasangan (layar consent).
- **Notifikasi tetap** "Perangkat ini sedang dipantau".
- **Indikator kamera/mikrofon** bawaan Android dibiarkan menyala.
- **Halaman status** bisa dibuka kapan saja → Jeda / Cabut + hapus data.
- Semua data **disimpan lokal** di perangkat (v1 tanpa server).

> Memantau orang dewasa tanpa persetujuannya dapat melanggar hukum
> (mis. UU ITE di Indonesia) dan kebijakan Google Play. Gunakan hanya
> pada perangkat Anda sendiri, anak di bawah perwalian Anda, atau
> perangkat kerja dengan pemberitahuan ke pengguna.

## Fitur v1

- Tangkap layar berkala (MediaProjection — butuh izin sistem).
- Klip audio berkala + rekam audio on-demand.
- Foto kamera depan/belakang on-demand (CameraX).
- Lokasi berkala (Fused Location).
- Laporan penggunaan aplikasi + batas waktu layar (Usage Access).
- Dashboard peninjau terkunci PIN; ekspor log ke teks.

## Build

Push ke repo ini memicu GitHub Actions (`.github/workflows/build.yml`) yang
mem-build `assembleDebug` dan menerbitkan `PantauAman.apk` ke Releases
(tag `terbaru`). Unduh APK itu dan pasang di HP (aktifkan "Install from
unknown sources").

Build lokal: `gradle assembleDebug` (JDK 17, Android SDK 34).

## Izin yang diminta saat dipakai

Kamera, mikrofon, lokasi, notifikasi (runtime), akses penggunaan aplikasi
(Settings), dan izin tangkap layar (dialog sistem). Semua bisa ditinjau di
halaman status.

## Peta jalan (belum ada)

- Live antar-perangkat (Firebase / server WebRTC).
- Rekaman layar video (bukan hanya screenshot).
- Enkripsi data lokal.
