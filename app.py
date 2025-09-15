import streamlit as st
import numpy as np
import soundfile as sf
import io
import base64

# ------------------------------
# App Setup
# ------------------------------
st.set_page_config(page_title="Code → Sound Waves", page_icon="🎶", layout="centered")

st.title("🎶 Code → Sound Waves")
st.write("Paste your code below. Indentation (spaces) will be turned into sound waves in different ways.")

# ------------------------------
# User Input
# ------------------------------
text = st.text_area(
    "Paste code here:", 
    height=240, 
    placeholder="def hello_world():\n    print('Hello!')"
)

mode = st.radio(
    "Choose how spacing maps to sound:",
    [
        "Rhythm (spaces = silence before tone)", 
        "Pitch (spaces = higher frequency note)", 
        "Volume (spaces = lower amplitude)",
        "Combined (spaces affect rhythm + pitch + volume)"
    ]
)

# UI options
sample_rate = st.sidebar.selectbox("Sample rate (Hz)", [22050, 44100, 48000], index=1)
duration = st.sidebar.slider("Duration per line (seconds)", 0.05, 1.0, 0.25, 0.05)
base_freq = st.sidebar.slider("Base frequency (Hz)", 55, 880, 220, 1)
wave_type = st.sidebar.selectbox("Waveform type", ["sine", "square", "sawtooth"], index=0)

# Helper: oscillator

def oscillator(wave_type, freq, t):
    if wave_type == "sine":
        return np.sin(2 * np.pi * freq * t)
    elif wave_type == "square":
        return np.sign(np.sin(2 * np.pi * freq * t))
    elif wave_type == "sawtooth":
        # simple saw by modulo
        return 2 * (t * freq - np.floor(0.5 + t * freq))
    return np.sin(2 * np.pi * freq * t)

# ------------------------------
# Generate Sound
# ------------------------------
if st.button("Generate & Preview"):
    fs = int(sample_rate)
    dur = float(duration)
    bfreq = float(base_freq)

    samples = []

    for line in text.splitlines():
        indent = len(line) - len(line.lstrip(" "))

        if mode.startswith("Rhythm"):
            silence = np.zeros(int(fs * dur * indent * 0.2))
            t = np.linspace(0, dur, int(fs * dur), endpoint=False)
            tone = 0.5 * oscillator(wave_type, bfreq, t)

            samples.append(silence)
            if line.strip() != "":
                samples.append(tone)

        elif mode.startswith("Pitch"):
            freq = bfreq + indent * 40
            t = np.linspace(0, dur, int(fs * dur), endpoint=False)
            tone = 0.5 * oscillator(wave_type, freq, t)
            if line.strip() != "":
                samples.append(tone)

        elif mode.startswith("Volume"):
            volume = max(0.02, 1.0 - indent * 0.1)
            t = np.linspace(0, dur, int(fs * dur), endpoint=False)
            tone = volume * oscillator(wave_type, bfreq, t)
            if line.strip() != "":
                samples.append(tone)

        elif mode.startswith("Combined"):
            silence = np.zeros(int(fs * dur * indent * 0.15))
            freq = bfreq + indent * 40
            volume = max(0.02, 1.0 - indent * 0.1)
            t = np.linspace(0, dur, int(fs * dur), endpoint=False)
            tone = volume * oscillator(wave_type, freq, t)
            samples.append(silence)
            if line.strip() != "":
                samples.append(tone)

    if samples:
        final_wave = np.concatenate(samples)
        # normalize
        max_val = np.max(np.abs(final_wave))
        if max_val > 0:
            final_wave = final_wave / max_val * 0.95

        # Save to buffer
        buffer = io.BytesIO()
        sf.write(buffer, final_wave, fs, format="WAV")
        buffer.seek(0)

        # Prepare base64 for embedding in HTML audio
        b64 = base64.b64encode(buffer.read()).decode()
        audio_data_url = f"data:audio/wav;base64,{b64}"

        # Waveform data (downsample for faster drawing)
        down =  max(1, int(len(final_wave) / 2000))
        waveform = final_wave[::down].tolist()

        # Display static waveform using matplotlib
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 2))
        ax.plot(waveform)
        ax.set_title('Waveform (downsampled)')
        ax.set_yticks([])
        ax.set_xticks([])
        st.pyplot(fig)

        # Embed HTML5 player + canvas waveform + playhead animation
        html = f"""
        <div>
          <audio id="audio" controls src="{audio_data_url}"></audio>
          <canvas id="canvas" width="800" height="120" style="border:1px solid #ddd; width:100%; height:120px;"></canvas>
        </div>
        <script>
        const waveform = {waveform};
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        const audio = document.getElementById('audio');
        const devicePixelRatio = window.devicePixelRatio || 1;
        canvas.width = canvas.clientWidth * devicePixelRatio;
        canvas.height = canvas.clientHeight * devicePixelRatio;
        ctx.scale(devicePixelRatio, devicePixelRatio);

        function drawWave() {{
            const w = canvas.clientWidth;
            const h = canvas.clientHeight;
            ctx.clearRect(0,0,w,h);
            ctx.beginPath();
            const mid = h/2;
            for (let i=0;i<waveform.length;i++){{
                const x = (i / waveform.length) * w;
                const y = mid + waveform[i] * (h/2) * 0.95;
                if (i===0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
            }}
            ctx.lineWidth = 1.2;
            ctx.strokeStyle = '#444';
            ctx.stroke();
        }}

        function drawPlayhead(){{
            const w = canvas.clientWidth;
            const h = canvas.clientHeight;
            const t = audio.currentTime / audio.duration || 0;
            const x = t * w;
            // redraw waveform
            drawWave();
            // draw playhead
            ctx.beginPath();
            ctx.moveTo(x,0);
            ctx.lineTo(x,h);
            ctx.lineWidth = 1;
            ctx.strokeStyle = 'red';
            ctx.stroke();
        }}

        audio.addEventListener('play', ()=>{{ requestAnimationFrame(loop); }});
        audio.addEventListener('pause', ()=>{{ /* stop animation */ }});

        function loop(){{
            if (!audio.paused){{
                drawPlayhead();
                requestAnimationFrame(loop);
            }}
        }}

        // initial draw
        drawWave();
        </script>
        """

        st.components.v1.html(html, height=220)

        # Download button (fresh buffer)
        buffer2 = io.BytesIO()
        sf.write(buffer2, final_wave, fs, format="WAV")
        buffer2.seek(0)
        st.download_button("💾 Download WAV", data=buffer2, file_name="code_sound.wav", mime="audio/wav")

    else:
        st.warning("No sound generated (empty input).")

# Footer
st.markdown("---")
st.write("Tips: try mixing tabs and spaces, or paste code with different indentation levels to hear different effects.")
