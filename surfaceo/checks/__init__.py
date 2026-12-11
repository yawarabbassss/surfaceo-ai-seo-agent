"""All checks. Each module exposes `run(site, **opts) -> list[Finding]`."""
from . import aeo, content, geo, local, onpage, schema, technical

ALL = {
    "technical": technical.run,
    "onpage": onpage.run,
    "schema": schema.run,
    "content": content.run,
    "geo": geo.run,
    "aeo": aeo.run,
    "local": local.run,
}
