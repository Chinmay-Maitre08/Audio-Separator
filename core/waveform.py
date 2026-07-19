import os
import subprocess
import tempfile
import numpy as np
import soundfile as sf

# Dynamically locate and register precompiled imageio-ffmpeg binaries in the PATH
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = os.path.dirname(ffmpeg_exe)
    if ffmpeg_dir and os.path.exists(ffmpeg_dir):
        if ffmpeg_dir not in os.environ["PATH"]:
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]
except ImportError:
    pass

class WaveformError(Exception):
    """Custom exception raised when waveform loading or computation fails."""
    pass

def load_waveform(path: str) -> np.ndarray:
    """
    Loads an audio file and returns its samples as a 1D float32 numpy array.
    Downmixes multi-channel files to mono (average of all channels).
    Uses soundfile as the primary loader, with a fallback to ffmpeg subprocess.
    """
    if not os.path.exists(path):
        raise WaveformError(f"File not found: {path}")

    try:
        # Try loading with soundfile first
        data, samplerate = sf.read(path, dtype='float32')
        # If multi-channel, average to mono
        if len(data.shape) > 1:
            data = np.mean(data, axis=1)
        return data
    except Exception as e:
        # Fallback to ffmpeg subprocess
        return _load_with_ffmpeg(path)

def _load_with_ffmpeg(path: str) -> np.ndarray:
    """
    Decodes audio file to raw f32 PCM bytes using ffmpeg and loads with numpy.
    """
    # Create a temporary file to hold the raw PCM bytes
    with tempfile.NamedTemporaryFile(delete=False, suffix=".raw") as temp_pcm:
        temp_pcm_path = temp_pcm.name

    try:
        # ffmpeg command to convert audio to f32le PCM, mono, 22050Hz sample rate
        # 22050Hz is fast to decode and plenty of resolution for a visual envelope
        cmd = [
            "ffmpeg", "-y",
            "-loglevel", "panic",
            "-i", path,
            "-ac", "1",           # mono
            "-ar", "22050",       # resample to 22050 Hz
            "-f", "f32le",        # float 32-bit little endian
            temp_pcm_path
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode != 0:
            raise WaveformError(
                "Failed to decode audio file. Make sure ffmpeg is installed and on your PATH, "
                "or install a compatible soundfile package."
            )
            
        samples = np.fromfile(temp_pcm_path, dtype=np.float32)
        if len(samples) == 0:
            raise WaveformError("Decoded audio file is empty.")
            
        return samples
    except Exception as e:
        if not isinstance(e, WaveformError):
            raise WaveformError(f"Error loading audio file: {e}")
        raise e
    finally:
        if os.path.exists(temp_pcm_path):
            try:
                os.remove(temp_pcm_path)
            except Exception:
                pass

def compute_envelope(samples: np.ndarray, cols: int) -> list[tuple[float, float]]:
    """
    Computes a min/max envelope of size `cols` from `samples`.
    Returns a list of (min_val, max_val) float tuples.
    Uses C-speed vectorized NumPy operations for near-instant execution.
    """
    if cols <= 0 or len(samples) == 0:
        return []
    
    n = len(samples)
    if n <= cols:
        return [(float(s), float(s)) for s in samples] + [(0.0, 0.0)] * (cols - n)
        
    chunk_size = n // cols
    trimmed_len = chunk_size * cols
    
    reshaped = samples[:trimmed_len].reshape(cols, chunk_size)
    mins = np.min(reshaped, axis=1)
    maxs = np.max(reshaped, axis=1)
    
    return list(zip(mins.tolist(), maxs.tolist()))
