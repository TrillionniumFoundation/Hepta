import sys,unittest
sys.path.insert(0,'/tmp/hia-build-profile-package-relation-38b4/candidate')
suite=unittest.defaultTestLoader.discover('/tmp/hia-build-profile-package-relation-38b4/candidate/tests',pattern="test_hia_build_profile_package_relation.py")
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() and result.testsRun==9 and not result.skipped else 1)
