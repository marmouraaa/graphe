# ui/results_view.py
import tkinter as tk
from model import Project

BG = "#ffffff"
TEXT = "#1e293b"
CRIT = "#dc2626"


def results_rows(project: Project):
    return [
        (t.id, t.name, t.duration, t.es, t.ef, t.ls, t.lf,
         t.total_float, t.free_float, "OUI" if t.critical else "non")
        for t in project.tasks.values()
    ]


def draw_critical_summary(canvas: tk.Canvas, project: Project, paths: list):
    canvas.delete("all")
    canvas.configure(bg=BG)
    if not paths:
        canvas.create_text(20, 20, text="Aucun chemin critique", anchor="w",
                           fill=TEXT, font=("Segoe UI", 11, "italic"))
        return

    makespan = max(t.ef for t in project.tasks.values())
    canvas.create_text(16, 16,
                       text=f"Chemin(s) critique(s) (durée totale = {makespan}) :",
                       anchor="w", fill=CRIT, font=("Segoe UI", 11, "bold"))
    for i, path in enumerate(paths):
        canvas.create_text(24, 44 + i * 22, text="  →  ".join(path), anchor="w",
                           fill=TEXT, font=("Consolas", 11, "bold"))
    canvas.configure(scrollregion=canvas.bbox("all"))
