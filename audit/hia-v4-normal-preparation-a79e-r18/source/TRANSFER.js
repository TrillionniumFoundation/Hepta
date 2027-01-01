/* Controller-side H binary transport only. No process or payload execution.
 * api.checkpoint must durably store and read back the entire state. Each call
 * transfers at most 64 KiB or commits the SAME upload. Unknown responses retain
 * their exact original request; they never create another upload or path.
 */
async function transferStep(plan, previous, api, allowExactReplay = false) {
  const need = (v, m) => { if (!v) throw new Error(m); };
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const clone = value => JSON.parse(JSON.stringify(value));
  const normal = value => typeof value === "string" && value.startsWith("/")
    && !value.includes("\u0000") && value.split("/").slice(1).every(p => p && p !== "." && p !== "..");
  need(plan && plan.ready === true && plan.schema === "hepta.audit.v4-create-only-file-transfer.v1",
       "unbound file transport cannot execute");
  need(plan.source.host === "ai395" && plan.destination.host === "pocket4"
       && normal(plan.source.path) && normal(plan.destination.path) && normal(plan.destination.root)
       && plan.destination.path.startsWith(plan.destination.root + "/")
       && Number.isSafeInteger(plan.bytes) && plan.bytes >= 0 && plan.bytes <= 3 * 2 ** 30
       && /^[0-9a-f]{64}$/.test(plan.sha256) && /^[A-Za-z0-9_.-]{8,160}$/.test(plan.upload_id),
       "closed explicit transport selection required");
  need(typeof api.checkpoint === "function" && typeof api.sha256 === "function"
       && typeof api.decode === "function" && typeof api.value === "function" && typeof api.retain === "function",
       "durable checkpoint and exact byte helpers required");
  let state = previous ? clone(previous) : {
    schema: plan.schema + ".checkpoint", plan: clone(plan), offset: 0,
    staged: false, source_version: null, pending: null, complete: false, originals: []
  };
  need(same(state.plan, plan), "same upload identity and entire binding required");
  const checkpoint = async () => { await api.checkpoint(clone(state)); };
  const retain = async (operation, args, raw) => {
    const reference = await api.retain({ operation, args, raw });
    need(reference && Number.isSafeInteger(reference.bytes) && /^[0-9a-f]{64}$/.test(reference.sha256),
         "complete durable original call record required");
    state.originals.push(reference); // Never accumulate large base64 payloads in the checkpoint.
  };
  const info = async source => {
    const args = {host:source.host,path:source.path};
    const raw = await api.file_info(args);
    await retain("file_info", args, raw);
    need(raw.isError !== true, "actual file_info failed");
    const value = api.value(raw);
    need(value.size === plan.bytes && value.sha256 === plan.sha256, "complete transfer file pin differs");
    return value;
  };
  if (state.complete) {
    await info(plan.destination);
    await checkpoint();
    return state;
  }
  if (!state.source_version) {
    const observed = await info(plan.source);
    need(typeof observed.version === "string" && observed.version.length > 0, "immutable source version required");
    state.source_version = observed.version;
    await checkpoint();
  }
  if (state.pending) {
    need(allowExactReplay, "original upload response is unknown; reconcile this exact request only");
  } else if (!state.staged || state.offset < plan.bytes) {
    const request = { ...plan.source, offset: state.offset, limit: 65536, expected_version: state.source_version };
    const raw = await api.binary_read(request);
    await retain("binary_read", request, raw);
    need(raw.isError !== true, "actual pinned source read failed");
    const observed = api.value(raw), bytes = api.decode(observed.data_base64);
    need(observed.version === state.source_version && observed.size === plan.bytes
         && bytes.length <= 65536 && bytes.length === Math.min(65536, plan.bytes-state.offset)
         && api.sha256(bytes) === observed.chunk_sha256
         && observed.next_offset === state.offset + bytes.length
         && observed.eof === (observed.next_offset === plan.bytes), "complete source chunk differs");
    state.pending = { action: "chunk", host: plan.destination.host, path: plan.destination.path,
      upload_id: plan.upload_id, expected_version: "absent", offset: state.offset,
      data_base64: observed.data_base64, size: plan.bytes, sha256: plan.sha256 };
    await checkpoint();
  } else {
    const observed = await info(plan.source);
    need(observed.version === state.source_version, "original export file changed before commit");
    state.pending = { action: "commit", host: plan.destination.host, path: plan.destination.path,
      upload_id: plan.upload_id, expected_version: "absent", size: plan.bytes, sha256: plan.sha256 };
    await checkpoint();
  }
  const actualRequest = clone(state.pending);
  let raw;
  try {
    raw = await api.binary_upload(actualRequest);
    await retain("binary_upload", actualRequest, raw);
    need(raw.isError !== true, "actual upload did not succeed");
  } catch (error) {
    state.unknown = { message: String(error), operation: actualRequest.action };
    await checkpoint();
    throw error;
  }
  if (actualRequest.action === "chunk") {
    state.offset = actualRequest.offset + api.decode(actualRequest.data_base64).length;
    state.staged = true;
  } else {
    await info(plan.destination);
    const source = await info(plan.source);
    need(source.version === state.source_version, "export source changed across complete transport");
    state.complete = true;
  }
  state.pending = null;
  delete state.unknown;
  await checkpoint();
  return state;
}
if (typeof module !== "undefined") module.exports = { transferStep };
