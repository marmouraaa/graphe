# ui/graph_view.py
import tkinter as tk
from model import Project, Task
from pert_builder import build_pert
from scheduler import topological_order, compute_schedule, is_critical_link

BG = "#ffffff"
TEXT = "#1e293b"
CRIT = "#dc2626"
EDGE = "#2563eb"      # Bleu pour les chemins normaux
FICTIVE = "#64748b"
BLUE = "#2563eb"


def compute_layers(project: Project):
    order = topological_order(project)
    layer = {}
    for tid in order:
        t = project.tasks[tid]
        layer[tid] = 0 if not t.predecessors else 1 + max(layer[p] for p in t.predecessors)
    return layer


def _positions(project, nw, nh, xg, yg, m):
    layer = compute_layers(project)
    cols = {}
    for tid, l in layer.items():
        cols.setdefault(l, []).append(tid)
    max_layer = max(layer.values(), default=0)
    max_rows = max((len(v) for v in cols.values()), default=1)
    total_h = max_rows * nh + max(0, max_rows - 1) * yg
    pos = {}
    for l in range(max_layer + 1):
        ids = cols.get(l, [])
        x = m + l * (nw + xg)
        col_h = len(ids) * nh + max(0, len(ids) - 1) * yg
        y0 = m + (total_h - col_h) // 2
        for i, tid in enumerate(ids):
            pos[tid] = (x, y0 + i * (nh + yg))
    return pos, total_h, max_layer


def _with_start_end(project: Project) -> Project:
    """Copie du projet avec les sommets Début (α) et Fin (ω) du graphe MPM."""
    p = Project(name=project.name)
    p.add_task(Task("α", "Début", 0))
    for t in project.tasks.values():
        p.add_task(Task(t.id, t.name, t.duration,
                        list(t.predecessors) or ["α"], delay=t.delay))
    sinks = [tid for tid in project.tasks if not project.successors_of(tid)]
    p.add_task(Task("ω", "Fin", 0, sinks))
    compute_schedule(p)
    return p


def draw_mpm(canvas: tk.Canvas, project: Project):
    canvas.delete("all")
    canvas.configure(bg=BG)
    project = _with_start_end(project)
    rw, rh = 110, 78
    xg, yg, m = 100, 50, 60
    pos, total_h, max_layer = _positions(project, rw, rh, xg, yg, m)

    # 1. Arcs : bleu = normal, rouge = critique
    for t in project.tasks.values():
        for p in t.predecessors:
            x1, y1 = pos[p]
            x2, y2 = pos[t.id]
            is_crit = is_critical_link(project, p, t.id)
            color = CRIT if is_crit else EDGE
            w = 3 if is_crit else 2
            sx, sy = x1 + rw, y1 + rh / 2
            ex, ey = x2, y2 + rh / 2
            # Les arcs qui sautent une colonne sont courbés pour éviter les sommets
            bend = -(rh + 10) if ex - sx > xg + 1 else 0
            mx, cy = (sx + ex) / 2, (sy + ey) / 2 + bend
            canvas.create_line(sx, sy, mx, cy, ex, ey, arrow=tk.LAST, fill=color,
                               width=w, smooth=True)
            d_label = str(project.tasks[p].duration + t.delay)
            my = (sy + ey) / 2 + bend / 2 - 12
            canvas.create_rectangle(mx - 12, my - 8, mx + 12, my + 8,
                                    fill="white", outline="")
            canvas.create_text(mx, my, text=d_label, fill=color,
                               font=("Segoe UI", 10, "bold"))

    # 2. Sommets
    for t in project.tasks.values():
        x, y = pos[t.id]
        outline = CRIT if t.critical else EDGE
        fill = "#fef2f2" if t.critical else "#eff6ff"
        w = 3 if t.critical else 2
        canvas.create_oval(x, y, x + rw, y + rh, outline=outline, width=w, fill=fill)
        mid_y = y + rh / 2
        mid_x = x + rw / 2
        canvas.create_line(x + 4, mid_y, x + rw - 4, mid_y, fill=outline, width=1)
        canvas.create_line(mid_x, mid_y, mid_x, y + rh - 4, fill=outline, width=1)
        canvas.create_text(mid_x, y + rh / 4, text=t.id, fill=outline,
                           font=("Segoe UI", 11, "bold"))
        canvas.create_text(x + rw / 4, y + 3 * rh / 4, text=str(t.es),
                           fill=TEXT, font=("Consolas", 10, "bold"))
        canvas.create_text(x + 3 * rw / 4, y + 3 * rh / 4, text=str(t.ls),
                           fill=TEXT, font=("Consolas", 10, "bold"))

    w_total = m + max_layer * (rw + xg) + rw + m
    h_total = total_h + 2 * m
    canvas.configure(scrollregion=(0, 0, w_total, h_total))


def draw_pert(canvas: tk.Canvas, project: Project):
    canvas.delete("all")
    canvas.configure(bg=BG)
    events, arcs = build_pert(project)

    layer = {e: 0 for e in events}
    changed = True
    while changed:
        changed = False
        for a in arcs:
            if layer[a["to"]] < layer[a["from"]] + 1:
                layer[a["to"]] = layer[a["from"]] + 1
                changed = True

    early = {e: 0 for e in events}
    changed = True
    while changed:
        changed = False
        for a in arcs:
            val = early[a["from"]] + a["duration"]
            if val > early[a["to"]]:
                early[a["to"]] = val
                changed = True
    project_end = max(early.values(), default=0)

    late = {e: project_end for e in events}
    changed = True
    while changed:
        changed = False
        for a in arcs:
            val = late[a["to"]] - a["duration"]
            if val < late[a["from"]]:
                late[a["from"]] = val
                changed = True

    cols = {}
    for e in events:
        cols.setdefault(layer[e], []).append(e)

    r, xg, yg, m = 38, 110, 65, 70
    max_layer = max(layer.values(), default=0)
    max_rows = max((len(v) for v in cols.values()), default=1)
    total_h = max_rows * (2 * r) + max(0, max_rows - 1) * yg

    pos = {}
    for l in range(max_layer + 1):
        evs = cols.get(l, [])
        x = m + l * (2 * r + xg)
        col_h = len(evs) * (2 * r) + max(0, len(evs) - 1) * yg
        y0 = m + (total_h - col_h) // 2
        for i, e in enumerate(evs):
            pos[e] = (x + r, y0 + i * (2 * r + yg) + r)

    # 1. Arcs : bleu normal / rouge critique / gris pointillé fictif
    for a in arcs:
        x1, y1 = pos[a["from"]]
        x2, y2 = pos[a["to"]]
        is_fict = a["fictive"]
        is_crit_arc = (
            early[a["from"]] == late[a["from"]]
            and early[a["to"]] == late[a["to"]]
            and early[a["to"]] - early[a["from"]] == a["duration"]
        )

        color = CRIT if is_crit_arc else (FICTIVE if is_fict else EDGE)
        dash = (5, 3) if is_fict else None
        w = 3 if is_crit_arc else 2

        sx, ex = x1 + r, x2 - r
        bend = -(2 * r + 10) if ex - sx > xg + 1 else 0
        canvas.create_line(sx, y1, (sx + ex) / 2, (y1 + y2) / 2 + bend, ex, y2,
                           arrow=tk.LAST, smooth=True,
                           fill=color, dash=dash, width=w)
        label = f"φ({a['duration']})" if is_fict else f"{a['task_id']}({a['duration']})"
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + bend / 2 - 12
        canvas.create_rectangle(mx - 30, my - 8, mx + 30, my + 8,
                                fill="white", outline="")
        canvas.create_text(mx, my, text=label, fill=color, font=("Segoe UI", 9, "bold"))

    # 2. Étapes
    for e in sorted(events, key=lambda x: (layer[x], x)):
        x, y = pos[e]
        is_crit = (early[e] == late[e])
        outline = CRIT if is_crit else BLUE
        fill = "#fef2f2" if is_crit else "#eff6ff"
        canvas.create_oval(x - r, y - r, x + r, y + r,
                           outline=outline, width=2, fill=fill)
        canvas.create_line(x - r + 3, y, x + r - 3, y, fill=outline)
        canvas.create_line(x, y, x, y + r - 3, fill=outline)
        num = e.replace("E", "")
        canvas.create_text(x, y - r / 2, text=num, fill=outline,
                           font=("Segoe UI", 10, "bold"))
        canvas.create_text(x - r / 2, y + r / 2, text=str(early[e]),
                           fill=TEXT, font=("Consolas", 9, "bold"))
        canvas.create_text(x + r / 2, y + r / 2, text=str(late[e]),
                           fill=TEXT, font=("Consolas", 9, "bold"))

    w_total = m + max_layer * (2 * r + xg) + 2 * r + m
    h_total = total_h + 2 * m
    canvas.configure(scrollregion=(0, 0, w_total, h_total))