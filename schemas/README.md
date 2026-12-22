# Component Mode schemas

> **ELI5 —** A schema file describes which JSON configurations are valid. It does not by itself make the generator render those configurations.

- [Component Mode v4 JSON Schema](component-v4.schema.json) is the machine-readable contract.
- [V4 contract reference](../docs/SCHEMA_V4.md) explains semantics and constraints that JSON Schema cannot express.
- The standard-library configuration-time semantic checks are implemented in [component_v4.py](../src/anki_template_generator/config/component_v4.py); run them after JSON Schema validation.
- [Canonical v4 examples](examples/) exercise the main configuration shapes.

The unit-test workflow validates the schema against the Draft 2020-12 meta-schema and validates every canonical example with the test-only `jsonschema` dependency.

Component Mode v3 remains the only version accepted by the current generator. V4 is a new breaking contract and is not wired into CLI generation yet. Do not pass v4 examples to the current `generate` command.
