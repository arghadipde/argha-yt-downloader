import os
import tempfile
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)  # Netlify বা GitHub Pages থেকে আসা রিকোয়েস্ট Allow করার জন্য

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "running", "message": "Argha YT Backend is live!"})

@app.route("/download", methods=["GET"])
def download_media():
    url = request.args.get("url")
    media_type = request.args.get("type", "mp4")  # 'mp4' অথবা 'mp3'

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    try:
        temp_dir = tempfile.mkdtemp()
        out_template = os.path.join(temp_dir, "%(title).80s.%(ext)s")

        if media_type == "mp3":
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": out_template,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
                "quiet": True,
                "noplaylist": True,
            }
        else:
            # 720p পর্যন্ত সিঙ্গেল mp4 (Render-এর 512MB RAM সেভ করার জন্য)
            ydl_opts = {
                "format": "best[height<=720][ext=mp4]/best[ext=mp4]/best",
                "outtmpl": out_template,
                "quiet": True,
                "noplaylist": True,
            }

        # Render Secret File-এর path চেক করে cookies add করা
        cookie_path = "/etc/secrets/cookies.txt"
        if os.path.exists(cookie_path):
            ydl_opts["cookiefile"] = cookie_path

        # Node.js JS runtime & YouTube extractor args
        ydl_opts["extractor_args"] = {
            "youtube": {
                "player_client": ["web", "android"]
            }
        }
        ydl_opts["js_runtimes"] = {"node": {}}

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            if media_type == "mp3":
                filename = os.path.splitext(filename)[0] + ".mp3"

        if not os.path.exists(filename):
            return jsonify({"error": "File creation failed"}), 500

        return send_file(
            filename,
            as_attachment=True,
            download_name=os.path.basename(filename),
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
