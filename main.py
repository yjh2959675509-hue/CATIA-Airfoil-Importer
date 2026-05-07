"""CATIA 翼型导入 — 一键将 .dat 翼型文件导入 CATIA 草图"""
import tkinter as tk
from src.gui import CatiaAirfoilApp


def main():
    root = tk.Tk()
    CatiaAirfoilApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
