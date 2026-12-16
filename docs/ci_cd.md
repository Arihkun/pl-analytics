# GitHub Actions dan Cloudflare Pages

Target repo adalah [Arihkun/pl-analytics](https://github.com/Arihkun/pl-analytics). Runner standar GitHub Actions gratis untuk repo publik. Untuk repo privat, cek kuota paket GitHub. Dashboard statis dapat memakai Cloudflare Pages Free dan alamat bawaan `pages.dev`. [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) · [Cloudflare Pages limits](https://developers.cloudflare.com/pages/platform/limits/)

## CI setelah kode dan lockfile tersedia

1. Tambahkan `.github/workflows/ci.yml` untuk pull request ke `main` dan push ke `main`. Job Python menjalankan `ruff check .` dan `pytest`. Job dashboard berjalan di `dashboard/` dan menjalankan `npm ci`, `npm run lint`, `npm run typecheck`, dan `npm run build`.
2. Gunakan fixture sintetis kecil dengan tanggal deterministik di `tests/fixtures/`. Sertakan tes leakage saat fitur tersedia. Unduh data resmi dan jalankan training penuh di luar CI.
3. Setelah kedua job muncul di GitHub Actions, buka pengaturan repo untuk mewajibkan kedua status check pada `main`. Tambahkan badge workflow ke README setelah CI aktif. [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## CD setelah static export siap dan publikasi disetujui

1. Buat proyek Cloudflare Pages melalui **Workers & Pages** dengan mode **Direct Upload**. Catat nama proyek dan account ID.
2. Buat API token dengan izin **Account → Cloudflare Pages → Edit** untuk akun yang bersangkutan. Di GitHub, buka **Settings → Secrets and variables → Actions**. Simpan token sebagai secret `CLOUDFLARE_API_TOKEN`, lalu buat variabel `CLOUDFLARE_ACCOUNT_ID` dan `CLOUDFLARE_PAGES_PROJECT`.
3. Konfigurasikan Next.js untuk static export dan unggah hasil build `dashboard/out` sebagai artefak GitHub Actions. Di workflow yang sama, job deploy memakai `needs` untuk kedua job CI dan kondisi push ke `refs/heads/main`. Unduh hasil build ke `dashboard/out`, lalu jalankan Wrangler yang versinya dipin dengan `wrangler pages deploy dashboard/out --project-name <nama-proyek> --branch main --commit-hash <SHA>`. Berikan token dan account ID melalui environment job deploy. [Cloudflare Direct Upload dengan CI](https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/)
4. Verifikasi bahwa PR hanya menjalankan CI, kegagalan check memblokir deployment, dan push yang lulus menghasilkan deployment dengan SHA yang cocok di Cloudflare. Siapkan artefak hasil model secara lokal dan sertakan dalam repo setelah izin publikasinya jelas.
