// Bounded serializer for the compact MCP Core record vocabulary.
use std::io::{self, Read, Write};
use std::process::ExitCode;

const LIMIT: usize = 900_000;
struct Parser<'a> {
    src: &'a [u8],
    at: usize,
    out: Vec<u8>,
    scratch: Vec<u8>,
}

impl<'a> Parser<'a> {
    fn peek(&self) -> u8 {
        self.src.get(self.at).copied().unwrap_or(0)
    }

    fn literal(&mut self, value: &[u8]) -> bool {
        if !self.src[self.at..].starts_with(value) {
            return false;
        }
        self.at += value.len();
        true
    }

    fn take(&mut self, c: u8) -> bool {
        if self.peek() != c {
            return false;
        }
        self.out.push(c);
        self.at += 1;
        true
    }

    fn string(&mut self) -> Option<&'a [u8]> {
        if self.peek() != b'"' {
            return None;
        }
        self.at += 1;
        let begin = self.at;
        loop {
            match self.peek() {
                b'"' => {
                    self.at += 1;
                    return Some(&self.src[begin..self.at - 1]);
                }
                b'\\' => return None,
                33..=126 => self.at += 1,
                _ => return None,
            }
        }
    }

    fn object(&mut self, depth: usize) -> Option<()> {
        if !self.take(b'{') {
            return None;
        }
        if self.take(b'}') {
            return Some(());
        }
        let begin = self.out.len();
        let mut fields: [(&[u8], usize, usize); 8] = [(&[], 0, 0); 8];
        let mut sorted = true;
        let mut n = 0;
        loop {
            if n == fields.len() {
                return None;
            }
            let from = self.at;
            let key = self.string()?;
            if key.is_empty() || key.len() > 32 {
                return None;
            }
            let start = self.out.len();
            self.out.extend_from_slice(&self.src[from..self.at]);
            if !self.take(b':') {
                return None;
            }
            self.value(depth)?;
            let mut i = n;
            while i > 0 && fields[i - 1].0 > key {
                fields[i] = fields[i - 1];
                sorted = false;
                i -= 1;
            }
            if i > 0 && fields[i - 1].0 == key {
                return None;
            }
            fields[i] = (key, start, self.out.len());
            n += 1;
            if !self.take(b',') {
                break;
            }
        }
        if !sorted {
            self.scratch.clear();
            for (_, lo, hi) in &fields[..n] {
                if !self.scratch.is_empty() {
                    self.scratch.push(b',');
                }
                self.scratch.extend_from_slice(&self.out[*lo..*hi]);
            }
            self.out[begin..].copy_from_slice(&self.scratch);
        }
        self.take(b'}').then_some(())
    }

    fn value(&mut self, depth: usize) -> Option<()> {
        let start = self.at;
        match self.peek() {
            b'{' if depth < 32 => return self.object(depth + 1),
            b'[' if depth < 32 => {
                self.take(b'[');
                if self.take(b']') {
                    return Some(());
                }
                loop {
                    self.value(depth + 1)?;
                    if !self.take(b',') {
                        break;
                    }
                }
                return self.take(b']').then_some(());
            }
            b'"' => {
                self.string()?;
            }
            b'0' => self.at += 1,
            b'1'..=b'9' => {
                while self.peek().is_ascii_digit() {
                    self.at += 1;
                }
            }
            _ => {
                if !self.literal(b"true") && !self.literal(b"false") {
                    return None;
                }
            }
        }
        self.out.extend_from_slice(&self.src[start..self.at]);
        Some(())
    }

    fn run(mut self) -> Option<Vec<u8>> {
        if !(64..=LIMIT).contains(&self.src.len())
            || !(self.literal(br#"{"schema":"hepta.hia.program.v8","module":""#)
                || self.literal(br#"{"schema":"hepta.hia.program.v9","module":""#))
        {
            return None;
        }
        let start = self.at;
        while self.peek() != b'"' {
            let c = self.peek();
            if !c.is_ascii_lowercase() && (start == self.at || (c != b'_' && !c.is_ascii_digit())) {
                return None;
            }
            self.at += 1;
        }
        if !(1..=64).contains(&(self.at - start)) || !self.literal(br#"","functions":["#) {
            return None;
        }
        for i in 0..256 {
            let pos = self.out.len();
            self.out.extend_from_slice(&[0; 8]);
            self.object(1)?;
            let size = (self.out.len() - pos - 8) as u64;
            self.out[pos..pos + 8].copy_from_slice(&size.to_le_bytes());
            if !self.literal(b",") {
                break;
            }
            if i == 255 {
                return None;
            }
        }
        (self.literal(b"]}") && self.at == self.src.len()).then_some(self.out)
    }
}

fn main() -> ExitCode {
    let mut data = Vec::with_capacity(LIMIT + 1);
    if io::stdin()
        .lock()
        .take((LIMIT + 1) as u64)
        .read_to_end(&mut data)
        .is_ok()
    {
        let parser = Parser {
            src: &data,
            at: 0,
            out: Vec::with_capacity(data.len() + 2048),
            scratch: Vec::with_capacity(data.len()),
        };
        if let Some(result) = parser.run() {
            let mut out = io::stdout().lock();
            if out.write_all(&result).is_ok() && out.flush().is_ok() {
                return ExitCode::SUCCESS;
            }
        }
    }
    ExitCode::from(2)
}
