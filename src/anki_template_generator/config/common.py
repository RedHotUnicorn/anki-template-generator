"""Shared config validation primitives."""

SCHEMA_VERSION = 1
COMPONENT_SCHEMA_VERSION = 2


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError("'{}' must be a JSON object".format(name))


def must_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(name))
