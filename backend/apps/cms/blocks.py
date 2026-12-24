"""Strict whitelist validation for page blocks. Unknown types and fields are rejected."""
import re
import uuid

from rest_framework import serializers

MAX_BLOCKS = 40
_HREF_RE = re.compile(r"^(?:/[A-Za-z0-9\-._~!$&'()*+,;=:@%/?#]*|#/[A-Za-z0-9\-._~!$&'()*+,;=:@%/?#]*|https://[^\s<>\"']+)$")

# type -> {field: (kind, max_length)} ; kinds: text, href, uuid, items
_TEXT = "text"
_HREF = "href"
_MEDIA = "media"

BLOCK_SPECS = {
    "hero": {"eyebrow": (_TEXT, 80), "title": (_TEXT, 160), "subtitle": (_TEXT, 400),
             "cta_label": (_TEXT, 60), "cta_href": (_HREF, 300), "media_id": (_MEDIA, 36)},
    "text": {"heading": (_TEXT, 160), "body": (_TEXT, 6000)},
    "stats": {"heading": (_TEXT, 160), "items": ("items", {"label": (_TEXT, 80), "value": (_TEXT, 40)}, 8)},
    "features": {"heading": (_TEXT, 160), "items": ("items", {"title": (_TEXT, 100), "text": (_TEXT, 400), "icon": (_TEXT, 30)}, 9)},
    "quote": {"text": (_TEXT, 600), "author": (_TEXT, 100), "role": (_TEXT, 100)},
    "cta": {"title": (_TEXT, 160), "text": (_TEXT, 400), "label": (_TEXT, 60), "href": (_HREF, 300)},
    "faq": {"heading": (_TEXT, 160), "items": ("items", {"q": (_TEXT, 200), "a": (_TEXT, 1500)}, 20)},
    "image": {"media_id": (_MEDIA, 36), "caption": (_TEXT, 240)},
}


def _clean_value(kind, limit, value, label):
    if not isinstance(value, str):
        raise serializers.ValidationError(f"{label} must be text.")
    value = value.strip()
    if len(value) > limit:
        raise serializers.ValidationError(f"{label} is longer than {limit} characters.")
    if kind == _HREF and value and not _HREF_RE.match(value):
        raise serializers.ValidationError(f"{label} must be an internal path or an https:// link.")
    if kind == _MEDIA and value:
        try:
            uuid.UUID(value)
        except ValueError:
            raise serializers.ValidationError(f"{label} must be a media asset ID.")
    return value


def validate_blocks(blocks):
    if not isinstance(blocks, list):
        raise serializers.ValidationError("Blocks must be a list.")
    if len(blocks) > MAX_BLOCKS:
        raise serializers.ValidationError(f"A page can contain at most {MAX_BLOCKS} blocks.")
    cleaned = []
    for index, block in enumerate(blocks, start=1):
        if not isinstance(block, dict):
            raise serializers.ValidationError(f"Block {index} must be an object.")
        block_type = block.get("type")
        spec = BLOCK_SPECS.get(block_type)
        if spec is None:
            raise serializers.ValidationError(f"Block {index} has an unsupported type.")
        unknown = set(block) - set(spec) - {"type", "id"}
        if unknown:
            raise serializers.ValidationError(f"Block {index} has unsupported fields: {', '.join(sorted(unknown))}.")
        out = {"type": block_type, "id": str(block.get("id") or uuid.uuid4())[:40]}
        for field, definition in spec.items():
            if field not in block:
                continue
            kind = definition[0]
            label = f"Block {index} {field}"
            if kind == "items":
                _, item_spec, max_items = definition
                items = block[field]
                if not isinstance(items, list) or len(items) > max_items:
                    raise serializers.ValidationError(f"{label} must be a list of at most {max_items} items.")
                clean_items = []
                for item in items:
                    if not isinstance(item, dict) or set(item) - set(item_spec):
                        raise serializers.ValidationError(f"{label} contains an invalid item.")
                    clean_items.append({
                        key: _clean_value(item_spec[key][0], item_spec[key][1], item[key], f"{label} {key}")
                        for key in item
                    })
                out[field] = clean_items
            else:
                out[field] = _clean_value(kind, definition[1], block[field], label)
        cleaned.append(out)
    return cleaned
