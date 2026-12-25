# Exact missing original Agent resource: repaired sdist-to-wheel path

Parent #2116 source-only tree 82930ef9226a279dae3d8cd4a4f8cfa1fae8fde7,
with actual full original author CURRENT retained in that parent. Its actual
sdist contained 204/205 original Agent resources; real pip wheel from that
archive failed (exit1) at exactly docs/HIA_ARM64_SCALAR_MODULE_OBJECT.md.

This separate child adds only that pre-existing exact resource path to
MANIFEST.in and regenerates the original source-support contract. It changes
two source paths; 10545 tracked leaves unchanged, 5471 actual support hashes
independently checked. Source-only tree
80becb9bb229b68433f2dd052ddbdf87fe57e592. The original Agent discovery roster,
source resource, package-data roster, native helper code, and runtime default
are unchanged. Original MCP and support contract generation/check and
coverage inventory completed. No new full original author CURRENT is claimed
from parent #2116; the combined source gates are separate.

Actual repaired sdist built with setuptools.build_meta.build_sdist:
39191933 bytes SHA256
7bca0e9f6edcd858061a4e1cb96a09a72630c60861560b5b1c6c61629c8ea7bc.
3677 tar members, 3410 regular, 3402 observed checkout files all exact.
Relative to the actual failing parent sdist, the only new regular member
is docs/HIA_ARM64_SCALAR_MODULE_OBJECT.md (5498 bytes SHA256
262dd9959bf659b742dca14c1695ea56f38ee5800e05d9ec9e575bcfc71fe9ad).
Existing changed members exactly MANIFEST.in, generated support JSON,
and generated SOURCES.txt. No removals. All205 original Agent resources and
23 direct package data resources exact.

Actual pip wheel from repaired sdist and actual isolated installation both
return0. Wheel7243651 bytes SHA256
1a679e09ad2f9cb9463fcc4235534c13cda026b0def60b0dc9f3ae12d1272005.
All631 member names and RECORD hash/size rows checked. Compared with parent
checkout fresh wheel, only corrected support JSON and its exact RECORD row
differ. Every original Agent/direct resource and all installed package
member bytes exact. The previously observed sdist-to-wheel missing-resource
blocker is closed for this exact scoped candidate. Actual archive and wheel
retained locally; remote evidence includes complete lossless member ledgers
and build logs.

Actual new source and installed helper proof (from this sdist-derived
wheel), isolated CPython3.12.16 -I -S -B empty PATH, both return0:
3/3 boundary methods, all126 original functions. Complete seven native
receipt ledgers and seven refusals exact #2116/#2063. Prior/current differ
only by actual support identity; source/installed only by package origin.
Original raw/final Core and checked-in 468872-byte assembly exact. Both new
raw reports preserved in ordered parts and independently compared.

This is not standalone developer authoring directly within the sdist:
the pre-existing generator and thirteen direct tools dependencies remain
absent. The actual external source-checkout developer tool selects helper
modules from the installed sdist-derived package, whose production wheel
does not contain that tool. No broad tools graft, no registry/default
changes, no current cold, runtime admission, whole-native delivery or
performance claim.
