# scheduler.py
from model import Project
from typing import List, Dict


def topological_order(project: Project) -> List[str]:
    indegree = {tid: len(set(t.predecessors)) for tid, t in project.tasks.items()}
    queue = [tid for tid, d in indegree.items() if d == 0]
    order = []
    while queue:
        tid = queue.pop(0)
        order.append(tid)
        for succ in project.successors_of(tid):
            indegree[succ] -= 1
            if indegree[succ] == 0:
                queue.append(succ)
    if len(order) != len(project.tasks):
        raise ValueError("Le graphe contient un cycle : ordonnancement impossible.")
    return order


def compute_schedule(project: Project) -> int:
    project.validate()
    order = topological_order(project)

    # Passe avant : T_i = max(T_p + d_p + delay_i)
    for tid in order:
        t = project.tasks[tid]
        if not t.predecessors:
            t.es = 0
        else:
            t.es = max(project.tasks[p].ef + t.delay for p in t.predecessors)
        t.ef = t.es + t.duration

    project_end = max((t.ef for t in project.tasks.values()), default=0)

    # Passe arrière : T'_i = min(T'_s - d_i - delay_s)
    for tid in reversed(order):
        t = project.tasks[tid]
        succs = project.successors_of(tid)
        if not succs:
            t.lf = project_end
        else:
            # Pour chaque successeur s : T'_i <= T'_s - delay_s - d_i
            t.lf = min(project.tasks[s].ls - project.tasks[s].delay for s in succs)
        t.ls = t.lf - t.duration
        t.total_float = t.ls - t.es
        t.critical = (t.total_float == 0)

    # Marge libre
    for t in project.tasks.values():
        succs = project.successors_of(t.id)
        if succs:
            t.free_float = min(
                project.tasks[s].es - project.tasks[s].delay for s in succs
            ) - t.ef
        else:
            t.free_float = project_end - t.ef

    return project_end


def is_critical_link(project: Project, p: str, s: str) -> bool:
    a, b = project.tasks[p], project.tasks[s]
    return a.critical and b.critical and a.ef + b.delay == b.es


def critical_paths(project: Project, limit: int = 5) -> List[List[str]]:
    """Tous les chemins critiques (au plus `limit`)."""
    paths: List[List[str]] = []

    def explore(path):
        if len(paths) >= limit:
            return
        nexts = [s for s in project.successors_of(path[-1])
                 if is_critical_link(project, path[-1], s)]
        if not nexts:
            paths.append(path)
        for s in nexts:
            explore(path + [s])

    for tid in topological_order(project):
        t = project.tasks[tid]
        if t.critical and not any(is_critical_link(project, p, tid) for p in t.predecessors):
            explore([tid])
    return paths


# ---------------- RCPSP : contraintes cumulatives ----------------

def rcpsp_schedule(project: Project) -> Dict[str, int]:
    """Heuristique de liste : parmi les tâches dont tous les prédécesseurs sont
    placés, on choisit la moins flexible (marge puis date au plus tard), puis on
    la place au plus tôt selon les précédences ET les capacités.
    Donne une bonne solution, pas forcément l'optimum.
    """
    for t in project.tasks.values():
        for res, qty in t.resources.items():
            cap = project.resources.get(res, 0)
            if qty > cap:
                raise ValueError(
                    f"Tâche {t.id} : demande {qty} {res}, capacité {cap}.")

    remaining = topological_order(project)
    start_times: Dict[str, int] = {}
    finish_times: Dict[str, int] = {}

    while remaining:
        eligible = [tid for tid in remaining
                    if all(p in finish_times for p in project.tasks[tid].predecessors)]
        tid = min(eligible, key=lambda x: (project.tasks[x].total_float,
                                           project.tasks[x].ls))
        t = project.tasks[tid]
        time = max((finish_times[p] + t.delay for p in t.predecessors), default=0)
        while not _resources_available(project, t, time, start_times, finish_times):
            time += 1
        start_times[tid] = time
        finish_times[tid] = time + t.duration
        remaining.remove(tid)
    return start_times


def _resources_available(project, task, start, start_times, finish_times):
    if not task.resources:
        return True
    for instant in range(start, start + task.duration):
        for res, qty in task.resources.items():
            used = qty
            for other_id, other_start in start_times.items():
                if other_id == task.id:
                    continue
                other = project.tasks[other_id]
                if other_start <= instant < finish_times[other_id]:
                    used += other.resources.get(res, 0)
            if used > project.resources.get(res, 0):
                return False
    return True


def resource_profile(project: Project, starts: Dict[str, int]):
    makespan = max((starts[tid] + project.tasks[tid].duration for tid in starts), default=0)
    profile = []
    for instant in range(makespan):
        used = {r: 0 for r in project.resources}
        for tid, st in starts.items():
            t = project.tasks[tid]
            if st <= instant < st + t.duration:
                for r, q in t.resources.items():
                    used[r] = used.get(r, 0) + q
        profile.append(used)
    return profile