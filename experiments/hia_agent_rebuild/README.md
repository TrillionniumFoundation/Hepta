# Rebuilding the native Agent from one executable

The Linux x86-64 experiment starts with the reviewed **exec** profile of
`hia-native` and the assembly sources. It rebuilds the flat, ELF and exec
profiles three times. Each generation uses the previous exec executable.
No Python interpreter, Rust compiler, C compiler or external linker is needed
for the replay. Bash and standard Linux utilities handle pipes, files,
deadlines and byte comparisons.

Run the fixed replay in a trusted checkout and a private working directory.
The last argument must be a new absolute directory. The script checks the
recorded seed digest and all intermediate executables before using them.

```sh
bash experiments/hia_agent_rebuild/rebuild.sh "$PWD" /absolute/reviewed/exec/hia-native /absolute/new-replay
```

## How the four images are produced

1. The exec Agent assembles `agent_rebuild.hepta` as a standalone HIA program.
2. Its S and P operations recognize the exact compiler and packer headers
   and select the existing executable output profile. The previous Agent
   assembles both sources. Their bodies are unchanged.
3. The resulting compiler builds the dispatcher, JSON frontend, assembly
   frontend and compiler from their original assembly. The L operation
   prefixes each output with its 64-bit little-endian size.
4. The framing program consumes a profile digit and four records. It checks
   each size against remaining input before copying, rejects empty images
   and trailing bytes, and emits the HIAAGNT2 frame. The native packer
   performs final ELF construction and call patching.

All records and frames stay inside the original 1 MiB bound. Malformed
input, unsupported profiles and lengths larger than remaining input must
fail without publishing stdout bytes.

## Qualification with an independently built reference

Use a source tree with an exact clean Git HEAD. The Python observer obtains
the initial three references from that checkout's cold-qualified B3. It
checks each flat component, compares complete executables byte for byte,
runs capabilities on the rebuilt artifacts and checks malformed records,
wrong source kinds and exact capacity. It launches the programs with an
empty PATH. Only use a trusted source checkout and an owned cold report.

```sh
python3 -I -B experiments/hia_agent_rebuild/run.py \
  --root "$PWD" --expected-head "$(git rev-parse HEAD)" \
  --cold /absolute/cold.json --output /absolute/new-observation
```

The [original observation](e8e4620.json) binds base commit `e8e4620` and
the separately identified observer and HIA framing source. All nine outputs
matched their three reference builds. This experiment covers the stdio Agent.
The original seed, filesystem orchestration, durable service, Rust MCP,
cross-target delivery and production deployment remain separate.
