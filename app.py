from flask import Flask, jsonify, request, render_template
import json
from pathlib import Path

app = Flask(__name__)

CATALOG_PATH = Path("static/data/catalog.json")

def load_catalog():
    if CATALOG_PATH.exists():
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "domains": {},
        "platforms": [],
        "certifications": []
    }

def filter_by_level(items, level):
    order = {"beginner": 1, "intermediate": 2, "advanced": 3}
    if not items:
        return []
    lvl = order.get(level, 1)
    # Keep items up to the user level (and one level above if few results)
    filtered = [x for x in items if order.get(x.get("level","beginner"),1) <= lvl]
    if len(filtered) < 5:
        filtered = items[:5]
    return filtered

def craft_checkpoints(duration_months):
    # Simple milestone scaffolding
    d = max(1, duration_months)
    return [
        {"title":"Foundation", "when": "Week 1–2", "goal":"Master basics & syntax; set up environment."},
        {"title":"Core Skills", "when": f"Week 3–{6 if d>=3 else 4}", "goal":"Complete key courses + 1 mini project."},
        {"title":"Build Projects", "when": "Midway", "goal":"Finish 2 hands-on projects; write notes & reflections."},
        {"title":"Specialize", "when": "Later", "goal":"Pick a subtopic; do 1 capstone aligned to your goal."},
        {"title":"Polish & Apply", "when": "Final 2–3 weeks", "goal":"Documentation, portfolio, mock interviews, apply to internships/certs."}
    ]

def estimate_duration(goal_text):
    # Very lightweight heuristic: look for "X month(s)"
    import re
    m = re.search(r"(\d+)\s*month", goal_text.lower())
    if m:
        return min(12, max(1, int(m.group(1))))
    # Defaults by ambition
    if "full-stack" in goal_text.lower():
        return 6
    if "data" in goal_text.lower():
        return 4
    return 3

def pick_platforms(catalog, domain):
    plats = catalog.get("platforms", [])
    # prefer platforms that list the target domain
    prioritized = [p for p in plats if domain.lower() in [x.lower() for x in p.get("focus", [])]]
    if not prioritized:
        return plats[:4]
    return prioritized[:4]

def pick_certs(catalog, domain, level):
    certs = catalog.get("certifications", [])
    # match by domain and level suitability
    candidates = []
    for c in certs:
        if domain.lower() in [x.lower() for x in c.get("domains", [])]:
            if level in c.get("levels", ["beginner","intermediate","advanced"]):
                candidates.append(c)
    if not candidates:
        candidates = [c for c in certs if level in c.get("levels", [])][:3]
    return candidates[:3]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/catalog")
def api_catalog():
    return jsonify(load_catalog())

@app.route("/api/generate", methods=["POST"])
def api_generate():
    payload = request.get_json(force=True)
    level = (payload.get("level") or "beginner").lower()
    domain = (payload.get("domain") or "web development").lower()
    goal   = payload.get("goal") or "Become job-ready"

    catalog = load_catalog()
    domains = catalog.get("domains", {})
    domain_data = domains.get(domain) or domains.get(domain.title()) or {}

    # Fallback when domain not found
    courses   = filter_by_level(domain_data.get("courses", []), level) or []
    projects  = filter_by_level(domain_data.get("projects", []), level) or []
    tutorials = filter_by_level(domain_data.get("tutorials", []), level) or []

    duration = estimate_duration(goal)
    checkpoints = craft_checkpoints(duration)
    platforms = pick_platforms(catalog, domain)
    certs = pick_certs(catalog, domain, level)

    # Lightweight weekly schedule sketch
    weekly_hours = 8 if level == "beginner" else (10 if level == "intermediate" else 12)
    weeks = max(4, duration * 4)
    schedule = {
        "duration_months": duration,
        "weeks": weeks,
        "weekly_hours": weekly_hours,
        "breakdown": [
            {"activity":"Courses", "hours": round(weekly_hours*0.45)},
            {"activity":"Projects", "hours": round(weekly_hours*0.35)},
            {"activity":"Reading/Tutorials", "hours": round(weekly_hours*0.15)},
            {"activity":"Reflection/Portfolio", "hours": round(weekly_hours*0.05)}
        ]
    }

    plan = {
        "meta": {
            "level": level,
            "domain": domain,
            "goal": goal,
            "generated_with": "Rule-based heuristic (no external API key needed)"
        },
        "courses": courses,
        "projects": projects,
        "tutorials": tutorials,
        "checkpoints": checkpoints,
        "internships_certifications": certs,
        "platforms": platforms,
        "schedule": schedule
    }
    return jsonify(plan)

if __name__ == "__main__":
    app.run(debug=True)
