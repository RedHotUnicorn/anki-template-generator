# Component Mode schemas

> **ELI5 —** A schema file describes which JSON configurations are valid. It does not by itself make the generator render those configurations.

- [Component Mode v4 JSON Schema](component-v4.schema.json) is the machine-readable contract.
- [V4 contract reference](../docs/SCHEMA_V4.md) explains semantics and constraints that JSON Schema cannot express.
- [Canonical v4 examples](examples/) exercise the main configuration shapes.

Component Mode v3 remains the only version accepted by the current generator. V4 is a new breaking contract and is not wired into CLI generation yet. Do not pass v4 examples to the current `generate` command.
