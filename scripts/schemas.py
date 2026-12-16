#!/usr/bin/env python3
"""
WINE³ai — Esquemas JSON de los contenidos generados + validador sin dependencias.

Los mismos esquemas se envían al modelo (LM Studio `response_format` / Gemini
`responseJsonSchema`) y se usan para validar la respuesta antes de guardarla.
"""

def _str(min_len=1):
    return {"type": "string", "minLength": min_len}


def _str_list(min_items=1):
    return {"type": "array", "items": _str(), "minItems": min_items}


WINEPEDIA_ARTICLE = {
    "title": "winepedia_article",
    "type": "object",
    "properties": {
        "id": _str(), "standard": _str(),
        "category_es": _str(), "category_en": _str(), "badge_color": _str(),
        "title_es": _str(), "title_en": _str(),
        "summary_es": _str(20), "summary_en": _str(20),
        "content_es": _str(200), "content_en": _str(200),
        "key_takeaways_es": _str_list(3), "key_takeaways_en": _str_list(3),
        "related_grapes": {"type": "array", "items": {"type": "string"}},
        "related_regions": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["id", "standard", "category_es", "category_en", "badge_color", "title_es", "title_en",
                 "summary_es", "summary_en", "content_es", "content_en",
                 "key_takeaways_es", "key_takeaways_en", "related_grapes", "related_regions", "tags"],
    "additionalProperties": False,
}

STUDY_CARD = {
    "title": "study_card",
    "type": "object",
    "properties": {
        "id": _str(), "standard": _str(), "category": _str(), "category_en": _str(),
        "question_es": _str(15), "question_en": _str(15),
        "answer_es": _str(40), "answer_en": _str(40),
        "solution_es": _str(10), "solution_en": _str(10),
    },
    "required": ["id", "standard", "category", "category_en", "question_es", "question_en",
                 "answer_es", "answer_en", "solution_es", "solution_en"],
    "additionalProperties": False,
}

_LEVEL = _str()
GRAPE_PROFILE = {
    "title": "grape_profile",
    "type": "object",
    "properties": {
        "grape": _str(),
        "profile": {
            "type": "object",
            "properties": {
                "acidity": _LEVEL, "tannin": _LEVEL, "alcohol": _LEVEL, "body": _LEVEL,
                "aromas_primary": _str_list(2), "aromas_secondary": _str_list(0),
                "aromas_tertiary": _str_list(0), "benchmark_appellations": _str_list(1),
                "ideal_food_pairings": _str_list(1),
            },
            "required": ["acidity", "tannin", "alcohol", "body", "aromas_primary", "aromas_secondary",
                         "aromas_tertiary", "benchmark_appellations", "ideal_food_pairings"],
            "additionalProperties": False,
        },
        "sommelier_note_es": _str(20), "sommelier_note_en": _str(20),
    },
    "required": ["grape", "profile", "sommelier_note_es", "sommelier_note_en"],
    "additionalProperties": False,
}

# Veredicto del verificador (Gemini con Google Search)
VERIFICATION = {
    "title": "verification",
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "minor_issues", "major_issues"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "field": _str(),
                    "claim": _str(),
                    "problem": _str(),
                    "suggested_fix": {"type": "string"},
                },
                "required": ["field", "claim", "problem", "suggested_fix"],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["verdict", "confidence", "issues", "summary"],
    "additionalProperties": False,
}

# Lectura de etiqueta / carta (SebastIAnus Vision)
LABEL_SCAN = {
    "title": "label_scan",
    "type": "object",
    "properties": {
        "producer": {"type": "string"}, "wine_name": {"type": "string"},
        "vintage": {"type": "string"}, "appellation": {"type": "string"},
        "country": {"type": "string"}, "grapes": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "warnings": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["producer", "wine_name", "vintage", "appellation", "country", "grapes", "confidence", "warnings"],
    "additionalProperties": False,
}

_MENU_WINE = {"type": "object", "properties": {"name": {"type": "string", "minLength": 1}, "price": {"type": "string"},
                                              "style": {"type": "string"}},
              "required": ["name", "price", "style"]}
_MENU_PICK = {"type": "object", "properties": {"name": {"type": "string", "minLength": 1}, "price": {"type": "string"},
                                              "reason": {"type": "string", "minLength": 1}},
              "required": ["name", "price", "reason"]}
WINE_LIST_PICK = {
    "title": "wine_list_pick",
    "type": "object",
    "properties": {
        "wines": {"type": "array", "items": _MENU_WINE},
        "picks": {"type": "array", "items": _MENU_PICK},
        "advice": {"type": "string"},
    },
    "required": ["wines", "picks", "advice"],
}

SCHEMAS = {
    "winepedia_articles": WINEPEDIA_ARTICLE,
    "study_cards": STUDY_CARD,
    "grape_profiles": GRAPE_PROFILE,
}


# ---------------------------------------------------------------------------
# Validador mínimo (subconjunto de JSON Schema usado arriba)
# ---------------------------------------------------------------------------

_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "number": (int, float), "integer": int, "null": type(None),
}


def validate(data, schema, path="$"):
    """Devuelve una lista de errores (vacía si `data` cumple `schema`)."""
    errors = []
    t = schema.get("type")
    if t:
        py = _TYPES[t]
        if not isinstance(data, py) or (t in ("number", "integer") and isinstance(data, bool)):
            return [f"{path}: se esperaba {t}, llegó {type(data).__name__}"]
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: valor '{data}' fuera de {schema['enum']}")
    if t == "string" and len(data.strip()) < schema.get("minLength", 0):
        errors.append(f"{path}: texto demasiado corto (mín. {schema['minLength']} caracteres)")
    if t in ("number", "integer"):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: {data} < {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: {data} > {schema['maximum']}")
    if t == "array":
        if len(data) < schema.get("minItems", 0):
            errors.append(f"{path}: se esperaban al menos {schema['minItems']} elementos")
        if "items" in schema:
            for i, item in enumerate(data):
                errors.extend(validate(item, schema["items"], f"{path}[{i}]"))
    if t == "object":
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}.{req}: campo obligatorio ausente")
        for k, v in data.items():
            if k in props:
                errors.extend(validate(v, props[k], f"{path}.{k}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{k}: campo no permitido")
    return errors
