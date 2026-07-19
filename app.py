import os
import sys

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

try:
    from gui.main_window import MainWindow
except ImportError as e:
    print(f"Error importing GUI dependencies: {e}")
    sys.exit(1)

def main():
    window = MainWindow()
    window.mainloop()

if __name__ == "__main__":
    main()