# pert_builder.py
from model import Project
from scheduler import topological_order
from typing import Dict, List


def build_pert(project: Project):
    """Construit un réseau PERT général (Activity-on-Arrow).

    Règles respectées :
    - Un événement par point logique (début de tâche ou fin de tâche).
    - Fusion : si une tâche n'a qu'un prédécesseur, elle démarre sur l'événement
      de fin de ce prédécesseur.
    - Convergence (Cas 2) : plusieurs prédécesseurs → événement de synchronisation
      + tâche fictive φ(0) depuis chaque fin de prédécesseur.
    - Délai (Cas 3) : si delay > 0, on insère un événement intermédiaire et une
      tâche fictive φ(delay).
    - Deux tâches ne partagent jamais exactement le même couple (début, fin).
    """
    order = topological_order(project)
    events = {"E0"}
    arcs = []
    task_end_event: Dict[str, str] = {}
    counter = 1
    sync_events: Dict[frozenset, str] = {}

    def new_event():
        nonlocal counter
        e = f"E{counter}"
        counter += 1
        events.add(e)
        return e

    for tid in order:
        t = project.tasks[tid]

        # 1. Déterminer l'événement de début
        if not t.predecessors:
            start_ev = "E0"
        elif len(set(t.predecessors)) == 1:
            start_ev = task_end_event[t.predecessors[0]]
        else:
            # Convergence : un seul événement par ensemble de prédécesseurs
            key = frozenset(t.predecessors)
            if key not in sync_events:
                sync_events[key] = new_event()
                for p in sorted(key):
                    arcs.append({
                        "from": task_end_event[p],
                        "to": sync_events[key],
                        "task_id": f"φ_{p}_{tid}",
                        "duration": 0,
                        "fictive": True,
                    })
            start_ev = sync_events[key]

        # 2. Si délai > 0 (Cas 3), insérer un événement intermédiaire + fictive φ(delay)
        if t.delay > 0 and t.predecessors:
            delay_ev = new_event()
            arcs.append({
                "from": start_ev,
                "to": delay_ev,
                "task_id": f"φ({t.delay})",
                "duration": t.delay,
                "fictive": True,
            })
            start_ev = delay_ev

        # 3. Événement de fin de la tâche
        end_ev = new_event()
        task_end_event[tid] = end_ev
        arcs.append({
            "from": start_ev,
            "to": end_ev,
            "task_id": tid,
            "duration": t.duration,
            "fictive": False,
        })

    # Événement final unique
    sinks = [tid for tid in order if not project.successors_of(tid)]
    if len(sinks) > 1:
        final = new_event()
        for tid in sinks:
            arcs.append({"from": task_end_event[tid], "to": final,
                         "task_id": f"φ_{tid}_fin", "duration": 0, "fictive": True})

    return list(events), arcs