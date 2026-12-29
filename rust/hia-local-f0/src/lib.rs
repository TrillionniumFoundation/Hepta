//! In-process policy for one trusted owner. No transport, path, command or service.
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

const INSTALL: &str = "960dad20b89e5c27e810985561026812d9930ba4a01779738524b8f5709b2aae";
const TRANSITION: &str = "ce24ed9a3e697baa693054b1d992cdb490d77a2b9dae79c2e181174e5583e94a";
const ARGUMENTS: &str = "91b31c1dcb7485eb3629f97b7f6bc1b4d59d7035c94db825dffa1673851e93a0";
const COMPILER: &str = "453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7";
const BUFFERS: [(&str, u64, &str); 3] = [
    (
        "readbuf",
        436,
        "03509aadbe4c3599f3ec2b5206b9b255648735fe3bd82df74da1b1c352a4b7e3",
    ),
    (
        "mutbuf",
        8192,
        "5376113f3992204a44e69c533c2d6ca4d002c193670b82d74ebecf6f3b3a71fc",
    ),
    (
        "mutbuf",
        1048576,
        "a05eabc820c349c441304be80bbf67ec6cb5e7138a749a240ee58dbe7011d0d0",
    ),
];
const LIMIT: usize = 4096;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum Operation {
    Acquire = 1,
    Lookup = 2,
    Invoke = 3,
    Release = 4,
    Close = 5,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rejected {
    Disabled,
    Encoding,
    Session,
    Receipt,
}

impl TryFrom<u32> for Operation {
    type Error = Rejected;
    fn try_from(value: u32) -> Result<Self, Self::Error> {
        match value {
            1 => Ok(Self::Acquire),
            2 => Ok(Self::Lookup),
            3 => Ok(Self::Invoke),
            4 => Ok(Self::Release),
            5 => Ok(Self::Close),
            _ => Err(Rejected::Encoding),
        }
    }
}

fn canonical(raw: &[u8]) -> Result<Value, Rejected> {
    if raw.is_empty() || raw.len() > LIMIT {
        return Err(Rejected::Encoding);
    }
    let value: Value = serde_json::from_slice(raw).map_err(|_| Rejected::Encoding)?;
    if !value.is_object() || value.to_string().as_bytes() != raw {
        return Err(Rejected::Encoding);
    }
    Ok(value)
}

fn hash(v: &Value) -> String {
    Sha256::digest(v.to_string().as_bytes())
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn exact_keys(v: &Value, keys: &[&str]) -> bool {
    v.as_object()
        .is_some_and(|m| m.len() == keys.len() && keys.iter().all(|k| m.contains_key(*k)))
}

fn hex(s: &str, n: usize) -> bool {
    s.len() == n
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn id(v: &Value, prefix: &str) -> bool {
    v.as_str()
        .and_then(|s| s.strip_prefix(prefix))
        .is_some_and(|s| hex(s, 32))
}

fn reference(v: &Value) -> bool {
    exact_keys(v, &["id", "sha256", "uri"])
        && id(&v["id"], "a-")
        && id(&v["uri"], "hia://artifacts/")
        && v["sha256"].as_str().is_some_and(|s| hex(s, 64))
}

/// A stateless verifier. Durable ordering, pending fences and replay remain with OwnedSlotLeases.
pub struct LocalF0 {
    session: Value,
}

impl LocalF0 {
    /// The host must supply its existing session pin independently of the observation.
    pub fn bind(enabled: bool, trusted_pin: &[u8; 32], binding: &[u8]) -> Result<Self, Rejected> {
        if !enabled || !cfg!(feature = "trusted-local-f0") {
            return Err(Rejected::Disabled);
        }
        let value = canonical(binding)?;
        let s = &value["session"];
        let slot_ok = s["slot"]
            .as_str()
            .and_then(|t| t.strip_prefix("buffer-continuation/"))
            .and_then(|t| t.strip_suffix("/nonproduction-compiler"))
            .is_some_and(|t| hex(t, 16));
        if !exact_keys(
            &value,
            &[
                "schema",
                "owner",
                "session",
                "implementation",
                "native_transition",
            ],
        ) || value["schema"] != "hepta.hia.owned-slot-leases.v1"
            || value["owner"] != "f0-session"
            || !exact_keys(
                s,
                &[
                    "arguments",
                    "artifact",
                    "config_sha256",
                    "evaluation",
                    "installation",
                    "slot",
                ],
            )
            || !slot_ok
            || !s["config_sha256"].as_str().is_some_and(|t| hex(t, 64))
            || !reference(&s["artifact"])
            || s["artifact"]["sha256"] != COMPILER
            || !reference(&s["evaluation"])
            || s["evaluation"]["id"] == s["artifact"]["id"]
            || s["installation"] != value["implementation"]
            || hash(&s["installation"]) != INSTALL
            || hash(&value["native_transition"]) != TRANSITION
            || hash(&s["arguments"]) != ARGUMENTS
            || &Sha256::digest(s.to_string().as_bytes())[..] != trusted_pin
        {
            return Err(Rejected::Session);
        }
        Ok(Self { session: s.clone() })
    }

    fn lease(&self, v: &Value) -> bool {
        exact_keys(v, &["id", "slot", "artifact", "generation"])
            && id(&v["id"], "lease-")
            && v["slot"] == self.session["slot"]
            && v["artifact"] == self.session["artifact"]
            && v["generation"] == "1"
    }

    fn lookup(&self, v: &Value) -> bool {
        if !self.lease(&v["lease"]) {
            return false;
        }
        let state = match (v["state"].as_str(), v["owner_state"].as_str()) {
            (Some("active"), Some("open")) => {
                v["release_result"].is_null()
                    && (v["pending_invocations"] == json!([])
                        || v["pending_invocations"] == json!(["call1"]))
            }
            (Some("released"), Some("open" | "closed" | "closing")) => {
                v["pending_invocations"] == json!([]) && v["release_result"] == released()
            }
            _ => false,
        };
        state
            && exact_keys(
                v,
                &[
                    "owner",
                    "owner_state",
                    "lease",
                    "request",
                    "state",
                    "request_id",
                    "pending_invocations",
                    "release_result",
                ],
            )
            && v["owner"] == "f0-session"
            && v["request_id"] == "hold"
            && v["request"]
                == json!({"target_slot":self.session["slot"],"expected_generation":"1",
                                    "expected_artifact":self.session["artifact"]})
    }

    fn invocation(&self, v: &Value) -> bool {
        if !exact_keys(
            v,
            &[
                "artifact",
                "buffers",
                "generation",
                "status",
                "termination_confirmed",
                "values",
            ],
        ) || v["artifact"] != self.session["artifact"]
            || v["generation"] != "1"
            || v["status"] != "returned"
            || v["termination_confirmed"] != true
            || v["values"] != json!([361])
        {
            return false;
        }
        let Some(items) = v["buffers"].as_array() else {
            return false;
        };
        items.len() == 3 && items.iter().enumerate().all(|(i, b)| {
            let (kind, len, pin) = BUFFERS[i];
            let a = &b["artifact"];
            reference(a)
                && a["sha256"] == pin
                && a["id"] != self.session["artifact"]["id"]
                && a["id"] != self.session["evaluation"]["id"]
                && items[..i]
                    .iter()
                    .all(|x| x["artifact"]["id"] != a["id"] && x["artifact"]["uri"] != a["uri"])
                && *b
                    == json!({"artifact":a,"kind":kind,"byte_length":len,"sha256":pin,"argument":i})
        })
    }

    pub fn verify(&self, operation: Operation, receipt: &[u8]) -> Result<(), Rejected> {
        let v = canonical(receipt)?;
        let ok = match operation {
            Operation::Acquire => self.lease(&v),
            Operation::Lookup => self.lookup(&v),
            Operation::Invoke => self.invocation(&v),
            Operation::Release => v == released(),
            Operation::Close => {
                v == json!({"owner":"f0-session","state":"closed","closed":true,
                                       "active":[],"released":[],"blocked":[]})
            }
        };
        ok.then_some(()).ok_or(Rejected::Receipt)
    }
}

fn released() -> Value {
    json!({"released":true,"generation":"1","artifact_retained":true})
}

/// Local bridge. Returns an exact operation tag or a tag plus 256 for an accepted receipt.
/// Zero is disabled. Negative values reject. The bridge never performs an owner operation.
///
/// # Safety
/// Non-null pointers must refer to immutable readable byte slices for the duration of the
/// call. The host supplies the lengths of the pin, binding and optional result. The
/// precheck passes a null result pointer with length zero.
#[no_mangle]
pub unsafe extern "C" fn hia_local_f0_v1(
    enabled: u32,
    code: u32,
    pin: *const u8,
    pin_len: usize,
    binding: *const u8,
    binding_len: usize,
    result: *const u8,
    result_len: usize,
) -> i32 {
    if enabled != 1 || !cfg!(feature = "trusted-local-f0") {
        return 0;
    }
    if pin.is_null()
        || pin_len != 32
        || binding.is_null()
        || !(1..=LIMIT).contains(&binding_len)
        || result.is_null() != (result_len == 0)
        || result_len > LIMIT
    {
        return -1;
    }
    let Ok(op) = Operation::try_from(code) else {
        return -1;
    };
    std::panic::catch_unwind(|| {
        // SAFETY: the host borrows live buffers for this synchronous call. Lengths are bounded above.
        let key = unsafe { std::slice::from_raw_parts(pin, 32) };
        let Ok(key) = key.try_into() else { return -1 };
        let bytes = unsafe { std::slice::from_raw_parts(binding, binding_len) };
        let Ok(gate) = LocalF0::bind(true, key, bytes) else {
            return -2;
        };
        if result_len == 0 {
            return code as i32;
        }
        let raw = unsafe { std::slice::from_raw_parts(result, result_len) };
        if gate.verify(op, raw).is_ok() {
            code as i32 + 256
        } else {
            -3
        }
    })
    .unwrap_or(-4)
}

#[cfg(test)]
mod tests;
