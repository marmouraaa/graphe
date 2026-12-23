# io_manager.py
import json
import csv
from model import Project, Task


def load_project_json(path: str) -> Project:
    # utf-8-sig accepte les fichiers avec ou sans BOM
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    project = Project(name=data.get("name", "Projet"))
    project.resources = data.get("resources", {})
    for td in data["tasks"]:
        project.add_task(Task(
            id=td["id"],
            name=td.get("name", td["id"]),
            duration=td["duration"],
            predecessors=td.get("predecessors", []),
            resources=td.get("resources", {}),
            delay=td.get("delay", 0),
        ))
    return project


def save_project_json(project: Project, path: str):
    data = {
        "name": project.name,
        "resources": project.resources,
        "tasks": [
            {
                "id": t.id,
                "name": t.name,
                "duration": t.duration,
                "predecessors": t.predecessors,
                "resources": t.resources,
                "delay": t.delay,
            }
            for t in project.tasks.values()
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_project_csv(path: str) -> Project:
    project = Project(name="Projet CSV")
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            preds = [p.strip() for p in row.get("predecessors", "").split(";") if p.strip()]
            res = {}
            for item in row.get("resources", "").split(";"):
                if ":" in item:
                    k, v = item.split(":", 1)
                    res[k.strip()] = int(v.strip())
            project.add_task(Task(
                id=row["id"].strip(),
                name=row.get("name", row["id"]).strip(),
                duration=int(row["duration"]),
                predecessors=preds,
                resources=res,
                delay=int(row.get("delay") or 0),
            ))
    return project