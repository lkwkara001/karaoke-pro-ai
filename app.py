import streamlit as st
import os, subprocess, tempfile

st.set_page_config(page_title="Karaoke Pro AI", page_icon="🎤")
st.title("🎤 Karaoke Pro AI - 真分轨 Demo")
st.write("上传一首歌，AI 会真的把它拆开，不是调音量。免费版要等 2-3 分钟，请耐心。")

uploaded = st.file_uploader("📂 上传歌曲 MP3 / WAV", type=["mp3","wav","m4a","flac"])
if uploaded is not None:
    st.audio(uploaded)
    if st.button("🚀 开始 AI 分轨", type="primary"):
        with st.spinner("AI 正在分轨中... 免费 CPU 要等 2-3 分钟，请不要关掉页面"):
            tmpdir = tempfile.mkdtemp()
            in_path = os.path.join(tmpdir, uploaded.name)
            with open(in_path, "wb") as f:
                f.write(uploaded.getbuffer())
            outdir = os.path.join(tmpdir, "out")
            subprocess.run(["python", "-m", "demucs", "-n", "htdemucs", "--out", outdir, in_path], check=True)
            base = None
            for root, dirs, files in os.walk(outdir):
                if "vocals.wav" in files:
                    base = root
                    break
            if base:
                st.success("✅ 分轨完成！")
                st.subheader("🎤 人声 (主唱+和音)")
                st.audio(os.path.join(base, "vocals.wav"))
                st.subheader("🥁 鼓")
                st.audio(os.path.join(base, "drums.wav"))
                st.subheader("🎸 Bass")
                st.audio(os.path.join(base, "bass.wav"))
                st.subheader("🎹 其他乐器")
                st.audio(os.path.join(base, "other.wav"))
            else:
                st.error("分轨失败，请再试一次")
