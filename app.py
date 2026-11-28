import os
import sys
import subprocess
import tempfile
import shutil
import streamlit as st

st.set_page_config(page_title="Karaoke Pro AI", layout="wide")
st.title("🎤 Karaoke Pro AI")

# 左 + 右
left, right = st.columns([1, 1.2])

with left:
    st.subheader("1. 上传音乐")
    uploaded = st.file_uploader("选择 MP3 / WAV 文件", type=["mp3", "wav", "m4a", "flac"])
    st.write("支持格式：MP3 / WAV / M4A / FLAC")

    st.subheader("2. 分离设置")
    model = st.selectbox("分离模型", ["htdemucs", "htdemucs_ft", "htdemucs_6s"], index=0)
    shifts = st.slider("Shifts (质量)", 0, 5, 1)
    overlap = st.slider("Overlap", 0.1, 0.9, 0.25)
    output_format = st.selectbox("输出格式", ["mp3", "wav"])

    separate_btn = st.button("🎵 开始分离", type="primary", use_container_width=True)

with right:
    st.subheader("预览与下载")
    st.info("上传音乐后，点击左侧「开始分离」")

if uploaded is not None and separate_btn:
    with st.status("正在分离人声与伴奏，请稍等...", expanded=True) as status:
        tmpdir = tempfile.mkdtemp()
        try:
            input_path = os.path.join(tmpdir, uploaded.name)
            with open(input_path, "wb") as f:
                f.write(uploaded.getbuffer())

            out_dir = os.path.join(tmpdir, "separated")
            os.makedirs(out_dir, exist_ok=True)

            st.write(f"正在使用模型：{model} ...")

            # 重点：用 sys.executable，唔好用 "python"
            cmd = [
                sys.executable, "-m", "demucs",
                "-n", model,
                "--out", out_dir,
                "--shifts", str(shifts),
                "--overlap", str(overlap),
                input_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                st.error("分离失败")
                st.code(result.stderr[-3000:])
                status.update(label="分离失败", state="error")
            else:
                # 找出输出文件夹
                base_name = os.path.splitext(uploaded.name)[0]
                song_dir = os.path.join(out_dir, model, base_name)
                files = os.listdir(song_dir) if os.path.exists(song_dir) else []
                st.success(f"分离完成！找到文件：{files}")

                # 找出 vocal 和伴奏
                vocal_file = None
                accompaniment_file = None
                for fn in files:
                    low = fn.lower()
                    if "vocal" in low and "no_vocal" not in low:
                        vocal_file = os.path.join(song_dir, fn)
                    if "no_vocal" in low or "instrumental" in low or "accompaniment" in low:
                        accompaniment_file = os.path.join(song_dir, fn)

                # 如果 demucs 出的是 drums+bass+other，要合成伴奏就直接用 no_vocals
                # htdemucs 默认就是 vocals + no_vocals
                if vocal_file and os.path.exists(vocal_file):
                    st.subheader("🎤 人声 (Vocal)")
                    st.audio(vocal_file)
                    with open(vocal_file, "rb") as f:
                        st.download_button("下载人声", f, file_name=f"{base_name}_vocal.{output_format}")

                if accompaniment_file and os.path.exists(accompaniment_file):
                    st.subheader("🎹 伴奏 (Accompaniment)")
                    st.audio(accompaniment_file)
                    with open(accompaniment_file, "rb") as f:
                        st.download_button("下载伴奏", f, file_name=f"{base_name}_accompaniment.{output_format}")

                if not vocal_file and not accompaniment_file:
                    st.warning("找不到 vocal / no_vocals，请看上面文件列表")
                    for fn in files:
                        p = os.path.join(song_dir, fn)
                        st.audio(p)
                        with open(p, "rb") as f:
                            st.download_button(f"下载 {fn}", f, file_name=fn)

                status.update(label="分离完成！", state="complete")
        except Exception as e:
            st.error(f"出错：{e}")
            status.update(label="出错", state="error")
