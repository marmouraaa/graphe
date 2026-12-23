# model.py
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Task:
    id: str
    name: str
    duration: int
    predecessors: List[str] = field(default_factory=list)
    resources: Dict[str, int] = field(default_factory=dict)
    # Délai minimal entre la fin des prédécesseurs et le début de la tâche (Cas 3 PERT)
    delay: int = 0

    # Résultats calculés
    es: int = 0
    ef: int = 0
    ls: int = 0
    lf: int = 0
    total_float: int = 0
    free_float: int = 0
    critical: bool = False


@dataclass
class Project:
    name: str
    tasks: Dict[str, Task] = field(default_factory=dict)
    resources: Dict[str, int] = field(default_factory=dict)

    def add_task(self, task: Task):
        if task.id in self.tasks:
            raise ValueError(f"Tâche en double : {task.id}")
        self.tasks[task.id] = task

    def successors_of(self, task_id: str) -> List[str]:
        return [t.id for t in self.tasks.values() if task_id in t.predecessors]

    def validate(self):
        for t in self.tasks.values():
            if t.duration < 0:
                raise ValueError(f"Durée négative pour {t.id}")
            if t.delay < 0:
                raise ValueError(f"Délai négatif pour {t.id}")
            for p in t.predecessors:
                if p not in self.tasks:
                    raise ValueError(f"Prédécesseur inconnu '{p}' pour {t.id}")
                if p == t.id:
                    raise ValueError(f"Tâche {t.id} se référence elle-même")
        from scheduler import topological_order
        topological_order(self)