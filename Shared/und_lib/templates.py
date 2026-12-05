"""Reading the project's annotation-template definitions.

The definitions live in the project directory's annotation_templates.json.
Reports read that file directly: the Python API deliberately keeps its
surface small -- an annotation is consumed through atn.text() and parsed
with deviations.fields_from_note -- but a coverage report legitimately
needs the definitions themselves (labels for empty columns, which fields
are required), and the project file is their source of truth.

The templates Understand ships are read from its conf directory and offered
beside the project's own, by the same rule the application uses: a built-in
template stands until the project stores a template with its id or name, or
lists its id under removedBuiltIns.

Personal (per-user) templates are not in the project file; annotations
using one fall back to the fields observed in the data, the same way a
deleted template's do."""

import json
import os


# This module installs to plugins/Shared/und_lib, beside conf.
_BUILT_IN = os.path.join(
  os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
  "conf", "understand", "annotations", "templates.json")


def _read(path):
  try:
    with open(path, encoding="utf-8") as f:
      data = json.load(f)
  except (OSError, ValueError):
    return {}
  return data if isinstance(data, dict) else {}


def _definitions(data):
  result = []
  for tmpl in data.get("templates", []):
    fields = []
    for field in tmpl.get("fields", []):
      label = field.get("label", "")
      fields.append({
        "key": field.get("key", label) or label,
        "label": label,
        "type": field.get("type", "text"),
        "required": bool(field.get("required", False)),
      })
    result.append({
      "id": tmpl.get("id", ""),
      "name": tmpl.get("name", ""),
      "body": tmpl.get("body", ""),
      "offerOnIgnore": bool(tmpl.get("offerOnIgnore", False)),
      "fields": fields,
    })
  return result


def load(db):
  """The template definitions the project offers: a list of dicts with id,
  name, body, offerOnIgnore, and fields (each with key, label, type,
  required). A missing or unreadable file reads as no templates."""
  project = _read(os.path.join(db.name(), "annotation_templates.json"))
  result = _definitions(project)

  ids = {tmpl["id"] for tmpl in result} | set(project.get("removedBuiltIns", []))
  names = {tmpl["name"] for tmpl in result}
  for tmpl in _definitions(_read(_BUILT_IN)):
    if tmpl["id"] not in ids and tmpl["name"] not in names:
      result.append(tmpl)
  return result
