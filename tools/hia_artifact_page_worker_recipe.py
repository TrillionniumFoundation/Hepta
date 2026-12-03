"""Page-specific additions to the existing native Worker installation DAG.

The original Worker stage order and all original Store roles stay with their
owners.  Every copied installed helper is independently recompiled here, and
its canonical manifest is rebuilt by HIA before the Page bundle is published.
"""
from __future__ import annotations

from tools.generate_hia_artifact_page_manifest import (
    TABLE_PATH, REQUEST_MAGIC, LEGACY_PROFILE, CURRENT_PROFILE, profile_paths)


def _manifest(recipe, mode, role, *parts, source_profile=LEGACY_PROFILE):
    source, table, _ = profile_paths(source_profile)
    prefix = 'artifact_page_current' if source_profile == CURRENT_PROFILE else 'artifact_page'
    framer_name, table_name = prefix + '_framer', prefix + '_tables'
    if not hasattr(recipe, framer_name):
        setattr(recipe, framer_name, recipe.leaf(source.rsplit('/', 1)[1]))
        setattr(recipe, table_name, recipe.source(table))
    wire = recipe.wire(REQUEST_MAGIC, (mode, role, len(parts) + 1),
                       (*parts, getattr(recipe, table_name)))
    return recipe.run(getattr(recipe, framer_name), wire)


def publish_page(recipe):
    rows = (
        (1, 'policy', 'artifact-page-policy', 'artifact_page'),
        (2, 'wire', 'json-wire', 'json_wire'),
    )
    paths = ['examples/hia_bootstrap/' + source + '.hepta' for _, _, _, source in rows]
    recipe.compile_paths(paths)
    manifests = []
    for (role, name, installed, _), path in zip(rows, paths, strict=True):
        image, source = recipe.compiled[path], recipe.source_views[path]
        manifest = _manifest(recipe, 1, role, source, image, recipe.compiler())
        recipe.node(8, (image, recipe.import_product(installed + '.image.bin')))
        recipe.node(8, (manifest, recipe.import_product(installed + '-manifest.json')))
        recipe.publish('page/' + name + '/' + installed + '.image.bin', image)
        recipe.publish('page/' + name + '/manifest.json', manifest)
        manifests.append(manifest)
    recipe.publish('page/manifest.json', _manifest(recipe, 2, 0, *manifests))


def wrap_page(recipe, scheduling, *, source_profile=LEGACY_PROFILE, native_source_authority=None):
    if native_source_authority is not None:
        if type(native_source_authority) is not bool:
            raise ValueError('native Page selector must be an explicit boolean')
        selected = CURRENT_PROFILE if native_source_authority else LEGACY_PROFILE
        if source_profile not in (LEGACY_PROFILE, selected):
            raise ValueError('conflicting Page source profile selectors')
        source_profile = selected
    profile_paths(source_profile)
    mode = 4 if source_profile == CURRENT_PROFILE else 3
    wrapper = _manifest(recipe, mode, 0, scheduling, recipe.import_product('page/manifest.json'),
                        source_profile=source_profile)
    recipe.publish('page-worker.json', wrapper)
    return wrapper
