# Actual Microsoft x64 stock profile refusal of the contextual ranker

The original exact #1938 source and exact #1950 inline source were both independently assembled into valid ordinary Core. Their exact canonical bytes were then submitted to the unchanged explicit stock Microsoft x64 COFF generator. The independent supplied-object validator was also invoked on each canonical source with an empty object placeholder; it refused source admission before object decoding. This is **not** an emitted-object validation or a machine proof.

- Original: two functions, including `choose_profile` with five `u64` parameters, one block, 24 operations, `trap` effect. Emitter: `one primitive v8 function required`. Independent validator: `exact primitive v8 single function required`.
- Inline: one function, five parameters, one block, 39 operations, `trap` effect. Emitter: `effect-free register-only u64 leaf required`. Independent validator: `bounded unsigned register leaf required`.
- Actual stock profile is one effect-free register-only `u64` function, at most four parameters and three operations. No fifth stack argument is admitted by this profile. Several other source constraints differ as well; refusal is not evidence of a single isolated fifth-parameter check.

The source and implementation paths were byte-identical to the immutable base. See `REFUSAL.json` for exact input identities, actual profile and outcome counts. Both attempts stopped at source admission; zero emitted objects, zero proof obligations, zero target executions; no target mapping/link/loading or fallback. No profile/gate changes. No rerun after the recorded refusal.

The separate SysV #1950 finite machine-plan evidence remains unchanged; this negative result does not qualify a Microsoft ABI candidate or establish that any other Microsoft profile accepts or refuses it.
