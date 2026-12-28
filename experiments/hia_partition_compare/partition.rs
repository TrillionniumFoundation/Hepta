// One bounded stdio frame per invocation. Inputs must already have passed Core admission.
use std::ffi::{c_int, c_void};
use std::io::{self, Read, Write};
use std::process::ExitCode;

const CAP: usize = 256;
const LIMIT: usize = 1 << 20;

unsafe extern "C" {
    fn memchr(ptr: *const c_void, value: c_int, size: usize) -> *const c_void;
}

#[inline]
fn find(line: &[u8], byte: u8) -> Option<usize> {
    // SAFETY: memchr reads at most the length of the borrowed slice. The
    // non-null return value points into that same immutable allocation.
    let ptr = unsafe { memchr(line.as_ptr().cast(), byte.into(), line.len()) };
    if ptr.is_null() {
        None
    } else {
        Some(ptr as usize - line.as_ptr() as usize)
    }
}

fn rank(text: &[u8], stop: u8) -> Option<usize> {
    let mut value = 0;
    for (pos, &b) in text.iter().take(4).enumerate() {
        if b == stop {
            return (pos > 0 && (pos == 1 || text[0] != b'0') && value < CAP).then_some(value);
        }
        if !b.is_ascii_digit() {
            break;
        }
        value = 10 * value + usize::from(b - b'0');
    }
    None
}

#[derive(Default)]
struct Function {
    start: usize,
    end: usize,
    ops: usize,
    calls: [u64; 4],
    index: usize,
    low: usize,
    active: bool,
    component: usize,
}

impl Function {
    fn operation(&mut self, line: &[u8]) -> Option<()> {
        if let Some(eq) = find(line, b'=') {
            self.ops += 1;
            if line.get(eq + 2..eq + 7) == Some(b"call(") {
                if !line.ends_with(b"\"}") {
                    return None;
                }
                let f = line[..line.len() - 2].iter().rposition(|&b| b == b'f')?;
                if f <= eq || f + 3 >= line.len() {
                    return None;
                }
                let target = rank(&line[f + 1..], b'"')?;
                if target == 0 {
                    return None;
                }
                self.calls[target / 64] |= 1u64 << (target % 64);
            }
        }
        Some(())
    }
}

// The bit set deduplicates calls and yields neighbors in increasing rank order.
fn neighbors(words: [u64; 4]) -> impl Iterator<Item = usize> {
    words.into_iter().enumerate().flat_map(|(i, mut word)| {
        std::iter::from_fn(move || {
            if word == 0 {
                return None;
            }
            let bit = word.trailing_zeros() as usize;
            word &= word - 1;
            Some(64 * i + bit)
        })
    })
}

fn scan(source: &[u8]) -> Option<Vec<Function>> {
    let mut fs = Vec::with_capacity(CAP);
    let mut at = find(source, b'\n')? + 1;
    if at < 33 || source.first() != Some(&b'h') {
        return None;
    }
    let mut open = false;
    while at < source.len() {
        let end = at + find(&source[at..], b'\n')?;
        let line = &source[at..end];
        if let Some(signature) = line.strip_prefix(b"fn f") {
            if open || fs.len() == CAP || rank(signature, b'(')? != fs.len() {
                return None;
            }
            fs.push(Function { start: at, ..Function::default() });
            open = true;
        } else if line == b"end" {
            if !open {
                return None;
            }
            fs.last_mut()?.end = end + 1;
            open = false;
        } else if !line.is_empty() {
            if !open {
                return None;
            }
            fs.last_mut()?.operation(line)?;
        }
        at = end + 1;
    }
    (!open).then_some(fs)
}

#[derive(Default)]
struct Traversal {
    clock: usize,
    active: Vec<usize>,
    weights: Vec<usize>,
}

impl Traversal {
    // Recursion is bounded by the admitted maximum of 256 functions.
    fn visit(&mut self, fs: &mut [Function], v: usize) -> Option<()> {
        self.clock += 1;
        fs[v].index = self.clock;
        fs[v].low = self.clock;
        fs[v].active = true;
        self.active.push(v);
        for next in neighbors(fs[v].calls) {
            let target = fs.get(next)?;
            if target.index == 0 {
                self.visit(fs, next)?;
                fs[v].low = fs[v].low.min(fs[next].low);
            } else if target.active {
                fs[v].low = fs[v].low.min(target.index);
            }
        }
        if fs[v].low == fs[v].index {
            let mut weight = 0;
            loop {
                let top = self.active.pop()?;
                fs[top].component = self.weights.len();
                fs[top].active = false;
                weight += fs[top].ops;
                if top == v {
                    break;
                }
            }
            if v != 0 {
                self.weights.push(weight);
            }
        }
        Some(())
    }
}

fn weighted_cut(weights: &[usize], parts: usize) -> Option<Vec<usize>> {
    if weights.len() < parts {
        return None;
    }
    let mut owners = Vec::with_capacity(weights.len());
    let mut remaining = weights.iter().sum::<usize>();
    for part in 0..parts {
        let slots = parts - part;
        let stop = weights.len() - slots + 1;
        let mut used = 0;
        let start = owners.len();
        while owners.len() < stop && (owners.len() == start || slots == 1 || used * slots < remaining) {
            used += weights[owners.len()];
            owners.push(part);
        }
        remaining -= used;
    }
    (remaining == 0 && owners.len() == weights.len()).then_some(owners)
}

fn plan(frame: &[u8]) -> Option<Vec<u8>> {
    if !(36..=LIMIT).contains(&frame.len()) || !(2..=64).contains(&frame[0]) {
        return None;
    }
    let parts = frame[0] as usize;
    let mut fs = scan(&frame[1..])?;
    let n = fs.len();
    if n < parts {
        return None;
    }
    let mut search = Traversal {
        clock: 0, active: Vec::with_capacity(n), weights: Vec::with_capacity(n),
    };
    for i in 0..n {
        if fs[i].index == 0 {
            search.visit(&mut fs, i)?;
        }
    }
    if !search.active.is_empty() || search.clock != n {
        return None;
    }
    // No incoming edge to the entry is admitted.
    fs[0].component = search.weights.len();
    search.weights.push(fs[0].ops);
    let owners = weighted_cut(&search.weights, parts)?;
    let matrix = 24 + n * 40;
    let mut out = Vec::with_capacity(matrix + n * n);
    let mut word = |number: usize| out.extend_from_slice(&(number as u64).to_le_bytes());
    word(n);
    word(owners.len());
    word(parts);
    for f in &fs {
        word(f.ops);
        word(f.start);
        word(f.end);
        word(f.component);
        word(owners[f.component]);
    }
    out.resize(matrix + n * n, 0);
    for (i, f) in fs.iter().enumerate() {
        for j in neighbors(f.calls) {
            if owners[fs[j].component] > owners[f.component] {
                return None;
            }
            out[matrix + i * n + j] = 1;
        }
    }
    Some(out)
}

fn main() -> ExitCode {
    let mut frame = Vec::with_capacity(LIMIT + 1);
    if io::stdin().lock().take((LIMIT + 1) as u64).read_to_end(&mut frame).is_ok() {
        if let Some(result) = plan(&frame) {
            let mut stdout = io::stdout().lock();
            if stdout.write_all(&result).is_ok() && stdout.flush().is_ok() {
                return ExitCode::SUCCESS;
            }
        }
    }
    ExitCode::from(2)
}
