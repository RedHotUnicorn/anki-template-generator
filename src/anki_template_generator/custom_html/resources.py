"""Read user resources relative to their Custom HTML config file."""

from pathlib import Path


def _read_custom_template_resource(config_path, resource_name):
    resource = config_path.parent / resource_name
    if not resource.is_file():
        raise ValueError("Template resource not found: {}".format(resource))
    try:
        return resource.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Template resource is not valid UTF-8: {}".format(resource)) from error
