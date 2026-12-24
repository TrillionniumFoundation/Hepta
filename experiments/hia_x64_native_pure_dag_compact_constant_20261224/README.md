# HIA-native compact exact x64 immediate encoding

Separate #1681 descendant; native HIA selects xor32 zero, zero-ext MOV r32, sign-ext MOV r64 imm32, or full MOVABS according to exact source u64 bits, using optional register-extension prefix and exact lengths. All original typed source constant folding/descriptor bounds retained. Independent actual decoder handles each encoding and complete machine arithmetic, not a hosted machine explanation.

394 exact ordinary Core programs (original384 plus10 u32/sign-extended32/full64 threshold edges),8,097 actual native queries,1,920 invalid controls,394 complete machine direct all-input UNSAT,96 semantic immediate mutants SAT never executed,22,458 actual full ABI calls. Original same384 text 3,819→3,396B (11.1%,74 smaller/0 larger). Original closed <=96-symbol independent modules, five new independent modules incl ten edge cases. 

48 matched cases exact GCC14.2/Rust1.95 -O3 outputs,258,048,000 timed calls/1,008 paired groups; median speed ratio0.999968 vs previous, median latency ratios0.999744 C++/0.999713 Rust,30/48 wins each reference, all negatives retained. Near parity, no demonstrated general speed advantage. Exact raw timing CSV gzip retained. No ordinary type/default/installed/production authority.
