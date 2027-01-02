"""Write the types of the page, and the topics, from what the backend defines.

python scripts/generate_types.py          writes frontend/src/protocol.ts and
                                          frontend/src/i18n/topics.ts
python scripts/generate_types.py --check  fails when one is out of date
"""

import argparse
import json
import pathlib
import sys
from typing import Any
from typing import Final

import pydantic
from pydantic import json_schema

_ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(_ROOT / "backend"))

from src.config import topics  # noqa: E402
from src.io.schemas import actions  # noqa: E402
from src.io.schemas import events  # noqa: E402
from src.io.schemas import http  # noqa: E402
from src.io.schemas import station  # noqa: E402

_OUTPUT = _ROOT / "frontend" / "src" / "protocol.ts"
_HEADER = """\
/**
 * @file Describe the messages between the page and the backend.
 *
 * Do not edit it: scripts/generate_types.py writes it from
 * backend/src/io/schemas.
 */
"""
_TOPICS_OUTPUT = _ROOT / "frontend" / "src" / "i18n" / "topics.ts"
_TOPICS_HEADER = """\
/**
 * @file Hold the topics of the rounds in both languages.
 *
 * Do not edit it: scripts/generate_types.py writes it from
 * backend/src/config/topics.py. The order does not tell which ones are similar.
 */

import type {Language} from '../protocol.ts';

/** Hold the text of each topic, by its identifier. */
export const TOPICS: Readonly<
  Record<string, Readonly<Record<Language, string>>>
> = {
"""
_ROOTS: Final[dict[str, Any]] = {
    "ClientAction": actions.ClientAction,
    "ServerEvent": events.ServerEvent,
    "CreateRoomRequest": http.CreateRoomRequest,
    "Health": http.Health,
    "InterviewRequest": http.InterviewRequest,
    "JoinRoomRequest": http.JoinRoomRequest,
    "ModelProvider": http.ModelProvider,
    "RoomResponse": http.RoomResponse,
    "Problem": http.Problem,
    "Station": station.Station,
}
_PLAIN = {
    "boolean": "boolean",
    "integer": "number",
    "null": "null",
    "number": "number",
    "string": "string",
}

_Schema = dict[str, Any]


def _write_literal(value: object) -> str:
    """Write a fixed value.

    Args:
        value: Text, number or boolean.

    Returns:
        The value in TypeScript.
    """
    if isinstance(value, bool):
        return str(value).lower()
    return f"'{value}'" if isinstance(value, str) else str(value)


def _write_union(options: list[str]) -> str:
    """Join several types, each one once.

    Args:
        options: Types.

    Returns:
        The union.
    """
    return " | ".join(dict.fromkeys(options))


def _write_type(schema: _Schema) -> str:
    """Translate a JSON schema that is not an object with a name.

    Args:
        schema: Schema that Pydantic wrote.

    Returns:
        The type in TypeScript.

    Raises:
        ValueError: If the schema uses something that this does not know.
    """
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", maxsplit=1)[-1]
    if "const" in schema or "enum" in schema:
        values = schema.get("enum", [schema.get("const")])
        return _write_union([_write_literal(v) for v in values])
    for key in ("anyOf", "oneOf"):
        if key in schema:
            return _write_union([_write_type(s) for s in schema[key]])
    if schema.get("type") == "array":
        return f"ReadonlyArray<{_write_type(schema['items'])}>"
    if isinstance(schema.get("additionalProperties"), dict):
        value = _write_type(schema["additionalProperties"])
        keys = schema.get("propertyNames")
        key = _write_type(keys) if keys else "string"
        return f"Record<{key}, {value}>"
    if schema.get("type") in _PLAIN:
        return _PLAIN[schema["type"]]
    raise ValueError(f"there is no translation for {schema}")


def _write_declaration(name: str, schema: _Schema) -> str:
    """Declare a type with a name.

    Args:
        name: Name of the type.
        schema: Its schema.

    Returns:
        The declaration.
    """
    summary = schema.get("description", "").split("\n", maxsplit=1)[0]
    comment = f"/** {summary} */\n" if summary else ""
    if "properties" not in schema:
        return f"{comment}export type {name} = {_write_type(schema)};\n"
    fields = "".join(
        f"  readonly {field}: {_write_type(content)};\n"
        for field, content in schema["properties"].items()
    )
    return f"{comment}export interface {name} {{\n{fields}}}\n"


def _write_file() -> str:
    """Write every type.

    Returns:
        The content of the file.
    """
    # Describe what is sent: there, the fields with a default are present too.
    mode: json_schema.JsonSchemaMode = "serialization"
    schemas, shared = pydantic.TypeAdapter.json_schemas([
        (name, mode, pydantic.TypeAdapter(kind))
        for name, kind in _ROOTS.items()
    ])
    types: dict[str, _Schema] = dict(shared.get("$defs", {}))
    for (name, _), schema in schemas.items():
        # Skip the ones that are already among the shared types.
        if schema != {"$ref": f"#/$defs/{name}"}:
            types[str(name)] = dict(schema)
    declarations = [_write_declaration(n, types[n]) for n in sorted(types)]
    return "\n".join([_HEADER, *declarations])


def _write_topics() -> str:
    """Write the topics, sorted by their identifier.

    Returns:
        The content of the file.
    """
    entries = "".join(
        f"  {topic.id}: {{\n"
        f"    es: {json.dumps(topic.es, ensure_ascii=False)},\n"
        f"    en: {json.dumps(topic.en, ensure_ascii=False)},\n"
        "  },\n"
        for _, topic in sorted(topics.BY_ID.items())
    )
    return f"{_TOPICS_HEADER}{entries}}};\n"


def main() -> None:
    """Write the files, or compare them with the ones in the repository."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    is_checking = parser.parse_args().check
    contents = {_OUTPUT: _write_file(), _TOPICS_OUTPUT: _write_topics()}
    for path, content in contents.items():
        if not is_checking:
            path.write_text(content, encoding="utf-8", newline="\n")
        elif not path.exists() or path.read_text(encoding="utf-8") != content:
            sys.exit(
                f"{path.name} is out of date: run"
                " docker compose run --rm checks fix"
            )


if __name__ == "__main__":
    main()
