"""Execute the original packet controls with explicit current component inputs.

The original matching-cold fixture remains unchanged. This separately named
component class accepts only images built by the current four-owner qualifier;
it makes no cold, release, installed product, or ARM execution claim.
"""
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import unittest

from hepta import hia_arm64_scalar_packet_native as packet_owner
from hepta import hia_arm64_scalar_lowering_native as lower_owner
from hepta import hia_arm64_object_container_native as container_owner
from tests import test_hia_arm64_scalar_packet_native as original

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get('HIA_CURRENT_ARM64_COMPONENTS'),
                     'requires actual current ARM64 component images')
class CurrentArm64PacketComponentTests(original.Arm64ScalarPacketNativeTests):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('HIA_CURRENT_ARM64_COMPONENTS')
        if not selected:
            raise AssertionError('the current component gate requires its actual image directory')
        output = Path(selected).resolve(strict=True)
        report = json.loads((output / 'components.json').read_bytes())
        if (report.get('schema') != 'hepta.hia.current-arm64-components.v1'
                or report.get('scope') != 'FRESH_B3_FOUR_NATIVE_ARM64_COMPONENTS'
                or report.get('whole_cold_qualified') is not False
                or report.get('target_native_execution_qualified') is not False):
            raise AssertionError('current ARM64 component scope differs')
        cls.folder = output / 'packet-observations'
        cls.folder.mkdir(mode=0o700, exist_ok=False)
        cls.compiler_sha256 = report['compiler']['sha256']
        for role, module, owner_type, attr, image_attr in (
            ('arm64-scalar-packet', packet_owner, packet_owner.Arm64ScalarPacketSelection,
             'packet_selection', 'packet'),
            ('arm64-scalar-lowering', lower_owner, lower_owner.Arm64ScalarLoweringSelection,
             'lower_selection', 'lowering'),
            ('arm64-object-container', container_owner, container_owner.Arm64ObjectContainerSelection,
             'container_selection', 'container'),
        ):
            row = report['parts'][role]
            source = ROOT / row['source']
            if (source != module.SOURCE or sha256(source.read_bytes()).hexdigest() != row['source_sha256']
                    or row['compiler_sha256'] != cls.compiler_sha256):
                raise AssertionError('current ARM64 source or compiler identity differs')
            path = output / row['manifest']
            if sha256(path.read_bytes()).hexdigest() != row['manifest_sha256']:
                raise AssertionError('current ARM64 manifest identity differs')
            setattr(cls, {'packet_selection': 'packet_manifest',
                          'lower_selection': 'lower_manifest',
                          'container_selection': 'container_manifest'}[attr], path)
            selection = owner_type(str(path), row['manifest_sha256'])
            if (not isinstance(getattr(selection, image_attr)._entry, ctypes._CFuncPtr)
                    or dict(selection.identity)['compiler_sha256'] != cls.compiler_sha256
                    or dict(selection.identity)['source_sha256'] != row['source_sha256']):
                raise AssertionError('current ARM64 image is not the admitted native owner')
            setattr(cls, attr, selection)
        cls.write_record('selection.json', {
            'scope': report['scope'], 'compiler_sha256': cls.compiler_sha256,
            'original_packet_assertions_reused_without_changes': True,
            'whole_cold_qualified': False, 'target_native_calls': 0,
            'whole_native_delivery_qualified': False,
        })
