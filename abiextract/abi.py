"""Canonical signatures plus selector and topic extraction for contract ABIs."""

import json
from pathlib import Path

from .keccak import keccak256


class AbiError(ValueError):
    """Raised when an ABI document cannot be interpreted."""


def canonical_type(entry):
    """Render one ABI parameter as its canonical type string."""
    if not isinstance(entry, dict) or "type" not in entry:
        raise AbiError("parameter entries need a type field")
    kind = entry["type"]
    if kind.startswith("tuple"):
        components = entry.get("components")
        if not components:
            raise AbiError("tuple parameters need components")
        inner = ",".join(canonical_type(item) for item in components)
        return "({0}){1}".format(inner, kind[len("tuple"):])
    return kind


def canonical_signature(entry):
    """Build name(type,type) for a function, error or event entry."""
    name = entry.get("name")
    if not name:
        raise AbiError("entry is missing a name")
    inputs = entry.get("inputs", [])
    return "{0}({1})".format(name, ",".join(canonical_type(item) for item in inputs))


def selector(signature):
    """First four bytes of keccak256(signature) as a hex string."""
    return "0x" + keccak256(signature.encode("utf-8"))[:4].hex()


def topic(signature):
    """Full 32 byte keccak256(signature) as a hex string."""
    return "0x" + keccak256(signature.encode("utf-8")).hex()


def load_abi(path):
    """Read an ABI document from disk and return its entry list."""
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(document, dict):
        for key in ("abi", "result"):
            if key in document:
                document = document[key]
                break
    if not isinstance(document, list):
        raise AbiError("ABI document must be a JSON array of entries")
    return document


def collect(entries, kinds):
    """Return one record per entry whose type is in kinds."""
    rows = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise AbiError("ABI entries must be JSON objects")
        kind = entry.get("type")
        if kind not in kinds:
            continue
        signature = canonical_signature(entry)
        digest = keccak256(signature.encode("utf-8"))
        value = "0x" + (digest.hex() if kind == "event" else digest[:4].hex())
        rows.append({
            "name": entry.get("name"),
            "type": kind,
            "signature": signature,
            "hex": value,
        })
    return rows
