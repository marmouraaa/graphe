# ui/task_editor.py
import tkinter as tk
from tkinter import ttk, messagebox
from model import Task, Project

BG = "#ffffff"
TEXT = "#1e293b"
MUTED = "#64748b"
BLUE = "#2563eb"
BORDER = "#e2e8f0"


class TaskEditor(tk.Toplevel):
    def __init__(self, parent, project: Project, on_change=None):
        super().__init__(parent)
        self.title("Saisie complète du projet")
        self.geometry("920x650")
        self.configure(bg=BG)
        self.project = project
        self.on_change = on_change
        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=20, pady=12)
        tk.Label(header, text="Éditeur de projet", bg=BG, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(side="left")
        tk.Label(header,
                 text="Ressources globales, tâches, prédécesseurs, délais (Cas 3 PERT).",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=15, pady=(5, 0))

        # Barre des ressources globales
        res_frame = tk.Frame(self, bg="#f8fafc",
                             highlightbackground=BORDER, highlightthickness=1)
        res_frame.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(res_frame, text="Ressources globales (ex: Ouvrier:2; Machine:1) :",
                 bg="#f8fafc", fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=10, pady=8)

        self.e_global_res = tk.Entry(res_frame, bg=BG, fg=TEXT, width=30,
                                     relief="solid", bd=1)
        self.e_global_res.pack(side="left", padx=5, pady=8)
        if self.project.resources:
            self.e_global_res.insert(
                0, "; ".join(f"{k}:{v}" for k, v in self.project.resources.items()))

        tk.Button(res_frame, text="Appliquer", command=self._save_global_res,
                  bg=BLUE, fg="white", relief="flat", padx=8, pady=2).pack(side="left", padx=5)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=5)

        # Gauche : liste
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Clean.Treeview", background=BG, foreground=TEXT,
                        fieldbackground=BG, rowheight=26, font=("Segoe UI", 9))
        style.configure("Clean.Treeview.Heading", background="#f1f5f9",
                        foreground=MUTED, font=("Segoe UI", 9, "bold"))

        self.tree = ttk.Treeview(left,
            columns=("id", "name", "dur", "delay", "preds", "res"),
            show="headings", style="Clean.Treeview", height=15)
        for col, txt, w in [("id", "ID", 45), ("name", "Nom", 110),
                            ("dur", "Durée", 55), ("delay", "Délai", 50),
                            ("preds", "Prédécesseurs", 110),
                            ("res", "Ressources", 130)]:
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=w, anchor="w" if col in ("name", "res") else "center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._load_selected)

        # Droite : formulaire
        right = tk.Frame(body, bg="#f8fafc", width=320,
                         highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        form = tk.Frame(right, bg="#f8fafc")
        form.pack(fill="both", expand=True, padx=15, pady=15)

        tk.Label(form, text="Nouvelle tâche", bg="#f8fafc", fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))

        def lbl(t):
            return tk.Label(form, text=t, bg="#f8fafc", fg=MUTED, font=("Segoe UI", 8))

        lbl("ID (ex: A, B, a, b)").pack(anchor="w")
        self.e_id = tk.Entry(form, bg=BG, fg=TEXT, relief="solid", bd=1)
        self.e_id.pack(fill="x", pady=(2, 6))

        lbl("Nom").pack(anchor="w")
        self.e_name = tk.Entry(form, bg=BG, fg=TEXT, relief="solid", bd=1)
        self.e_name.pack(fill="x", pady=(2, 6))

        row_dur = tk.Frame(form, bg="#f8fafc")
        row_dur.pack(fill="x")
        col1 = tk.Frame(row_dur, bg="#f8fafc")
        col1.pack(side="left", fill="x", expand=True)
        lbl("Durée").pack(in_=col1, anchor="w")
        self.e_dur = tk.Entry(col1, bg=BG, fg=TEXT, relief="solid", bd=1)
        self.e_dur.pack(in_=col1, fill="x", pady=(2, 6))
        col2 = tk.Frame(row_dur, bg="#f8fafc")
        col2.pack(side="left", fill="x", expand=True, padx=(6, 0))
        lbl("Délai après préd. (Cas 3)").pack(in_=col2, anchor="w")
        self.e_delay = tk.Entry(col2, bg=BG, fg=TEXT, relief="solid", bd=1)
        self.e_delay.insert(0, "0")
        self.e_delay.pack(in_=col2, fill="x", pady=(2, 6))

        lbl("Prédécesseurs (cliquez pour sélectionner)").pack(anchor="w", pady=(4, 2))
        self.pred_list = tk.Listbox(form, selectmode="multiple", height=5,
                                    exportselection=False, relief="solid", bd=1)
        self.pred_list.pack(fill="x", pady=(0, 6))

        lbl("Ressources tâche (ex: Ouvrier:1)").pack(anchor="w")
        self.e_res = tk.Entry(form, bg=BG, fg=TEXT, relief="solid", bd=1)
        self.e_res.pack(fill="x", pady=(2, 10))

        tk.Button(form, text="Ajouter / Modifier", command=self._add_task,
                  bg=BLUE, fg="white", relief="flat",
                  font=("Segoe UI", 9, "bold"), pady=6).pack(fill="x", pady=(2, 4))

        tk.Button(form, text="Supprimer sélection", command=self._del_task,
                  bg="#fee2e2", fg="#b91c1c", relief="flat",
                  font=("Segoe UI", 9), pady=4).pack(fill="x")

    def _save_global_res(self):
        res = {}
        try:
            for item in self.e_global_res.get().split(";"):
                if item.strip():
                    k, v = item.split(":", 1)
                    res[k.strip()] = int(v.strip())
            self.project.resources = res
            if self.on_change:
                self.on_change()
            messagebox.showinfo("Succès", "Ressources globales mises à jour.")
        except Exception as e:
            messagebox.showerror("Erreur", f"Format invalide : {e}")

    def _refresh_list(self):
        self.tree.delete(*self.tree.get_children())
        for t in self.project.tasks.values():
            preds = ", ".join(t.predecessors) if t.predecessors else "-"
            res = ", ".join(f"{k}:{v}" for k, v in t.resources.items()) if t.resources else "-"
            self.tree.insert("", "end", iid=t.id,
                             values=(t.id, t.name, t.duration, t.delay, preds, res))
        self._update_pred_list()

    def _update_pred_list(self):
        self.pred_list.delete(0, "end")
        for tid in self.project.tasks:
            self.pred_list.insert("end", tid)

    def _load_selected(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        t = self.project.tasks[sel[0]]
        res = "; ".join(f"{k}:{v}" for k, v in t.resources.items())
        for entry, value in ((self.e_id, t.id), (self.e_name, t.name),
                             (self.e_dur, t.duration), (self.e_delay, t.delay),
                             (self.e_res, res)):
            entry.delete(0, "end")
            entry.insert(0, str(value))
        self.pred_list.selection_clear(0, "end")
        for i, tid in enumerate(self.project.tasks):
            if tid in t.predecessors:
                self.pred_list.selection_set(i)

    def _add_task(self):
        try:
            tid = self.e_id.get().strip()
            name = self.e_name.get().strip() or tid
            dur = int(self.e_dur.get())
            delay = int(self.e_delay.get() or 0)
            if not tid:
                raise ValueError("ID vide")
            if dur < 0:
                raise ValueError("Durée doit être >= 0")
            if delay < 0:
                raise ValueError("Délai doit être >= 0")
            preds = [self.pred_list.get(i) for i in self.pred_list.curselection()]
            res = {}
            for item in self.e_res.get().split(";"):
                if item.strip():
                    k, v = item.split(":", 1)
                    res[k.strip()] = int(v.strip())
            task = Task(id=tid, name=name, duration=dur,
                        predecessors=preds, resources=res, delay=delay)
            old = self.project.tasks.get(tid)
            if old and not messagebox.askyesno("Modifier", f"Remplacer la tâche {tid} ?"):
                return
            self.project.tasks[tid] = task
            try:
                self.project.validate()  # refuse les cycles
            except ValueError:
                if old:
                    self.project.tasks[tid] = old
                else:
                    del self.project.tasks[tid]
                raise
            for e in (self.e_id, self.e_name, self.e_dur, self.e_res):
                e.delete(0, "end")
            self.e_delay.delete(0, "end")
            self.e_delay.insert(0, "0")
            self._refresh_list()
            if self.on_change:
                self.on_change()
        except Exception as e:
            messagebox.showerror("Erreur de saisie", str(e))

    def _del_task(self):
        sel = self.tree.selection()
        if not sel:
            return
        for item in sel:
            tid = item
            self.project.tasks.pop(tid, None)
            for t in self.project.tasks.values():
                if tid in t.predecessors:
                    t.predecessors.remove(tid)
        self._refresh_list()
        if self.on_change:
            self.on_change()


def open_task_editor(parent, project, on_change=None):
    editor = TaskEditor(parent, project, on_change)
    editor.grab_set()