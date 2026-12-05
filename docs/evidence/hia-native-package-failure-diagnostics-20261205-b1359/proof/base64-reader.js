return function decode64(s) {
  if(typeof s!=="string"||s.length%4||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s))throw Error("noncanonical base64");
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const pad=s.endsWith("==")?2:s.endsWith("=")?1:0;
  const out=new Uint8Array(s.length/4*3-pad);
  let j=0;
  for(let i=0;i<s.length;i+=4){
    const a=alphabet.indexOf(s[i]),b=alphabet.indexOf(s[i+1]),c=s[i+2]==="="?0:alphabet.indexOf(s[i+2]),d=s[i+3]==="="?0:alphabet.indexOf(s[i+3]);
    if(i+4===s.length&&((pad===2&&(b&15))||(pad===1&&(c&3))))throw Error("nonzero base64 pad bits");
    const n=(a<<18)|(b<<12)|(c<<6)|d;
    if(j<out.length)out[j++]=(n>>>16)&255;
    if(j<out.length)out[j++]=(n>>>8)&255;
    if(j<out.length)out[j++]=n&255;
  }
  return out;
};