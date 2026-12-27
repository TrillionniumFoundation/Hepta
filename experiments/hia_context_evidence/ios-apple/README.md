# iOS device and simulator SDK checks

The [arm64 Simulator change](https://github.com/TrillionniumFoundation/Hepta/commit/d313bc8192a4c54c180339c4d7f8c880d84df745)
makes the simulator an explicit optional output. The original scalar text is
164 bytes. It goes into separate 515-byte device and Simulator objects with
minimum iOS 16. We validated input platform IDs 2 and 7 independently and
checked the two final Mach-O platform commands after C and Swift links.
The shared header in this directory accepts both profiles. The device-only
header in [ios-weighted](../ios-weighted) correctly rejected macOS, Simulator
and iOS 15. Apple's linker also accepted the separately generated device
BSD archive from that experiment.

The two configured macOS observations used Apple clang 21.0.0, Swift 6.4.4
and iPhoneOS and iPhoneSimulator SDKs 27.3. Both linked all four clients and
exported the expected symbol. The first two XCFramework builds had identical
library bytes but opposite library order in Info.plist. After sorting only
the two library records and checking the decoded dictionary, both reproduced
the same 5,301-byte ZIP, SHA-256
`58296f348ac4c0af290799cfe8aa1cba32a1b81e456f12a4012dce97d948fa21`.
The archive is an unsigned static development library. No simulator runtime
was installed, no iPhone app was provisioned and no client was executed.
The SDK build is independent of the [instruction simulation](../ios-weighted).

Use a clean checkout at the commit above on a supported build host. Run from
this directory and transfer only the input file and apple.py to the trusted
Mac if compiling on a different host.

```sh
python3 -I -B "$CHECKOUT/tools/build_hia_portable_scalar.py" ../six-targets/weighted.hepta \
  --ios-simulator --output "$PWD/weighted-six.zip"
python3 -I -B inputs.py weighted-six.zip > input.json
python3 -I -B apple.py <input.json > product.txt
tail -1 product.txt | base64 -D > HIAWeighted.xcframework.zip
shasum -a 256 HIAWeighted.xcframework.zip
```

The builder admits only the pinned files. Content and archive ordering are
verified. It does not install a service or run any supplied native object.
Add the extracted XCFramework to a matching arm64 target for static linking.
The Swift module name is HIAWeighted. The four UInt64 arguments are x, gain,
bias and charge. The return value is x times gain plus bias minus charge with
unsigned wrapping arithmetic.
