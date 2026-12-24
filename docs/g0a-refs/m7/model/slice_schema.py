#!/usr/bin/env python3
"""rsb.slice.v1 save schema, validator, corrupt-JSON fallback and legacy migration.

Canonical key: `rsb.slice.v1` (docs/GDD/README.md:72 A8; docs/GDD/BACKLOG.md:56 CP-02).
Legacy alias read-only: `rsb.slice.night01.v1` (m1 REPORT §3.7.3) and optional telemetry
`rsb.slice.night01.log` (m1 §3.7.4), folded into the optional `last` block of the single key.

The schema is a JSON Schema 2020-12 document; validate_save() uses `jsonschema` when
available and falls back to the built-in structural checks otherwise. On top of the schema
it enforces the cross-field score/grade invariants from m1 REPORT §3.7.1.
"""
from __future__ import annotations

import copy
import json
import math
from typing import Any

SAVE_KEY = 'rsb.slice.v1'
LEGACY_SAVE_KEY = 'rsb.slice.night01.v1'
LEGACY_LOG_KEY = 'rsb.slice.night01.log'
LOG_KEY = 'rsb.slice.log.v1'

GRADES = ['S', 'A', 'B', 'C']
LOADS = ['motor', 'inertial']
K1S = ['heat', 'greenhouse', 'comms']

BEST_SCHEMA: dict[str, Any] = {
    'type': 'object',
    'required': ['score', 'grade', 'time', 'pulseAvg', 'pulseMin', 'integrity', 'rescue',
                 'filmEnd', 'trust', 'loadout', 'k1', 'at'],
    'properties': {
        'score': {'type': 'number', 'minimum': 0, 'maximum': 100},
        'grade': {'type': 'string', 'enum': GRADES},
        'time': {'type': 'number', 'minimum': 60, 'maximum': 1080},
        'pulseAvg': {'type': 'number', 'minimum': 0, 'maximum': 100},
        'pulseMin': {'type': 'number', 'minimum': 0, 'maximum': 100},
        'integrity': {'type': 'number', 'minimum': 0, 'maximum': 100},
        'rescue': {'type': 'string', 'enum': ['home', 'lost']},
        'filmEnd': {'type': 'number', 'minimum': 0, 'maximum': 1},
        'trust': {'type': 'number', 'minimum': 40, 'maximum': 100},
        'loadout': {'type': 'string', 'enum': LOADS},
        'k1': {'type': ['string', 'null'], 'enum': K1S + [None]},
        'at': {'type': 'string', 'minLength': 10},
    },
    'additionalProperties': False,
}

PULSE_SAMPLE_SCHEMA = {
    'type': 'array', 'minItems': 7, 'maxItems': 7,
    'prefixItems': [
        {'type': 'number', 'minimum': 0},            # t (slice seconds)
        {'type': 'number', 'minimum': 0, 'maximum': 100},  # P
        {'type': 'number', 'minimum': 0, 'maximum': 100},  # W
        {'type': 'number', 'minimum': 0, 'maximum': 100},  # O
        {'type': 'number', 'minimum': 0, 'maximum': 100},  # H
        {'type': 'number', 'minimum': 0, 'maximum': 100},  # pulse
        {'type': 'string', 'enum': ['CRITICAL', 'STRAINED', 'STEADY', 'THRIVING']},
    ],
    'items': False,
}

TELEMETRY_SCHEMA: dict[str, Any] = {
    'type': 'object',
    'required': ['v', 'seed', 'loadout', 'events', 'pulseSamples', 'counters', 'stuck', 'fps'],
    'properties': {
        'v': {'const': 1},
        'seed': {'type': 'integer'},
        'loadout': {'type': 'string', 'enum': LOADS},
        'events': {
            'type': 'array', 'maxItems': 400,
            'items': {
                'type': 'object', 'required': ['t', 'k'],
                'properties': {'t': {'type': 'number', 'minimum': 0}, 'k': {'type': 'string'}},
                'additionalProperties': True,
            },
        },
        'pulseSamples': {'type': 'array', 'items': PULSE_SAMPLE_SCHEMA},
        'counters': {
            'type': 'object',
            'required': ['pings', 'quickHits', 'collisions', 'lanceSeconds', 'radioSkip', 'radioDrop'],
            'properties': {k: {'type': 'number', 'minimum': 0} for k in
                           ('pings', 'quickHits', 'collisions', 'lanceSeconds', 'radioSkip', 'radioDrop')},
            'additionalProperties': False,
        },
        'stuck': {'type': 'array', 'items': {'type': 'array', 'minItems': 2, 'maxItems': 2}},
        'fps': {
            'type': 'object', 'required': ['median', 'p95ms'],
            'properties': {'median': {'type': 'number'}, 'p95ms': {'type': 'number'}},
            'additionalProperties': False,
        },
    },
    'additionalProperties': False,
}

SCHEMA: dict[str, Any] = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    '$id': 'rsb.slice.v1.schema.json',
    'title': 'RED STARBASE slice save — rsb.slice.v1 (G0-a, SOL 388 · The Wall)',
    'description': ('Single persisted G0-a slice key (README A8). best/runs/lastLoadout mirror '
                    'm1 §3.7.3; optional `last` folds m1 §3.7.4 telemetry into the same key so that '
                    'G0-a writes exactly one localStorage key.'),
    'type': 'object',
    'required': ['v', 'runs', 'lastLoadout', 'best'],
    'properties': {
        'v': {'const': 1},
        'runs': {'type': 'integer', 'minimum': 0},
        'lastLoadout': {'type': ['string', 'null'], 'enum': LOADS + [None]},
        'best': {'$ref': '#/$defs/best'},
        'last': {'$ref': '#/$defs/telemetry'},
        'migratedFrom': {'type': 'string'},
    },
    'additionalProperties': False,
    '$defs': {'best': BEST_SCHEMA, 'telemetry': TELEMETRY_SCHEMA},
    'x-rsb-invariants': [
        "score == round(100*(0.30*pulseAvg/100 + 0.20*(rescue=='home') + 0.15*integrity/100 "
        "+ 0.15*(1-filmEnd) + 0.20*trust/100), 1)",
        'grade == S if score>=92 else A if score>=78 else B if score>=62 else C',
        '40 <= trust <= 100 (slice starts 40, full success path 70)',
        '60 <= time <= 1080 (T_DRIVE=60, hardStop=1080)',
        'filmEnd == 1 - clamp(max(hab.film, sci.film), 0, 1)',
    ],
}

LOG_SCHEMA: dict[str, Any] = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    '$id': 'rsb.slice.log.v1.schema.json',
    'title': 'RED STARBASE slice telemetry (dev/DDP only; legacy alias rsb.slice.night01.log)',
    'type': 'object',
    'required': ['v', 'seed', 'loadout', 'events', 'pulseSamples', 'counters', 'stuck', 'fps'],
    'properties': TELEMETRY_SCHEMA['properties'],
    'additionalProperties': False,
}


def _grade(score: float) -> str:
    if score >= 92:
        return 'S'
    if score >= 78:
        return 'A'
    if score >= 62:
        return 'B'
    return 'C'


def _manual_shape_errors(obj: Any) -> list[str]:
    """Minimal structural validation used if jsonschema is unavailable."""
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ['root must be object']
    for k in ('v', 'runs', 'lastLoadout', 'best'):
        if k not in obj:
            errs.append(f'missing required {k}')
    if obj.get('v') != 1:
        errs.append('v must be 1')
    if not isinstance(obj.get('runs'), int) or obj.get('runs', -1) < 0:
        errs.append('runs must be integer >= 0')
    if obj.get('lastLoadout') not in LOADS + [None]:
        errs.append('lastLoadout invalid')
    b = obj.get('best')
    if not isinstance(b, dict):
        errs.append('best must be object')
        return errs
    for k in BEST_SCHEMA['required']:
        if k not in b:
            errs.append(f'best.{k} missing')
    for k in ('grade',):
        if b.get(k) not in GRADES:
            errs.append(f'best.{k} invalid')
    for k in ('rescue',):
        if b.get(k) not in ('home', 'lost'):
            errs.append(f'best.{k} invalid')
    for k in ('loadout',):
        if b.get(k) not in LOADS:
            errs.append(f'best.{k} invalid')
    if b.get('k1') not in K1S + [None]:
        errs.append('best.k1 invalid')
    for k in ('score', 'time', 'pulseAvg', 'pulseMin', 'integrity', 'filmEnd', 'trust'):
        if not isinstance(b.get(k), (int, float)) or isinstance(b.get(k), bool) or not math.isfinite(b.get(k)):
            errs.append(f'best.{k} must be finite number')
    return errs


def schema_errors(obj: Any) -> list[str]:
    try:
        import jsonschema
        v = jsonschema.Draft202012Validator(SCHEMA)
        out = []
        for e in sorted(v.iter_errors(obj), key=lambda e: [str(x) for x in e.absolute_path]):
            path = '/'.join(str(x) for x in e.absolute_path) or '$'
            out.append(f'schema {path}: {e.message}')
        return out
    except ImportError:
        return _manual_shape_errors(obj)


def invariant_errors(obj: Any) -> list[str]:
    errs: list[str] = []
    b = obj.get('best') if isinstance(obj, dict) else None
    if not isinstance(b, dict):
        return ['best missing']
    for k in ('score', 'time', 'pulseAvg', 'pulseMin', 'integrity', 'filmEnd', 'trust'):
        v = b.get(k)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            errs.append(f'best.{k} must be a finite number')
    if errs:
        return errs
    try:
        score = round(100.0 * (0.30 * b['pulseAvg'] / 100.0
                               + 0.20 * (1.0 if b['rescue'] == 'home' else 0.0)
                               + 0.15 * b['integrity'] / 100.0
                               + 0.15 * (1.0 - b['filmEnd'])
                               + 0.20 * b['trust'] / 100.0), 1)
    except Exception as exc:  # missing / wrong types already reported by schema
        return [f'cannot recompute score: {exc}']
    if abs(score - b['score']) > 0.051:
        errs.append(f"score invariant: recomputed {score} != stored {b['score']}")
    if _grade(b['score']) != b['grade']:
        errs.append(f"grade invariant: score {b['score']} -> {_grade(b['score'])} != {b['grade']}")
    if not (40.0 <= b['trust'] <= 100.0):
        errs.append('trust out of slice range 40..100')
    if not (60.0 <= b['time'] <= 1080.0):
        errs.append('time out of range 60..1080')
    return errs


def validate_save(obj: Any) -> list[str]:
    """Full validation: JSON Schema + cross-field invariants. Empty list == valid."""
    return schema_errors(obj) + invariant_errors(obj)


def parse_json_or_none(text: str | None) -> tuple[Any | None, str | None]:
    """Same fallback semantics as expedition.js:15-20 read(): corrupt JSON -> null."""
    if text is None or text == '':
        return None, 'empty'
    try:
        return json.loads(text), None
    except Exception as exc:  # JSONDecodeError / TypeError
        return None, f'corrupt-json: {exc}'


def load_save(text: str | None) -> tuple[dict | None, str | None]:
    """Read rsb.slice.v1 with corrupt/malformed fallback -> (None, reason)."""
    obj, err = parse_json_or_none(text)
    if err is not None:
        return None, err
    if not isinstance(obj, dict):
        return None, 'not-object'
    errs = validate_save(obj)
    if errs:
        return None, 'invalid: ' + '; '.join(errs)
    return obj, None


def migrate_legacy(legacy_text: str | None, log_text: str | None = None) -> tuple[dict | None, str | None]:
    """Migrate rsb.slice.night01.v1 (+ optional rsb.slice.night01.log) to rsb.slice.v1.

    - corrupt legacy JSON -> (None, reason), matching read() fallback to a new save
    - `migratedFrom` records the legacy key
    - legacy log is validated against TELEMETRY_SCHEMA and folded into `last` when valid
    """
    obj, err = parse_json_or_none(legacy_text)
    if err is not None:
        return None, err
    if not isinstance(obj, dict) or obj.get('v') != 1 or 'best' not in obj:
        return None, 'legacy-shape-invalid'
    out = copy.deepcopy(obj)
    out.pop('migratedFrom', None)
    out['migratedFrom'] = LEGACY_SAVE_KEY
    if log_text:
        lg, lerr = parse_json_or_none(log_text)
        if lerr is None and isinstance(lg, dict):
            lerrs = schema_errors_telemetry(lg)
            if not lerrs:
                out['last'] = lg
    errs = validate_save(out)
    if errs:
        return None, 'invalid-after-migration: ' + '; '.join(errs)
    return out, None


def schema_errors_telemetry(obj: Any) -> list[str]:
    try:
        import jsonschema
        v = jsonschema.Draft202012Validator(LOG_SCHEMA)
        return [f'schema /{"/".join(str(x) for x in e.absolute_path)}: {e.message}'
                for e in v.iter_errors(obj)]
    except ImportError:
        if not isinstance(obj, dict):
            return ['telemetry must be object']
        return [f'missing {k}' for k in TELEMETRY_SCHEMA['required'] if k not in obj]
