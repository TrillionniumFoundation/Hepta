# Public selfhost native release member

The ordinary native member recipe now includes hia-public-selfhost. Its
three sources are the current Core admission program, public JSON frontend,
and selfhost compiler. The HIA member policy requires their exact aliases
and module declarations, compiles each source, preserves each actual image,
and checks that the resulting ELF contains those images in the declared order.

core_public_release_packer.hepta is a separate HIA release packer. It emits
exactly the executable constructed by the existing component packer's two
windows. The existing component packer and its transport declaration are
unchanged. Each compiler input, compiled image and compiler workspace keeps
its original 1 MiB bound. The selected public container keeps its existing
2 MiB extent inside the ordinary source builder's established transport.
No other release member receives that container limit.

The new primary alias is hia-public-selfhost.hepta, whose declared module
must be core_admission. The public frontend is companion role 35; role 22
remains the original selfhost compiler. Roles 32, 33 and 34 keep their prior
meanings. All companion roles remain in the existing bounded table.

## Actual component evidence

The component campaign executed 22 native commands and both original native
pack windows. The 1,505,452-byte ELF had SHA-256
69f293a333448374003323c326970040fa63dea23c581932fbe7a9caf996ebfa.
Its complete bytes matched both an independent container oracle and the two
actual original pack windows. Reversing the input source order preserved the
executable and the retained images.

Nine missing-source, wrong-module, unknown-alias and extra-source controls
refused without publishing stdout. The complete existing hia-core-json
member packet was identical under the original and extended member policies.
All 21 captured inputs retained their physical identities and complete bytes
through the campaign. The adjacent JSON records the original report digest,
native call identities, exact executable and explicit scope.

## Remaining integration

This is a release member component. Its low-level public protocol can return
a nominal continuation. The complete default public owner must consume that
continuation through the selected constructor; explicit assembly routing
must use the complete native source-input owner as well.

The component does not transfer the base commit's cold qualification to the
new source tree. Complete native/cold inventory registration, actual
same-source contract production, default release construction and installed
public-owner checks remain required after the D/E/v6 merge.
