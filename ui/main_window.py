# ui/main_window.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from model import Project
from scheduler import compute_schedule, critical_paths, rcpsp_schedule, resource_profile
from io_manager import load_project_json, load_project_csv, save_project_json
from ui.graph_view import draw_mpm, draw_pert
from ui.results_view import results_rows, draw_critical_summary
from ui.task_editor import open_task_editor

APP_BG = "#f4f6f9"
CARD = "#ffffff"
BORDER = "#d1d5db"
TEXT = "#1e293b"
MUTED = "#64748b"
BLUE = "#2563eb"
GREEN = "#059669"
ORANGE = "#d97706"


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ordonnancement de projet MPM / PERT")
        self.geometry("1280x820")
        self.minsize(900, 600)
        self.configure(bg=APP_BG)
        self.project = Project(name="Nouveau projet")
        self._current_view = "mpm"
        self._resize_job = None
        self._tables = []

        self._build_header()
        self._build_body()
        self._build_footer()
        self._set_step(1)

    def _build_header(self):
        head = tk.Frame(self, bg=CARD, height=60,
                        highlightbackground=BORDER, highlightthickness=1)
        head.pack(fill="x")
        head.pack_propagate(False)

        tk.Label(head, text="Ordonnancement de projet", bg=CARD, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).pack(side="left", padx=16)

        steps_frame = tk.Frame(head, bg=CARD)
        steps_frame.pack(side="right", padx=16)

        self.step_labels = []
        for i, text in enumerate(["1. Définir", "2. Calculer", "3. Résultats"]):
            lbl = tk.Label(steps_frame, text=text, bg="#f1f5f9", fg=MUTED,
                           font=("Segoe UI", 9, "bold"), padx=10, pady=5)
            lbl.pack(side="left", padx=3)
            self.step_labels.append(lbl)
            if i < 2:
                tk.Label(steps_frame, text="→", bg=CARD, fg=MUTED).pack(side="left")

    def _set_step(self, n):
        for i, lbl in enumerate(self.step_labels):
            if i + 1 == n:
                lbl.config(bg=BLUE, fg="white")
            elif i + 1 < n:
                lbl.config(bg="#dcfce7", fg=GREEN)
            else:
                lbl.config(bg="#f1f5f9", fg=MUTED)

    def _build_body(self):
        body = tk.PanedWindow(self, orient="horizontal", bg=APP_BG,
                              sashwidth=5, sashrelief="flat", bd=0)
        body.pack(fill="both", expand=True, padx=8, pady=6)

        # ---- Colonne gauche (20 %) ----
        left = tk.Frame(body, bg=CARD, width=230,
                        highlightbackground=BORDER, highlightthickness=1)
        body.add(left, minsize=190, stretch="never")

        tk.Label(left, text="ÉTAPE 1 : PROJET", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(10, 2))

        self.lbl_project = tk.Label(left, text="Nouveau projet", bg=CARD, fg=TEXT,
                                    font=("Segoe UI", 11, "bold"),
                                    wraplength=200, justify="left")
        self.lbl_project.pack(anchor="w", padx=10)

        def small_btn(text, cmd, bg, fg, bold=True):
            return tk.Button(left, text=text, command=cmd, bg=bg, fg=fg,
                             relief="flat",
                             font=("Segoe UI", 8, "bold" if bold else "normal"),
                             pady=5, cursor="hand2", wraplength=195)

        small_btn("+ Nouveau projet", self.new_empty_project, "#f0fdf4", "#166534")\
            .pack(fill="x", padx=10, pady=(8, 2))
        small_btn("Saisir / Modifier", self.open_editor, BLUE, "white")\
            .pack(fill="x", padx=10, pady=2)
        small_btn("Importer JSON / CSV...", self.open_json, "#f1f5f9", TEXT, bold=False)\
            .pack(fill="x", padx=10, pady=2)
        small_btn("Enregistrer JSON", self.save_json, "#f1f5f9", TEXT, bold=False)\
            .pack(fill="x", padx=10, pady=2)

        tk.Frame(left, bg=BORDER, height=1).pack(fill="x", padx=10, pady=6)

        tk.Label(left, text="Aperçu des tâches", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(0, 2))

        preview_frame = tk.Frame(left, bg="#f8fafc")
        preview_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.task_preview = tk.Text(preview_frame, bg="#f8fafc", fg=TEXT,
                                    font=("Consolas", 8), relief="flat",
                                    padx=6, pady=6, wrap="none")
        scroll_y = ttk.Scrollbar(preview_frame, orient="vertical",
                                 command=self.task_preview.yview)
        self.task_preview.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side="right", fill="y")
        self.task_preview.pack(side="left", fill="both", expand=True)
        self.task_preview.config(state="disabled")

        # ---- Colonne droite (80 %) ----
        right = tk.Frame(body, bg=APP_BG)
        body.add(right, minsize=500, stretch="always")
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        toolbar = tk.Frame(right, bg=CARD,
                           highlightbackground=BORDER, highlightthickness=1)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        tk.Label(toolbar, text="ÉTAPE 2 : MÉTHODE", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(10, 4), pady=6)

        tk.Button(toolbar, text="MPM", command=self.calc_mpm,
                  bg=BLUE, fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                  padx=16, pady=5, cursor="hand2").pack(side="left", padx=3)

        tk.Button(toolbar, text="PERT", command=self.calc_pert,
                  bg=GREEN, fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                  padx=16, pady=5, cursor="hand2").pack(side="left", padx=3)

        tk.Button(toolbar, text="RCPSP", command=self.calc_rcpsp,
                  bg=ORANGE, fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                  padx=16, pady=5, cursor="hand2").pack(side="left", padx=3)

        self.lbl_makespan = tk.Label(toolbar, text="Durée : -", bg=CARD,
                                     fg=BLUE, font=("Segoe UI", 11, "bold"))
        self.lbl_makespan.pack(side="right", padx=10)

        self.lbl_view_title = tk.Label(
            right, text="Sélectionnez une méthode (MPM, PERT ou RCPSP)",
            bg=APP_BG, fg=MUTED, font=("Segoe UI", 9, "bold"), anchor="w")
        self.lbl_view_title.grid(row=1, column=0, sticky="ew", pady=(0, 4), padx=2)

        self.tabs = ttk.Notebook(right)
        self.tabs.grid(row=2, column=0, sticky="nsew")

    def _build_footer(self):
        foot = tk.Frame(self, bg="#e2e8f0", height=28)
        foot.pack(fill="x", side="bottom")
        foot.pack_propagate(False)
        self.status = tk.Label(
            foot, text="Prêt. Créez un projet ou importez un JSON.",
            bg="#e2e8f0", fg=MUTED, font=("Segoe UI", 9), anchor="w", padx=12)
        self.status.pack(fill="both", expand=True)

    # ---------- Construction dynamique des onglets ----------
    def _clear_tabs(self):
        for tab in self.tabs.tabs():
            self.tabs.forget(tab)
        self._tables = []

    def _build_tabs_mpm(self):
        self._clear_tabs()
        self.tab_mpm_graph = tk.Frame(self.tabs, bg=CARD)
        g_frame = tk.Frame(self.tab_mpm_graph, bg=CARD)
        g_frame.pack(fill="both", expand=True)
        self.canvas_mpm = tk.Canvas(g_frame, bg=CARD, highlightthickness=0)
        sb_y = ttk.Scrollbar(g_frame, orient="vertical", command=self.canvas_mpm.yview)
        sb_x = ttk.Scrollbar(g_frame, orient="horizontal", command=self.canvas_mpm.xview)
        self.canvas_mpm.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self.canvas_mpm.pack(side="left", fill="both", expand=True)
        self.tabs.add(self.tab_mpm_graph, text="  Graphe MPM  ")

        self.tab_mpm_table = tk.Frame(self.tabs, bg=CARD)
        self._build_table_tab(self.tab_mpm_table)
        self.tabs.add(self.tab_mpm_table, text="  Tableau & Chemin critique  ")

        self.canvas_mpm.bind("<Configure>", self._on_canvas_resize)
        self.lbl_view_title.config(text="MÉTHODE MPM — Tâches sur les sommets (T_i | T'_i)")

    def _build_tabs_pert(self):
        self._clear_tabs()
        self.tab_pert_graph = tk.Frame(self.tabs, bg=CARD)
        g_frame = tk.Frame(self.tab_pert_graph, bg=CARD)
        g_frame.pack(fill="both", expand=True)
        self.canvas_pert = tk.Canvas(g_frame, bg=CARD, highlightthickness=0)
        sb_y = ttk.Scrollbar(g_frame, orient="vertical", command=self.canvas_pert.yview)
        sb_x = ttk.Scrollbar(g_frame, orient="horizontal", command=self.canvas_pert.xview)
        self.canvas_pert.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self.canvas_pert.pack(side="left", fill="both", expand=True)
        self.tabs.add(self.tab_pert_graph, text="  Graphe PERT  ")

        self.tab_pert_table = tk.Frame(self.tabs, bg=CARD)
        self._build_table_tab(self.tab_pert_table)
        self.tabs.add(self.tab_pert_table, text="  Tableau & Chemin critique  ")

        self.canvas_pert.bind("<Configure>", self._on_canvas_resize)
        self.lbl_view_title.config(text="MÉTHODE PERT — Tâches sur les arcs (étapes T_i | T'_i)")

    def _build_tabs_rcpsp(self):
        self._clear_tabs()
        self.tab_rcpsp = tk.Frame(self.tabs, bg=CARD)
        r_frame = tk.Frame(self.tab_rcpsp, bg=CARD)
        r_frame.pack(fill="both", expand=True)

        self.txt_rcpsp = tk.Text(r_frame, bg=CARD, fg=TEXT,
                                 font=("Consolas", 10), relief="flat",
                                 padx=12, pady=12, wrap="none")
        sb_r = ttk.Scrollbar(r_frame, orient="vertical", command=self.txt_rcpsp.yview)
        sb_rx = ttk.Scrollbar(r_frame, orient="horizontal", command=self.txt_rcpsp.xview)
        self.txt_rcpsp.configure(yscrollcommand=sb_r.set, xscrollcommand=sb_rx.set)
        sb_r.pack(side="right", fill="y")
        sb_rx.pack(side="bottom", fill="x")
        self.txt_rcpsp.pack(side="left", fill="both", expand=True)
        self.tabs.add(self.tab_rcpsp, text="  RCPSP (Contraintes cumulatives)  ")
        self.lbl_view_title.config(text="MÉTHODE RCPSP — Contraintes de ressources")

    def _build_table_tab(self, parent):
        t_frame = tk.Frame(parent, bg=CARD)
        t_frame.pack(fill="both", expand=True, padx=6, pady=6)

        tree = ttk.Treeview(t_frame,
            columns=("id", "name", "dur", "es", "ef", "ls", "lf", "marge", "libre", "crit"),
            show="headings", height=7)
        for col, txt, w in [("id", "ID", 45), ("name", "Nom", 130),
                            ("dur", "Durée", 55), ("es", "T (tôt)", 70),
                            ("ef", "Fin tôt", 65), ("ls", "T' (tard)", 75),
                            ("lf", "Fin tard", 70), ("marge", "M_T", 55), ("libre", "M_L", 55),
                            ("crit", "Critique", 65)]:
            tree.heading(col, text=txt)
            tree.column(col, width=w, anchor="center")
        sb_tree = ttk.Scrollbar(t_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb_tree.set)
        sb_tree.pack(side="right", fill="y")
        tree.pack(side="top", fill="both", expand=True)

        canvas_cp = tk.Canvas(parent, bg=CARD, height=130, highlightthickness=0)
        canvas_cp.pack(fill="x", padx=6, pady=(0, 6))

        self._tables.append((tree, canvas_cp))

    # ---------- Redimensionnement ----------
    def _on_canvas_resize(self, event):
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(150, self._redraw_graph)

    def _redraw_graph(self):
        if not self.project.tasks:
            return
        try:
            if self._current_view == "pert" and hasattr(self, "canvas_pert"):
                self.canvas_pert.update_idletasks()
                draw_pert(self.canvas_pert, self.project)
            elif self._current_view == "mpm" and hasattr(self, "canvas_mpm"):
                self.canvas_mpm.update_idletasks()
                draw_mpm(self.canvas_mpm, self.project)
        except Exception:
            pass

    # ---------- Actions ----------
    def new_empty_project(self):
        self.project = Project(name="Mon propre projet")
        self._clear_tabs()
        self.lbl_makespan.config(text="Durée : -")
        self.refresh()
        self.open_editor()

    def open_json(self):
        path = filedialog.askopenfilename(filetypes=[("Projet", "*.json *.csv")])
        if not path:
            return
        try:
            loader = load_project_csv if path.lower().endswith(".csv") else load_project_json
            project = loader(path)
            project.validate()
            self.project = project
            self._clear_tabs()
            self.refresh()
            self.status.config(text=f"Importé : {path}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def open_editor(self):
        open_task_editor(self, self.project, self.refresh)

    def save_json(self):
        path = filedialog.asksaveasfilename(defaultextension=".json",
                                           filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            save_project_json(self.project, path)
            self.status.config(text=f"Enregistré : {path}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def refresh(self):
        self.lbl_project.config(text=self.project.name)
        self.task_preview.config(state="normal")
        self.task_preview.delete("1.0", "end")
        if not self.project.tasks:
            self.task_preview.insert(
                "end",
                "Aucune tâche.\nCliquez sur « Saisir / Modifier » ou « Importer JSON... ».")
        else:
            self.task_preview.insert(
                "end", f"{'ID':<4} {'Nom':<12} {'Dur':<4} {'Préd.'}\n")
            self.task_preview.insert("end", "-" * 40 + "\n")
            for t in self.project.tasks.values():
                preds = ",".join(t.predecessors) if t.predecessors else "-"
                self.task_preview.insert(
                    "end", f"{t.id:<4} {t.name[:10]:<12} {t.duration:<4} {preds}\n")
        self.task_preview.config(state="disabled")

        if not self.project.tasks:
            self._clear_tabs()
            self.lbl_makespan.config(text="Durée : -")
        else:
            try:
                compute_schedule(self.project)
                ms = max(t.ef for t in self.project.tasks.values())
                self.lbl_makespan.config(text=f"Durée : {ms}")
                self._set_step(2)
                if self._current_view == "mpm" and hasattr(self, "canvas_mpm"):
                    self._fill_table_tab()
                    self._redraw_graph()
                elif self._current_view == "pert" and hasattr(self, "canvas_pert"):
                    self._fill_table_tab()
                    self._redraw_graph()
                elif self._current_view == "rcpsp" and hasattr(self, "txt_rcpsp"):
                    self._fill_rcpsp()
            except Exception as e:
                self.status.config(text=f"Attention : {e}")

    def _fill_table_tab(self):
        if not self._tables:
            return
        tree, canvas_cp = self._tables[-1]
        for i in tree.get_children():
            tree.delete(i)
        for row in results_rows(self.project):
            tree.insert("", "end", values=row)
        cp = critical_paths(self.project)
        canvas_cp.update_idletasks()
        draw_critical_summary(canvas_cp, self.project, cp)

    def _fill_rcpsp(self):
        if not hasattr(self, "txt_rcpsp"):
            return
        compute_schedule(self.project)
        starts = rcpsp_schedule(self.project)
        self.txt_rcpsp.delete("1.0", "end")
        self.txt_rcpsp.insert("end", "CONTRAINTES CUMULATIVES (RCPSP)\n")
        self.txt_rcpsp.insert("end", "=" * 62 + "\n\n")
        self.txt_rcpsp.insert("end", "Capacités des ressources :\n")
        if not self.project.resources:
            self.txt_rcpsp.insert("end", "  (aucune ressource globale déclarée)\n")
        for res, cap in self.project.resources.items():
            self.txt_rcpsp.insert("end", f"  {res} : {cap}\n")
        self.txt_rcpsp.insert("end", "\n")

        self.txt_rcpsp.insert("end", "Dates avec contraintes (list scheduling) :\n")
        self.txt_rcpsp.insert(
            "end", f"{'Tâche':<8}{'Durée':<8}{'Début':<8}{'Fin':<8}{'Ressources'}\n")
        self.txt_rcpsp.insert("end", "-" * 60 + "\n")
        makespan_rcpsp = 0
        for tid in sorted(starts, key=lambda x: starts[x]):
            t = self.project.tasks[tid]
            res_str = ", ".join(f"{k}:{v}" for k, v in t.resources.items()) or "-"
            self.txt_rcpsp.insert(
                "end",
                f"{tid:<8}{t.duration:<8}{starts[tid]:<8}"
                f"{starts[tid] + t.duration:<8}{res_str}\n")
            makespan_rcpsp = max(makespan_rcpsp, starts[tid] + t.duration)

        makespan_sans = max(t.ef for t in self.project.tasks.values())
        self.txt_rcpsp.insert(
            "end", f"\nDurée sans contraintes de ressources : {makespan_sans}\n")
        self.txt_rcpsp.insert(
            "end", f"Durée avec contraintes de ressources : {makespan_rcpsp}\n\n")

        if self.project.resources:
            self.txt_rcpsp.insert("end", "Profil d'utilisation des ressources :\n")
            header = "Instant | " + " | ".join(
                f"{r}(max {c})" for r, c in self.project.resources.items())
            self.txt_rcpsp.insert("end", header + "\n")
            self.txt_rcpsp.insert("end", "-" * len(header) + "\n")
            profile = resource_profile(self.project, starts)
            for instant, used in enumerate(profile):
                ok = all(used.get(r, 0) <= self.project.resources[r]
                         for r in self.project.resources)
                line = f"t={instant:<5} | " + " | ".join(
                    f"{used.get(r, 0):<6}"
                    f"{'OK' if used.get(r, 0) <= self.project.resources[r] else 'DEPASSE'}"
                    for r in self.project.resources)
                self.txt_rcpsp.insert(
                    "end", line + ("\n" if ok else "   <-- VIOLATION\n"))

        self.lbl_makespan.config(text=f"Durée RCPSP : {makespan_rcpsp}")
        self.status.config(
            text=f"RCPSP — durée avec ressources = {makespan_rcpsp} (sans : {makespan_sans})")

    def calc_mpm(self):
        if not self.project.tasks:
            messagebox.showinfo("Info", "Créez ou importez d'abord un projet.")
            return
        try:
            compute_schedule(self.project)
            self._current_view = "mpm"
            self._build_tabs_mpm()
            self._fill_table_tab()
            self._redraw_graph()
            cp = " | ".join(" → ".join(p) for p in critical_paths(self.project))
            ms = max(t.ef for t in self.project.tasks.values())
            self.lbl_makespan.config(text=f"Durée : {ms}")
            self.status.config(
                text=f"MPM — Fin au plus tôt = {ms} — Chemin(s) critique(s) : {cp}")
            self._set_step(3)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def calc_pert(self):
        if not self.project.tasks:
            messagebox.showinfo("Info", "Créez ou importez d'abord un projet.")
            return
        try:
            compute_schedule(self.project)
            self._current_view = "pert"
            self._build_tabs_pert()
            self._fill_table_tab()
            self._redraw_graph()
            ms = max(t.ef for t in self.project.tasks.values())
            self.status.config(text=f"PERT — Fin au plus tôt = {ms}")
            self._set_step(3)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def calc_rcpsp(self):
        if not self.project.tasks:
            messagebox.showinfo("Info", "Créez ou importez d'abord un projet.")
            return
        try:
            compute_schedule(self.project)
            self._current_view = "rcpsp"
            self._build_tabs_rcpsp()
            self._fill_rcpsp()
            self._set_step(3)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))