"""Structural checks for the kit's deliberately narrow, text-only package profile."""
import json
from pathlib import Path
import re
from .lab import pairs

SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def slug(name):
    ensure(isinstance(name, str) and len(name) <= 64 and
           re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), "Nombre no portable.")


def read(path):
    ensure(path.is_file() and not path.is_symlink() and path.stat().st_size <= 131072,
           f"Archivo ausente, enlazado o demasiado grande: {path.name}")
    return path.read_text(encoding="utf-8")


def skill(folder):
    slug(folder.name)
    text = read(folder / "SKILL.md")
    rows = text.splitlines()
    ensure(len(rows) >= 5 and rows[0] == rows[3] == "---", "Frontmatter de dos campos requerido.")
    ensure(rows[1] == "name: " + folder.name, "El nombre debe coincidir con el directorio.")
    ensure(rows[2].startswith('description: "'), "Usá description entre comillas dobles.")
    desc = json.loads(rows[2][13:])
    ensure(isinstance(desc, str) and desc.strip() and len(desc) <= 1024, "Descripción inválida.")
    ensure("\n".join(rows[4:]).strip(), "Faltan instrucciones.")


def check(folder: Path):
    ensure(folder.is_dir() and not folder.is_symlink(), "Directorio inválido.")
    folder = folder.resolve()
    plugin = (folder / "plugin.json").exists() or (folder / ".claude-plugin").exists()
    for item in folder.rglob("*"):
        ensure(not item.is_symlink() and (item.is_dir() or item.is_file()),
               "El perfil no acepta enlaces ni archivos especiales.")
        if item.is_dir():
            continue
        rel = item.relative_to(folder)
        if rel.as_posix() in ("README.md", "LICENSE", "LICENSE.md"):
            continue
        if plugin:
            if rel.as_posix() in ("plugin.json", ".claude-plugin/plugin.json"):
                continue
            ensure(len(rel.parts) >= 3 and rel.parts[0] == "skills", "Archivo fuera del perfil dual.")
            rel = Path(*rel.parts[2:])
        ensure(rel.as_posix() == "SKILL.md" or
               (rel.parts[0] == "references" and rel.suffix in (".md", ".txt")),
               "Para este perfil solo se admite SKILL.md y referencias de texto.")
    if not plugin:
        skill(folder)
        return "Perfil mínimo de skill conforme. Uso y seguridad pendientes de prueba."
    root = json.loads(read(folder / "plugin.json"), object_pairs_hook=pairs)
    claude = json.loads(read(folder / ".claude-plugin/plugin.json"), object_pairs_hook=pairs)
    fields = {"name", "version", "description"}
    ensure(type(root) is dict and type(claude) is dict and set(claude) == fields and
           root == {"$schema": SCHEMA, **claude}, "Manifiestos fuera de perfil o inconsistentes.")
    slug(root["name"])
    ensure(isinstance(root["version"], str) and
           re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", root["version"]),
           "Se requiere una versión x.y.z.")
    ensure(isinstance(root["description"], str) and root["description"].strip(), "Falta descripción.")
    skills = list((folder / "skills").iterdir())
    ensure(skills, "Faltan skills.")
    for entry in skills:
        ensure(entry.is_dir(), "Solo se admiten directorios en skills/.")
        skill(entry)
    return f"Perfil dual mínimo conforme · {len(skills)} skill(s). Falta validar con los clientes."
