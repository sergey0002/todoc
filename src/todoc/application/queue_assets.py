"""Single packaged work_queue bundle, safe to import from fresh dataset init.

No service/config imports here: config -> service -> queue orchestration would
otherwise introduce an initialization cycle. Existing roots use the explicit
transactional installer, never this low-level resource reader to write files.
"""
from importlib.resources import files


QUEUE_ASSET_PATHS = (
    'type.json', 'schema.json', 'template.json',
    'prompts/read.md', 'prompts/create.md', 'prompts/edit.md', 'prompts/delete.md',
)


def queue_assets() -> dict[str, bytes]:
    base = files('todoc').joinpath('data', 'queue')
    return {path: base.joinpath(*path.split('/')).read_bytes() for path in QUEUE_ASSET_PATHS}
