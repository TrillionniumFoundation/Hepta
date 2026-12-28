// One workspace segment from an already partitioned assembly program.
use std::io::{self, Read, Write};
use std::process::ExitCode;

const LIMIT: usize = 900000;

fn word(bytes: &[u8], offset: usize) -> Option<usize> {
    let raw = bytes.get(offset..offset + 8)?.try_into().ok()?;
    usize::try_from(u64::from_le_bytes(raw)).ok()
}

fn number(out: &mut Vec<u8>, n: usize) {
    if n >= 100 {
        out.push(b'0' + (n / 100) as u8);
    }
    if n >= 10 {
        out.push(b'0' + ((n / 10) % 10) as u8);
    }
    out.push(b'0' + (n % 10) as u8);
}

fn segment(raw: &[u8]) -> Option<Vec<u8>> {
    if !(72..=LIMIT).contains(&raw.len()) { return None; }
    let (n, groups, count) = (word(raw,0)?,word(raw,8)?,word(raw,16)?);
    if !(2..=64).contains(&count) || groups < count || groups > n || n > 256 {return None;}
    let edges = 24 + 40*n;
    let header = edges + n*n;
    let part = word(raw,header)?;
    let start = word(raw,header+8)?;
    let stop = word(raw,header+16)?;
    let width = word(raw,header+24)?;
    if part>=count || start>=stop || stop>n || !(1..=48).contains(&width) {return None;}
    let revision = *raw.get(header+32)?;
    let name = raw.get(header+33..header+33+width)?;
    if !matches!(revision,8|9) || !name[0].is_ascii_lowercase() ||
        !name.iter().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || *b == b'_') {return None;}

    let mut owners = [0usize;256];
    let mut assigned = [0usize;256];
    let mut present = [false;64];
    let mut exports = [false;256];
    let mut imports = [false;256];
    let mut defs = 0;
    for (i,slot) in owners[..n].iter_mut().enumerate() {
        let layer = word(raw,48+40*i)?;
        let module = word(raw,56+40*i)?;
        if layer>=groups || module>=count ||
            (assigned[layer]!=0 && assigned[layer]!=module+1) {return None;}
        assigned[layer]=module+1;
        present[module]=true;
        *slot=module;
        defs+=usize::from(module==part);
    }
    if owners[0]!=count-1 || assigned[..groups].contains(&0) || present[..count].contains(&false) {return None;}
    exports[0]=true;
    for (i,row) in raw[edges..header].chunks_exact(n).enumerate() {
        let from=owners[i];
        for (j,&edge) in row.iter().enumerate() {
            if edge==0 {continue;}
            let to=owners[j];
            if edge!=1 || j==0 || to>from {return None;}
            if from!=to {
                exports[j]=true;
                imports[j]|=from==part;
            }
        }
    }
    if defs + imports[..n].iter().filter(|&&b| b).count()>128 {return None;}

    let label=|out:&mut Vec<u8>, p:usize| {
        out.extend_from_slice(name);
        out.extend_from_slice(b"_part_");
        number(out,p);
    };
    let mut out=Vec::with_capacity(raw.len()+16384);
    out.push(1);
    if start==0 {
        if part==0 {
            out.extend_from_slice(b"{\"entry\":\"");
            label(&mut out,count-1);
            out.extend_from_slice(b"\",\"modules\":[");
        } else {
            out.push(b',');
        }
        out.extend_from_slice(b"{\"core\":{\"functions\":[");
    }
    let mut seen = owners[..start].contains(&part);
    let mut bodies = &raw[header+33+width..];
    for &owner in &owners[start..stop] {
        let size=word(bodies,0)?;
        bodies=&bodies[8..];
        let body=bodies.get(..size)?;
        if body.first()!=Some(&b'{') || body.last()!=Some(&b'}') {return None;}
        if owner==part {
            if seen {out.push(b',');}
            out.extend_from_slice(body);
            seen=true;
        }
        bodies=&bodies[size..];
    }
    if !bodies.is_empty() {return None;}
    if stop==n {
        out.extend_from_slice(b"],\"module\":\"");
        label(&mut out,part);
        out.extend_from_slice(b"\",\"schema\":\"hepta.hia.program.v");
        out.push(b'0'+revision);
        out.extend_from_slice(b"\"},\"exports\":[");
        seen=false;
        for i in 0..n {
            if owners[i]!=part || !exports[i] {continue;}
            if seen {out.push(b',');}
            out.extend_from_slice(b"\"f");
            number(&mut out,i);
            out.push(b'"');
            seen=true;
        }
        out.extend_from_slice(b"],\"imports\":[");
        seen=false;
        for i in 0..n {
            if !imports[i] {continue;}
            if seen {out.push(b',');}
            out.extend_from_slice(b"{\"alias\":\"f");
            number(&mut out,i);
            out.extend_from_slice(b"\",\"module\":\"");
            label(&mut out,owners[i]);
            out.extend_from_slice(b"\",\"symbol\":\"f");
            number(&mut out,i);
            out.extend_from_slice(b"\"}");
            seen=true;
        }
        out.extend_from_slice(b"]}");
        if part+1==count {
            out.extend_from_slice(b"],\"schema\":\"hepta.hia.core-workspace.v1\"}");
        }
    }
    (out.len()<=1048576).then_some(out)
}

fn main() -> ExitCode {
    let mut raw=Vec::with_capacity(LIMIT+1);
    if io::stdin().lock().take((LIMIT+1) as u64).read_to_end(&mut raw).is_err() {return ExitCode::from(2);}
    match segment(&raw) {
        Some(output) if io::stdout().lock().write_all(&output).is_ok() => ExitCode::SUCCESS,
        _ => ExitCode::from(2),
    }
}
