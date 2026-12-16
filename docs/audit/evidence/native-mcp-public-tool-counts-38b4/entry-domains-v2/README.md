# Complete retained Worker protocol test domains, v2

Source candidate: `eacdf276d76ae6bef16f611dd535bc37d0ec2857`, tree `6ebb0fd0d1829460a14da03c67bbe9318b817c86`, sole test-file successor of `bd699978f810f954d65e0851f5c6e3372c1e7883`. Full tree: 11,353 files / 722,603,232 bytes. The production protocol module is unchanged and continues to accept only protocol 03.

The additional identified incompatibility is the old complete 01/02 recipe regression calling the current 03-only module. This successor materializes the complete fixed 3,399-byte historical protocol module, complete original author and both complete original recipes in the existing explicit legacy fixture. It temporarily binds both the Python module registry and package attribute, and restores them on normal and exceptional exits. It does not re-enable retired protocols in the product.

All 31 original test method bodies remain byte-identical. The module still contains 34 methods: the three independent current-domain methods also check 01/02 rejection, actual current protocol identity and restoration of both retained fixture scopes. This candidate changes no product, author or generated file.

`RESULT.json` is the original pure stdlib AST/data check result: source inverse, full fixed byte pins and old method AST checks passed in 119,058,923 ns. `REVIEW.json` additionally records complete original method text equality. No project module was imported by these static checks; the normal writers, full 34-method module, native products and installed fixture have not been executed on this source. The future joint-source run must bind its own final source and generated outputs.

`SOURCE.diff` is v1 to v2. `INPUTS.json` and `check_static.py` retain the actual static check inputs. The first derived diff preparation rejected a comparison copy containing one extra terminal newline; its original receipt and exact correction are retained. The candidate and original static check were not changed or rerun by that correction.

The original session 65815 eight-method PASS remains separate. Its stdout/stderr/terminal are public in v1; original physical maps were lost on executor replacement. This v2 evidence does not recover or replace those maps and grants no new native or installation qualification.
