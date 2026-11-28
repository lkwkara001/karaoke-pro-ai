import os
import sys
import subprocess
import tempfile
import streamlit as st
import numpy as np

try:
    import soundfile as sf
except:
    sf = None

st.set_page_config(page_title="Karaoke Pro AI", layout="wide")
st.title("🎤 Karaoke Pro AI")

left, right = st.columns([1, 1.2])

with left:
    st.subheader("1. 上传音乐")
    uploaded = st.file_uploader("选择 MP3 / WAV 文件", type=["mp3", "wav", "m4a", "flac"])
    st.write("支持格式：MP3 / WAV / M4A / FLAC")

    st.subheader("2. 分离设置")
    st.info("做卡拉OK，请选 htdemucs，不要选 htdemucs_6s")
    model = st.selectbox("分离模型", ["htdemucs", "htdemucs_ft", "htdemucs_6s"], index=0)
    shifts = st.slider("Shifts (质量，越大越干净越慢)", 0, 5, 1)
    overlap = st.slider("Overlap", 0.1, 0.9, 0.25)
    separate_btn = st.button("🎵 开始分离", type="primary", use_container_width=True)

with right:
    st.subheader("预览与下载")

if uploaded is not None and separate_btn:
    with st.status("正在分离，请稍等...", expanded=True) as status:
        tmpdir = tempfile.mkdtemp()
        try:
            input_path = os.path.join(tmpdir, uploaded.name)
            with open(input_path, "wb") as f:
                f.write(uploaded.getbuffer())
            out_dir = os.path.join(tmpdir, "separated")
            os.makedirs(out_dir, exist_ok=True)

            cmd = [sys.executable, "-m", "demucs", "-n", model, "--out", out_dir, "--shifts", str(shifts), "--overlap", str(overlap), input_path]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                st.error("分离失败")
                st.code(result.stderr[-3000:])
                status.update(label="分离失败", state="error")
            else:
                base_name = os.path.splitext(uploaded.name)[0]
                song_dir = os.path.join(out_dir, model, base_name)
                files = os.listdir(song_dir) if os.path.exists(song_dir) else []
                st.success(f"分离完成！文件：{files}")

                def find_file(keywords):
                    for fn in files:
                        low = fn.lower()
                        if all(k in low for k in keywords):
                            return os.path.join(song_dir, fn)
                    return None

                vocal_file = find_file(["vocal"])
                # 优先找 no_vocals
                acc_file = find_file(["no_vocal"])

                # 如果是 6s，没有 no_vocals，就把其他轨合成为伴奏
                if not acc_file and model == "htdemucs_6s" and sf is not None:
                    st.write("正在合成伴奏：鼓 + 贝斯 + 其他 + 钢琴 + 吉他...")
                    others = []
                    for fn in files:
                        if "vocal" not in fn.lower():
                            p = os.path.join(song_dir, fn)
                            data, sr = sf.read(p)
                            others.append(data)
                    if others:
                        # 对齐长度
                        min_len = min([len(x) for x in others])
                        mix = np.zeros_like(others[0][:min_len])
                        for d in others:
                            mix += d[:min_len]
                        # 防止爆音
                        mix = mix / max(1.0, np.max(np.abs(mix)) * 1.05)
                        acc_file = os.path.join(song_dir, "accompaniment_mix.wav")
                        sf.write(acc_file, mix, sr)

                with right:
                    if vocal_file:
                        st.subheader("🎤 1. 人声 - 只有李克勤把声，无音乐")
                        st.audio(vocal_file)
                        with open(vocal_file, "rb") as f:
                            st.download_button("⬇️ 下载人声", f, file_name=f"{base_name}_vocal.wav")
                    if acc_file:
                        st.subheader("🎹 2. 伴奏 - 只有音乐，无人声")
                        st.audio(acc_file)
                        with open(acc_file, "rb") as f:
                            st.download_button("⬇️ 下载伴奏", f, file_name=f"{base_name}_accompaniment.wav")
                    if not vocal_file or not acc_file:
                        st.warning("未找到完整两轨，请看上面文件列表")
                        for fn in files:
                            p = os.path.join(song_dir, fn)
                            st.audio(p)
                status.update(label="分离完成！", state="complete")
        except Exception as e:
            st.error(f"出错：{e}")
