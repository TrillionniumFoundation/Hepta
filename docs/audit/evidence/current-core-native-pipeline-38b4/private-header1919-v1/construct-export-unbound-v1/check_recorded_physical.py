def check_original_normal_physical(members, original, before_rows, after_rows, authority):
    """Check recorded original maps, never treat them as current-host identity."""
    before = {row['path']: row for row in before_rows}
    after = {row['path']: row for row in after_rows}
    assert len(before) == len(after) == COUNT and set(before) == set(after)
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    maps = []
    for label, whole in (('before', before), ('after', after)):
        declaration = original['source_' + label]['physical_source']
        assert declaration['path'] == 'SOURCE_' + label.upper() + '_PHYSICAL.json.gz'
        compressed = members[declaration['path']]
        data = gzip.decompress(compressed)
        assert pin(compressed) == declaration['compressed']
        assert pin(data) == {key: declaration[key] for key in ('bytes', 'sha256')}
        assert declaration['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'nlink']
        physical = json.loads(data)
        assert encoded(physical) == data
        assert len(physical) == declaration['files'] == COUNT and set(physical) == set(whole)
        for path, row in physical.items():
            assert type(row) is list and len(row) == 7 and all(type(value) is int for value in row)
            assert row[2] == whole[path]['bytes'] and row[6] == 1 and stat.S_ISREG(row[5])
            assert stat.S_IMODE(row[5]) == (0o755 if whole[path]['mode'] == '100755' else 0o644)
        maps.append(physical)
    first, last = maps
    assert original['source_before']['physical_source']['changes'] == []
    same_bytes_paths = {'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
        'examples/hia_bootstrap/cold_plans/base.json',
        'examples/hia_bootstrap/cold_plans/reference-names.json'}
    authors = {
        'tools/generate_hia_artifact_page_manifest.py': {'bytes': 11241, 'sha256': 'befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617'},
        'tools/generate_hia_cold_source_phase_plans.py': {'bytes': 24643, 'sha256': '3ae19f0411932047956eb5b1e6948a0917e8f96fe389353de0c407535fd11ba6'},
        'tools/generate_hia_private_header_core_worker_sources.py': {'bytes': 3524, 'sha256': 'dcec3be3b24c7461332ffc6c53b5fa566ff53f6fccbd5f20f42215a4aa599c47'}}
    assert original['same_bytes_writer_domain'] == dict(paths=sorted(same_bytes_paths), authors=authors,
        allowed_changed_stat_fields=['mtime_ns', 'ctime_ns'], whole_current_bytes_required_unchanged=True,
        previous_1918_outer_failure_reclassified=False)
    assert not same_bytes_paths.intersection(allowed)
    for name in same_bytes_paths:
        assert before[name] == after[name]
        assert all(first[name][index] == last[name][index] for index in (0, 1, 2, 5, 6))
    for name, expected in authors.items():
        assert expected == {key: before[name][key] for key in ('bytes', 'sha256')}
        assert expected == {key: after[name][key] for key in ('bytes', 'sha256')}
        assert first[name] == last[name]
        absolute = original['source'] + '/' + name
        assert original['captured_inputs_before'][absolute]['pin'] == expected
        assert original['captured_inputs_before'][absolute] == original['captured_inputs_after'][absolute]
    changes = []
    for name in sorted(first):
        if first[name] == last[name]:
            continue
        admitted = (name in same_bytes_paths and before[name] == after[name]
            and all(first[name][index] == last[name][index] for index in (0, 1, 2, 5, 6)))
        changes.append(dict(path=name, before=first[name], after=last[name],
            declared_output_domain=name in allowed,
            declared_same_bytes_write_domain=name in same_bytes_paths,
            same_bytes_metadata_change_admitted=admitted))
    assert changes == original['source_after']['physical_source']['changes']
    assert all(row['declared_output_domain'] or row['same_bytes_metadata_change_admitted'] for row in changes)
    return dict(files=COUNT, both_complete_maps_checked=True, changes=len(changes),
        recorded_source_identity_checked=True, current_host_physical_identity_inferred=False,
        old_failure_reclassified=False)
