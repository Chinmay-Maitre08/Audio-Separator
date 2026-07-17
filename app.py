import sys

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