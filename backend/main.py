from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import json
import re
from pathlib import Path

app = FastAPI()

# ✅ CORS (obligatoire pour le frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RULES_FILE = Path("rules_codex.json")

class Question(BaseModel):
    question: str

def load_rules():
    with open(RULES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def extract_montant(question):
    match = re.search(r"(\d+)", question)
    return int(match.group(1)) if match else None

@app.get("/sante")
def sante():
    return {"statut": "ok"}

@app.post("/decision")
def decision(input: Question):
    question = input.question
    montant = extract_montant(question)

    rules = load_rules()

    candidates_conditionnelles = []
    candidates_generales = []

    for r in rules:
        if not r.get("valide_metier"):
            continue

        if r.get("type_regle") == "autorisation_conditionnelle":
            if montant is not None:
                if r.get("operateur") == "<=" and montant <= r.get("valeur_condition"):
                    candidates_conditionnelles.append(r)
        else:
            candidates_generales.append(r)

    if candidates_conditionnelles:
        best = sorted(candidates_conditionnelles, key=lambda x: x["priorite"])[0]
        arbitrage = "conditionnel"
    else:
        best = sorted(candidates_generales, key=lambda x: x["priorite"], reverse=True)[0]
        arbitrage = "general"

    result = {
        "question": question,
        "decision": best["decision"],
        "rule_id": best["id"],
        "priorite": best["priorite"],
        "type_regle": best.get("type_regle"),
        "montant_detecte": montant,
        "arbitrage": arbitrage,
        "timestamp": datetime.utcnow().isoformat()
    }

    return result