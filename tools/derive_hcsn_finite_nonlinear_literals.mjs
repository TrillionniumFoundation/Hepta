// Exact source-literal derivation; no transcendental evaluation, HIA, model or solver.
// Fixed64 terms of the rational ln2 series and finite IEEE binary search only.
(function deriveHcsnFiniteNonlinearConstants(){
"use strict";
let steps=0,peakBits=0;
const MAX_STEPS=100000,MAX_BITS=8192;
function count(...xs){if(++steps>MAX_STEPS)throw Error("literal operation cap");for(const x of xs){const n=(x<0n?-x:x).toString(2).length;peakBits=Math.max(peakBits,n);if(n>MAX_BITS)throw Error("literal integer bit cap");}}
function gcd(a,b){while(b){count(a,b);const t=a%b;a=b;b=t;}return a;}
function q(n,d=1n){if(d===0n)throw Error("zero rational denominator");if(d<0n){n=-n;d=-d;}count(n,d);const g=gcd(n<0n?-n:n,d);return[n/g,d/g];}
function add(a,b){count(...a,...b);return q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);}
function neg(a){return[-a[0],a[1]];}
function sub(a,b){return add(a,neg(b));}
function mul(a,b){count(...a,...b);return q(a[0]*b[0],a[1]*b[1]);}
function div(a,b){return mul(a,q(b[1],b[0]));}
function cmp(a,b){count(...a,...b);const d=a[0]*b[1]-b[0]*a[1];count(d);return d<0n?-1:d>0n?1:0;}
function pow(a,n){let z=q(1n);for(let i=0;i<n;i++)z=mul(z,a);return z;}
function need(b,m){if(!b)throw Error(m);}
function exactWord(bits){
 need(bits>=0n&&bits<=0x7fefffffffffffffn,"finite positive word");
 const field=Number((bits>>52n)&2047n),fraction=bits&((1n<<52n)-1n);
 if(field===0)return q(fraction,1n<<1074n);
 const mantissa=(1n<<52n)+fraction,exponent=field-1023-52;
 return exponent>=0?q(mantissa<<BigInt(exponent)):q(mantissa,1n<<BigInt(-exponent));
}
function floorWord(a){let lo=0n,hi=0x7fefffffffffffffn;while(lo<hi){const m=(lo+hi+1n)>>1n;if(cmp(exactWord(m),a)<=0)lo=m;else hi=m-1n;}return lo;}
function rnWord(a){const lo=floorWord(a),v=exactWord(lo);if(cmp(v,a)===0)return lo;const hi=lo+1n,mid=mul(add(v,exactWord(hi)),q(1n,2n)),c=cmp(a,mid);return c<0?lo:c>0?hi:(lo&1n)?hi:lo;}
const record=a=>({numerator:a[0].toString(),denominator:a[1].toString()});
const wordRecord=b=>({hex:"0x"+b.toString(16).padStart(16,"0"),u64:b.toString(),exact:record(exactWord(b))});
const one=q(1n),u=q(1n,1n<<53n),nu=q(1n,1n<<1075n);
let sum=q(0n),three=3n;
for(let k=0;k<64;k++){sum=add(sum,q(2n,BigInt(2*k+1)*three));three*=9n;count(three);}
const tail=q(9n,4n*129n*three),lnlo=sum,lnhi=add(sum,tail);
const cutlo=mul(q(1075n),lnlo),cuthi=mul(q(1075n),lnhi);
const below=floorWord(cutlo),above=below+1n;
need(cmp(exactWord(below),cutlo)<0&&cmp(cuthi,exactWord(above))<0,"strict adjacent cutoff bracket");
const left=sub(cutlo,exactWord(below)),right=sub(exactWord(above),cuthi);
need(cmp(left,q(1n,1n<<60n))>0&&cmp(right,q(1n,1n<<60n))>0,"cutoff margins exceed2^-60");
need(cmp(exactWord(above),q(746n))<0,"cutoff below746");
need(cmp(sub(cuthi,exactWord(below)),lnlo)<0,"below-cut exact exp less than two nu");
need(cmp(mul(q(57n),lnhi),q(40n))<0,"exp(-40) less than2^-57");
need(cmp(add(q(60n,163n),mul(q(129n),u)),q(369n,1000n))<0,"base below.369");
const w=q(3n,8n),logtail=div(mul(q(2n),pow(w,41)),mul(q(41n),sub(one,mul(w,w))));
need(cmp(logtail,div(u,q(64n)))<0,"log tail less than u/64");
need(cmp(mul(q(3n,4n),add(one,u)),q(4n,5n))<0,"square additive contraction");
const theta=mul(q(528895n),u);need(cmp(theta,one)<0,"relative product domain");
const rho=div(theta,sub(one,theta));
const coefficients=[];
for(let odd=1;odd<=39;odd+=2){
 const exact=q(1n,BigInt(odd)),bits=rnWord(exact),value=exactWord(bits),err=sub(value,exact);
 const relative=q((err[0]<0n?-err[0]:err[0])*exact[1],err[1]*exact[0]);
 need(cmp(relative,u)<=0,"coefficient relative error");
 coefficients.push({odd,word:wordRecord(bits),exact:record(exact),relative_error:record(relative)});
}
return{
 schema:"hepta.hcsn-finite-nonlinear-literals.v1",
 scope:"source constants and rational inequalities only; no transcendental, HIA, VM, native, model or comparison execution",
 ln2:{terms:64,lower:record(lnlo),upper:record(lnhi),tail_upper:record(tail)},
 cutoff:{definition:"1075*ln(2)",below:wordRecord(below),above:wordRecord(above),lower:record(cutlo),upper:record(cuthi),left_margin_lower:record(left),right_margin_lower:record(right),both_margins_strictly_greater_than:"2^-60"},
 coefficients,
 proof_constants:{u:record(u),half_min_subnormal:record(nu),initial_abs_bound:record(mul(q(129n),u)),relative_theta:record(theta),relative_rho:record(rho),additive_nu_factor:5,log1p_abs_bound:record(mul(q(128n),u)),softplus_abs_bound:record(mul(q(512n),u)),sigmoid_abs_bound:record(mul(q(256n),u)),atanh_tail_at_three_eighths:record(logtail)},
 verified_rational_claims:["strict adjacent cutoff words","cutoff margins>2^-60","cutoff<746","57ln2<40","60/163+129u<.369","atanh20 tail< u/64 at3/8",".75(1+u)<.8","theta<1","20 rounded coefficients within u relative"],
 instrumentation:{rational_or_integer_steps:steps,peak_integer_bits:peakBits,limits:{steps:MAX_STEPS,bits:MAX_BITS}},
 scientific_evaluation:false
};
})
