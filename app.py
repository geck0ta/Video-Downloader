from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import yt_dlp
from urllib.parse import urlparse, quote
import uuid

app = Flask(__name__)

DOWNLOAD_FOLDER = "downloads"

os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

app.config["DOWNLOAD_FOLDER"] = DOWNLOAD_FOLDER


# =========================
# HALAMAN UTAMA
# =========================

@app.route("/")
def index():
    return render_template("index.html")


# =========================
# CEK URL
# =========================

@app.route("/check-url", methods=["POST"])
def check_url():

    data = request.get_json()

    url = data.get("url", "").strip()

    if not url:
        return jsonify({
            "success": False,
            "message": "Masukkan link terlebih dahulu."
        })

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:

        parsed = urlparse(url)

        if not parsed.netloc:
            return jsonify({
                "success": False,
                "message": "URL tidak valid."
            })

        domain = parsed.netloc.lower().replace("www.", "")

        if "youtube.com" in domain or "youtu.be" in domain:
            platform = "YouTube"

        elif "tiktok.com" in domain:
            platform = "TikTok"

        elif "instagram.com" in domain:
            platform = "Instagram"

        else:
            platform = "Website lain"

        return jsonify({
            "success": True,
            "message": f"URL valid. Platform terdeteksi: {platform}",
            "platform": platform,
            "url": url
        })

    except Exception:

        return jsonify({
            "success": False,
            "message": "URL tidak dapat diperiksa."
        })


# =========================
# DOWNLOAD
# =========================

@app.route("/download-url", methods=["POST"])
def download_url():

    data = request.get_json()

    url = data.get("url", "").strip()

    if not url:
        return jsonify({
            "success": False,
            "message": "URL belum dimasukkan."
        })

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    download_id = str(uuid.uuid4())

    output_folder = os.path.join(
        app.config["DOWNLOAD_FOLDER"],
        download_id
    )

    os.makedirs(output_folder, exist_ok=True)

    try:

        ydl_opts = {

            "format": "bestvideo+bestaudio/best",

            "outtmpl": os.path.join(
                output_folder,
                "%(title)s.%(ext)s"
            ),

            "merge_output_format": "mp4",

            "noplaylist": True,

            "quiet": False,

        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:

            ydl.download([url])


        # Cari file hasil download yang benar
        files = []

        for filename in os.listdir(output_folder):

            filepath = os.path.join(
                output_folder,
                filename
            )

            if os.path.isfile(filepath):

                extension = os.path.splitext(
                    filename
                )[1].lower()

                if extension in [
                    ".mp4",
                    ".webm",
                    ".mkv",
                    ".mov",
                    ".avi",
                    ".m4v",
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".webp",
                    ".gif"
                ]:

                    files.append(filename)


        if not files:

            raise Exception(
                "File hasil download tidak ditemukan."
            )


        # Ambil file terakhir
        filename = files[-1]


        # Encode nama file supaya aman untuk URL
        encoded_filename = quote(
            filename,
            safe=""
        )


        download_url = (
            f"/files/{download_id}/{encoded_filename}"
        )


        print()
        print("==============================")
        print("DOWNLOAD BERHASIL")
        print("Folder :", output_folder)
        print("File   :", filename)
        print("URL    :", download_url)
        print("==============================")
        print()


        return jsonify({

            "success": True,

            "message":
                "Download berhasil! "
                "Tekan tombol Simpan File.",

            "download_url":
                download_url

        })


    except Exception as e:

        print()
        print("==============================")
        print("ERROR DOWNLOAD:")
        print(e)
        print("==============================")
        print()

        return jsonify({

            "success": False,

            "message":
                "Download gagal. "
                "Lihat terminal untuk detail."

        })


# =========================
# KIRIM FILE KE BROWSER
# =========================

@app.route(
    "/files/<download_id>/<path:filename>"
)
def get_file(download_id, filename):

    folder = os.path.join(
        app.config["DOWNLOAD_FOLDER"],
        download_id
    )

    filename = os.path.basename(filename)

    file_path = os.path.join(
        folder,
        filename
    )

    print()
    print("MEMINTA FILE:")
    print(file_path)
    print()


    if not os.path.isfile(file_path):

        return jsonify({

            "success": False,

            "message":
                "File tidak ditemukan."

        }), 404


    return send_from_directory(

        folder,

        filename,

        as_attachment=True,

        download_name=filename

    )


# =========================
# JALANKAN SERVER
# =========================

if __name__ == "__main__":

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True

    )