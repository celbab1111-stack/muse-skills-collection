# Setup perangkat user sebagai proxy egress IP rumah

Tujuan: alat di VM keluar internet lewat IP rumah user, supaya X/pr.social
tidak menolak IP datacenter. Tailscale bawaan Muse tidak punya exit-node,
jadi perangkat user menjalankan proxy kecil yang hanya terjangkau via tailnet.

## Langkah user (sekali)
1. Pasang Tailscale di perangkat (HP/laptop) dan login akun yang sama.
2. Hubungkan Muse ke tailnet yang sama (tautan connect dari asisten).
3. Jalankan proxy kecil di perangkat, bind HANYA ke IP tailnet perangkat
   (100.x.x.x), port 8889, dengan username+password kuat:
   - Android/Termux: `pkg install tinyproxy` lalu konfigurasi Listen <IP tailnet>,
     Port 8889, BasicAuth user:password.
   - Windows: 3proxy atau tinyproxy via WSL, konfigurasi sama.
   - Linux/macOS: `tinyproxy` dengan konfigurasi sama.
4. Beri tahu asisten: IP tailnet perangkat + port. Password proxy masuk
   lewat penyimpanan aman, JANGAN tempel di chat.

## Langkah asisten setelah itu
1. `EGRESS_PROXY=http://<ip-tailnet>:8889 egress_check.py` harus OK
   (IP keluar != IP VM).
2. Tes x.com dan pr.social lewat proxy.
3. Login X sekali di profil persisten VM lewat proxy, sesi tersimpan.
4. Semua alat baru memakai EGRESS_PROXY + cek fail-closed.

## Keamanan
- Proxy tidak boleh terbuka ke internet publik, hanya tailnet + auth.
- Matikan proxy bila tidak dipakai; traffic tugas lewat IP rumah user.
- Jangan pakai untuk melanggar aturan situs; rate-limit seperti manusia.
