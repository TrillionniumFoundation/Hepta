// Standalone assembly reader. Arithmetic is wrapping except for checked shifts.
#![allow(unused_mut,unused_parens,unused_assignments)]
use std::io::{self,Read,Write};
use std::process::ExitCode;

const CAP:usize=1048576;
#[inline(always)]
fn truth(x:u64)->bool {x!=0}
#[inline(always)]
fn p_choose(c:u64,x:u64,y:u64)->u64 {if c!=0 {x} else {y}}
#[inline(always)]
fn p_length(s:&[u8])->u64 {s.len() as u64}
#[inline(always)]
fn shl(v:u64,n:u64)->u64 {assert!(n<64); v<<n}
#[inline(always)]
fn shr(v:u64,n:u64)->u64 {assert!(n<64); v>>n}
#[inline(always)]
fn p_byte(pos:u64,s:&[u8])->u64 {s[pos as usize] as u64}
#[inline(always)]
fn p_load_word(pos:u64,s:&[u8])->u64 {
    u64::from_le_bytes(s[pos as usize..][..8].try_into().unwrap())
}
#[inline(always)]
fn p_store(pos:u64,v:u64,s:&mut [u8]) {s[pos as usize]=v as u8;}
#[inline(always)]
fn p_store_word(pos:u64,v:u64,s:&mut [u8]) {
    s[pos as usize..][..8].copy_from_slice(&v.to_le_bytes());
}
#[inline(always)]
fn p_fill_range(pos:u64,n:u64,v:u64,s:&mut [u8]) {
    s[pos as usize..][..n as usize].fill(v as u8);
}
#[inline(always)]
fn p_transfer(pos:u64,start:u64,n:u64,dst:&mut [u8],src:&[u8]) {
    dst[pos as usize..][..n as usize].copy_from_slice(&src[start as usize..][..n as usize]);
}

// PARSER

fn main()->ExitCode {
    let mut bytes=Vec::with_capacity(CAP+1);
    if io::stdin().lock().take((CAP+1) as u64).read_to_end(&mut bytes).is_err() || bytes.len()>CAP {
        return ExitCode::from(2);
    }
    let mut output=vec![0u8;CAP];
    let mut scratch=vec![0u8;CAP];
    let written=p_parse(&bytes,&mut output,&mut scratch) as usize;
    if written>CAP {return ExitCode::from(if written==0xfffffffe {3}else{2});}
    if io::stdout().lock().write_all(&output[..written]).is_err(){return ExitCode::from(2);}
    ExitCode::SUCCESS
}
