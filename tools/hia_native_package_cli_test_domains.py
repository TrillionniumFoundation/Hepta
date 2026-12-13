"""Execute original CLI/source-map controls in explicit physical source domains.

All fourteen actual inputs stay captured. Existing whole-source inverses supply
historical support for unchanged original methods; every original ID must run.
These source tests grant no current product or native qualification.
"""
from __future__ import annotations

import ast
import base64
import zlib
from contextlib import contextmanager
from contextvars import ContextVar
from difflib import SequenceMatcher
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests import hia_current_caller_input_profile as physical_custody
from tools import build_hia_safe_core_binder as binder
from tools import hia_audit_package_successor as splices
from tools import hia_cli_assembly_source_history as assembly
from tools import hia_native_package_cli_additional_successor as additional
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_source_history as history
from tools import hia_public_native_package_cli_comparison as comparison
from tools import hia_public_native_package_custody as public

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_package_cli_test_domains.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SUPPORT_DOMAIN = 'EXPLICIT_ORIGINAL_CLI_SUPPORT_TEST_INPUTS'
PUBLIC_DOMAIN = 'EXPLICIT_ORIGINAL_PUBLIC_COMPARISON_TEST_INPUTS'
CALLER = 'tests/hia_current_caller_input_profile.py'
HISTORY = 'tests/fixtures/hia_native_final_component_package_history_v1.json.gz'
HISTORY_PIN = {'bytes': 3207486, 'sha256': 'e2f7ec41f8f72e5c33e3da5e52ff8d3572ca9b2b73fd34deff35d682a013a57c'}
ENGINE_PIN = {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}
ORIGINALS = {
    'tests.test_hia_native_package_cli_input_successor': (
        'PackageCliInputSuccessorTests', 11, SUPPORT_DOMAIN, 10798,
        '864dbdd5404b05b663f4644864032831ca3dfcab6fee4d9783a696a4f2722b7a'),
    'tests.test_hia_native_package_cli_additional_successor': (
        'AdditionalCliSourceTests', 4, SUPPORT_DOMAIN, 9374,
        '293ed63af9fda7e0d3bd76a6f84a299feac992bf18077c6c93571050fff6a05e'),
    'tests.test_hia_public_native_package_custody': (
        'PublicNativePackageCustodyTests', 6, PUBLIC_DOMAIN, 6426,
        '89a2042d5561f967dc573c6f3924aed519b796f33d5b1f9083d43d5e804aca50'),
    'tests.test_hia_native_package_cli_history': (
        'PackageCliSourceHistoryTests', 10, SUPPORT_DOMAIN, 14115,
        '4371024091d8cf09cb13c8083563a643bcdba17731cde93f83f9fab05246ce20'),
    'tests.test_hia_native_package_source_history': (
        'PackageSourceHistoryTests', 8, SUPPORT_DOMAIN, 11149,
        '5c94c5952f402353eb785265a3ea1164545cd21c21b512186a49ec90c9beacde'),
}
SELECTORS = tuple(ORIGINALS)
QUALIFICATION = {'physical_capture_rewritten': False,
                 'original_test_methods_rewritten': False,
                 'native_execution_qualified': False,
                 'current_product_execution_qualified': False,
                 'whole_native_delivery_qualified': False}
require = history.require


def pin(raw):
    require(type(raw) is bytes, 'CLI test domain requires complete immutable source bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def original_plan(module, raw):
    require(module in ORIGINALS, 'unregistered original CLI test module')
    class_name, count, _, size, digest = ORIGINALS[module]
    require(pin(raw) == {'bytes': size, 'sha256': digest},
            'complete original CLI test source changed: ' + module)
    classes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)]
    require(len(classes) == 1 and classes[0].name == class_name,
            'complete original CLI class inventory changed')
    names = sorted(node.name for node in classes[0].body
                   if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
    require(len(names) == len(set(names)) == count, 'original CLI method inventory changed')
    return tuple(module + '.' + class_name + '.' + name for name in names)


def python_sources(root):
    return tuple(sorted(path.relative_to(root).as_posix()
                        for package in ('hepta', 'tools', 'tests')
                        for path in (root / package).rglob('*.py')
                        if '__pycache__' not in path.parts))


# The seven complete relations are authored from two public Git source trees.
# They extend comparison buffers; all physical owners keep live current capture.
CURRENT_CLI_PATHS = (
    'examples/hia_bootstrap/cli_control.hepta', 'examples/hia_bootstrap/cli_format.hepta',
    'hepta/cli.py',
    'hepta/hia_cli_native.py', 'tools/generate_hia_cli_control.py',
    'tools/generate_hia_cli_format.py',
    'tools/hia_cli_control_phases.py',
)
CURRENT_CLI_SOURCE_BASE = {'head': '99883e5e8901b261f1ba12fde9a58fe3628ac4f7', 'tree': 'c10c80ca710e9077c7ba5869f375abe4d6158dfe'}
CURRENT_CLI_RETAINED_HEAD = '0c1c524edf58e22bef42b12c17ec858a277ffa6e'
CURRENT_CLI_SCHEMA = 'hepta.hia.current-cli-complete-input-comparison.v1'
_CURRENT_CONTEXT = ContextVar('hia_current_cli_comparison_context', default=None)
_CURRENT_RELATION_ARCHIVE = (
    b'c-q{(>#ilaZYKEOPhr$=qpd3`^{X@nh0L8h=M+#rb-F4&w$bprPpptcDHOT|BQkf+*swEdtsPnvNl_H_k^DdZ^w0nN%m4oOPrv{6'
    b'^|!ZA-+ue!@4x)dfBrw)hug<*|NiHn?|=XH>p%Yd<IBIlef#zOKi}W}{q-lm#uwhdY=8Xq)9-)1|4Vq|@7oCf&-=n3{_*E;|Mzcy'
    b'|MdH>-`@ZF_UpgBfBV}XU;g^_&-efM^S5u`-v3_x^*{dhUw>`X{r>CQr+<9=_dnmefA}AN`{VcbUn3P?-hbcz`SZWdL~MWj->)}*'
    b'`Sbnvea?U7Nx%Q+r+@p$@9%&8>)(F+^y}w8{`mISw?9Aq<6qx?|LxbeKmPvh&p&?uAAfuQ$G1=P#`eyquixJPEI!yi`utzp%(jmd'
    b'Xs_^J@)v*o?US;wee=tgPv*<}CnetBEPQ&yPx8yxFJJX1^ltk^*w3H7zJXA04&T1wmrtMHKDp0Mna}TEwh`X|KK~L2{qHpTFQ4DP'
    b'{_*E~hY$<ev<U(6S$+EQ^(!JsKxw{O17MtXpC!I~^~rA382PTgsITx<;FmWI?_be>{`&dt&2HbH33>nW+qc(`{xABuOwmhC-v8s*'
    b'zrFwG>$jCq0zre8+sv)jS}CEwD6xGc;SJuD+rG6LmEZpEvr+(P;T<#@@bDGhmC~PHpKfnDrSOaR^vl20KlR7guYbLN+kQ<Vz~S3J'
    b'e*f|v2*DO1ub(;)LSO#(zpQczwHgq&{jYl4|Hb&Pn-XiZoN`S`sV7|f9)yW07hi-ixac-A`^4h5x}MNAWl&AH_5>kwU3(G2;F8p0'
    b'6I7qP*Z1lXPHAbxgi}uuGw0Te7#6qWCa@8Ka{J;DZW(W;+<JzX1#WG`u()N0s=tw^?IYYW3g)`?3^8+Vy@+9PYrHARZCiRqw+z}j'
    b'x1J$pfm<6fEN;2sX7pMb<`Hh$ZK_jlJwwc#TQ6c5+)~^B`T>Ej@8u)hg3bS&aO){z=G=M_!{QbWw;{FU+N^L3aq2xhMa-OAFJc(n'
    b'(l2*;K%m~e&nLL$ak>(pB4*C57cmTOncZ}b2=q^#f`l`2!mg*NSvU&4sA2I-4+Uzr1@MdyA*Hl_%CBdrS>V@;8Wz8BbCO>aZqH2$'
    b'?b3lmEbz<wxqdxC&9+@E@N1*yD!)LX+Njxn6WmVk%Xq-+^OyS*LjiV^^jmz=^t5m1+uyyMY&-kQF&_=UQ12e1QeLI<$ln*041KgO'
    b'3o_7v*IY1CflIm&*G@6MJB`1+u?=e!ZHx%7-`vKuuaREvZ8e6U(C8zLekG`Jpb)kdATCqrs}VM59MtyK*Nvt;#upSIH|?<M9V{jZ'
    b'`$+Bn%P+Y$wP+tTYLRZp!WB|UbH}Jpo^*cU4e_G<ZKGDh=fm&4D0sQe8~qz)W~0yo5arupZJVFP`g7C#Tt){Rf+iE^)a&oBYR7^1'
    b'>a{~I@_wfyQlv5^4c@=@iNFh+d6DOyXPf62dH)KtEx*y=efmAMyOk~8zg*51kJW3XH9ptTL9Kaj7%TI|Z8-4XG}h*PedA#a%UFRM'
    b'ORF(tHHP0tFq`x@j%=Fo{_>wUjS!K)hE}1?t1$kz>WuV~glUZAXe3#Uqz86uml(aNF54}8d+peTweto^BQ0sM9j+ZqYsY0>&bphm'
    b'HR~shYiSkX^1H27l-6MI2V1L1cUOyVer}3=GRqj_I=#1wFs$iYs|dsTzqN{xj{a+_2uUXUuOIlLPiuO#ijd^I(@>2hhpR}(mAwDv'
    b'#Z~lrN8MUQuMzZg72#{NG#jE;byv|o>aNR3yRjzy*M<K3te-Tlj;m<n<?_3&RfM$idwY@X>_xV-x}dWcImQlf-iusAQ|7D4Rb!~z'
    b'dyzZY{qbJpqE76;Uh&0T+KV<m(nz`*$qrYMCB1M9!O(gyattdds}b<RUbM}Is0CU@8wIbwuXZ0>>@S%0GixM`)LsQ?9N6t^YZX9e'
    b'&)84b&Cj!?PM`Q<_Wix}<+}%}e5NW>k$*S;64?S=f1|+#Pn_>@!F9OcJ6tGFhNZoiEL&g>Hd!((fv84M!}a1L$98(@X&$_UYX6Z9'
    b'A8|&ht41)(l<I=g@zZP`vOMV@R$kULSJ)JvwIR#Dp=oK)!aW$=(lp$|$Y+hhaMEdfZVC>Snr0t30pWg*zPIb(eloo4yTPRs&`x*c'
    b'4;)TFxO>=Fe79sxcN(gZMkgR7-+%wj%f1`jJOSap6Ri7gK<lT_q)PX7*50hGSwFKz(nz+s3eq^H<9lH^ku<g4H9xn-9-ThHg<WU='
    b'yGWJERAnmi@8(~scAcd+8eGVn?{NV-T!0Q2u<3zf+}G~yI*wrpj=PQ@#^aIpZY0~f|LWyk$20avUyYy^DfP6kII=jsr~A7Ol1GOG'
    b'bt|dCj;4jTU5H>dH0||GYu9lB6xH}#Hg_FIcY53%-|g^^KJRymhz5Jnsyc!#akbd(fQ!|b>^>W!7Q0qxA2rI#Wm#p}WNBpnSMl(r'
    b'HyXO(h*ICt4b}8<U!Tj)=f0^MhOsW~f%k@Se#OJC=m?6{(=Qp<>^{HvWQwQxPA)5*GdFi~x8GH+>ztw)n3DwH!Z;>+1g&w-=h^gM'
    b'@4IFj8pF~UFwlP!cj4C=|11Y_l86fSbbmuGzwt)%I<JKM%cgS*bm2arq4Bn}LTvLC=m^Zr-;dqyaow|II6PbJvx@V;c-yo8>c#!o'
    b'?H<teGek`*EYoTWTE|cP9XVUw<mWlMbt$Q_&2wPZ*>E;$=^Avb>wbP|d|sj*(kHT`eR$Iz;iWwgX$|6V55%|!x_C<7xs$n(=bvXx'
    b'Hb5`G@kYPZl8Yjmd%L0QtaaCsmuv2ZK6qRgrBGS`Pk{9+Bfx149Ih)QolbFFPu|5&!NuM1^^UuxeXkMxvi9vWBx+srT${D0oUN$l'
    b'?Z}(oDQId>8pn6A1+Q;(Q%igkTi_!~A+Ks5Q3%z!cK?PITRd>~6j|KNu6;$OLB}|OCoj`eY|w|)h{HJQf`lY#mK<P4_E96BP3Cjv'
    b'Yvv@4Cdoe7^*0)FHAJay%GHPSP(yyQd9Hfthi+O0&9KdN)Xs<d-^)9$ug35<qjoQy78jy+p6>7VUqA50bmM=msGX-f!JUR`q|w=a'
    b'ml(Y%FP<-b^K@~|x|zfJo~<1d_1Pz{wzGC#9(>Sc$hw?$H*0Iw&+2@+^hRUtq_=l0Q*-U8W{kmius}XU$Qx_Nv%Knh?Rbs^tF_}9'
    b'C%$^^_>+GyUOS$o<4=5nOKZoIPWceOEk?rO+EKLX{DNmtuN{BeGw=(Z0n$$93u@h9?RcGb5ubHA>u%Q8te>Z~v+zb^?EtOv-r6yp'
    b'wPQMK#~#<t5F0#C5NRW9uXwRM3@u#7&|(uGx{j-r58!HLh3F7N>`$gOVrefUf7NZ|ufBjj6@>E;1ME-0i(W(idRk2v-WVc(O&9rV'
    b'JIG(?Ab(8<`3tv^zjz7xYY06EL*y@>kiRC+J<m4JuYvrXzA;4px-Rn9cQA{h^SNvC-adl1vMjV!jr>&)Ab+o+tt_oVTcNG&MYNSA'
    b'EQ77kR(686(#4yGf&7Kr$X{Ic0s=1gjj&Y5dAi$(J9`OpT4J|q`N1X3=}~^Z8c8n74;cFnES&u__o2{NsHmLpKJNv78;R!8?gO;@'
    b';0dR$Xur)I&;`cKuD>xvZTpS|G#yK4nvun0c0zgEFCI7tVc7j|qPE5Da}YM-q+{fdARLQ0@dYj+e^QRiPD3>k4p)#NRDigA4#L|J'
    b'Qe29VX5^0`B!L*5gZ5G5N{|&gJrvV<JIp<2p@cWnyJGp>5o#N{J{)v>IOzCr*zw^UEBC>ialbe2=%9(*Ig~vr5WWYj@1;9BV4-`C'
    b'JKY%FbEMQ4l#ZY7U}kLAm8=^lWHfeg5y=Y3&JA6};WkiMvUx*?0Y}lW*P3A^&-PlgZdqM52HdvS=Lq)LULO&JN4~gA_PRtRVl|Q<'
    b';<+SQdVM*^78_CStM=L~<k*&3Hl8qsqJz|wS$i7@Xq7dRMv~1{ASr`Mbyk6D-e_USer@8IRfW_%<`}JH4XI33rXv4tnS*q&1xs%X'
    b'P}`=<1=Hbz>2Sd|bB1}S-x{e23`-!Y5n#ApN`&tL>w6KY35@;GS0lJ(O0l4H{B(cULAsei!cmpf*p8;9w_SJFah+Yqb#@)!*>yN5'
    b'S$7E~>xcvX@=Y4D?qO=Y@%l{~(yhn-%L6Oq<4qdI6CDy(00}E_oV%#vmrHLnbOVS|+tCf*$r16*+W>bsTlt$PS$jswUXJS5NZ|3V'
    b'?P<-XSbjj+z7eAKDpFJ3+{qIrb`=?wak}boOYOpbdjVzayW{9Zq-KefR0EWjqFvZE<Nzm$2)Yf!cz?F?#v9FRgjrTyJiF@P*;NP6'
    b't~+>kb31dwv8qTM(T{d`wsLf*SfdfIA~ktY@0wP%NUJSS)qe7H2dSyEwq)(d`j9oCscSyItvgvdE}VFpI^~+5n<`hyb?Ps;W{r(&'
    b'_Q+n?107{AxiaS8umP6PBqDPsb0g2c#C})E*ZCW7^jjmew(abOF5DzEQQ6o**0y&;PUij50&w!~;WUPxAfRoYUjw^%J#WF?&RcMo'
    b'@)jH+@?0kaF>6mbTR6=d=v&u8R%HCO>*B9{A7|bC+*PYOAcfCJO~;EZR-DBNQuBymg(L2{7{^_b5Edi$?SpF|xn1V#361Tjx>t$h'
    b'p1v`_Z@Vsj+jr#WJNRwi!EbYN+s|k-$ys9++KiKPr%%XVxP&%4A^?wk!Aoef5>*J*NN#BHe1RLr%V;yn$!tH2pbqPMj&gQHtskJx'
    b'ULO1r<?KlRJ?XzE%YMekEWOc1ultBgYN5?UGsfUM74wdG@=~&Jr#8W`QY5dAuy581ovxvSHXtXSvTLEL#^Lx1wi-j<M5p;icG%b='
    b'AfZO_fEV$N{I9V^Kw8&W>CHF`%#;7R|K??jz{!iMdDh-dhhsqauWkRX#`24E1<Ff7%E&-MnPS0{g@{PWm1f49r<_htUV2H5?RZ?C'
    b'+GvPQY%_e<+J(b6s`HI(MmYC|9k-+DVU&CE^f1OqbL0GIM(Ly)fBoV)KD@=LxhGGfxJy*yf$Ej#`x%%~qe=}bb*9vkhF+GVVCRG%'
    b'zQd08Ve^zPcN7P7^pb-MaFuM_R5l448-MYlJq&O8+nVn$cu8?y1=W2|DUKbb2&EKDsg-gnB||<FUVihf`1O`XWm<g4lM3JU>{&ZU'
    b'P)03oX_RE00ggL<7-eRqQkF^l&C5C^S$7NmG={sNQ<AE1#NThm7D`R<g$?nA4Jl`z?Tid}4Gm2|qCj*q2g7%!D{tHRraXP-&&<L-'
    b'di={sp(`mYDJp3wf0e4bi{tFp-fi&66;kqD9<^(bgl}Z`8{b(ioJu71TH)0q(Wg=LaK%Zw+lh0fXLESI8r=(T-HY#qG3=$4XbMd+'
    b'gG$SBY|=H+;fHAQCRYau>-6foZv_QsojuZHx?Y3qWMPGGT<06x@fsxSj9SYJ7w#t$syb3blwk*LbmXzohxwN?F6UT`Dmy%u1r@H#'
    b'W7~|=hP_O5zi}t)2}@N<<6jbus-&@`sidO(-9j(*<#!8OJ3PzuU<a!dzUz4y*xid<6R{MmHr$GxgfZ}vUOL*9Wym${=%p_CQO>`d'
    b'aXH6gRP69r7gU%ok6m}~cFlXK@SEnOm;PX3M|$ZCdud7<OPWe5%HM77>&x#p`IKq!gZ1k>>sN(1LFXIS)J4TYaMUM$6?}?Y=N=Ui'
    b'll`4t6{l8J>_%%X=;{-{I#iTcKLMOaF_);;2dY<|`6vFPZu-I=da{{E`b5(&FUL{cd;Rbob~I3T_HT8#-9PH4xqa$aO+3m`KAQNV'
    b'LhbvDCp2{%uOjz|*_BhjD!c=gaz8qDZXcWE=t?=3aw{cO%I4HNYxZtifAa6z?ipVNEKE~NY-a~nhwQwg{@jo1hf!uL+!m{PrApda'
    b'gE$r6{Amohq(ONf4>;P92BjWm`x&*AWGT5)R;6@Kea)`C`&LlU(yWpm?DTgD-}USdcK1`)L>b9F!}=b=C5&+w;}S;E6Ya!eeInU?'
    b'UBqMbQmgLzJgiySit;qZmGiJJA}6}cSFHBEQqzv}cMV=B!f8Z`I+~Wpblu2{>fj~9H?sSUul!gYy}7v`yZ<H8s7e}3no26l-z`?B'
    b'zWi=MYlmm5kX+Ai&>=sx!5JMq*XB2}<2UF=x1noj>@bGBSvfb1GWKaTRf33frDsiC-)Uj2PJJ^UAdF!ytxiprJp4y*b?VOivB?Wr'
    b'{EhCMp2{(0_w=Mg%(SUby@;tk-0J1ed=sk{XtcNO;wiK6gjb7H6r8ao#V4BZwlAccb@Gn-tPXm6-J90DI(pR@W{Cej)476|wkJx>'
    b'ur9>;SF%Q%!{@Nxg}AwzY^nLBrkA?iSvC1x+r4qo5f$B98}<~nIqDtUu|lVrLP>2&T}cl;L-PjZI1Y3pQo55FAHIRkH`qCi=;k?M'
    b'A>L4(XmvO%%z9%LHUbMj4~I7h``E-IEO}J&q~t<5@4}OCOYgR2g9YV%j{&<L19m+I*Q_BbcZ;)I+wBKEe%d&AL|tvG8cVC|iZkAq'
    b'jd~NLwMj4GvT93_s=m3DQS_o~`yab4>-U`l5=x2XRqQpKXzgWr*L0Ts;8*GN2Ri#ByVa5H*Vde0qrul*Tl1{(Fzfv64;(POT5^Y('
    b'n#Kukgt1Fff6EkfeH$qCx762CLyM7QXC1iWm;39$b=QGAt%I72>ZX5a==AyW`$igL4kyf+E^aeDys0OZ7q_3*v+njx#OeuaDlcI?'
    b'k4Qs5M6Hf7o<L}5JapA+V^>SuqaeIEUhb;pdAn9Mg1t~<6bow20QH@ADi`+)Pw@;-D7JF$xwf@0aoe*u2DPnK7xk?=sBhIled`YD'
    b'+psW7zN(H4H*wmmD0~B_ZCDx3wi?6V#%bG&HMR|{JX6)!wijz`mzZBsjie@Zf;GK)y~Z{tE3)R9c?_pLu7+67wS}9uv{G%s6LSlv'
    b't@Db`E4ZlAO{=tN50ESubnF3kY74hLRX@PNiU)3M1uJ?jPGgKUw#0zeXyfbXY+h|Wc^buBpjmei(*5WAIoJI>1k#KqCQuU+({@oT'
    b'qI-uXy61aw=>B=sMY!3kHjH5=_*q*Z`+;${CT>^v31h$|Og0>-wnI!d#Je?5_zzLsh>0T7QFB98RnxD$`BwaTOQTFN7wl>jbg}%<'
    b'iL;7B){w7|@A7txQcSAsMA{03vSjEKr`C=?jbSe7RE?|llN=8y5cyD8wsQ6*YQK$3I_7)$t|qun^jvi6FV)!+Z_Vt7>$wcRq^P9f'
    b'm?Lq*rd@b<lEGjH84S?PV89Wgy_3O!w=vnAszX>=M>(lG6uDB)^^jX|$O*WN$yN_we6Q3XYN4V>7{ixOdBpA4+<+!$M9~w&Uw*U1'
    b'X^(RV)ByFWx~NyxMZM}S>Xma6H7E2u-t2urSn^>GfhusVs=##CSZz)Y!CkDFyoeP$BFRgv*m39Zo!RRqCv@>Qwv*SDN7Mt{ukPZ0'
    b'br<(*8n|DxjQefpN$A7uY)Qp21EYa!UVe9y8_~zc$u2fdcKv$U#l}e%Hcp+^BPTj2PGi`~YP1LR`4NeJ^(-lyIq_F<zp|P8KB5|$'
    b'`1#TEJ=|}ZD<MlADz&E6lLhR)A7Ii&7ojh^-}nx0lN05ralc}6H!lxZrtAHJ!dvP#?)OU1pg6CBYBfY{rp`fieuFRNR!ZuC4?m+e'
    b'$M24F8dSH7Q25SvGZ&!qO}m#+@Mz!x+^?Ffa8+QJROlmgS%VbA|MsUb{3Q)i1s+lj`WM8pNs>@XvXopYt5Q0R44L(J-wF!angs<K'
    b'T?{f3WH%#0bu$t~N3$$rzcVMKzrBt7Rn4wHbzXxg=UO1FP4R3m`>-n11H5(SQXxa}g4SAH<^o_he+@hHmrY)n;&1Fi?u+T3mQ<&r'
    b'dHBY3vl>+8$EHk&xgQ&_^5^^tbC{nlsW>3+^Xl}M-!0Ml^L&p!RvNlkY3Qz7==u$g;nUhmFF7?F;pBa|iBGGFtkq+lgDbf1R=mK|'
    b'>g3c)6sIxp(&}`DC3l1DQs0@sXz~IognnDoe1Y_rgZvNG&HvEd{116ro$gR)y4F8;+b*6e$TV=js>r)lMg5mhr}IdYzuk9}G8ZOU'
    b'Ci;*uaNQT;bR*WMG4v%m6$AIHn%#;=zf$H*l&jk>;C^9%`z>=^%1kMB%tjmLvOJfUaYQM~J67m4Q*}9CV3v&{ySG{~f1s0d($5|+'
    b'9c(GDve+5-s}?+_w?l3~nXQ0B+^>rDXX`u)EP2vFmYd?FXqMic<!`92$DljiO(|oi^Gz>PC`Mx!ala)}e+^HYutsaRUtJ)zO@(^Z'
    b'1GG_1r!DO7DxGQx_gkWmp2Gc>nNFtAtYbgVoS|?pujX1;*Ch3~BJ03UZPYO<=a|P;<}9?=L8%Y@bzr*d;N1PP=Aylw7nV++Gu*E}'
    b'oG`E8es$_^I;vjlx4n*0y%r`t0#naBT-cwZA2UEFYY)aw(8*6yq+1jn`1T6wcn05Oqqk^%)0;60<`M20A-$h)?|Hgbc(@J6;-Q=5'
    b're#b9E_sLxJd_U2l!s5#HRqv`Mmwe+nrSu9x+ZLT)&<VP6gUsFfCPH^Ni%M5e6nsqV?SyJIF-xm)WEZ=gZb=Kss;M|oWlmKm|D~)'
    b'XmN91ZA>>;c(r*#?;AZq5-)0cvFmCN-{$p2Z*OkzL{D}bC3;pb+VSN-$8ok1Uc0Nu*KWI=3F1y0-gtlgH+touofRssP(@yWx)m4K'
    b'H&Gp<^LShzQRc7zuP;W`?9HCUt99DKYVV^(V-1$Wtist#9X~t!m9dXlyTeD{Ta-8a?b4fT(WD~cxrdhPQ>AX#Ub(JqSY^HqaO7zQ'
    b'DGHN3^UJZ^yM8)cs1TTTnh{nx=%21;88pz;pPuBc$&YAD+zo7tyb&49de}z8B^_;Rq8ezTx~YkZrHSq^!Z;G?(;VWzD*k&_7w=Z|'
    b'R~K|Kc|B^Niz@1(J<T&{Bb+}!$vyoVcI4jIM}4dMQ`X0JMiE51+WM#m`lxU3!W@0{hY?2lnBpQSCX#Mq^<{n3H}z3p(8q-B(}%uI'
    b'`ew)1QzeztJx_`|rTTj1@0U6hZmnNjGvZU>UAhZ?+}pu}dpme!ZwLSCJNlsmk6#LFUH4GMbg6&BNgu;o!b;0IhaKy^a<o(JnDQ%?'
    b'pDgW`ZeX=V#1rY_{wddSDJq5JS_vw>p@whR_Pb-Pl4ARx=}{dRknJO^051Wy^JHLH*b`#{j4F!wtT9s+MJjGEv(i?#Ex)VU+VV0Z'
    b'Iy+A*SNpbvOUzR^ew!F4>8aH>K93FE+fO*%efon);i0opyRv1TUmw-b!!+Ot9gm$XB31{l>MYdm;dP80%1m*lG1Ep*^Z2$a?!#M4'
    b'!bR?3^S6`kxMj*(lF4KH?pbDZes#AxDVDm^&PU7h>(^WFRa-A>o~BRQwZl2ck{T)Ho0(Uo?zn;un`z9n#itd_$yj%M%+ykZC_4Uj'
    b'+K0q4Wi82gI&Jolgy(KX{;)5rM|6kK<Mk<>=I6U7b>GBC9C7>UlUDwTV&(H6PZ|+VKGdC@6_;wC=W6E}Ngr_X7j!4SbFao@M7G~L'
    b'Q;TU&<BYe?XzPHr_DzkzrbfsVJ?S{s;oiEX5p~z49%`T0hX5;nsEIXE6qVa4&NOD)Qk>+bHBprJsbk!${_SK<%ra#y$tZf;b|nKH'
    b'$>2#c?(~Uo%1U!8`BZVQ_0xqSED_b0@9<pH>B45dWIp71=J}BvVE6{M-)%@FNxPR<s~TCgN8UbV-*v~n8=?@q6t?ZVKG}EOvG1Hn'
    b'5?1z6PwacnWC<P*(U@tYr|b4z-?s1iwtd$N_FWgUu=Lcn@492(Del^}@1|ql&B?x-j(xW*`(DSOXZGEY^bJYhkQFsKvV7aVTe9!i'
    b'{Ox2{+%jb?$pF1=yOM#9Wbh;zclxAl-#x2R?a@2)7wY;es*I*m6_O6uQ^zJlcGi&A8=dFw@(k1c6xqGw8!fIUiQ29Ww?i8akJ)hO'
    b'*l<S_Vwb|U4TqBrhmH*gmJQd{t<TJcTavsbsR6AOy0>4d{WM;&5PNv)cm}I~JL!p7rmQ6yPm=4c*mLdZlIwVD-zjyc9lgl&!>+Z*'
    b'j<v^=wa1RN=S0V_x*Nr24pON*NYX&k6C|681(k49cV3aHz&+Xg?W8+unX;B-^4P8`89&gSd-+GD?zE#9d48@_D?aAWHFT%UN=u($'
    b'Q+GJgF|2Mc+C8*O-EkxhS5TCxMSAj=eMf%_Hv`OEC{c}|r@o^nE%l_OzChiV8sVFnM0p?fojAJc)V4bJywQjFQF+tKiIhNf+bX8k'
    b'#Os3MOk<{vp6*$bkhc`LXPdvBtO+br){;!R9~PbagV=$pizTqPDr=QD)V4#RB??`aLO(=dxQ8f|9eW4#z3xyboA&OQ|CT<%rglq~'
    b'y@P{xtBJkS6id<+<;s0^a<-OEF_9bEt>U$$iGFnb+ey3KGG#5vq_I_3yVX#;^+VW3-9ho>`KgX&jG2KA-BBmYs5_QXvwEsyh56AF'
    b'-BG%rIMbMEqbGG!cXX_1V4@#g|8~$F8-3Un%36}~BstTOj2?8g(Kq|Rm%7tF_viWPE()xj|D|Jvic)t>v+IdwRhP%Z{hf}{hmr1R'
    b'l7=BYF@*avwD!$HB@$O*z|74$B$`!|UQ{FaDUQqNEFGjL*F<y0yw5ReWgC3~wE{PjC4s@-8i4Gk#SEZ8yA;ri26JLN_yL&XdqO1~'
    b'W5cMS635~Zcc2n(A=PJm-Tf*d@%^C^8N>oz$zVq^?j#w1f+mO#G{N7zpc0o5TUfvl{1E;oDi}a640uehqxqd+2kkdp``rO}#dX`g'
    b'osaNG-s*?IEA1m?30`qs3fpBE{Hb7z@06qU50v?7hq#a66_+W_G-lf9$z0t0WNKM<!@m35_T4Yo_gu0#7cBN2`|gLJ8Pz??s>V_F'
    b'ErUcVNQ!NSog~Y?A1^)R#J(RvCo0o;f@sK__I;<Nf^Qsu+gA{RIc0sYkm?qZQJoSpM~L!Uh8$M_1knMD_}dp$`hta5R9=P(5_Ta7'
    b'q5=X4U2r1LG|%t^1v$Pk2IS~2?86Mxmh?k`V%4<aB{0QxDfCUfP?Zf=hcv6>EX)ItAv=W(m5>jjG1Ep*=5nA|-L&C~Ra~g%fSU%2'
    b'71<@Fvz)LQC{|4yp4Wr!+Hl>m;re95b;pJqmJPR6Lfy=Um%tL0X*|I&%xxQP$cEeIZ`a_ZIb|b2knY-WJ%GZuiyd;Wo$LglqPsAN'
    b'k-f8z**n{@cNwVRx)iqUojut*+p%|+W$$DKp|Mj4O$nYL8Z&M5WNt%f><L1125yuPni*wdFb8y@5;z2Nz++$z7=k&VYZ;+q8R29Z'
    b'p<@|2v78!y1(QUNBV0pe8Z&M5gtx&Q?gY3ff4c^A%qbg#Iehm*UJSt;{xL9zpMW_`mqObCbKnWg;W`)c;x-V-O`&@wT*GD>Gi`Js'
    b'FE0C8?iL^mn5Bh9HG-M?S&p>Sk(Rn#a<1Ad%{(K|dCja%<5MDSBh2!_xxmsmzmf~=ex@lLB_p@@EVJ^J<Q{s4Jarq-7K&D}W8gz>'
    b'7>An44feJ+=7yFl+(2%`XvhsK6>rt*T)XK<)s7l*QEfBU3+vQ>EYTJBy)c5Mi=zru^J;l@y_I{Tsp_Wm-e`JSk!_=1OFLaL_s9^B'
    b'vPeG4A~h`(w`rEVR#mT9*Yf9D*9LLAu0Pxu)!bLkFuAXOChoruFm{3a@@L}yE9l3oWWwuTV5WH7x;~(yE4sD*1#rUrGP)PU;6p%e'
    b'hro~7kJ+%JFJJ$IV^nWvCRn0**Jd)(Ipem!n^^a@sQPS{3ou%E0$3f-;TVdj#v4Ez8skkxIA*S7%z)82I-GiE`-`y#1#^wr2iR)&'
    b'L;jvST}>Gl*y`!{?-!6@XSU)Uwie?s5XF05j5ygGzclNtOzz^WHLFizn6<0MksRAKw;Imb1*>6~7^TYu!OQ9a4=}2&W-VIbhK1uO'
    b'U?>Xh_N@aWEK}_FGLof~<^z<{SCDqWvh~GM9NS88oC^4wRk_5)t4Sa0>p&C~?g9yx6syUbB|$mLlh6!7Stf&z-EevNIk<<Fy$14v'
    b'Y=oTp{UUPj>~+rIneaptgk~*I=gbqX{Z|z(Sg^7>cJDrBZ{vP#Y4&-mC@-k+%W}cx%Ds_xsxI?{1B?=#EE_pH-59UbY|r2=LVwz%'
    b'*OpmWTyL@LGyITc=JxySV8>OwJFpRN7aD<|w{TdRi7b}M^_k#9iXi6I1PutoJ+JGZ>AY?{Sh;XsS3lEvefxR$OcZq0db(j~Zy}~1'
    b'GhO6<DK7UTUO1nGgIxsgjwOX!UyfmNwoF#i*6t~beHHp00Ui8Nw{M#Js+xK|uQkn(s(HYn<N6vpj53y+138hKd1PDXS@M)UVj}K5'
    b'NX$idP|oki3>eQ@jrhPO=@=(NGnbg3HYDN^e_Utoo;e!J1SGe25hqTF@jw>>SFn4BJ_eL*6(^Jn@lIRzZ@AzFaJp~EcqqNwg#%++'
    b'n~ZS%VDT;W<$WzGyWFSadVdbM-Jc_H!fI9b>A0T%y~l{%&IgPd5fTu@&J`6-3ZqqMg>Yu!mYcH<Rh21necx24*4%SZrhnySQR?p='
    b'ykAj9_rq0DSFN6bX`J*va~oq!30bdq-Yj4q3~Xzg*-ei(aX6(iUEkXEzJ;ftQ>bcbV|R0rqdMa?Xbdd0=6lBEazYY*-*oiufd(XM'
    b'2vT4)#cpA*M1hudGa=d1byboB!~E=f?t&Gy=%-O``N&qGSex&Phlxr!mW0d$Zkl47FPxtatN`z(@-fU^&OI^>SU9_FtB<#a@PQ3n'
    b'aV!3gCF7<jJ1+UU%I9{x#z<p{7^9hY2#;T4kNNDiScs`|&bD^n>inMFBIg{l7Firq4=hhkP2#XT-TXvrrBHgxW8O5(?IvA^O>rzC'
    b'xE6K2(T~foMR%-}Mou})`+2L?oFmAJnQ{7qO)qlCd{PS<h|CBU?knA-Q`wkfj;TZbf#qRX))n_(S92cEapBx)91kS?X*6A;T0)+6'
    b'+A>T7c64G5!+@z33%n`9GzzSkvT-*jFqerF#<OJd9j_P1{I<qV`F)+Z;MVL>gIMA*#3^v$6tnr0n#Dt8Ew<MpJuX`J{VsOsH|7wY'
    b'RAtOuhVNLW*?Doo9mbL0@2Z4;V;&N;^sl_k3H^W>x6F&D*ZhySXLez(I{s@e&lMgpi<Ys9jzM1ASU=}kLi`sm&(eSQATKQ7act`I'
    b'ei@6yy?!=n|D<u$_Y3pVZ_JVEDJdJ)QR*~0cU@_H9LIjYkSP5IEO5faf9+*XaQ7~AuvEYVo*uQ|FU%C<zgPDrWL`xbYb7Il4Vi;f'
    b'abfpC`d40_D{uF4hjos(`?%o3zLWYI;N^XX(<LIHMgw|OM^IYmRT2)UFW<o)eghX~AmhJqc?OQDO}5fX&*DUwIm9SID1&1o9MGo|'
    b'ErB7#0w-Mj_v+r{*y{=^ya{J-(!1<mGq#7Z=6g^ox!^AEL5_K8P)o%!`G(avurOB>|FxIr$_c~Q=Oa#k5_Ld4yM-MlC1|<JJIqP~'
    b'Tk7?C-Fx%w6>`i{@+|nE-|a$>f!Xg9bi7Lt(Th9MI$t@dkg31Cay;96J9<`}ytRN44TX{dQdCrDwv~Lflp=FISIx6m(sAb8edmbE'
    b'TuBH@IcnFFfh02-s6PGj3Xhm-ge3q`@gy0u)z4g_6(gDj`8c9kGibIf38@o*fu)hQ!kfyaJReDUK9Z5=BUyPq{&aej%`Bf5t?q_a'
    b'N#@n;>C&bcQ7%!P(ik}?QOOFm*QZj+g67GXO;%I1f(FfaP!0@FGFOwSN{h>dJxCV4iXDSed^$8=jO~`F*Yt!8`u!uxNHTSD9^ZAq'
    b'6s2b#%8oJ%xlvA8%gl{3Db46mCjWygy4me--9nC({yB)RrLq0ZBiR|(N)A~yPIb68+Cmi&YdosUSsT~LFpo~k&Z{yRXALmdlC9M7'
    b'qgIa<UM;L1^HJp19N)%gavXjRj&IwZT*>LQKL^JFoa62nxKKp%?U2&=b||OzK@xfe0#_si|6iHjQKAl|u`G<$$fU0Hetfwn)1AT_'
    b'lxm8Tx=#ws?YnauN13|s7E-cP8UF9D(Z&g}pwalTMAzKkhGuf#-&~q+SeHk)hyQ{Pw^7?^YQ^hy|Nmn|ttHO$Dr1^Xk;$LpRO8XP'
    b'l@;rM-a6I(RaK5D87e^8Y~j`_N&j=$S+DHen=TaZXP;grQRNiez_Y&yZT5LxIF7lg=b*%^-NPb^{SGNO_Z+-NRt=Qo@VCjc3(@LD'
    b'PC1<AMLa>u3a5-=d82+PNdK5ly-ouYPCY@&3a4IYbyl8p!f3V$l%f62Bizz3t)}u6IV&7PrFoqaU?|ep_fP4U*?6|lkNF95mN*8I'
    b'SG&m%&BY%1e~M#h)Rbe-kh8+ESGxx$$K>!3>!?MqTRPCH72Y{x7kKw9VRD6wMtW9;vX}_kKc;t9fSG0-KSR!v-ht+2-KQkbHi@xG'
    b'=_4G2?I))kdxo49j(O|NV|C<95?AnlW}y?tHiWnGX07y9a^_tpHs{AG`&gyhlEfA4lSvmkLym1H62YqZd7T`+!ZD|L`K#kw`%s5<'
    b'PNH4mn1y+j)Mv;s3mj9MQDkxqha|3GFwDZ;<;F2^Zh>P@kYiUkrkGjfW@u`6G{!@g-#IzYyMKlpT;Z5z-eH+sT6G~*^D(hPCA?d>'
    b'QM?vZ`<R&FrUraT{Y;g6l{C<=kJnPKpMv{NS;xwO_CwR>;xz)CGK_ow&X>KPTOn!Zl|ny)bhlu!yfqw2*rB6iB0jOqY!3gb?!V7S'
    b'Vk2U<gMI|*OOimtLuic@3!*}$#<i(!ZE9MZKX>%+Lz39c!4!w}<4IqTgxt>7k`*Z)O~*wtQ{$B~W1;u&Gm^l~E15=?e>~|+l5kQz'
    b')^oKCm8)hhMb1!2Plko$UzCgWlGVTUM^0o#N>TzZ`mKhUyRs~nOW6sMTC*vds3JBfnzCBR^j(zGwnt9o^zl<!l9W}Bc~3E(o+Yv~'
    b'b{=R_mXr=?QW+Wzk4ef)p%(5qK6)xEl2U-YX#aRql{y!2M#`N*3bZ3l6pOzrpB|EwK{u7u$4_NNQd(HWyqD3F>yM;}o)pp3q#P-t'
    b'FaEB4dPq`kT0!e)n97o*jM7X=;beM1#2R|C#pTr-UCOkc9+8w1+ev>xQXf5)B}swdbqQ5Nld;#pi9jbsfJ8+ZYKl5ts%R+cr-vlv'
    b'<h)bu$4_NNQm>>ymZa=tdWI&IHe^NB!xU}9ib5rO4J>+kN>UPWei!@kQ(2Le)rNPE3zJJNLu!?~J|>4rQ2=GHLDhVENK)R<*VM;P'
    b'Wl2&NkXc22tcXA+1B)l533&R<HJ_f5)W#;iP*MG(r?Mm|hx)N@*7enT?(?2odAAx3x1Ju76oR<f8~H~}Wkpik-*NBD{p7k;#Z(5l'
    b'bX6@D_^z!K3-`cJ64p_Oii;?mVcixuRy}1|)!j7u6R7RIuiGT^C|^*3d|gthcd#hq^pgX$|Mu%b>NO6i*QM2q0pRkeug~}Ja(WXY'
    b'<02#of{{6Yi}d8mH)hgxpcd{Z#BGM@{kHWw!*sa8>o9B^b!Q30oRA*F1fOBG))@`VdjI1kVu%b&L|P)!QX^Vh{9XC<jFmM8aG`g='
    b'M^9zN$~s{rGjBr=rw3%rkQxOeO$w-=HWq(ZK0PF<IjZ$%n97o*csN+Ys+J|DoVC{I=?yyPr{$CrUdqef_Q@=o{o3Va_-w?7XmWRS'
    b'O3m26HO+6+(|q@^FwR<joHRe>p93bAgHvIzt}|~hY;m686}w~E+2Zz5;}(}0W+I!QV3Q#>!GhfUT*D2k{Nj-%d;bUqOH62d-(krM'
    b'7ZJ1sPb{%9`*+HcT5}Y$(=)HXt30qt@;iJKV;II5qN;CbniaW9NQ#IX!2XN#Glo*t=y0RxQy2l4>B~<#KBX&XL$$yR1uw(X^6q>p'
    b'LnT8Ys!iSBwl_3<KA18SuFp?tuI5m$E`3rYG9Tvdc$-c!f?r;cI~_!k8!X7z<#Cv+&2!DOqooPWZ)whRyX6)-)^N)I8C|QXd|*MU'
    b'hZdy1pzzlhq`AEy*9}G~?DK-ug<)AYG2~-57NnglNN6s|vPh-BX}tCuk;^9Ria|O{lu<PLmXScVktjIcFcODvXZyDiyiP{?0dt`r'
    b'Fc<nEbD?LDQd)$XVJ`G-bD<~ZqNFcBC3B(3Na*6p6i@v9TX)O_5M{P$F3M)9>65kr(HsL(aStynO%<;m_Fo<>%~wK6=};TGyfx{1'
    b'ws5WMZ)wg=?jdp4HMwUxz7D51*!C;c@x$L<mzEX$Jg-YTOfWVD?A|VvYOL3#WmpeUji49lGsTlH4s40~{G^H}{<^f`;D6Grq>Xz@'
    b'Ra3K|T9;+XS$~-Ob*rW;?%50LGN)A7;o0BDv%ihu?R~C!b`%8=&2MSWP40Q(Zrcg69UBG=8&-E51y<*?dJOl-x*YdlG8Do#OC6Z%'
    b'b&1>vWif(WrY}Eb{qpo#dcxfGaH%M4Z(U+Iu~nLtwXt2+$>_ScnmNE={bBCvRu=;k0^rN*5@=uBgWHF3u3HFOQDT{t)I5RHIO)IM'
    b';VUYVj;0apz{b386NB9HZ_6wxvN5Xowk35*zuS&-l--p4p#vx~?1`<qh`QVM#IbyZvppFXDlh~LF>8fHDtp4|iBm_Z)iQng$z>^0'
    b')H*-O;)!ohd{}cQ%}Sc*&L!av^WyY9@J08wBQ3f~i>B|PON(uGA-UpDSXP%2U3F3wtZ+rG(RPydV<>EIm(qC5sedk`2XHk4rx#r6'
    b'!Fle(dvC|KlWrkLei?eQ^n~=}=*g!9&>K6pO)=J!R;TYpv#6#$^aApSncltoupzv;xG!1?CfX3}>;gkx!Nf2(o99M*85Ez<44a&>'
    b'#5prq?~3E6RD4jZJD|G1v$?6e<J2)rp;=4GVU}VtmcZZrC%*2gW^^XYQa0lYcDHCP-BqmqORC})UeH}d+NK84n0?eZH_US*-F3xh'
    b'G{Yumkbc(<be9v8(v{w6)_JZT!`;+fJv_--idF4%rl$-vbCV~&?&@Z2EXz`#Je%~Zrm4Gz)pcH1eb(g#-PN>;%@B}hDnMQ?)SF>='
    b';WL_HlQZdUGw}H=D>kRA{ob--_gIagZtCth`eut#5V;scE(c+YZ`)6N-EBwTvMfzAeq;~v+oQ}lNE=ge%U;l3L#uccZL<_@L!I9Q'
    b'(p^=2Ml)=3MiS>nX9P}1c75nIZCTyeYu$yLhzzU8O^hr>sLFEsK>jWi-?pFlx(m(NXO<;&{9WkyyS$$7w&Iq*pu0e;7zUTC`>1hl'
    b'I?s)C*OZ?%_>tbhb5W*(a%A1e9CZa*Q5LMQ_jgZdZg@ho6d|>gsIyZ}7=AH%;%lsHp3t%cad-}Ktn*kq24X`=%?2%&zPHWQ<2sh#'
    b'-$uDv7EV)DUOT4?vZzLYq5c#-ujy>$$@V$YDPR0u`NY?s2z5Nk42Uw{l$ozEX!a0kOrNNZT=4;!xC>U%(`xg<!gs9VtN2ftKj!)8'
    b'*^qs7jc@ZW$nuQ_Z;_~K@fJGK6KKZO7Sd{7=a_<b(2Ss!+UVn~fMQD!;vJVdhyp9lcI>1Jtmv9LoLqnf&hvYWCiGraduiOgGkv_T'
    b'2s?tRenowkU-8wi=v%f3CS7`u(oatbhzAr;1A^oM;bvi}d~44ZK>+VH){BeZi{`yO9HQsx6MOmunrlk3JmOlvVA&P{#c(0P4V$)T'
    b'A2rV3=lMqq<l<=xs7zKlZi)><h_5#|>WSmn^$wsJ+q=4c74uF(Riiv(`P9(z0YMY@U%YrT0nMTpPgsDXwsG)>^Is7ar}WKxLuld?'
    b'd%U*v1oY(SDOn*+R!CpDHyk3wH;tbo#MJ}PGW7toOg{uI(~}FQBc$>=<Wt>-e6B)Lk8r{><Wm;V)pZbSA0e(g(6S8qG#$t%b^xB{'
    b'b~2D=ndw@y;33VziR4TPFukl<?k4O`-)d?f;BjJkhWRPOUy(k`PmZ4a4c#=&U`+<po?(xE0yn)1X;e2M2yIX)4?JszQp&(byV7ys'
    b'1fI3GAP9!Kdp!X`FngHiE|}LX^Q#5dHS}cZDFZ|ChF05V(7XimVh7CYJJ4N!+v0{W@H%+c7vRc1u<jLXt--t4fb3!crXB%x8~q9<'
    b'FxG1j1RhvbRVx8+1JrN=P%GhyEl8`JJn?lGJ0Ot^c(onCD|X<m`X&S+0#h%*N|89BhoDe%0)^TJ6x0@g<1r}I4s@4OkVjW~=U9Q^'
    b'dJKD0cik{BY^ZMhK4*F|^kgSbeBE`;&_R|ZHiMVua8+^_wks<S!(9ma?vxb3)V}Vz81&6xO{DBX(5Co|W;ld;o<rtG*eTwGAea#R'
    b'zNx$ZrYCHh6-`Rrb;L1GR>YI9>x*yOPh8!N(7i5fF+zVEy6c;11+VesZ3u$6P}#y1*E?cR*&@IYOW>g?YN7z0N<G;Q-vPyC(4!t)'
    b'7jgpWH3Wf|<&I|v=uOD&I0!E28cx!6jx3<0dh*2AUD*LRWe6&EAh*5)xwW?;2v-8!NAR&7LT;e~9*V->b>(LRu;M6$ZCN2~bAq_S'
    b'13+864YYL=pe+)-(-yGNH-d<cpZFT9nkTd@K{YssSXNxL4?$2J;G~}dC+%av$r^%SSb#xQjd2$+XeNNc46!tHm2JrOY0@cE{9XCP'
    b'*B>(h4C)SGu#7dnogl$)Cy4J+uI2%m*h_#|ByO1@Ahre-mf&N5f)~!9$$khq?1M4=V_?klMVxI$(2np`C?J?b(?tk^WyRT4wfkAt'
    b'<)f~~aNiw*U|F%Ps}O_;g1iX;mCMr4Pgv+d`YZ!=J;5Hu4O;{qIGrMBY8wD*PvECA8vb^IY#%|Q>b8EtrKG3~1czZ#6vU*c4EVGS'
    b'kmw9xu7?m(7y=ZL#T#2eNcC+9f@LLiw=5q{EML|ayj(8NhGg&W3_-9VW&1lr5P0z6Ie56oYei3*o-929Jz)X#<=YwT?915>xen0W'
    b'S5^g2Kul~#;CL|T+Lv{gl7Qd<fgY7HmlaeP3K+Gl%9xkm=3giw*m43xRvj3!?Z8#VBP-uec0ETr=nHVTz3lUNmd&ik(6{Zbznxs_'
    b'C$_TWm^uNdOHj3GKJnLYJC0VurlF%_^_j(;&MdCud;14`S$`=3)seOH!vs_x6HrUoG&I1{1s6`xcGt0p87%DvP({H?N|hB{nd9ff'
    b'6k5%LX!{9B*Ac|iT?Q)NEm;7Qk_AWlpaCX71B;JO+?5HPk_9D*Sam?e`UDvs!HWG&=y$C-SIQccu-{Qx1E8`7C5TuRFyS+tIDgv)'
    b'7LVb?rpa5`yw3(!83b8DZs%OXLN_wxbi_3kx#qMiq3Q86ReVPCYw#s=wOwie4qb2(UE=hKZ1PUuj!MI&;*dZce_>c05~w(&i)TEb'
    b'(gP4m55#ZH>D&AZimZWZuIDTnH8?*43yVt8<#GMk&E>dKKenqJs#*2yxH#UjvR9v&j&j`1oC|GP)|Eq%;m`x1$Uf>xfHKeKw8+YD'
    b'Rpvwa#y~lA6JP^}Kyk@8!|U{P+P=;3dJ!m`4g{=&rHT=ChLvGKf9o;ec9w^^dA$YA>a9JF<)=cP^cgmv_*qHqto^K^x|79cPNv*c'
    b'K|(lO>m2p)e&(FL08#|H^nnB`?5tlKL5kV9=Szuf(lr_Ka$K2b-Q;K*(GD&QffeMgU4393>7g1!K4L3ik|$${Z?FJHtX+M$oi7Lz'
    b'TbAjwBy}LE16ge#OLu(YuT1Dze?yeDt-r16{KDaiCw<c1A$S!uYR$QlFKEfi!7yJCBAmj-Ko<}g8&Z?B{aa{!n>mB!8x7uC;ypHb'
    b'i_Pj;&<uNDbM<k7YuVLD(m)(?4T)=*XGXko#b-3XCSQPlS9bVPdvkd5=CI?<x!W}`AOta&bq;COy5Vl%X*ckB{&{|pkDh$p@>^B>'
    b'9nHVVTco!~*{Y5ObZP@hAOv0;v^e^{Eoax2A>7peGl14_?;G_R!)}h@JK{?|D2T#>rizxaujNQeZY2vgb%ky4ux&$<uJ{fQee<Fe'
    b'Sdi6Y>ITM&m8<K(lWzLKI@m{znx5a3r2VS+jAq#2OkO9xvvc{=&gD-#mv8P|$kM=LdKLy9yuiIcHzqK7hkGst4CD@WB@W~n=9xvF'
    b'$~{n(|FXr)FcJpvZpUgMt44)B@I<m|%86<W`9RtmHUp7)W$(O*5|NjENo2upu^PcVmiC4$Xlu=PSmaj<StA9ikpRI+;9sPmAO`R&'
    b')3?RY$f=>#iYRMY2s~V3_`^)`X6g{eFy`9oM+*023XgVHzl`Y@KA!)u2uyoziqB|<P0ncIoFA-rb-VH?vdRJ2O7qms^b2ej11NP@'
    b'lEx~ML`s)ON|*0H@pV@>edH`l)l9#@16bQ1W-4!{4q*iTuIjELZPSDFi+$8MH=E~1x(mf;G{YumEOAZ`bl2QW(MA@G7%IIpkECeh'
    b'Bu0wVuL}b}_~Kq=Sf_!STkzm+bvH(elNjldW0IZ}JsEnk^aS*TH&%Q*Mw(ZEZbl2R1J6cQ{PUP_g_q)=ND)gM#y^qbpFW;S_qoxE'
    b'cg1Hk!zO3a+ji)k+S}eKC(;RrNHQ`bo#zz~6YtcL)&j#jh1<!|$f~j1U-59;KZS{ZnmJ}ke}Vi{ptTQV8Gx(+-11MM<DWXBtnHuL'
    b'j(-X)|FqWAEB>jaH3~!j6v#jId2YoyRFt1KIO2(8BfpdbsXeZA4qO&0&lVr)X@pIvX{onB+KQKZ8ey{<@72AXSNT@Nq<=ikSKnOe'
    b'ZsHA<97B3?6kieaB<V@flfJRiT{9|MYCaCV)+gh#*on*L$PvaO0cXooSFFVYAh)F0vpRho<#`2Yi3Iq?A<z;DXeoDi7R@)$r?5+='
    b'{e6>nis<NfPjI|$@*PRK)cm<YjV5YZl5~f3{E|Mwl3QsP918@B2iZF|2vi(AST_NIB7rO&0|e@BgFxK`1bU<|%MR(uXL-h_6kBt*'
    b'`c}CP2sEz>*MWh$4#d+jJ6D;CUz(9NQ}f(BqFZtZt#<?jbqV@-QMcf>Zs9V0`AO50&GMwrpm@5YTX=3Rf2=C1B^c~g73~6vR0k!h'
    b'y9iKy^GfkteR6!Is0*-~tZ1>rE5%&S^-jxm=(Jof!ANcj#_~78Z?fW|xpXO30-{DJT0<yWo9A`{ag@L}F$BYy4({EYU<l@fdpF&{'
    b'tiFBqbq!`}=pZ|SnIgeVJ#o(v;J}pgs)DtBa9SS64Z&$}>lg>DY;#>fw(KLVuG>(%a#b7BKFi2L;e@8}HUzI1t^rmawwQwLdi-iZ'
    b'u3GRpSpezySuxNA9F$-%)q%>H4h+uR47Nom-31t&Ax@Yf49-@tAxn)rGJMC9HLw%V5e%Ag0W&KcD`1<wd7TKXyzhDh9O^D;C}3I{'
    b'TK7gUy73cVcd?UQ<1*B53b{MV%-uXDLacsx9ZrXXrd<1|CpevGfapX4q8kCM+@L)du$rLj3X<k;UMB)GyZXFWjkBwPLSzB7cy+Jx'
    b'tmB`q#?TM$R(G?jVUk^4a?H`b<!Fy8!ECC4wWTL>W5xF%T^ZVFI^av_00-gb;T<jo^h)rhAA0#IpqGJzj*_4<aL|#(b)9RM44ZR9'
    b'up8XGWZ;Cy>gz=Dh<A#U@EB0|2^rxr9<1*Sn39je-PCQkn_lKv0Vo?n;A8=Y<F5Dspc}*8R0r;6I&e30`#Mox@K2Glq%l?S?84pb'
    b'3GSvEa5pspxxo<RW^S%?PTfp6!Q|kPb*_e<DN<k$L!0!A>s;OT29a6AvUi!NZwBUZ(%<LEF;hU(R^WpAMs)^)(+!}3VxZUh!FHtq'
    b'yf+5p*$!w4tBXY4f!rGwBt@KIau;AsSc2xdR>)9%EW?;G<k2+%O^0uXP_Gfp0Uo^!hK`?z1WRj6&~)TwS@O~q?9AM}Ktxu5ne!zN'
    b'HlvZH9mqgHy8s5NEvLN=XtWbRV@aQ;Cqqw#JTttgc;eeB+tG4Il=%+4Np&>qKA;g;jsL_0P`<Nf&7gdyfTR5wD4&=D`P%f2fpfMA'
    b'q0=`sD{985wurJ8;Zki8*nV0-xY~IA%xM$d$oQhSzuCTx%DMgh_RaP`_C-Fv9LtT&jY+TN^}6=++uN_@XW|uLc;o%`-{_SC6)v2H'
    b'_n?4-d(cd@{#c?b?t2M%h5J$I^w8KQ_bRm{Oy#yylepw`Y5F_+OovO2&cdX_<wub2TBIK(vB~P%Iw17GxS|4Kv(xsG7IwnRCG0@L'
    b'3p^x=?KmqZlK2SHS0o|PNQNY2vsF!=kfhL-q%fkSFruU^P)WI@l7f*k^m2bfGDaf0iDZ6;sjNuKNbeYuQitkNEhCUZJ&MYxDJtEi'
    b'2z#TbbeE#qO)8XIdqh&oirE_a8K$x%DX%0;Qf7F(S7e|S!9x_~x2VEw8=Btn=^06BA#f_GkDtnlq^wcMlGGSLp$Lki$k9}E)KOHS'
    b'MbS}5(E&#-K`s_0wH<S&lKS|mtVjxk0hXl3W!V)S2^1BdR)on{RM$k&)~qNzq?QV~uSsg#sKiuKA3v2PNm(ygl5)dvup%c&(T1$3'
    b'6tp7ONYNEt{q&HetZ`FGef(6GB;~=e&O>5i+&xXe6WN}Of+v;qbl?#2jqvo0q^uBrdOrI2sjNr}x5dellpGp&O_y7m(AJvVBu!{*'
    b'O&1HA94j62Jf4vhC^wbV$4_NNQcf7&ni>PGHC0K~ba|uc@<ta&cuiAQ#1Q@1KJ~hpm`dv7r?Mm|>lHH^1jFfBA{NLL08Pr0`T<Q3'
    b'iZ>pL4w=_w;6ilhqo=YWDZe=^EJ@)oTUC>zswn`Y$#v2cK-T0$)lUye%4#u{)W=U{NmAYlmZaRoWFRRR64{Pa(vd-N#ot-_>?!Mq'
    b'&dsgg$4_NJQs(8GFeGIr4wI(Pm!_61nnGlnTqjMCBwaLze$MxEM$e*2Kf_d(B;~ARNlH#y&<koepI~2x0%(R@CqtFb41veYwHjz+'
    b'Np0MlO6udMvLdN%B*(nnvp>`Ap7GY(h1)&zGu`fOiXkoYj5G@Vr=wm9nWW=79mmrFFdh1ySr=Ap{8=~?{b<rx)`9X)GX1sDQCw7)'
    b'l)Ac{gwwwdNn+d47yPpyP5O!?w6dHvVTaQx+DNBXps8tJ_upqEu^Cu1k;F%kz9b1m!;l0{fZdeHk&+Tp|C9uyPSE89_k2nc&dts&'
    b'A3^$xBwqJdEbPI!W=E<)kZKmBiUp}kLHa&b$#^JsW?uo}DfZyUlfEPgCo~ItAcjY*6pBr5d2-4n)gzHqWkOOrv`|CjA(=RDr>KLE'
    b'oWzQBtY-OBvf2EtbV~$*BP0PUB!MWB+al@WUeX3CL({NFWTdwVPG$7*Q(2OfL*6>lL&G2mASNj&E6ItGbV)DCk&y&bmrGr*)+A+w'
    b'gsG%Hekv=H0;9S3PxzTmh}KA4IU(Ag>Vyc}v6gu=Jp>&QSaP|e#+bJrVBv=O8In3nu;LtQ2do&B8V1<XMM4UsxfGm9p_$Xa&sda~'
    b'TR)9C{dm$>EC`}gtP|ZhfR>IyGXASN$E5u4Lz0-|Ge3g#6-hWA9utO3H<yY@1vsdsY$^?L`u7=0fSlgJe+21ElCZ2h_gO95bnwIj'
    b'1Uo~t{psI_B(W{>>51;glfEPg=Q(&vKb%fJkot#qSiosS?>Umzc33a3Md}JC3x6ul5L|z6{dwHkn)|BURpZnDmEQQ}AD_Pc?M46l'
    b'e}4M6fBgRb*T4Slw@<%*{^O5te|`J&(?9<8?f2h)ef#6@-~RmL_y6&?_kVo*^vgdLQXIYY^^ZUQ?bEmT(*Go3|MKbUxA#Ab54Mj!'
    b'|JS$ozqXIIql$M0uI-n<{`P6(`indZpWnWq5pVVtRr{hop~SCmpEve?5ude__$J=q6MFHc-rnE9zQ2o?wA81s%8Ko8fBC0M{eJoU'
    b'zESwzA!OUVjcO9&Klyk4S$_R&^k>+l_5KO`C-wH_)m;0_``676cVCTrT@+aH{?)*{M5n)gabG`4rQeM_6Y~D$w{Nc>{a@=&dw=!D'
    b'6ZpI-bIM;FDg4IPIUe*0TJ+qCyl7!2^9=J}QpDmRj)Bk%IXO>Jw8A%F2O=-m(wJ~ZYU`&Lf2_`Q6DEWoW*v{O6Jw@a*!BlAT~>?&'
    b'V^c1?ewd{ToThbUT^bo{zbsdTDB_L1dJy}VdxpEFGWw|sm8KdzIp@$%q~gHJspDjBvB6&|&ZA>+ykD5d$Fe+%%6}vVs9f5j&wxrh'
    b'UJSUZ9SxF1CaEIEHESZqzdSPOdes5l%3N>PWJ~n;W*sJfv)<U1nrjJrHLACks;#{uUYVng-k<5U-(1G2Udx*-=M@_ihxe;1Rn(iS'
    b'`xac|I9U;yCF8$}#8!%2_mm8eoo9Vvp2W@aMKX45T@^dhm6jM7xYu=9U-URsZFea5<C{IpB&$3dREAw&n0LNXQbWV8<7|9<&y!&n'
    b'hmm53<Dp&K7Jy`WK&<u&g*C`(DLd8Ck~n3jLCAjp$@4*q5!S0Q9q(ZEP&rK&QYD@+N^7=0*!r=>QfL;uM0iv<FcFUJ2nTPqGmxRM'
    b'<OSha5)RHapOad3WJ{|NU@2wSF)QM>zbG%UB^wrT+rYil#GZ}Zt?l7d+wru$Nka8X%JPz_#^gydvRMH<dBXD0_Ne5CVr=!tnWzg*'
    b'X^-dtIj|-wHl=;J?%A4{VwBcw6@Bjy+nqcdpvw7kx<4E@JblTUO2W42p*2mtA9Qq70-7T60ZyZ-X6KB^y_tPA4yX22-u8%2g=8Bl'
    b'pBJv6sg+CksPf${<#b3rngDluCjOGhZ2^rLc{x5W+Unp+N8hgLEz<@FlG9OnPElZADZRYJ0U)IpL#3BlZ3$L%Ui?sijyguKGIHjo'
    b'(J%E*bxf_I?{&x2+MB+Cx)3yx1csNXWB1rM00va_$d<M+^7qhTi@VJhe~B$XY;g}P40EU$ELn}-MKyw&8cJ2{BceciwG3suMr__$'
    b'bVo9pQSb3M6LX<`wWOQ?nHo-a%!G+CC0!hYHM!=x>AL4Vv#xwAJC$!Gx6bQ<18`}{W*i<2Bb^W<orVl$u6Jv+IgJ+U-HyBfBj%-!'
    b'c#Bn>7wc5H^Ag3zVm+E2-*bFU4&G6@;r24cOQO{z3>fZ#n3w0t;nU4%mM%nYPReaN%FQ_lL8aXK5(f+^w;C$9j*6V$w4~fhxt=jQ'
    b'%+D|nda}9an~n(u`o0~kF*n;A%1foQC4unduynSh(%EejYQjb`@)wMdiWfyQ%y_=*2&U~8=c$;EVBof3@RDE*2?mCONy|S+(F{5H'
    b'W**-+!ua`>v*DF;E?k|X5d1_4?G4s)Z#9b%<Ru}b)1@7rLoA&`+Cp&i)d5DZR)=MpE#DN3ZJMn-727deoEq}AV6K=gOJ>Us&6bU3'
    b'%M?dsLkBP03<#LhagbNXyzEwY<gsu5YNo2^U5Z=xiZawezrbTh+pl=Q6|j{(gxfJuScr)NX$nwG6gn|cXdcwF&kP;O;O!F}UW$nV'
    b'Nd|{8QH(KBQ@DnPTo7o+MDu9?PBBsJ#6&&k5~Fer{iSORpwn!;#_Vw5b<Ovhl_l3O_ZGCtH5~7bfOEu=W!@#Zj)8!Q5w;y8j5iI0'
    b'y(9!naY~zoaKm7l(@|L5HW2d&vMu&_-!OPb1JT_uP62?U!F0E0;x8=^OEYo9latRT?i3DaH=3anRZ)8Nj`_>{Rmq&S3~*&|&4U{<'
    b'cFcbMUU$s?-S{kC3if1J8xDg#NWq?#*~hT?jlEGPd01Iw?F79;bh`&`ITh###@!Z-za$tS!MLGdk}$9kj4MW&?MB<8obN`Cg~qZS'
    b'A-K+(1p2=16gY;HcsvrgOVJ`nVQn{z7CDL*wS?fN2@#tRE+#4$6XKaI)e%hFY~`uwj$rI<!N4WKXcCMa3MQGYe2BK>^thJUs#nLh'
    b'gD<QO_oxuuL<rasg1_mj`Ab(Nj^g5OcvX_%w>=@?e06{{%sdO8*=hr_eA8^@src?$M%@<76|?2ZY?W}-@ZUUZVJd3uP1o~;XKpyr'
    b'Wycp&^nUS8$v{&wGSvfXN=C78jO9$!B^;xoTIFhpV^oA=w1pFGwJAnv&GzU-YZe@_<<9B^MI2j7l(>*)WFK9ScCsK%XF<YE_^Q7Y'
    b'crO(ghL#eu;+7!=8l|J;l~Svli@ZEPwIRZZD%F7q^OlyqwY20TOKX1XB#~9fT=6=g&oZ}+Qfi*L^-$_u#R;XPWpV<aNF}Q|VT4-X'
    b'#Py%XIVZN&$!r#8o=7dMIboexXzq3Wr`?<r+md8)f`eHyb55Y0rwem_+Rr(G#xptLc&2mAiEZy$;DqBg+8*=5GaG+#ZtABwzeY=G'
    b'7Fw!td=)w6g_Z)CP0-X6rmN<~_U1y<GLBE7=DbkOKGqP9VZ3Tyn1!}ryqgF;=Y;{o;sr3=SwH6mEHvH%-YwOf7hv@5ykE7~JbF2J'
    b'SUA*3u50^l7EcZ}@?dHmhZ>s>b*2hC4mEOMT-9k6FS*pm4t9N)8ly{%g-eZkd;x>i1&j*uaR!%dhs(bCtNDA^<g#PoujPTu?gA#_'
    b'*qcraxa=Yz2#YHij3INCZV68FwH22gYr#TsvtDx9HRCRsD%ZTcZ1?M1+)j!y+yyR|-TrXMWf$jw1(#hhN^8DYaoMxhDm0;Os*^sR'
    b'sVd`(M=A_=qbkO*7r5-HBj%_?grXu5ScHUK4BMy_wLHz&pW<7B#bwutakZjqB~`6-^>#<Y#VxQHLtWxBb&x2sEy92E^v+k*m|Ia%'
    b'eXg~AitlQwrmd-(cIYYSo3gRf_@kc39~BEVaooydlh>PJ<5PRF6N3~LZmiqO`sQ{wzhm4O^i<WQvYys*MW`Zm@rkIkY=!D7ov;$@'
    b'cc|^uCTA`Iv+;x3TIzDNEcAtrd#%}br0`$ClFj{p6vi$zin_j<aK~JSHj_5AHQWgdIj!^aGw{yOhM9mFmYs|N0T(*gha{Of4<*8s'
    b'hkUXE_X4)v#mWy$9NY{Bi-UNBgLcPb2NGdd0J9L&-3;5DgLs33xV!v*cU8^qO8JGz_sbz>m4#*`8|>bJ)uA%8-~EkHOW>uA^Oy#j'
    b'Y25D)S#}qw-PbSfoK$VW)*LjR$3e{|6(fn^W;C6L=h4DfsnjV4^$o%9%?)>>qT+fM3o%syg%6b`UpV3J21f6JKoxy&j3=E14sJdH'
    b'qwM%9St@REDhf8Bg%>!8md8QQ61LmXT7KssMw<w`KH|bXA38PX;T^)<zQLK8d|-A{qgodWH5Z*jR$+DqDkf$p?R}}^MZViN0G*ul'
    b'F%P}PY0-5)Sz$H1=yL5%oL?F`<sb^lD{X)Mf+Fl6dSAW4Z3yCb39LEfpA&A*KQ2)!9;R^*QepHH=lX}zJk=OrzF6G8IAGs<#g2#c'
    b'arwxFJ2<DNt#$5@6^O!Jw08ejq{ID~g9?$=ERS<8*-dlkksY@{+(+^$e`m}=ZD866k55(z-nxBT3+wmA$N5fzM({Xz-T60h*9dDi'
    b'@G_{4YG1k495guR;2p9=B+QUKgawa!`#By5k!h~Y{=Xq+=Jur$Jn97<1Tp6zpDe8*9^L(}kHMo}&_Q6GNjNti!C5d7V&`Ztj_2b!'
    b'2XT5PxkpxrGU#|hF}sVfpo8dn9ArS<;#qi4@Q$~Bekb{*i}O>Rb1>&1pRADQ=HnUJ#8|`pREIpA2j^A_cfT3;X}WzE_R$C}a?txZ'
    b'2l-^7PFZ?l52)Kk4mx4+p?0ZrVTX!Xd*QISNNkMGxCL*<O9hNpsH<d!tkh5%Ns^mC_hy`Qyrwu@#~-2><21xDrrl$#^Ye&T7N&Ku'
    b'xn$YhposW{yB0#q5FT@II|{Hk$jAcPiIve+6*0%i?;D_9h*EFse$GKYS?RJ`L=zKsmpPWl8N=hCV+cD$^i|wFAQEeKj^ctp<E@<Y'
    b'&@oPR>5^9OZh?+_NjP>cSVGG>l}Of&>>l<l{6e#bHGPbF$%V7ApW~$@^RgIsVnWz5lyigVC%$%>1x})HOiuDHCwwG0ToHxd<YEsF'
    b'`vvdNqg$!9%_l8giTP-<L##n9+?=>=VKX_2%tNW!i44~jW;f@-C@t(R+pr6K<P)~%+QefN?(5sFSx4^#v*!yVjUk#H8+~lCpObAk'
    b'63o3ED}=S*r8054!2^nZnOH-9$6-&o=q0mZxa1)Tca9-NUsXgHiQPVmIUl7L3w-307B;@UBHq3M+L+@oN1JYL7*`*8MOsWuW>@k2'
    b'XLtMP_9dj|oYV>yILRjs;~7xz{~eC0`-R1vlf1^ove|)bMes<bNXD3=+x7AFiJo)POdAv5Bh5vukEW<t{A|w2Z6FpW6{ko79T7qW'
    b'tgxno0|#^8#|rD+Lfuv_VS8AP&<^2%+A-cW7r{Cv7wru$?zbsBslmmND-j7Rwmo!#i<ZqrzprQ!LnJl^Jm>zSN3WS&<X&ckE1*!1'
    b'B>)t{-VJjuI&j~mhHxM(c#0z4w}cD`y_5sBxnn$C)U5N2K3oXNxNt(mY<jM?QY<u$<P&D%<u}B&tak(M=f30Sj)7)!k#}IgxGiFY'
    b'7s%+5FWlK%xoz_cT;via4#!qc7rS=OMP4)YW99PeT=eni6{0)A(VctXQsIg&BAbgk`i~)itRgzm&$+n$6|?@ZU;-y~6uOP)8Idra'
    b'b1oX;7HaZx36s%mr(FeOg*iFrq5;R`BJYAj#<Pov3r9p;&dO;}TC-Bwm`j+9Ee~Y8i#9QgvY?CHp1PbW)H<F6ZM^Ex(am+i<C$|2'
    b'a77ongzX5#cquO9y}?V&YR<(?g_&IBL9cYYv`lfvupydun7-zsli#Pxb|6g0*jTvJH#=8ds#-PXqC@?|Do+Qu%*Q({h{!~<KkJ3K'
    b'g!Bt>TRvefR(lLPwB3WCyV$2(+*~ln<f3I<od^7bj(0GUZlqNkgjI1-38xph$R*6gO6~ipFP>#yqMqADDGgT_9ea1d{XQm~TtfA('
    b'y;9?xi%PEOqGRtaDIhP4OE$OQb#E>hPZxo8L~t=nz{V>R7tew|mH!`eaeHsdMLuCJ-W`PFl!-A%yWr`(ifuBvXc*yT8<7z<;v#G$'
    b'9F{yCWt>~!BA2j`caic}R17<<csiR4#??h+L5eV<v|U^<Hs15Q73{lJpjNbzOIm<Y>UfedQPfL_vCR#0npu;V1I|)0O^HMu4_bRv'
    b'V$Mgj^Gck2!jOQ`0fDR{l5t^GJL#ER)XY$xkNb>|!cWfb0vDY(3tZ$9<|1;($Ga?_{{Nhd-Wnzsff<Af(5$@}cr@tY`eVMPU%8$O'
    b'T;vi4F@UUNE`be*iG>xtxnW#g^em{G+x=|V-_Q0@E}a6kgcV)n5*GFrh*9r+b1*-@yh`dZt1&BvYZeX%5U<&E$V!XmXyq15E5A~s'
    b'm`_>=Hie8`UEq^(&Pi=OlarQd$U}@#$Cx7!K6HVP+e{buXxUqzj;9wL?^DB(b#5D#@s`O&$8sxdM3qT8B80`W#6^qZyHw0J(JDer'
    b'd9ZPR38(6XRlU9V!>UM!*lf5U!d(|#Tttv6kc_#A!Y)+P<r1bTZ#QJ$s|XofSkVZU$wk8gvO)~b>xhrYu>QHXqn!~8T;vj_34kEu'
    b'0m1YR1vMAF;OZhW%s50OWAeZ;lD?bsITt;y=pvUeh$xeARFyHlvrs*7ziMDr%;QuJN?Z&`#stK)DbhIQqLFf5TaZr}=+xjk++vAn'
    b'cow)QQ82lv*<1|wsV4UM3$a?W!bLT$N^*xVi18g0gLVPFp;ox41y>h=&Bd^ERJ^#;5mUCnMeSB}5!hVxF$&>hHl<kHqqQ+yUG!`&'
    b'y69BM=zoh~&gWdTazz)pgkdz;BJ$70`n(HVw8*W?t(e!pj!ch?|Ax@$e2+F@#X{9?E@2SeR}+cyJ7*U%QaArX3MLnM*BmnHppT&7'
    b'0IL>Dd$d7k7r1EITue6y>5?sk@aDHzn+wL(MQ+MT3PYLbJIV+joX5P)95K%$3@8J}#A+oWdK=Kn3%bZd%!f)<+!YNmt1<+l0=Rm`'
    b'>$Y>mJeRO=ndT#I9_Yf-FX^I@%zg!&Qu!Fc{4Q23QSk~h+zigKV|I?0=Mk1xbSMeuW1R?>YQN06$V1DAsyElS!f<j4?d^3e&?RD8'
    b'+5C2Y<Nb;*A`>Iws7?;V9GI~E&2O=`^>3No0R(g5q&AnqjEfi)TtOypo3vQy9l*PL@x)0RuQ7Z)56<nPu}Uzxs2PX;V75gRa)?5R'
    b'v_a0fXuVzFqGqmWjQ4;#mT-0PUUhzJu(@DdT?D4cRkVr;vExD&tcC0syIHFRE^_W(Am08ZLv13oO|N7TZ7!JS>Y``*i!vsMYKqrJ'
    b'2W`$p2P?YhnV4D|@2xZin_^{{ITyXM%uXSSWyH-cY8~^=4JCxG;B`O<vCv0^haGcKs2FecZQKkOD%;r?9Q23vTahuoEg~iv;^GN@'
    b'xS4ZNYWrQfv6yHTRa_t<*4OE#lGI$3o~w(FX~YvKOGHQlMqKFJ(*cDmy2$G9vmc~(Ue0-@wP1F1x$ZuM8dz{Bt!<gWE*DD$>Bw_T'
    b'2%iOCeftT&&^LzTxT!$g?I}7+>4S*PaJwzRXrpEOTB??=QC#V2mUQdV>y}xX3}aB-M!biO9*A18@>ZAy>1w8Q{Yim2Q^X=*WMj-#'
    b'#RQR1E_i;={PIwl(uK!V8-J8)*HQ+(vW9sR-97T#6UBH_rU*9Y<K<{j?%l_lOBq<XU);u5EfojWQIVzMwUiOvck1vJuv_Z(M1$I<'
    b'DW;m_D&EqEOpJxK>@+gFiK&NF92h2%sp7Si{ZcOw?nG79%>!7QTTBXwFxZsdmn!`%Rn6S&H3C!0_AwQQAEn}zlu=k%kg{b<+1;LK'
    b'!prG+|D>rXlFyY&rcwrO+?v<!rmf=sN2z!%Ww{VF<4;tdwkF<0gTs-4oS`a!jwY<rETopQvb_F}$ht~tsW`Gi6)Y96rM$g9l`?;#'
    b'rrMe~6UBHqhln_o@y0|HH>2}RD&TgCM%GnNOU0345}7JqOW8~_`R`2BR$CKiq6r!oyKuw?12)Ew!s%>bEpMbSrHqfMxcgBmUP~FI'
    b'T97h#qHyY^=2%86l;0A2*jGoX=RQgcwR*QBBeU1JV}^pxD(+YiV3vy4QbsGMQsz$-s;$W}V_rZtdvv_#RuQEeN=46WrGR7NfE+U<'
    b'bXIZ4Fo{eRucho3Pzd~qVzo7KChB6X3?E?vsg8-InEy)60`SH&r3{a$IQ}RVucYke`D}M4>Z+~DF=Jmjy<Wz6x{Vb-e5krIl`;zF'
    b'm{Rr+skmp|bFfsrma+u5AZ6}EeYG`tR!vkN6S!2Y_F&@0tfIzQbMFh4;>Er^J0w)AxM#+`7%E;%dD}atQsz#SI@8^pXh>p~u_nEW'
    b'CJZBhSg%yI-j0j_Oex#PR2+Vkiq}#$1{S1j*;015C+gy@eW>(@5h-V=q=#CmC~MI&^C~<uB-B!I|D#mAma<(yb@L}GPg|2`hH_I&'
    b'Ll-k>e9U}^2-CTgfmK(X+kO44;;{$&k5Tbj%BW_suR9Y}t!DGABcszP)|xKVb#cs?qX!UK^+q(a*#B9@8=dLDpNiK~cAyue%$=w{'
    b'Y)#yWrvAN}x=w_ymM&*n&!y~Hm8&(Y6+utM-H%f7O3GdcwIF5gM9pDq;!V`W5_y)2HriMwK~Nvv`TepJAX!qD%#hGo#U(5D#ZvKF'
    b'%F@WGl=%}i)z&0$)LHhie6fxH-^HefcBLbpb&8dzu9=M-S}HD?At8o}*HTu~EZI8~wbj-nSxH7B2KWTE*m2Y~(uUaFT*}+&gDGWr'
    b'OvUj>sdz1ABmIJuxf6wIYm%%WpNZIStAWxPB^@L65;E5rRt-nZY=F^Ham9i|u~fX4vbAnO%G`-!wKef38k|c<A$muB#bs)7IhQi9'
    b'diQBodyck>D;6AzrQ)@e!Q)iQ{E511Yf`K_d73&ssc583Op1b7muF#L-o|4}**>P?@S{|`ma?06556-|S8Yv-75nO`Gf*k0`OTwq'
    b'to#$rYH!k0asQ)Kyq5C3>d>8u`qS3rnb$HQY0Sm{RWWVH$K<lPl>PQ+EGcVtNT^nE&5C`oRQxDq5K_)#U)+h>3X;s5D8}OaE(UNz'
    b'm_CH}e1fsgr7Tf1rEDHjam~Vgu~fX4va)(X%7!UrS#3?475h40zA4HD4p(sVsK}-diYaA$OvT-gQt?{K+N%XAb0?~*tx2;1ZZ;kr'
    b'd`zN-DDj}u3l`g0UhK;-Lqca2H>}tfOT}v`Z^TTc%%7;LwkF<0Ejg5unr)^cl76kf>UL!Gf+=PFkct~tNQkB4wUhzHf|R)v)z#Ky'
    b'SOB+FoXEtoPnKG#LJR@TV_zPXXG$3!Q*r!JDqc(33BMp^?nF(sHSs2@V{qO_xOu9F9y$lE^}F*998=2vAr<GOe=}9Qmh!yA(VdCf'
    b'YHPC0AfJr28bUj^1fDb0U2Yl`c~#@!#l9>vBy?7B%Ys9(RJ@Y16mA~-;!hN+t%*C)5EMwQuPqg87pWrkT*}e_Q_A)+6^9?C;<c2O'
    b'f(0pCwv^rNiN+$d`-Da8-ke(b`dA%S&84iIWlGsSrsDobsdz1A4R%4w+==38YvKm^T<T%4PZ45;9T9;sdM;(7c(E^FhlFYs2PW=|'
    b'q2jfa=XFKyOw?6d6K|p-=4xS4pIyhxJ?xdTtfg#0Go@@EQgL9lO=qciEoCrzLCV~T`f6(eCcrHn8wCY@(p7q>$mr)%MxmHe#>Z6L'
    b'{U{Z$rHoE3NSQZLs36I_iRNn=8CxofcvCH7-)p;Kv7O<?zK|Ufs#P4BIgd*!Ui`}0Ty7)6n{wOtLcOI~(UVNS4Y2+0`zCDz{zch~'
    b'g4d_7-&6Hm^g}9v%pAcbl_-A2E^$TElVNcM*j#bdNVr5V#HURYSoAt3y){0$)$XiCue+sn+_YRcA#FKnxmpADu}7VnYU!9M5whDB'
    b'_EoRuacE>u^sGqok~!E|#Zn~om?G&VdKJ-YS@fER6p2%-VOf!ehNZ<7Lr*-eaQAtw?;Dn}LlX)-XqM5z!u<S5qf<kI9rI4e#{*gj'
    b't3vE;=%QPoSA1Mv9|rk|I;iib3PVe)z|8x9aV6_+O%Njl#l^5%DC7(=Y#v&kO)GbA&b#15A<QG{Y=4w0*HT5CMIX2mJi>l03tE(F'
    b'w?Vw1PW>K3ncf9dJIL*i7*fSYRN4I~Rj#G##Vp#uo!}AX>mCb$Lo`g#ZZ1<x)q`SLVDX4DOI8^gmO59GeVOv973NOz2=0~41NQy9'
    b'9VNVENmoCj)Z7#thFaIsl>k%eawmBN^-5O1Qx!KB7mJUW*gMF_`tS=~PeCcg>m3UZsWpDkea?0ynfIXuwshUiN!DSY)O9|!PTNCe'
    b'bLnz>efvk$nv-(FRO?#0Mw^BHxV%Z$rLzUAM3j%MV!~-TlqtY?IB+YS+(8*;-AeU{THi~xxun*$bnQabB;F+PR5F{7sYs>JeJs11'
    b'lI7&mZMy<y#U%TXTEmZ0>sq=f)IvRYo^;QpvN;J;I;Jj%He(`=tRrmKE<`Q1QMq+0pHXZ7qtv>V?mSbBKS^~e6U5nmLP_iZ<_slP'
    b'b*zwQ*E(i_;%14-N7R~^Qo~Z~TDl%r^7FaUbvGwjO4r0}Q6EEcGM37o@4H&C@ySo9wPuCoS!!KL*T@BQ40n=eaPBjQdJ`oaio4A%'
    b'^LFgh%-i&5)Y|<hwXUVR5wdW5$D5=%T~cxm^|((3ViGIv$AM5ZId-(4OILYh#g)Y)YHc2iRZZ2pmaaxMjV*I0c?9EfCYehxhE^jc'
    b'mNqxBw7p$I!n}T(C0+f9S{r7pilNrEbgh7?bh(o}f^d10wELBaijxX%Mkp1dV&Cfp>2AZZqzezJHU22IuB8h`Or;BK>AIVf%m)J*'
    b'`=3KR;$ws^;eyYs!F!f;{Ud74OOauzbuHbMTR-k3vAXvY%p!bYGNzcKiv`=nN_CX|HHLI8JB)KwYkMn<b4jgh>3T8qs`!&Uf^99U'
    b'fqE(#;A2Mz7t34AUE($c{l?PufGp|ShtwK=lv-EPwZf>Wbh(o}f^2ztKd?_y#bB$7{}qaNg-$K=wYwerBul#PA+`2DO08?@N`$F&'
    b'd6RS%SlF^-Rbh9)qWDWV(C?6wd2QI&v5(_b0XvLyRBIlFilx@IbhVs$RoqFs3abjtVm>X1f{fuCSm}DT9s9tuq-!2gYhcH!7Sx)4'
    b'V-6sN2p{D@YPs;7vl6)Prv&sHet{Pl|Gf?w<$||e1%_UMZYSWjVdN`tLEEkZK_jbfqKY_9LzpoiW9i`>xX=|DtTAS4oy;S`fQ1AS'
    b'ApEssEFgG97{IF2x+sjnB0cj0Xdzwag=g~O2t4L3#9&Z$Y&>RTfjAYxt9!+Xi;Hxd4=vUow@8n0U1S~ZTx_xz%BF?WQ)v8RV_VI6'
    b'7Ok;@hiA19DFLuEXd&L>s@;P!MfS8>h$h=@3!Y+HEnB+o<|I=ZxDB>$U;U7z8Xb!T>3Zi`(sd81wP)8L^0A6*Sl$5@hq0H!JR$`G'
    b'%v8GEN!rR0@GR*<EU}czTl#&XhOS2D_k30=&f0bCBSDQu=iJfDc+Lru#kiq~m}y{FIwfpF`dLJZKgk-Au9%iN6%to5IYz}&OLAB5'
    b'`CWlk7Fp6YkEpd{oqNtk%kFq8h`kcjigfi9lg^*y5xnbI7CxlO1g|Urc4fTG)Ts^XT)LWtNq6j%T&>pbk%<Qus)&AEspko1ib>~B'
    b'@(AALOcKcc!tQOG*mOP^D!<mL8?0qv(mnfZdQ@xAFn%VU(N*j==41AkhzM7)R26R9cxPS}f09S=u4g5QhsGWl!!a_ZStR)Vo@g<b'
    b'F0e4^o_T#;tF>pPS_For+S)GO8-(~{#6HfYi&IQGf09S=u4muTn+OXF?WslFe{E{zGM6s0FzKEhBB<3GS$72@<{XG!jcq&^X{rae'
    b'uy)-Plg^!_ufV&Wbw@9Cs?cmgS>fF}hpDTe#B=F-7AD=ZgC4%h^b@QL?DDAZVqnQfcO!Hjn<H#+-bIc(O<%!xdDBd-mqOZ1Sj#@T'
    b'kuo`xQwamFhn!@!uxu%Jz>{BhJRsEHiM=f3K5ojj7duPl78<udTFB?*PE=Jne}b7n6Qu0OWSRIRW8;VUo!{#S$ds~uOvO2|D--Ky'
    b'i+JN_<37CKwd~ATkg`IzAZ5#zvU_Br;p)p%+hQAQsMrV=oTD;cp&q7`-D4{5Z)XwNh|`F>eUSKE%0}XXl(`etr;X|QL}R102>mp1'
    b'dO8;Rip2)zQZ@)IDNAOM=d9wA73MJ%%SzV|siuMp$k(}yt(|9R^QUR5jfpeO<E|XMY8hS5kQ#>zUiCJnWy;t*q~MZStus#^W0jj='
    b'#=`ZbScqsLc(Wj7?nLdW&Vpr`tPqP1MF-rzx0`6iMZUNhOBt<UN*NzhamUOY!?-|FFVRrRAsjDO@&a+=(Snq@6NPGHlB{Z-$^B4q'
    b'9S1Kvl!Xrm#|01Du};X6m1y2pam9*o`B=X}$Dn`+9WA1hvY)2rQua8nn8KeZR2!4J(WSZcuw6t8gwN%I?}Zz8m{QgcskmYVfkN9o'
    b'AG^h+!>9>6!qWYclTt3om^)3ZHYUX?vT9;OJh^W|A(W>n9IsNqe=K8(k||?&Ou>;E57E)t41GQ!_NR%peOIKcj9-v4ccQM^m=rrN'
    b'CHMvqRXTX;7;hKN!mhk+Y=S9e|B#AnhCwv36Oo|WWiI}IAM=h@JnT(J+=7(36ZO@`#F=Plrv+3HJ~Ui11mj;jMWHdCS>;MSq~iK^'
    b'ILJgBtz(^>u$3;XWvg(Z(iLZ-p)`beaH8oPWvF=s#CxcD+zYL9Oex#PR2-Pci*RxZPEG3c>Eca=S-3lPuvE{?vZd^9Pc-;gE_Q_t'
    b'Ef7P$4Y{kgYdavdlu;p5%I+~0_v~tu3C1Mp^n|;*+ofzm=Y(C5GIyf#v^Dt$!nj7KXk55i_A3^9(`S~H4J#njQgL%DAe1e3sJkL}'
    b'iOVG%i1TJ16X8!(ok}pO8xDw$4u^~oL>Eg^s0AFC6T&j3Y#vf^!))J@cHtm#PmvM5yDM`Ud*SqgjJea))y8C40Y0-EEJ>}X1KKB)'
    b'H1OHU8OvB2!;~>Trr^BhEh>7~A(pA)J#(l%Y!dQhEM=wSf|R)vHK#hGyz(*-uh(3}ctKQdjM)?mQdW)^_p+>TP)o%vGaMu$hAUuh'
    b'HOXAW)APJy;kKd8tBvv}YO0ONvZ@9981e~sjp^j<;ufWsswX+46jRFjAr-d_ljx$2h6qD7G59BAwJhp4IhL~VenHCIiPmMWEgR(('
    b'dXe}DLiN$@lqvURE@jI^iC9)ZsIB72>b;=j%7uXHjeBxHT$^@ix0W(!w;*NiMC<a`mWlQ<F~uh)yHiFT#FN!LhV4)Yrj-3dDh>>j'
    b'2vpkvW6FSu@(vNy{kyr85phAv+=<p@uz^{A2IDaTs89(NYYgFnxs<mB&#VBh9#U~&CGaIQu1OU^VuVCQ7^`21Z+b6bp$a&6qIH#b'
    b'V5Ji$!~p8lO){)v5sTZa6^rfBF{NxDQ*mBENJX`FF+AXD%L>rdX=TIBj9I%NWy_YbyFJm+Vg!qJ1vVC6b@3d%(yPHsiA*WG$5h<k'
    b'fKLP~oiLoKFOph`iJ*`RI1&Ct{b_6Rx7TvWmPyley*7Kbl$GU0zK|UdIyW@nA--(9U$!ws5Q0=dIZ$FQWxaqC;Z9VZz{to<(==3&'
    b'Mn%;&v7BSTaxSc8?JZNv<{=fwTa|_(1`A~D#;rp{WTiF_3bTL{;Z9VZz{tqPd<7g|DpaH6l*8m#d~Cn@FH9-pV=B(6OA`WoCK|G^'
    b'8;7zKHg;n1b1B0DQiMOz8jOrAa9hxqP$eQ<!^l`>O2<s}g|!UGi+wp}Na(EMysogJ#%<`mqT?kEMkso?z%g?vqn*dT_!F(c$c|NF'
    b'Sw~G1@zPwzRV?FfA{K6>ypxJ4W&Mzfw^F<7k}do1#V1bNP{~aEZVQWdCJ=-<J$4rfPF1~+xrL6?`>f~*SX^;TuILlJykdZ2U#l{z'
    b'vX600jEFCJD0C#7sl+X=IC}C7u6VX9R%4Srvl%JIv?v?>5{#S*+qbV)kY8xhyw8fB6pJfd*QLhtde-fvkNCfIeW&+5JR=Rv=~rNh'
    b'D~6sdi!0o%9!^r^ZuKhlWJpNJxbuY^QmlT(FL4Fw>AJO5tYlDG-ZB>>Nmk6<#asa!HAX}mV`4k(`d8GHEBmbINwT=Y-81pjzKwHV'
    b'B%`Ykprt0BV@13S-~X@r6}!Y0O;3i!6<~73RsEp^>wYDnij7Wzu+#_H#&joL{fb-S3eXd>xZ;^y@m0Gp$qLh}2!qivS{+045h7z#'
    b'n7;TGxx^J8pCqIB-v3M7*Pu&s>Pl`25CUmE@0<N^VU7zyWkGhK6G`_Sf1b|gYgZ-`KSBycB&eM&TAUH4U&09Z;)kAcu^Jo?1nc~k'
    b'?6AtusKygPR$<sGGW}A4)j+Z}BZ%?7lEp8%UpFsrsV=MVcq))p1hh(=cH8(sc}|SRGuTzU^R~ZkG9PbAj@b4!s_~?NRT3E6rU`$P'
    b'Ai2t`>XTUMK<)fxyAhS?E#$CDve@?ZRghIOXceOQml%py)Y>k|Xc1aHp_jjTTBpeo+rCCMo*1%91+9{&eK3Ja_Q9H9#OmQ;@XSd|'
    b'PET)9msRR`LSkD2W81WRFM;_jHrB3pcDnP27`@f>7Ef$Tm!}9>g+QzDwBiYhZQtzr$qJEbWI<wcXqL!jmsMyyWymT8v`SgNw}N^h'
    b')tcJcJjq5O9gSINev7!QQpQt-tfHV*>a^QtD7NkWWpB2uY;+dI_L@AsCAzHAW7`bHwi%9XX9e>N#kOg1#PvcT+1T0gP;q*TC$`Na'
    b'w#`s%o8j1YzT;;Q;*f2YWMjf4({>+m@AQ`HvI>u<0$Bx(ZD+;o3_$|!cH3xRp{A<*8S%3#w#_59%}{L1U~Ef^(lmo4z`g0dP$&4{'
    b'k>jT2X3nnImPc&MP;AR!Y)gyqI74~cd(0cznG`$b?edo5vPvFL3|XauR+$C68O+-Ti{ql<!#aDi^xb!Qi@K~*#}g9U7BIG@sY;e0'
    b'86q)#Ng4#LjfJgO>R;<>dW$Evy*@?ADg;`Emha7AgK4$?yJYpUWPKftv6rW}u*)hmo-$;W0$OE0GYb^kvfT{h$UJpl1!D}DZ7(jX'
    b'l<`y{t0-s{o_5;`!mGQMLW|IXfj@XKJM;9G=(0+WZ7USpRxq}uC8LU|8+8^5wYkz5;nZ>*u_J#jZ}G&ob;Pz6ift<x+tN}ct59s)'
    b'Za@uspNFsx84YV*_VntCZR?0_D-_#SFt(*-#aAe{<<`$^oi=Z@hS-frrgbW=*tU+?wnDM3z_IOo#}_DXOD}5#Q|@T@vTF8e_ynEa'
    b';)!i##I^#(wgShtx_FUcbTHWoO_tw})<|5JJzZR}t&G@Kpx9Qx*fuX!GI@}<&Al_-=1tGDrwOT%Zm~mmR;l9&iER~(ZSztkQ>axn'
    b'7#@f%*VLlHW~V0cM$=n7v8`U7B4iZ;tuj~1FarPYcjnwdjF-2t%PKUUGGvtkT4k=1DTqmE)%Vym-v>tF%^5v^uehvI##4o?qM%hi'
    b't7HV>gJh7dWUF<MMf+?>M)}B4(k*uA&MIm$kpYNp2_#o<XGNHPi68|gvHGczR~UMQEbgx#5kK8xhi0q1Mm3%YvI@gik?EHTcm}mf'
    b'M>gC>F%nemD5&Wz)nyePPX)4yfL8gek`c&Ko;ne`kyZselY?b~>7#Z?x7eXOtH^j#z$y`pZSzzmBaqd*SINlw1IU2%?cQ2%tU?Z}'
    b'M2l@-Uj<nugI1|D{}Mll_{+djwiCLOjmor6qa(I`jcPnGWEC{Fm1(z)5UmW^{@U(5*|IHc%+Y0vis%+QbZ3=1o&>N;f@9m+iwTTv'
    b'lU2Lp;Nop(v{(acnck8dR!Ntq2w4S<ZFTwH{D`?D+ifUV%_A8eIZSV1msMyyWymU6Y|B%Xj39gvSqIHK&L^uIvhj`8DT+&u*!DH5'
    b'@l+wJC}@>9?Y0EwZPh9tE#|LASk=jHil@(5L>*mgbgbnkgCPi;QX7vBMKSrom3&kji{jcICcvV=n!4^=egrCJyj#nI3HQa(<dWVD'
    b'M_(Ja?yOSAQ-!Re$69^@2+i*eob>K$93e=WtfGz!Uuz2M%`E|H`ANrGeh5^>i$ip#K~eh5p|@t**T${8mY+192(k(vY59pz@<j}$'
    b'MB^$`1`S7TA^?l+tIH}po(g0YInweIq2x=~$0U=J8|7CMZO%*5F}NBmbu?HiRLlr)gXP-tlODF6idmzTEULi)!?tnjuDK<SrvzCg'
    b'A8PptAUA}V268m%GPbm=TzOu;Hg4TnC66bDtWpoP`~;9Rf(_axCUYJvUZ@7c)@|d~omJ|15~#T)9BcWBFeD|}f8SH}*%ID-(?XM6'
    b'%`NYz2w8=Wwfy8`?P12a(b|EwjazqCq4AU<tCT}6KM{;=KMP;cn){Qr<c6g^Ok7qe<EcVc(PJ$?;X%?dTUwyn%_xq!!`sHKJFDnu'
    b'ZV6D!Pde7}gYgCyTSo>!u>^q_gCNtsaqF(-Cygh9tip#{ei9hlwg$p7+8{b4BwEx`wvAhNR^jnfAgjosmY)PRSoXVeC&yLWPimLg'
    b'-8OFBSw+T^Ld`AlSj$fWBYu62pKZrgi|bOqId2=c?wVWTcuJ5}@}ZU=ItW7V#H+NNbmWR{X~eb!#kK^;wsXr5L9uNxx?wS1?Uq*x'
    b'Lt$=?ZOIke(ui#difuC-+paA?5z0`uoJuklHL^&*ftq9i0A^Qgn=elhvI-q*`N_wb_V3=pF00UZ%8*scp_U&+uOb<AtHZgH!Tx$7'
    b'jTfM9cEz@N#I_lVZ8Ho)Ut4~{14@-*dAVXDBlTscw2+6eE4Ixewq+=`Wf+9Mw*1fmTIf!i!FGe5;}v$rwmf26hGJWWLFnuEmcK`%'
    b'{IzlG&MG{f3S<>I)bhhnY};CW#4-_TrBUvLgj0_HzH#f$Dl(oFYHo?gT7J?Ym_f2N)EWTlwsGsOxh0OL1X(2?YWXQ3dB|^I2KS9y'
    b'cUH;ci6N`hLoGiA0_sGg2w?*kkO3^oAYHUH&8f>Obvy~w+!Btp{KUTpGx*xLb=TbTeu|J)=vd27hEL{d<PTjMo-FGkQ}zA6aqG@1'
    b'G@deKm2#-%r-H&m@20s%KB}Xo!_@M&jazqCDdVX^R?%ZEKj9xV&50|vts}M-D7F<Cgub@?&_8LK%dVE6G@b~u3Lk3uLGVHQra7AK'
    b'LE?&SWyH1u#kK;2(B~?dK(Xy_o95IN+scS-1&VDI2BEJlKj~4^TpBFy!Q={z<apb-b=TYy$5Vo=l8?0fB#`v^_f2!fWtBXh7_v$|'
    b'((;o)(&yhd&8f>Obvy~w+!Btp{KSJzb83IrrR68Nnp@sa5wZ#$Yx&9lq-l;_R-y5fA*+-_Ek6MQp{wN$s%d<ufk!ANgj~0cTX$9|'
    b'<EcVc(PJ$?;U6^3c}SmWkUkSc`b;qC^Igji{gbA->}vT*<B1@v@S&C;jP&`lX)aoByCe2!!e*0;^qB_fGeM-!1d~3mEk6+wH2H1Q'
    b'Tyiy7#?fFIp$1Eo^!cvkC;fw_x#ViFOryavK@FBD>GRt1lfc;a&rNei;<Rnty0c0iPYhY5f>udOJDaa@t3JpxKWW@blYNoKEj3vu'
    b'vOTZb8KI`oNB5GxvkI3oqD@W^MCjgG^q{1<O`Lx1TB}ud+T>3LO4Hs#ATF_E<J;{oTCPitRGIf0sI>?O(93*mikAb4;A|x)u`np#'
    b'$qCM0)>Iu{MhBXwbBdstCXUlO8hJ*Sa7c!Aad=rpK`+a(Dembxrwbz)5^A9^t<_oCb&bd$$#Ud-(Jh2&{v`qhc9UJIqOn#MYdy+K'
    b'@tR!x+BEpJ3F6l#m|vTxQXxT5tgdE2wxzbY8*Qs?b9=9qE}<01-Xe$GPcT}!4!Z1W@>|Io-@_6EXV=Yu#?64hMG=p=Ke?uBd~}mR'
    b'QIInd&%eCr(H#R{UUiud<?tONyfejLPqZ47Kqp#;m)z<sgzZSI*ro%L_-=e{eA}PQSnOJIc`UgMO<{(Y+&m@Nwd8m#IfBw}3@<sE'
    b'&Utn%IUY-npc9SZC8sq1QaJ>h=&%d}B290pF01f(Dv(vMwOA&A0J)gx=>j#xqDz#CzD%Wix&<w+-&-C=mj#S2*W_1$SOE7>gD|}%'
    b'yR4GN6G2vC&?<AOp}3M?<pPah=zA;py)(mQdB~g_4Q|V(495oMoaeT>tWw7lQrNBVTAUd!t7|RRN1V0<v(1;K5M5n~=r<4iuh?e4'
    b'-)T67?VSb>uw=P{>n}ndG*`=T%3wX3Ba8{IMw*)J?_gWx3uO-lSl3YN-vwBANAqt2EDWuS2UzRT%&twHFM<LY`rdlzXlAg>at#Qx'
    b'Nv+ja{fnUht6oB_e;Ht{NAvFjEP<{ec!0GY&Gd`V2g9Bc+!eAOn&lCF>z@O{1O-_65^DX+04pz{kNhI^!BC+D%lVWAy;WgEPDeZD'
    b'i|k$;vad*hRR$ubLTeEZux9ku?*lAG1FSi##gc%mRy;Bt(os!-UUijiRH>3^%MgkUaOP?FYpB+*UKJ4ryqb?pXa0Ne%<o=RP8+YH'
    b'1N=nL@v&*!60x~SR&TwkA!fj<^~h94nh(XAf}(BGjXI8usN+Q_xAUrmAaUc>3VT%^4G^5RvsYs#Xa^2QCUXQEC|wZQ@19LDY<FRF'
    b'kUH^(MhG3PqZg%hh!(3-b^*OT4nkAK&R04zsUr-QcR+o=dzW(FdKVjHo$#0#OCdCcXYb}vAn%q#)4Cqe`KUtyK3fuq_TJ4^w%#qE'
    b'cjLsGUH{b-p1sRCK;G3O(;6XEbVIMdd$+{2^)5QdwD8eBN8R^++a?hFV)od3w^SsWLa8C^LMlXm4?_OkyFXXOjd$@uu55$<XbR8X'
    b'l^~FJ`Ovg3$Ms{hD@K0zu1MH=7aim(<o%DP@a$d93G%KSn%4UF2x`81H~w4!x86kunU~(`-w!fV8FDrzKmPisk$SiGHmdr$^3?(%'
    b't>TesO;B@B9JCK*koR_kcx&F?$ILP2eGdRSNM5>ie)~I(@1z(bezJ2ozHpo!yju3&{kismIJy(l8YfPDs7oaA=l318Y;2Hasez(v'
    b'm(0Iv6PituYOoA__wLWN5Atq3G_B=-)4wAz$36PG!rqmKgY1e8En_9dCK0TTEsZ;G@7<qkACy-PN2Ya#(l{Mk--vniLh_q>tJ>bX'
    b'%wd~bMhE!`Xw6VUj;x~Ddz(iMbtre}-n&27KFGUtWLhJHylkz8#q!CW_`6zg`QQJ>d+!#>TkoQS{KOdLM~WKN21w)drLK*(_wLWN'
    b'5Atp~G_5O0x7<9MtS^SGJ&n8X_ul>aYwKNfke`SwWRTgikSzhkhLKV0j0vxaUH9Jox%NTc)g#lI!Lq)I<h=gw^`VwvuWxGI@80!P'
    b'{jfpGge=1b*^p0ac}JnnaH5va2##|%VwFFJ(>R~gn!#q_mY{1y;Kig%nz))Yk)*A6Q;=O$g$`0C93IYQo$Rco5lE8pl?6|)?CaVG'
    b'd6y4OYox!U7)4Oqi;K|@tC3a*S8X??ExH#U<R@wo8Dz3-RpZUdrcV@xmtT3Ty>}CYut7Uj)@iLkRMmtbljR+Y;qS>LWwci+zI&HA'
    b'Z@r5SGEK*iLZM@{;G*4mJIbusKCS!e{p;EXcozj2&C?o(81;CnP!~tjfzPOpTvf_jz6yMhpQua>DAuzXYHPK=Je)gU;(v$H-n$HO'
    b'RiHqld0L}bDz(U}lS!mOqTkH2uMwq^($>4^AU~14$RMwo$T*U7*=qXbtzG)vyFb@H$h-B>w3bH#G@VqqMOkc+GS|-h^LtzGR@l4p'
    b'aFA=BIT_>3TkSdRz5DYQgq90OrZqxL&qhT+CQ217ycFBK`2H$5dsj4U5p(DuKLNZIRF+Buo6+$Y?KsL;Hv8}1{kir*-lZecx<a_B'
    b'ei)H8A%r1n(kcnjaU-IT^47cPAU}b;=pe7xKDHWysX)H<lfQcRziS`l-EwGJS16nmo5XBI?L1_4!<&ZlyLThY*1PB+KLNcJO31ad'
    b'HeWOZyV7y6Uao!2{NJ??@~$44)`;N2JI~y1Ks{U4ODNeDGym5>we>DK$WK_WK;W@7E`4HE`<Dj5%f~Hgv#%ojckKhbD{vZT#;Mao'
    b'g7sv(F&i1bw5h%KZce+X3LoT*RVPTpJsXpLdF{|LG8%084TpDsu6>Yq`Ovg3;IwWDx!%wk3;>)h-M+_F5tp#_E;`6hSg%0fF&;W#'
    b'Z|z^Uim$%ahQE9F=h_E(R}M{U{a4d^_HNO<^)5C@onXC~T1YR1HBG)a6fpvIEfa@#e|`_}uEJ@Y&uNVbf;8Y*G9U_D^jypU;zGRA'
    b'&z)%FU38E-!Fm-`^m`va{T9@;<Dx+X9Xs>SwGZ-cJ~FLQVG|uteYUbmFrgO{P}+M}OWJxD9pophS7Gp283d1NXvl{2FpT8ZyZ>GL'
    b'An(>g(^^1KO0-7SV(XP`w{Au5{o2hz%htOU_O3h}q!{idSx-VXfKeIxKkBFv{desHdjP|ci5(%anKa-h#VSVHPjyQGu;b2~e?G<0'
    b'2Z#=orj{vWpx^S%jhHGs5IFx`|3EL(kqI6l@tkUv`)ZQsWsqoOgA{tQlKCgZa(EdXXr4L(v4PTH3VDT%mYsY>S9TWfb65Xu>!6p*'
    b'u_<0bC_}K{OGZJ!mV$4z8+#;O<{%C)qXXrsGcbUPo@BjZWa~E!HMMqEa-7Fp1L$QvG{qw%+_^SrypfY_liSyia>>=<WptorX;2SP'
    b'LxviZjI1ZW_mF8<x7>TV28FzgiZ!iM9BGoCbJ59E3c7%xboAbLFV`*h>d8RMbTmZ}WTuz3+;SaVb+xhE?Xi<2SwJuIu_=xUHAHiQ'
    b'm^^E-42Zs^iNAYU6Fa<&4zw;j3<b=76ax-6j4WGvhiyaKR~<;Df?k$mQygolW1|ErR(weob0<UW?4vIZB|E%~4pf$-Ngt(pdPiB;'
    b'21vaqzV&jB31ehPZ~|za;t7H)^%7|{cv863i`yZ#&r$Qw`?g-j2ddN2l%QN!vU_o~@@PAagLQqgtA{YB!l0M)p(&mqY*w(MY4b80'
    b'TDH>?zS0JJFaNyJ;bml?jQ}JZ7-%w1B(=m|yHmYm@8H<6a}F8way>T11-vgu>)vNWzK7AXA}(w+=PmCQI?(22c|1@Wu~x8RX)(s6'
    b'CiC+ukng?BApaFXDWSV5PEgBTKdzdGd+saPdCjie7nc+qEJ^4<<8(A(1JyCaY^^#Sl-9r%E-x2Bd9div6i1q?TkV+bG#2abXG46n'
    b'|81Yc=E~~uGCI&S9Zdw`wwiCnY7<>Al}+i1x=hS>FH4G`m&>s!ULQ-|k#)25d(|sPviGv6IJ}Gwl%}JJz$9NZoR*jZR~qG*{B9ok'
    b'?qw|j^s*kB;u&hiYin05VZe>!()d>z&ENi9E<Y!p!^`ME^K>*}16Au1ZkNV5B%s<c^=h%)dYOY_xi3s%@NSCdBPk)WNIMNU`To9K'
    b'V%_Jy@PX!qq><pd@=LRO^t$AM2nnton}7aQ(93*miWitosdpSkgFNMzIa(&$;bn^K@G?43o{lDDplbSb$u5e~>J&O4Fu~Ca@n3-s'
    b'^s*eA;)sxZwTa!nq%rT1HRrXwwqwW6oE=_92U?b+3Dd<CV})j`LsdgmYj45adzmAa`@*#N?xr|H+*uu;+4)(jWxawyWgN=NQdsx7'
    b'FMObNI+_^DeRUEk9%)@2$b$T)i2Uy5!VG#jADZF}!k~iT=CdWJdXk{s);vrt<;M>WFQWsUsj-oPwpf}wDdcPICc8kAozi<00awkS'
    b'm+P@9j<oKv={quY*iJUSkYY!e<6M>+9bT@mm*w$5*;;HnFh;DIt6CkU-h<m_FaJyhkUu&cn&Jg&;S&>a?$^o2SK2nR_P_4ET!VxE'
    b'9UtgSm0cj*SG8+{jw6Y!bCFG)aDOhB0CK<=I3+Ys@dEO|>!oKxj6<!_nv_2!{$?-7tPU?@1C0w4e1QROY2fOki6hHsruTHUl@ufB'
    b'<#KF_*MmEDOAVEKpv>&$BpyEa0(yC7gfDRKVl@mxZ3IM(E8Ien<T#gq%oRW{>!B%LA>0>@J)10n-}r}{@Zt--yZ3TV)!}7ypfe;H'
    b'(+Ud)Y?G1h>-d3U>7ae?t7O4)UlmLV#T(HBg73@8=*5yT`7}^tcrzV;_cE7#?h7C23`wpKz^#>2dmBM8#&{i=zv8$_m68PXG9R1b'
    b'1y1j(6=xbvZ^vRAwqWn&8rb1wbfB~dl@!3s#o7ss4A9cI-SfF8nZA3umI``Vj!khSCDhYEWT$dFpQ~}M<$EH9*~{Wk;lT%*m!k>c'
    b';YxNU_p)uLxT#&Y)Y1J`6jb67FeS83ae-1o->@RBlXZ{#sw(^37e3G#k}P17?@hzZ)UzwSyjoot&Kfd<Ue1T6xWKqCwbe|fxzw8u'
    b'@}EQ<CofA($>C*mpfe;{z$9NC+!0-^rPH4n1Nq*|Q8MV|dTfdd#EDr4<Sp6sR_nHCz{mZ$EU83?mn-aLc|6e0H6Yd?q(<l38Vk75'
    b'Rqeg}^Iw4KTH(+XR|pOz7I9UpTSPNMwIsd=buT#thr$**&>51f5OIDSRSC78^w#Ox2?o^>ebrnN=w&)I#q~ieAazuz1)$md{s+Q^'
    b'*~>p`!{KFgpfe;{p(J0i<B0~VZ8FxbWT@SJ^i@lUpqI<BDPDmo-t*OLK#JZ08Q$7GdoLG<79u{-8Ir6p?(0o(l&x05h7lqc9=ldp'
    b'4^fXy@dUMjzflCiKv8THyIB6q!$a^BepQE;v4N%ul8g?t$JoWBm(yj#N^g<6?_U17PC(jf0Zs|&q>LCq4zDoei}K*nRQtQSGMu8k'
    b'*G5DKnkGmxHqg#W9<9<SMh{v|g6zMue$O}|AqwbaJ~qV*RFLbnr)Wg%-6h!o9(&CQ4ayELqXUhTN@9S;AcNH`+D(dvf^8!p+{f4w'
    b'xq@DnV^duJRY7j{@{hF~UPcF+mZM2QWuIXEj@5kJ_x}c1-pANKzg{3OM=&L{PVorlzJP+<?B$>Ta_eP$pfnv#@lozehy16J<JdnT'
    b'kC!ts=;eH9iX&~{Y>3>B8;FJ|AX6XsgCyweW!@@MKN)DAj;08cnRUo{i>q4}t#?*LM~p2Ds!~TVC3H8%1r)L3!8Q>LI2~<Et1fk0'
    b'EgT(QuCSNo@j%!5@*AC<jmU1F;glK))E*Cqrg(zjP#r7M=v`XFXGe9m{;B;<N~;Ek{x~{No{pvjCHWfhe(!Q@37|T7IEyRy^|P20'
    b'=w&)I#S@eg`rf6UTwUs_NgZBB2U@112^nZMgnbvIY`@Fa2H2=Z_xI(Wkw(zV<=7OjP=>Ql=U{PlG*Eh%h~4I~HH0D#FQWsk)6s+t'
    b'v|3S~O{c94rKf28_51s>{_J?5m-WyTCnzOUEF{s<3fSowinaXG-pfC~?eH=>P??S<f_ol|;Rm8Mh6Ph@i_REZQ^9gy1gC`NDNYa^'
    b'Dh<kS>bb602wLp_FP^nbd7t~j2P)IiL=TdDaex=AwSq<4zdh<AnuCB|=3`U5Kwj?RInf}EJg_5%3EO))3p>1w4pgV3iJ<1rY~ZKP'
    b'G?6Xw*Z1=3V0BZ@74)(ko8k(~0Y|$-RcrMO7UZZ$zfD6)+2Lhupfo{}v4QqzI@s1Frtwt`NKstTmlnZtUl~pb%~L!>d|&js6O(1Y'
    b'*kDk>PzB|_t#|hF&-=GtMh8k0BpDs(n^z=TI#=w%sP@ktYgrP5Ue1T6c!qFabfL>>N0bbvug1g~_g?;qzZ_mh2b!j%DTBDL?+JTP'
    b'pOk9JpqJ~hDK3Y&`?48V-XhSKx2)Uc&o7q$OY-x-hxC7aRO4y9yOf{z{=c8~lZ*cMW&eG_fB*D9x24aqFqlGFrv!s3lwg%P69%(x'
    b'qGSP^)nhMjNe-*<<tai|A=oN1{Sv|_)e7@E$UB0OcC^xM?W|#!x3J49G@deKl>%CYrqd8<%UyK@I&QL93eNbKE^iT+Rmym(kX014'
    b'N}f)S0=6<$ODTsTED<aSZuPP<y(PM=qW1LPKl{B^3U~#i31yq0w$J<C<IV-s+C_AFOLkc0=kM`EkX0D8N|{!Cfv!ws8Ti(i9F40^'
    b'ECo_K>A>YJ)nyePPX)4yz*dpzm(I|tbn-K8NYQDo+_fCuSw+T^0#>PTNM5HEU!jn^le2b>@IpQIQOp0z^cHeh<!4mmDM402L)aN5'
    b'SYgWAJcNA6g4tlV?-w3)dP{LxC66bDtb)e2Gpepav2Cz@y5ColMR06;jR8k5Z&8<3>Uct8TLEL+yr9qog2pGSgoyzw`_(pBt0PZV'
    b'5m#(0m!}9>g<z}5^h;RXu!9nLh+%c!`j)Jnt->y=(0Iy_RSIa88RaCP+)P`=JsVF(-KN$CN6U;9msQGms*qI_w91SMQYg0V67X%V'
    b'=}^tCb~4Yqt-4}c8L_QGv8{r!ZC+3`3Y9nJ-lE><-USfiG*{FW+v<pI6^d;YjBWFRI?)GE*kB3bo+{>x9Qpjc)nyePPX)4yz*dpz'
    b'mlTfpi$!c?tvtmlfUhj$<t=pEQgCM#8Bf2DZ3&XsYgYM0H4p@|*P+MWkV@fAxn^4J@gwU*w-Ef<Dz8zErvzCggI4)O0njZh{qB2P'
    b')cI<whrSm*Ge7IubSu$z_q}C&Z-%}XU5m1;5`6^lWxH3&fFIDp)I_(EW_MPR@r10!2(QJ@N+v<D=Xa(in#yk;+$Gt#OXlzOti?Fi'
    b'VuaRWgxBKgMLts8<_iNvy0Lw6StXArhOC0!GkL0%5eTbw7K1NuQI}QfcoM)WC=8XS$`U~^RCn?8@|NVVO1eBn$SMR{B~4yTj`;QU'
    b'K8r~L5Y-bTVbs4@re7+q?`1p9DiB!`EbGHlHHL0weeS-uj_+0IdlmfNJnbFysK0k*2`B3kOw(JU%PMM51kE}WD#ufugg~fV+bMzp'
    b'*0W{nIvi4`+&A6I#;jH$yGyo5#46}oEYsdW;9as;r5oNx4E{|<^%_6&4s<KCa%UADPX)4yz*dpzmry8HHkyxCA0gYFljYMtt&&~w'
    b'D~<S-pnU~}F7Z?+Aqcv(=BRWCB5@a+o!;V!U-O7xGZep~P#>P^Bm`obTE2n|yB4f&lm?f(PU|$g&dfaG*9^t489p<W=3f$6CyWM)'
    b'BicM6>xR=QQp>LRHIMi;L-8w$0V-3SgdhyiTZ^an=ttXQ-x+b9-r|X0`SKJYs}O7znSLn)U39^?Wm>m$*Q-gk*VJX5vMcA)F+c=i'
    b'fC$C_m8nib5C*94ubo1U4ExfexW;xmzeQYDDdVX^R#DI@Y4T!$d7FzxY}NF>JK0)8GsNjF(Pfn$+ZHIcMKM5S$@vs0wtY)Qza?g6'
    b';NxE%Fw<K+v27W#ZGmE26a!SIItf7-pp}-dj7DYa0a|QdT~^`oR3NJeY!#V)Nnw_W)+Qu2Te|p8d<$rew^UbbTSjbKpx7400F`AQ'
    b'tcSQas%0iahip%8@x-=u#I_ZRZBYzRS?VMeg0c5}0a35v=E2?CatmR4OL18xk0*w#QbDWKWp2xZOhUCrJ2GzhRs-c__o}YgwvO1g'
    b'La{A^0eXLDD*WHS*MBMLrVAs6935R4^$@r`yFeg$B<>0X0?9DId4+w4zef%8wGrXYDtc)aKw#hL5bPVdXt=3VzBVG<!M@X_SpcyL'
    b'AA)@|DEO&%ZS0I_!M5mRVY+M^5$>$Qmu3OPDsl++%@7DAnR0VuQ;%c)boQaRz`ldaDspKSKw#hT80<SeU`Xs7dewkyonDL<tB?!!'
    b'9WTuSh*k0-*mr?~o8F|HhKgAlO%siQPPUB*cUH-lW&y-1^$_eExo9Lyz6Yb+s0K@wLFpZ)HnrjcIF|u%E)c-E!p(at?ECL0?(Q2A'
    b'?qJ{7W&y-1bO`oc|0Xfg*G7aptI(xc0I^Cr1pBUklSt@mBf_0k%B5KVv5Fppeg8$`ov)1ucUI9$vj777PKRLM@;8ZUzBVG<!M@X_'
    b'SpcyLAA)_$-z0YV+K6yx6}~hJAXbq>uy6UBL?~Yy5$>!amu3M3_8pJGzSASvcQziRWK9$86spTx$OZe3mu3OPD)|WP8*4TY%O6C$'
    b'163oZ%r=WwIuCWlwmM>4g<@L;W81utzbV|j*J);g&B0`vBdw`q--vK$m3nCwK)~AJ7`Qxw=}a<CK(&@NE74n-By1ZI?!emDW&y-1'
    b'bPU3t9|IVI5xpk6@o3j)`*kA%U0M?UWh252qYjWjOt%VKmX=;CG1w}4-Oaa+2!C#OczqRQ6+H%F4-d%(^3ardOOd7t))8Gr=`f1Y'
    b'5h_YY7;w2l*a?jId&bimJB_G=4T`JVMua;Edm2v!S%nWl*dvs;W!tCoD>f-ZdnjA{QkHgy>aq%trvh0;4nf!>9NTuq7O`@r4xZYw'
    b'>|V)Ll#Zh)9YG*>JO-3Ui7DDT&X%>U9ccM_$6Vx1uA+1rMd<_;r4tOeT;cdAw_360vS50>4bs9^CsL?MAz#`R{$-OwUc88EQ0nWv'
    b'tz!ix%i|hH`?g8p&#e%zuY!Qw;TY&Yg1I>9^27!PN*DRUw7|ua3&{O`ijY<480bGg&{C34?P%G`VpKqRidV=L+tP?_35snAjBW2g'
    b'{}tM8lhr#K>@pY`U9YL;#rEQ|N*PZTvWgx9{Ra?+%0{5oDUy1AyWX_TWLIoUBeu;@Y@6ZOb_M;@WBtgt7=1G4cU>ApvJ2jx#uGtS'
    b';bWlx@}TYeO$F3<TQbV1ux(PfvkH%=0$D{4f&LMEP_L+VO*Apka<qT?!Ygc>6z;4d<4GYPcRU9A#{iena4T$xm2?5Q%K}4XS8U58'
    b'wq+=`Wf*X|g8mr<a>rN1FLp0%`O0MRT%NK{?22u9#I_8@whRL<(=xZ^L5{!Ja~vw`J+Bb9O$v8bspCl?Aa^(h`j1fCOtsrj8WdwP'
    b'VmMiviHa+>y*@?ADs&9=k75$Us9_u8ODtjuMn_$@O$v8bq4AU<tCVA)e=Kj?fzy2^h@D4l`;2az6z;52##4o?qQ^l00n9py(JF`6'
    b'uF^%Yso$cvO$v8b(E;QR5WGDd1N{?pXKrMLV%4!cR62V;LAFf_ckuQ!o(QrE9|Qdt=pNKb=kg#_NY=dAr2g`@N#V{aJe~?<6*RUL'
    b'N0Wjt>y)i7)$EXs_Oj)i%Cv&S72DPk+hPP90>`#<o>@SB+eW(4ThPdAsbulWeEy3owv`dv3KZKSB&L6A5XozU$ftURh8Pe{&v;}y'
    b'r@vS5{n{1tb3p96V$cE3GCOEw6h=#NG|F$X#=o@JB+;KqfT&32Bg+v{TUHB(b88eCGShJ!{(HT@n)6Pf6&qlkDy<A+<(eXEGK@MK'
    b'o+or_-Mv?9KvbjZk*O@e)kmy<H4H74GIUiM`?SNWTy~1A74+(7rC7i`Kv(5#*~Va4Ke0L~?Y%0HLV5(Rwew_-@TIncxU<2u$gV5a'
    b'g}V1_QQ7Xo=paAq-4Ucq|I=-ZY;Uf6?_%mu5xkzylR82I!)hFuWGxic00YVP>F7CQe{8k&F2UZFhl4D(Ep<FYHX6%dNRMzYK00}~'
    b'1{KJ=<<PXQ;Ki{6O?wkjury$NpXT4atEFtciw^P=e}D~=jdrpV`ezfbQxmjv==W*;IjSM=>XB)kAcp$R8_`uS>fl3bJ?{>!dzBc%'
    b'*1PB+=Wb)P+L<hDY<IY59h1e-+52<%=ie=$Hui~WouH%-TkzP_I@myp!I~?5Dy#A{Aso8c*dTckhDPZu<TY1<<%8KWLZy+#?7hnY'
    b'Q$FWI)4CjMNz2wOt*&_aC+6O3+oOYAMZd79s=fx>>7;2;Bk7+usM)(euY|lSho-eY(68#uPd(HqR%Q*3m|57Nsw%K|<?$fN>czph'
    b'4}xJY)KFXM*_mrWqACKDHg$n(r3YG&)c`ncukLWa*SWm+?$4Vx-o*!57gQ%k0oc3#*g}mwDDtHv(!P6FLxQ}Uk4$TX$(L;1zLgQ!'
    b'iV3}iEqc6LYuI`h9pp;Bc)m*DiK^u1KZLwn4^3+XxKJ$ZN~Y!1!MM@dAmZJ$p1rFfZ@r5SQkO~uUhOF6<$fcg(T%x3cO}*U<(0#c'
    b'X`P`ojuA~+!L%5diL9ah1zOp9SAWj4ZEhJGq)fONWRPrv95V32V&^W|=9L}UjGzBHL*At$(>g;ylGK5buhmKeC|L%x{(kLhtZD0A'
    b'g1svb2ia3LYU=dS7zm<aiT*Ii*}Fgg8syz_Xj<2YAcuB`?s=-7$l2$re$MT(^)5QdPdp(qNVYOp%Rw4WexM0k50&HG<(eSx>XB*9'
    b'u$p4FbsDX}*;<Opu7VElda8ctAk$R$3*db>4T<Yuw;~#{qxmkGK6@9d{GpV9^Rz|?0Xv|YOq)25=gwtofS>Q)<+_Wi@Iij!I~YvJ'
    b'b@F24BC{kbjkLOBXO<iw@A9E(jViaRmBZ3tTI~$QBis4iyEVwxyXYW4ajFcV$)qQ4hx{4aKsytK!@F8D<Xt&5trbkc#(@J+1K?(('
    b'3ec`i^xeCX)7HBJdsiM0a_$a_wmo&8gy6_CYYa$Kg#wJ`X<eYEj%$KF8GxaY_Z0)H*S&YO?xHGuke|3=Y>;7edc~2V55}ii-|PwB'
    b'y_<4^yqk|qYXoZ4l60L7y(u#X+sN9$d3z&DA;cKA-bDxbiGMDjoKNq$Z|KjylA~>1$>UwB1@dk^G_B<kiAlApA6q*TSzRIRy_<60'
    b'dKVq!CypD(Rox3^RKw8i&t2shAhcXKGOa7DoY}nEeu0gghE07ZZ7YC3-lZyA#2h-vPXI46$lj|=#)jP_LEC+ZjGc6!iPVxa<Xt*4'
    b'tt$jM>KW^%U?FCNXqxbUxC+kR<(RhKCD^<2c#xkpqGbGs<?UO~&RnZN-YtiwH3m7VV=r!Mw>(;h8;P~<y<2kGdKVq!C!n`N><g{y'
    b'mwGR)ZBEf{!6Q8V?p=)u@~$44)&k|Kh&tVU=oD&3$lMyzf+wn~61LvO2B{OQ7aL?4GBSOeQj<OJLf5-o)z2V9MxrW#(>OCu9U=G)'
    b'wsyN*g_z1}FwIQ$oVyx#Q58B!U9jo|YEe|<I8fV~*mBM4x)J?%F^~Xxmk&*A6mpcQ)3h*kVUU))A_wv&g&4AIy^9X=6V@vrc&uYx'
    b'b#U#z8Oi8=gPOfdF+<*!L(^JeIi6s3-FERWmZWR=kNwUZqol2O1@^8y9Axhb6HCU4RRQ|}^x~Y`dpBn!szRxw=V`4_8b?fVl&yb='
    b'4bNPtw;MawF2!9`g%9!*){C-Zciw|&_4{lSS}dijd+)L&$h-N-v{ndL^)8OpL2DeWAw&KITbR9@Ic&X)4)PP$s}QbAta_iUwWf@E'
    b'ell@7+IzRg0(rL{n$`kFRb|9gt-C}G`r8CG_V?Y$lDFPP2l)x>#n{SwCNkJS#csdVGFZuT?g|I62QVC&*byWpUrQ)qG-FuNdwR>B'
    b'+$IiE@(7WVN0^j+o)8ftCGS~09%4Jmf^4?Pq%5{)msMyyWymT8v`U$}&H|Jl(IMLvjFO|+eh}N`W0@=BvPv0G6|#!LR*|X2G=Mq5'
    b'Or3nNC(oim=Cx;hFK>x1tEfF8q~sAMCD#d$8$nX?PEnYLYIrb;j+R%eOAm8)Sf!JaM~IX>!ldLn;aDTo9LctCHzaxkXRCGib%DzH'
    b'd#lSTJe~?<74%}H%lE45dmHTxBKZ=bhQny}moWVjUi?r)Lj@~YHuj737GwJ!6V>SHoDavg`}m7P8_}G(4-BwvIDi{Y=M<KK#0&$<'
    b'q&J6CcG)Cd4sXONd}tdE5Xh_dPFG`c7lVid+nmD(AKiUmaAy_19Nvgk<j^*Z9R6f10d)kq$!>DJJ9Q=42rjG0<?u$f;dpEtPM}rD'
    b'dN_G7EcbScSMGTm7~F04@p5=0R>_C9`v~Dw#Iys$!2gQ%W>mW#mu+BhXO(<8yb-HZ*ede)@TXBP41>UnjeRp&eX&A;LA`_s|1va)'
    b'lNS@H@FgR+o9#N<)iTOkz5aV9K?UQRNzk47Zb~HR&P=0Lt5$UEZA{frZ2Pz<)w++1@PVdjUr$gk&$Y`kTAv47>w{f+wq8ylqh2n@'
    b'rZ`G)Tdbm*tOAs+nttg!`0izm)!}7yphW4&K!edSb*Q`=w<B2@a=(^S6au}hho(5eIgL(u-NG)m@VY_1X^SuZd0F7%@G?5kJe}?Y'
    b'Dau9DXb~$tzPW}vi}gOU|DU=O$PkteO>u(Y1Z2Xc)qLGqIkO#rp1LbVWd}=Gg1sz{2YOXg6l1nf)68HiV}!kzbBUmr`PdXMkI>|;'
    b'%O_iC|86*zy_adrIP_$oJRMC0-E}{c_Q9g$Y(sxx-u7NDA%I?%V^jQTD@^OgjDzbU{t4DMdpTEfco`jNS&k+>f?q7wRo%F1)PbW&'
    b'l@#)FhOX#$Q#^yz!fNH{wwa{?uMgHMGSe!0uIPDO(KB>K&+rv}o)Q@<&)?IH72EI1a$08B6+MqDdWNp(8NQ;|<$DqC-aIHzX`mqA'
    b'lJ>8LjOi`vvPvCK$Q7O8E4oalAwySmwJ<MOzg$C&rrsgYp&XaDc<SAJd5Vx#2)2q$zm$QxR5g3@xVLu<ZHKzV=`HNC3XP`>Sp~fU'
    b'>a^Q3RPPo`h*u+~EYx@Ib^)Ym_hMJQn@7Eyp?WuiSEjh6wF`7N41?Mt4(5KgOH<>d<>@WaWtCp<E>OL@fLDyT@GTbze_k5fg;jLL'
    b'G9qO6D4L|n<8AZhYLzm|PX#JJ6)+@^3r}%@AkDv%Es3{Hi+5Jx@l+tI2y7LZeo4XWXdKjgVkAJF0;=3_L<g5uWIQ3|rwYcl@rLdh'
    b'6X907vAjycud_NE$4o0i#px}c*tU+?wnDLO1!LQ|;PWaJ+p3*CU4)wlb5iLdm(yE{%PM(1F=UkrT4l!PRVcRYl6)O=Tr3vql2LKm'
    b'ZL2G`ts}OrP;4t;Y#SHA1|qEVW-u+byY%vZeV3)Cw|HV(xjaS4Dg;|areDf%zkO>{)*<0oOs2dn5x=-%TN$yfK(VcWv29#{Ap*65'
    b')`3Nf7X^VUr}1nRaapB|rwUmGjcsROh(hg?Vg+#-jIqfG>Z5h5==7H8vPzF_6^d;Yj%{aPh{7V=^>Y5m=nNohKdjSRJh82g*jAy~'
    b'R>9adEx-_kV%xdc&(=uYS@7n(uDW7d9kH!Kv8{r!ZCX$O3e$(HHOEwoXz4X$qV-^hNjxIBtRmy-_pxn)dLyEN!^-qa=^_1R7!CKu'
    b'*r($pH=S-Fkh4`@qZ&^MvPuT6k`@UNJ~UUtE5{yeRn6a9Tvo~Bi6N_0&?>ZiuYd|6(G<DrMHxg#7DuPIsLLvKJPBZx2*$Q)s$wPx'
    b'=Gb%m)OS`Z687gjWu4M31ah@XygWt7Dg;|areDgBNVGcd5Lu5-wmdgYZ()~JXgp=eDh0F(PrGe|V%uo-?reFcWVxnyDOjhsh|4Nv'
    b'JXOdl3R<O1yKMqv+r~uI;qk@hOfcTSG+8A%V%yiK>?r}UZ32ag8f;_!C4xW$hG()nS++c1q7DPC(_6B`D#>Eo*H=MSL1WulpBK|H'
    b'>cl_|J(8_vnryELOT3aCvF&SA<EcPa5!fm+{gT3&gkn)#v2(d`B$p)*nr<O!cUF<{gv7Q4$F{nBZ~6<pvUPcjC$^;#+Y%Jp5*XXk'
    b'R3%FgtjP^ixxA&gtdhqQLsqGvRpKHGClFt}8asSjLuByy&MaQ0D2`mQEsfZgpx8Epu`NxNngrp4>V<}_QUA2n6Rdis%N;bkV%vOq'
    b'ijY+Zwu(%@l>Y(%Tc&lIU9oK*v2BK8+YH9Gw44svb!O&EMiu*B0lzmd_Ep#S%7YAWg7HDLDEu+R-`YhTf_3zYooLo4Gu7LY3m=pQ'
    b'J}5!>pakQC)_fa-Ymx27aOHDSLkHC*C&8|@$YU)sG`AUEi?dK7f)DB%>N1d1Z0A|ejnj0RvFo16<DSXj3R2K2bEH<FmI^XCoOY*5'
    b'qjti!hj_U9e(bW>9>>ABE5I`S0wya^5hp)@_=U%CTN?Ut4cMmx1j;rsSDUcQCUk+zB33DffR7nU74>Vab`HMR)|H1iiY@?UaapBY'
    b';IfES^ce6FZ~ux0pYF{;*HArgp}2Qe(F<G_0Y0Wfz()pCMZGi=Z3VF@(Fbabu4N0wy#qd`3tSel3LgSKGT2_!55Zu1XThL3og94+'
    b'#l5o%U*NKcRpb!x5mTn=MI5o~&s#f8tX(#3p}2QekqcZF0Y1iKz{dn$bffW8h_#beYfNaDySRno-T@!u1ulzNB_9Gl7Fe~nmw?0?'
    b'Fsr5crKNhdP~1DK<O^IDu}VDze8dz)8lWN?LvE)MAS>g%5+qwF?wwWY1ulyKAHy-=BUT1&&0k_sO19#S4stcxLUHeak5{-XVih_B'
    b'e5?>7LsuhttLW-Dms%u~wou$VtI!25i&&)`0zP6&51)YQV#Pmw192uWTXn^@b;Pz6ift<l@mqn9;XyBWu?Q|&I=ZQ7$A#rcT(NB('
    b'u`PBx6gak>fsX=G0q7w44F;cJ+kNYs3g9ag_YU}&E^t}IDtrj|h{_JI0h8321GEbxzitD(fMl!7Dtv*<B36+@z(;}GSJ+B8T@Y4='
    b'=3-vBpVSrG$|Z5E5b!Y`13uym@MQb`n^`UyG+~CBt1GtE5!+&9nF>Sv=6jpMDt|p!rvtPVZ0A~A64Vvj>WFPIu1bX=erbW3BkXA{'
    b'ZxF2II1CsUkCyeih2q{>rC#8&2=Fl+13pIR9@I(+*~$!Y5KXCRyXGwv_YU}Yh07vVp+msO@BrdhtTfg3*;cYnM)O~{P~1DK&;>4w'
    b'Sfv~SK4MhlWG!I5FdR&#fQ;WKFCbZQS*2XyvWQjm81OMbIsR<E5d%OL>I`V9H9T#hxOZ033tScfKBhy!M~sS`ESJy(-?GIiY%P>!'
    b'fmcKq#4iqrUxXlj5r+89z{dzd{DQ?LorSFdPkKAp>(4C|_s%MOfy*LRkwd`82&y#oX7z0CaKR`Kl0gH)7K(dk6}iA=5#VDy27F8q'
    b'+pCNlawm)H>q=k$oVHNhJK$ryz-1Au<U_#61m|sgjiXxJ)*}C6v`l*_?wwWg1ulzNr5*x4CMa(kY_AZzH&+A51`~jg1!k@;tJDiz'
    b'76CqnW5CA<5_gHw;<iRx;~6&r!xaviT)@XGTo$nk9RfZQ6x(+0=wQ&;Vz&vk=HwYjNUqqHMr=z^Y)de#X#HL!Z_5|i@Gh;^6`31)'
    b'V-Ll>vr4(ZWf80BG2r8q*tV^ju8WzhEv!ytO!rXSJFDmgE{nh`(=m7@fmJdZHFq*8qOJ;17f@t&#kP6Gwi$|TGZ@>_&G!~Clh6q8'
    b'cmNf%-J@FzOM;-dd;#VDODJwxVCGLLLW4<gX0ubfN7ELH`)9!K>#HERVmt=oOki7Fv?^-Xo8SRHe>M7Sp}2P-&N!YDWR-jf#K~a$'
    b'%4as4M%y5n_|YDUduNqAo*1$U8r#mz0$wO?eUN8<0>#zIz6cbzYasEU{LFSnsG+skp=|kM5JYo0!Hj&XvkFN1T@3E3w#6j_VYMqs'
    b'x}$@haL7Nuts5LNKF~bX<FJ9&p(mY<%Un$(gAGAb9US(OYX-f{$EJ7zi;=;YX@UXD*op_#4(+{{X{!v64>V8p#RO6*lC`zdK>lPy'
    b'LW#*U?0K)HL;}4m$ELVKeS>5WTQbi!9*AhLr|8h5&@9#AWpto%X`WC>ZA$I*ZOt~-R4Ag|1(SorUMeTZ%P0fnI>jp}K-OiX#8NMz'
    b'^@Mf_b&r=zDqAn(1D$J-PpB@VW#7eUwA6-MT<5ZgM$pUo&=jwrVm#X^U#wKe#^VwU<eBzfu7w?5Mh80Avnv!s7dwWU&S13-OiVsB'
    b'_v+SHFYC|#33|C6o8s~SP}WMdz4NQ{uD|5f_g>bJ9bQHUI@jkbl<)4M*wJVLJEo&kTFITf%IxJ>6!J34IJ!=8fzsME0IQwZAQ-Hy'
    b'^dj`m%Q1vZTQB1So$&?&VpH0Qtfp~DmdWqmRvkO`k9h?2G98-Y0t((GGn`tx6C00EdQE@cYre%0B{{r|4s^y(2uwLZCZrM!JzWg#'
    b'*zjt5%{R@tf?h7irg#OXcr_4kmrd%aC{sPydzn&nco`k&j0X`=*{_S)iDeD*YqKgQtwxTUl(H1i%X(;vV+^-_f9_01Vj2ZxU_09D'
    b'M8%LxaCjLV=!|bs80X)w5?v-KS^l<Bq3PbsH8JF6g;PTF6jun&pX_ejcp5sZGaF>#l?vQ@nRTE0!UsCzbrj5fv1PrhW#U>7L$z$a'
    b'EBca>K`-;MDPF*2L9mv)V2Rx(VM%6C-h25cN_BXdVK2+$fwB=vh!I;R!+vJdD}NDF@4WmIW(ESiEXSs}{ymt{cP~q=4lknv)#YeX'
    b'z{|nvk;Qgwxv*ATL><0+Ic6mHMKDA3JjDrQh<3uJzIyp*^t;>_K2V<UVc0;~R<Bykx!O?KI;ymHgnajMk_dV^ADQ9=GG5=oz@nL='
    b'H6iX}>=>CHUe2JGKk;tZK-throiMc1L3WJsi|B6e<)0UVUarTcxcog>+jlP~%?>Z41O3GBVFS(9trIV@lI0bWBun^}{eAf-%w&bU'
    b'j53n1Q#?YsFDFdzyO)2qfUTGDfu`wbig50$WklGX^H|%B=1lfpE-Ijx>ChC9AZ^wTcDRqeBG=^bGCEM2jwWoNad0JcxI~MtlSz=N'
    b'$ICwlI_TwcY>L;v2c!J%<r<^I%jiJ!bTnbq_{BO1$->QS*sW}cx9mBWwHDCJdT5Gc4ES$YXy+wlE7P#G_c+dF;o$HxI#8aDrUd4`'
    b'*s4-&6z<XRUtPv(iwKJU#hH+oQAYoDiYHjD$^moz?qwC-dKn*RnT{q*y5LP!tAlwh8x+cNVS6tp&Y+k1*c2~+54QW&%RhgK!^;eN'
    b'SsoAc?d53vU^*@mY63V8FaP|zpqJ&?6xU-g<d!&Scjo<$ol>a|FQWsk%h9BdV(gZ{jmGmDjJGK`qObTf{~<3EoD!O+IDv2|7fHx>'
    b'FXyn&ec=O@>1ZMd;P&UsMDN<KdoPz7K`-Y+Q=A~&msl30(XVyIYcdGyi;#4B%f6+6h9U+*iWmedV%$v$`Rk-7<Wj_-p@>0{A_l>V'
    b'7(Ai62_otKE$Iol2)t=1Vi2T=K`@1PnNZLKQFvcTPt;oRWvIV}23^?ilbqSHPv%4J_jK&iMb-xCHzc@YcXbRsVx!51*=~F^G(yt2'
    b'9FyX*O1Ug&#3~9~MYh|)-S<A>i6NNJe`av;ZwK)KgUgfcVBXa8@zi8XXXSk~ArY&w<OfS`o?P{>Qyr0uxSs}bKS9L(1QYkKQ<&i<'
    b'c|X+=xrqB|5cd;A+)prZ|GH2Z%n1FN>Zql==kLu9t90Uif{6PGChjj2cAFsLemB+8*Jy%b*yp_Qt%8<dvi@QbqtOJ~r(Y(xHGzHl'
    b'?`Wb}dO8fI{C0H;+pXfxDsoxQ$aIacRb;yz+%2#8D4JmSbmnD~^lb<9D4M{xgR*Rr<#;slQa{;76aO(*LD2*sTXGCh8plz`FD7`?'
    b';f1}L@Oj@Xt|iA~$uYF#%CRL^TuZKuC8yx`o?3Fnwd9H|xfc`-`rcDZu0SVnwodhG5V+1%P+tEeELo1?I{u2$)V#h5vI@EuE6u;8'
    b'5Uz%dl1GeO@U1D=WMV$wQeA7YjI~&xxn1G4DANvwwG0Pqb*$Dv8i$?Os$g+?3puP(ZN<O73bIOuts>Je@gtd~zK<lM0%qIAXR8#K'
    b'Rq}XZ$SM`I%8W9_T2kX^btwkjAv@OjwZ3?nk?OKa9ZyJ38EN5se`hNE-@n&?De3NJ^7HR+Zzg<ft7Df5`NEY&(AFFdZ9)Z9AL=&~'
    b'wPPz<pX42{nm_Eg1|a`3?2si)`c2q@-c0bYLzghA{30MgZziY`SY6=M1yW1+b~CY6wGBJ&tWqzb0kX*l&?=Gkp~c<y8y@W)NZ4_|'
    b'{k}ql-Azyw!4<_L6D`4_Ho?#(snf8S6km1qxaX>}RV~H_IP>k|dv{k!DAstA?DAV3)q<Zx6~P4NBMXJWNT^r~O0<#<5BbR#24U}2'
    b'O}j`U!(Np~19X=`zI(L_vR3Pnsf@(8y>mSpmZV%jG_Ch_j~C*=JG>A&z)!HU{Jk>HcdshM^%mh{ZI+0Q2Uvs1?z(Bn3)j78qwsbY'
    b'Mh7`-o5thujP(5eSMTNk^|_)=CUudz&2YtuUq0?koZ6ZW3<u@#E=ApX7aioR(VG8NE6MEL2z6MX%_Zx!Mk?}^x;#RDP2yr0-SWzx'
    b'r~4-T*}Iu(>s@q^tJW-@vTZPPHvNWP<t+C_)7iTOVJ^_7l9dD=rBi7+*<uqp8uMy4{;z!`#k^(U#0OaxT``PfHIB-w4)RGdrjy`^'
    b'k@L_0gLo#=k!g+f%(Tv^Y82ne7@wpwxZYDQ%-*dI?k9ARGpjlMD@wxIy9}~n^Py>tB0XpbSdz)kbf%c<;bM#|yl31*2e}e{W2Jy%'
    b'M^76Ro366-Ubww?YfK=k*O_Up4+b7=u)QOy(V6+W8hPLEh7VE~vZLSrPBF6BY7@B{i%0`QJ2~58mW=kTo|x81%SdYgQWLstXRR37'
    b'LbhIkeN<Iq@~{jbgOmk9jTSf6)CtId?ZKKh^PigeX78$?NY)e6nxOntweyy(_)tcVax`k3Jx^Onj!IXCy(<p~*>a1WiY{5}j2hQw'
    b'qjul-oO6s=pK3ictx;;=Vhm2v?!CcC%o=~herNt!{d<HZI>;Fgj24@lM?3uq8T;|rrT5-VS)jafI5Mp>R16Kq*%hn|Rqdu52P4eB'
    b'8|UZ8c$-^B2l)w}#s;YaM3610NXENLMj^Vt5&c*7hP+EhrgesLRoO%~`hc_LGy0zG$yJrYy7ewP$WIs)I>=%HMHyl_U9(Rc{AKT5'
    b'js@~=IW(;+bndD}$JH3wl0mH-zoLiLr&Oh_chNz9!df%fl@_geo(%0kMh06A4787`ets=L-qj=18tH<$PU~#_9b(yy-t*yDyPm3_'
    b'!rqm~gS;~Nq|vs~6=kJ^yuN!EtNfw;JoB_hyLp1;nS-$?2K!4a>AvS`s-f(nDtwTiU}kiXGO|;ho~YrevV|Isomrzm-sMBnx`5$i'
    b'v>c>b@v|{~6f2MIW9Ax_x86ku`3e2T2U#pT)mfUVHN3S(g#C@E1gO^ng*>j)S|9L|S8MO$AuHc$`1djM&-&J_chN!C>G)BQnurXG'
    b'(YmwLj-+1o-81%-2<ZzHIF0i;tuctveBYH<=#j?mTpZ_a&1Dx=;e-4{!4@c2)!5yF6~VfERU<H|Z>`?%-X)0Hw!mqe&uLvi?&ACE'
    b'{riHrXQ-~Mb?e;>dsiL~va6(uk*|p9K4w#L`foMwvl%5roN5J5<IK}qj?r@0!L#M5@7AA_ZR=fhke}FR3^;bZ5oOz+%FuGEE|#sr'
    b'A`n_G9GTWg9}-B%J$qNSntSLVbpr5KC|A|9Q`u++n=b0ReasbA)s!Ib(vfM6^i#2QJT-t(Qv_+cify`!OYNoVR_z5Hq)tHI3gN1P'
    b'T?fb{ZL<BdYDw4N*_nk4<lS;;T35ik#aIuk(G&)g#9(8S&yE|B#4XP_KFCi%Z-sDGbucHff$!7EM;Z)e?_JdZc~_52Yox!84Vhl7'
    b'-#i%EcCk>BTndV^XSl=%`3dV42v?=H7<4GFRokpepW0jR)|il}O29OZE;w}zawH8D*cIID|7yaK>Z%b*-g2zqgPgJI1V&ZKIu4|p'
    b'&SEQZvRc-}0(qAYO>2ZQqm%8EF*wm+A7<OD9c%X|QrUVJ9pophS0M1%dkR-;tFE07#AK=VG4s!APmp)z(6mN*2)eLIH7JTUtaOL!'
    b'@4Z`!ZoP{RlBeTGVeb|LdbTGW`HWYe@7}wdkf=(*G|oJ&73%lv=&24LYoLW<GTq|JGmC^>RD}=n6V|I>&tJO$RO5vYhHWN8H<Rbw'
    b'EhRwS%}1uSKGc|x1ELa5Tg{7Bm!HMH^=^i}D-Q?xE`)Wh;%NEiYNZno|6{FCpRR&woON2u19^*Vh$<SQ&19@idrYK;8n@m>2l)x>'
    b'RY*jP#(;`RGOKl;h*bdhH=?RZz#hPGWMW51Zt!|6y|=1Pgx5B-ePs3X+nzo^bf7Y|Oko2ZB1Wd+QH+AI%a(Z1a}r7dy-Y_Yc!cBz'
    b'?|C_sF=4e`+Odu)XNQ;3f$G!|7$BV0{aP;8R25y-d`TgKUM|O`c>N#ojA|Bgco`XJD_Dld1AU*z#fZA134QW_o9$!iACm{r%X(;v'
    b'M_5~{T7#9EEO#}Y`bLDhkGQm?<nXe>UY5rL?Wpy3HxgIHNOD!krx8l)+)e2CKU31ux<y)H1I>0}dp^)O>b=QIo<kSlyI)H{{mRFt'
    b'@c&9XOEm<CUm5o6^MR((ryYiPh$m{6nj`2}0sR`Mcq&4`qd)PSTdm?hKkxjS!jJVGeihKK^}s-rA#kc~QEk0CA}FaCBT9mjI8Ddr'
    b'GlEJELcG`e>?r^$1QBYF?%A;UmogX&i0vh6<#;kIXKo^A(_7eO6&g<&vI-g==IM}04j$gu`|Js!-HTwuZTnuCeo0;5E8}|$@Vx|G'
    b'rC&>T+7t-v$GYGB>g%7sfVKPGFV;PS8?qg=-A^3b!G8B^IPk^?$<_f-w;RB>Z6*Qazu4xGEmxVg8^GQU*-$+lA&@4WrTZm+XNNqV'
    b'7_vhJ>=19lbY#gVL&L;@NFCh)zuo}qWh?kM8$h>%Jl+73)h44II;~w`U*GtNV;N-9LQmN;Z3E<>oqfIUQB*+it)tTXO9hMy)UMAm'
    b'fVMpPwPMTZUfxn&R^jo4om%KAE7Rg7*CM0KDT_n}89rrYT4dQlI~#{)A{rHBIESGN<J?K@C$TnH-q(5mqrVLf&N%{izqo`y8QA@b'
    b'HCm|Ah0r7k5M5e~*KLNNFdNw%njO-zEmp`59XHsxCGsQ!5MAnvai}jwNPRIv>WiHg;`x#%g8{3tm$m9c0ycoI>e#k|f3pGP-rV_k'
    b'10ZWp$>SmrJACAORPeJqKv6*kPuVzOh2w4W_}%`@kD`JM6}c^GJN=TtQGw+)2kmVmRc!oZae9lotWw7l63Q}o%Ek#b8eIyDulGHQ'
    b'3K%?P<HFj@uB&6$K18DehJZ7+El<D12crTV%pcpDWQwWmt5q4wfXAC8P6i>WY<UK;GfAc}JG;W{_coKkFi=1{@Dc_ply#tS>4=85'
    b'h}$K9X9pQi3Qhb7+F`ylGIXx?6l{|;FxV8d0mREz@NYJNY?b-+cmwDd$YfILtwz7C&ZiIxRvBXWl+BCV#pRy*C@NsE$Q~C8?E;|*'
    b'8Y4jMNt~tyVUUW}fE}l|_)gg#$`&Y;E$}Hjm#GWXO>(D<*Sil|69!Lj@#K}tILiwZdlWe0or}B$Y*2{C;?x?p*?4|>b1zTH@!~r0'
    b'$~f=}bl?>*uN0ROX@L|?I~#kj6~l(VYS-hk*uJ`szcP-$0v&%9tfa=JbW$Ned}}rfh74~_qzy+**6FU(TRewh9fx6s4#NsZ!*d}8'
    b'Q&AKnov8*$<Uz7qERj;Dw-lFE@_1s%D%hEsma+<_q8LU(t=|yTiVSRl<ovzrvPvCK$jwy1n`v5#Eb<VU-Oe7dCcnlSF^iMO+t$R@'
    b'Dsp*>kW~n@%A9-^5Xl?|8B7`fceNJC7ie*M3%jgB<0(T{DWFy6RIEG%#FF9oyO4Y^lIQt*#buQ;o+@M&1+6kCW)+NWqpcJ*UJkPS'
    b'SFy7wOmB%UtMu4bq1aZz*fuR`S_PYkgF!F5W=XKF>1aB`^IJTzt&Z4Mq1aZz*fuTc8-;47WGN7XkK5_Yc0$JmNu{pXR!3~BP;9GU'
    b'Y@3#3j)G0A(VA47*r!-rCr0g~ld3{+#kM+PTLog<1T_FfBf7}bFCiVRoh~w1tlzt))My2HvC2NSeT`~7CCDlnv`Sr6i})`PSo6o7'
    b'Io&pq+*u`$Cx)zo#<nu4{RF7F&`JD!d5gNNQpb}3R*7(IE0anNrapLOr_^x*m7%+lm$xK`RpR9-LRLXz+j$?v1nvH;QPK90)Ie63'
    b'x3J49ZxQVbSp|!2Y0(Ofjx+Q1J`-ZbX10J|8)^QfC%mg_JzBv47iAPiK7E)RC+2HZ;|V!2QCvMOa>xnH2E}oM)pw@W<X7u-YfCOz'
    b'Z5puJ1i@+(1gq^<k?EHh1Wb@I+a#0pXwuOg(;ug|6qi-<cw)#Z6|@RXyI_Ji2X^_?u&f|;S*4CAWM4rs_cYa&5{$X;6clW{IBhp+'
    b'f4^8nr?+@cOu9Tp$SMR{Wmd{0u-!Xem?`p*^<`7K<wdcPT~?v-lp(92C+4a!Ss(Bzv8|e9Ia9T4h)ny62d0+>OfNw&y#&GZx>Y`R'
    b'+YDxdlC_kGi6~X$ywApRlBTyrmsQlB5YS$NQM<G#8fK6;uR$fsV1%f4KWX2_i|w<+D%r9@udjlv!k|@Vfy)dc=+&$e?MxQC+p0A%'
    b'$LTHAWfdMz1+oen+pcpP%?43xEj7T?8w@S4+4331u`9OCBeu;@Y|CJ5o2Tkkf`C3fa~MXJqw~?e^N4kNizl|_5!*5p+oHI?JXNm}'
    b'1pB!s?+*qnYI;FwkNcCbXPjZUCrlOqDT17<X6!nIHCEh|{t8IMP`R?eJz=tdL*hebhe3V51@+tkAKp(9vIE*3q6-`(A7DbD4srbo'
    b'<GHf~ji(IR0qYJ~;qe9P4q2H4>M|e1Wrs4JDr5%*?GP8(K{(PwtP98^y6m6>&JZAwM*{7T7LW%W=^>T{7?oYHjx?SKvIE0*kS#dp'
    b'_dUe2?32}1TCAhASfSEl1##kQV?c$NMdlvj*f~<a0&wo^Amd3PkU|9QkQeAiI?zqHHsXj28Ycr9ClEAFK%DprL>7o+VC^Q9#SX<~'
    b'hdiDbvO@*!P!>Rzz}<u`IUz=5AGWZXJ3G|zBoOo<z;=)=tj60-NJGOQFI~3kiYN8*6d^khXotE$Ff!a%6pReCaX;`DI&)_S8c!Lr'
    b'0~$}xfMSJKSi4}i5=k}~df0+x?(9&;Q-$n+#*@0hECSqD^a8IL<Z(_g1Xnz%BXJp^#AN{E$+V<h0<^-)1&Gsk+pq=1+(9YQcp}IS'
    b'4BJ7rfEaK7AsR?aTY+l}fw{8-kEa6JK|nji1ulh9@+E`RwB&KL^kX&l(7c7e+*w4%lR{902wEg9-;1m@9uzRyax%e~k239nFLxk>'
    b'IGz$@j||#_mhWX~h6KBH6qDH{OJ|3hHx!pe@_1s%A{Deqp7y#3HD26Vgsp=)E^|;_7O5A=3IaX|utnrC<Ru%xrAMD?g1wf-+5%zj'
    b'U<X&Q3Stie?ZFEeBSSMpt%W}iCGBXjSayJ5?kqwVpbBD<0$OAS|0bx_VqP<*5MlR}um!-}S)^P*Du_iCv`D2r$mQ;P_0jhdd@jlY'
    b'kMMz9;=}JH_<Lmwa`^^7LBAJ`NM{%;xlTbEkz)cuMA#{~0!#^nXlKjL^UDTJfm&`>hq|m$$CE%s{s3AdIsh!ba<&XX>Nwi%8h^<i'
    b'ymD9Ie?LXYA_Q7w2Cru53?yr5X!a-uXAPE{D_h{ookeIoWym50wuo$jD;}VFG;7jm*rg%7nYW;oJByU@R3VEfXptGT%Fz0o<Hlkz'
    b'=l}MTyoIaW*+U2XBS7$v1ll7n-|K^`q(@O5%2KleNg0BUspXOCsN7crfazWrDg_oqpCZ9*HF-&zFmwSV!<(z2y2J|A$<h#Iy7aK?'
    b'2;^}DGIRtM5Nn;6#7TjUK(RzK8GlEz;(xWI&fJGnT*u(`DMD5u&?<9sqrk_YT2E}-{MovygQ>;s5nUyxozi215nU^Mnq6lPUs?ky'
    b'w09}|y|SJ7ci;Oy8yK2M5&Yg6a_pV>&+cCZj{juY4iH3F8ZvomCq>s}76+3Vhb++9P{1yNyd(z;)J5>gKT>)}((A}==^x#%ciCzN'
    b'CK#!<!kRIp8rw$CM#>{5!8Oz#zWX=B{#Dq&pW6lkOcUF=dmp<2K?kc!?N^)c{?)BoV1f~ND?l4V;EA<3yk+F;pmm_Ve_1l*-wJki'
    b'<Rx`mVLtX~7n5WJlx!e8Z3}4Y-x{|%feA(yu2Ay|@lH2d<BkB3p}hUytyK5^tto*1WzfI#6}dt^DuWxk?ZtL2uO@{_eHMN9Z`x`G'
    b'CKxffUQ#Nw(|_Kr8_h=Jxpl2y;R5<sK>yBZvI=$EWa_~s8wsu0>D&2AKNpX<g2y_F+7&8l3*2opC+`K~Ub)ig*4LS(7NDs?A!vGw'
    b'Cw(C!L=~vCEpWGuEM8==UoD&ZZ#K3#GLFusHyNk56qi-<cw)#ZXm(>RL<p!}UoBwIT@7#O;BW)pPH$0{RqA*`vKtC!H+U&`D3sk;'
    b'=ZYFjr}oa+=`Eg1o?f0JWEBFfGM7EnRb<nVf=9i`;P=k64gprOfnZuGzRQpB^t;t%2OduavV$BE6iyJZ@{6Fb{VusU$<p8?OAsd+'
    b'L7ZfF0=xtPE58WvUVe9f64GEHBZ!5JAQrMa!CHcVm0tvFFTYz{cF5z2Av@F~(v<`OEBDfs<YF45!8Aq?(-=WaV|UV(1i>ly(v{@m'
    b'7Nfx}Mi93cLEK_@(v<|kDEHEp<YE(}!6rr!n;1cCVt3M&1c4{NNLOBdS6p@|<EcV+&?6#t1VJYEB6f5OpuDq#+EW4w)dca0-HF%{'
    b'1eM&2*wHO;a<xOU0{H7YAUp685j%nal6w(5a%pkD#xb4>WCuASVn+}x@{5Sw_+1Z3l7`0j>pK8D5G-Gmr+t#3Jj+hbif&<%s~u>>'
    b'lLW<+1j`rkv`=EN$eo-Oxj>Syaf~O1>`;%$SrG)1{32)dJ-?hoaO9T-%rB=Uk*>c=fnr!C0TG%j5JRBO*p4s@7SLrY<-IyVw<*@U'
    b'gw{0;ir9ldd*menmmxat&SUeYwI{nu#cgu+&K`70fFkxNusvj(K)w6kXZ-^LuRmVWw8)W5hNxvDg3gxInq{``Q>S<KknyBYN-Ki)'
    b'C`*Di9jbT9%O+(iZm6rcp`*B=P;o=SBX})@scZe|g}^pL-;1t4SyGa|6l!_2e=5BG=HijM&Og1Zj|`=@(DP516kl|upu&Uwjo?o8'
    b'x!^)zr#jo7Rt=TF);AWXls&mR)@gLC6V$OzaL4*wYVoI1`9YT~no5mJspUSE`sb7<*279r|9byk*(Oi#zE>agUlH7=&QtG%Kb0CE'
    b'?C*Fgm6xl0bgj4es2`7@ZuM;O&^~#3_r3h^d(rh)mQ=Mbm0BNuufpFe+f?eGQ=aJeCV0KoCH0$Jsi^p9e@O6plO;u)!TwCOl<!N*'
    b'&aj-7_9@gmYtVSgkTnWu4Rs_`J#84-U<7QX-eSeRSw56p{pU3L&k3H-*!o*b^#l>Smrg$Y`o(HUeeP7|+qCMPMRX+V0+g&vutj8>'
    b'Wc3LN1q1u4b$qmZNSFX}<myRp$=m)!kVP1@NL<pmzI5xeGZ0O;mZdC35RA0<Bg#c`JXoR5fq7L;0Opn8=JT*@#u+-~jH}+Ly_z;q'
    b'oPO7H<mJl~a^z*WS})U<mZ9Xyj#Qjnjpj5O%?WBWC%DmkCKV^B(R@!TPOkQH8tvr-wU-mzULKZ|2Se5R9jQ3E+RACPl@rufPH<a!'
    b'Tv90vRqJ=8;&j_czS@DuamLVb#xRNWoI+uUMEZ}U;@_%q6k^$RYvD&gS%3)HIVGQE_c9!7<z=g;BiVW~VU*%H3hwNYE}J)E4~Fd_'
    b'+s*&(d-+i|C&Q7}T;R_TP_lP_%Imh!HW#tRNZK9(clM~`NuaF-U4LcSV&j8ux@<E#T3>CMs;T#f!QEE-eu|Ji2((9Cwp!oO@GRTM'
    b'@cNVGNG}i20m)!H!Pp#Q2k?BoIs8}xyE!l{Cy<t5>tB$UAQ!p9YaHVV!EF^-P9QDcoBo2l1l`gptac~^w^bnAR)OUN=AuG@`T%zF'
    b'5_C&DaA$`+o*1%2Jt8kbw{khp<t6C0J^#)Qbvz-*T7~5V<|0Ui`T%zF5_H?fzS^N)o+4z2-ydi1{V^5(@89dclyn#IEAuwuN4D<!'
    b'PkPZkZB7{FiuBvZBcdGXq#(yv%g3L&u+^?Z;{<s$q`NzdF+RJpi&{ejJeZHjiSS7&k?$UqA{!58(1V{zA^tnO%-?+|sRBN%N2E~X'
    b'qzuY;AFA%~$JmhSl+cpHI6vNdP&q^UXgDO}690;bi$~I@|B1-?&=K(#Ov+#<-4b0wK3&EK6NNk>*@6K?c7iR@CkNTZ-XQ6oQ$j6&'
    b'L#D+g+S3I|Ae#6y@+|b1#aTS;4V`S3AiBmgqAcaFO0sx>$35{{AkhCADHi>!LM%Q(g2CJXfyYh=un?pi?w4Qj_1g7}O@h+!CuCPJ'
    b'n1@$%#RvW9`5K09=O@Hg2o&S-O0AG9W7G3Bzt7fWScK=Z1c3<<_ytxxSdcvajDQ{Jh_H&M@Yj(V*mv>~K^0HIub2C<@2p3JR6LlE'
    b'UWUWIQ;!I!u;cW)AToaaoeUE>e_mb@RL52}<?FpX#hA9)u>ju8XWjPbzEUE3!3q4zSyi3j&eukcQtXP=bV_E8ZjZ8h8W+spTY+IK'
    b'$ioY&zK)16>1;%ohB}W+C887k`w`PZV-rCVXnlEEmP?68F<r)G5>YI~MjaP5y5Igzd2KZGK|+yyx|QS7i0H~-<4uc-%J02QhDRxz'
    b'Yv+x6%(x)_e#8|V@yc!RWM0$KiR<8X7}r6hXAc{7UOJwhjhZ%>%A4-Larr|~?&zrH;pMT7I@sPFHdn|SeE+!YAtiZi)bk~;J{)!0'
    b'Tp4eQ@Z)Ot`%x=6>iJ3+9*%l<L0m_z<0AL_Kt6$^o-c6pXkBOEI+(__@ZVeqX=z@_kN`=w7&J_Ta@i4)y)Tyq7`4EomWP+WXsJtW'
    b'C5~TT0cBhT|IHPUmc|4I#VYy?=Y7qYLJ$P`flI@EUIZB`v^(T5zut87&!{&yT?V7fxLo5Inz_lqkzrqTrYKS%AJ!uho~X**R>1SS'
    b'4`U8nA6C$Z^CT6>hpj<Kdp!EphbaU^t+2qtw4axJOq0(cIr`m)sqQjP1-u2!5at5i0{RK^B0t{y@aLtF59x?ZDh7Spillz`U=Dff'
    b'L4rLf4~O@;3LPFy%#a7m5n<Qj2*=8}aQyyCUBC+SEa-}<q;2I~2ly*EtRVL1@58eSXXrn1s~&7}wL}+E@u={=@QKc>j;l?z%R6RI'
    b'J|bON9ci@spwd<0c;^!hQz6X%R<LsXx;m^-?a$xu0Rl%1pJ+RQ5dT|Q$MNg?wI$=v2v~uR$R7&C`@a=G9KX&EE0Fz}0V|XvB7ume'
    b'ltUtL{JJ=-Q0&hNSV50S>FEKH`Wqp=@$1oHg_f36AT6h`VB}|6#Y2Cpqn%oS@61Pto)zj^@X|c1<1FixstS~Z6g<mjdS``j|6X!u'
    b'5A~_qS*E~Th!1E_^HlN;K1jj?<Whu5PiIo+2$7yTNS(jm^?v@d?Om^ccfI*4TOVaUg?87TKV7Q|aDWuBjx)EDBJG$h!#H1{qGP;j'
    b'A!Gmo=>(4V^BP&93XX+IljS^DoHVXF|K^HAORHlA<>TM;S~eG&KV6tAP`#;O^(HPC&}VoW{Ww%SlDb_@0+G`duzIsL)TKvNS)M{{'
    b'a)f`;{!GBA(RznWJ$L+Q)MdI}700Nv{mH<n(F(zQ8J35m-d#x6QCIsD38Ar^`rLA+kB~LG{91AZi~Y|CjGEw4%fk!Ey8{1eTijej'
    b')=|^AF#LYh1swH!xvh`tCwa1=I7VH@1>yIjR&dm5LaYWDThr!vTmtv#7`a}q8~^H>K}#bUcFnj}ugjjf;J?J5fIZWEL=q<6N+ukT'
    b'g!y`#DnHJ1pzRs-WS)@h0mKdU>X|yQB%~5RPs$N7o9NQdeZ3FPKSj6+A}_twzBY(Bwgra1HXRYNiMQ<#cVC+x<Z~jN-P38K_4VyX'
    b'3m&n2PK0Ua!@}E8|DuRZboTMTJNdC*eq8inZV&P`O}u;W6>1WSM<i^bOY$L(rU#@KI6e@3nA>@hukmQWxv>T;J|bTeUCkBoqHrtF'
    b'*VZHAHPI#R5Jy`Cw(BH#l`+k{E5Y@(`rvB`US(xz#`CN)dVsiyVEe@?TN7Op4skS1pkK>JL~Ej}i$4wl2W(Fuc$Lj8M@TQfSF$F$'
    b'I{D-1<&WT=gZA_D4eL?-tCBU*)zcqGSAPU&bB0NUXC@>>-{CisHPNN?5C?xigp?j4tn^TphSm(p8u=w_qO1Qu4$X%MX+A`l1)wa6'
    b'7<Qd~`O(?OFrDO_hQeAwwt_X6-}l_@*v{71_dxc@M`R4*ZCl0N_vT05D@Q~OBG`!F6)}jn4GMSGDC4O@_Ru3D2GPa({d(Vnm>#Ec'
    b'ov{`;=eI|~AiB7}<KX^|5chW^oEUY^mSTLbUI~Nf;sB3>13VH&5mI1@i#c8_K90mkcfJCzJy}>H!`~1vxcq)}S)-RYDpcaAu)xfm'
    b')vSjEW+t-c%kO*cfprkQREX-O!U7j_-n6<_UwxEssfP%DBM4FXCCTqxx%oLq9hDn_D>t$&Y5b=0TBgffbRE87Fwz7lxf($fO<IoM'
    b'2!+1Ys%QVzZ!1*Bh?j!Kzba(VLf01|9;a5dlSWv$Em{1zED|Agc(j~B3rSyuIGx(XhwVbI)>0g|rHVT{)bWHRmQke5O2Lh^+XU*@'
    b'gJy?1Vd?y(i)#_%UllKCAsPH_@dEc7T6fn+<qQ0KvGqpFfr@cNS<n3PTl$M)NQ79TBFqy-OVN>_HP%vO@s%WFyC7hNi)#tvUzILs'
    b'p>z0c=>naz1g<e!3Yr9ATiSKBOo?4`aTL;6uLSWF5*Qt>9FpE*g*=*D8D3*^fi%0Whxu{>W5tyOelOF$C~^0_>Ct@1V6;d}D$rY)'
    b'$Ped3fxmZOnD|yUK<5Lx-s-~Hs;=*Sw%!<CZ?Y5)qAS(<Y`rnO-gHUq`w9{1p?$ISmX}iF?+OvPeGB}(vMoh?D;1#j74Uo4GM&1<'
    b'S033HWf{s#%v+r4&+zEHDBya_OCil$e0a9r3cTLtQd)7XxAJhk6?na^rLOAw-turhpzCcdb}1-mnwGU&U75x*)^33^jTOu^u5ADn'
    b'lA=tnbT%((e{!YK<D~$Aj2&H9bDph2MLo5gM}SHQ`BF^yS49N6f#Fw(1mTsbedQ+`v-Yb;bK4`4W5Bvy<e2n=xQ-|pRKEfd@t=}l'
    b'kiRU#Ag*MGi~~@h`kWjSV~~S#4B|SRWF$KT6lFLi%OFRE8RBgt?A`cfJSn7bct)ThLL5DJ5)IMC()0TA@syyEpOI>a5L?f^SVMGi'
    b'^Tff<6T!YKJtW!?A&#Cu%Qi$8D^DD}JQ3>TN+2`OD&LT9TV`<qhjiN>y9!r?%Tt8Le@4h5z5dBLDTj31RC+gl8c!J-{~1Y#^jg8^'
    b'L><yCG~;gkWjs}A{Aa`+64Y<{XL*O@>N<UWf0ycklx^c7nTG_)aQ#{6A-RON(&%GNkoZ;t<+oPBhXi$*{#o)Nxn#J~5aLRZ6jyp6'
    b'#wCje^GWfC<mxR=Ly{|jqFm{a2t<N}xo%`2F2Cmy=(<RBK_Xr0kbpu0g}N3Ah0E_1*ZA{zVrcwl#0L@x$ynqEF2AR)@z?Q$#D8>%'
    b'xIcjcUJG^q<@Y@CA6=dzH2yQR_X(8pT8Qs2zsIie(|F3z_|H&5rU#;4cVv*sCF_-juvdbly%H?$HIqUn2z+rz3z=Nti!{W&5+v`H'
    b'VDQCE51BxTuRDUs<P!Kw1IUpek*@^He9c6W2^9MJ6IEn#0WH!H`$~}9SAu~SGi77~CBObe8kt=Eo@oF#5+wYUVCk>8NQ&}N`pD!0'
    b'R;1D4nV=5O^guRC7ID^-M3U(iLUA|#A=3&)eSC;eGJ&E~f1;F3E+ED0`^OU!^_4@^k_i-S`V+Zix`j-v<G(&dX#8hLCKD`obWbyx'
    b'T)>If_m8IxjsFbYWCAI`7sAP}om|R}PA-A5L9&#uB1GEWx|n*Mc@~C<F0qt%K{rBzDG`)Rp&M#8glo8Am-tl-X?FO}$+Ru9-r0f1'
    b'Q-<t-P4SiV&0BtbhQ&k6uY3a>&|j5HG3*t}PQ22xsSD_!53zU(UUybvHjJT|Umm8V$eCSZPveQ8u`@V!0*kWzXf2>c*_G%`T}}V`'
    b'uzwKcG3Mne9b8a{H}kMU*WUnMe|QPky+zviU_RhQT3)WJ!IfSJk9wvO%m>WN^)k4wL*Y@M6IQxy-#cFik$!r%6p}0e0CkPMjwgW%'
    b'VCXrfOTjV%V}Hr0Ey?ugT37M%6rr(W>#8i*Hl&ZfB|rZ=8SAzrdpC9(PZ=6}fyXY}LhYWkt<7&;ivHpndl^p^8oPpHk4w?hSESWP'
    b'`#)NwoeA2KtB?L&R7Lmy1g|TieR=lod+E{skM_}*o1$d_C_mZGpnYlfZtOgsu(1m~cG(te_mJO)!(WS^!8LXnPYM;k&~?R2@y}PR'
    b'eHI52ysl=j7P;0HJ&XehURRa&W!k&%eHI527zdUG425*g*H_Nwzlb1iOSE@muj5Iel30MpE<pJ<KjM+V%eQ3#E@fBA>D@aYLHlAQ'
    b'r@8=*vMWBk_ReD^(gJ>OT*~9Vl5Tl)j-e&py4*doYrW-%XAjytUl-sFyVl#acOEMlCh&V{DH;1pywBDf!|N?OO1ytA$zt473GSV*'
    b'OAd`)>y00ARV27~zTT9)eI;Lc^t}aMZ)GWY#$S|ZBM3|^@OrCDiIQC3n;xCV1zvA+4$WHv&JX7Uy58oz7ghq+7Uj0J@U<7W{)BWu'
    b'FK&VbpVN{ys7K`mlZ$;f4ffpxvF|2W06Hych<Zj~@bY_}>sK8pzY3K(>LFRa1PVegvV51{tFH0$cq-8N&yd?DP#XGA<hIEr4xNTP'
    b'bb<t;6D$#(mh^@kCAUp3ndmfxq7x()onW!(w4_VqAh~UF$wj9j7@Z)==md*KrzQC!e}&vOxqupJNJuA0L^?f?k)D$}`d7$plS@)M'
    b'4FE`jWTn#sVd*)+qps6SM}Z3U+Zl4(<N|G^0ouU7_YAph0z2vN$ZeCWi#`niNP@cP3GSkw$!!UOX6(sr$pzG)(M?ZKH$A~XjhWn*'
    b'TtE%FbiWJew=?9n1PV9bk=xQO9OG{6Je~?P_A}(R<N|8YMa>zTTk#ONEx9`D=>o36=2kpJZc8pH1R9<2=zNHW$Zg35;GiL1fX|0B'
    b'<hJDMw5JQ`0-X<M$Zg3bia?_?9<^^eL~cvB@Qw9*)5G<a4w2iEtMmT#zK8ZbLvBmA@Qu6g%@6H+hTN81z>e4Z9@_T|xh=Um@#zA_'
    b'!0bzh$ZhEs*0FvsT~6i#eeW4^Te^jH+<ot}^+t!tZOPS{|9aoU`EZ8ZmRw>9G&<?=`SAPo_O@#({NKOVe<|trp0J;Ra^3WV;ROI$'
    b'@U7LAuq+R8jwna2ESS{lN~zR`IL8WJ_vEG^;wuQe+aBvbEC|R=L8$y9fsfCJ3V!cez!BH?)`#-}U2k*2#akeFw%!C@Z+S^+r(Y!W'
    b'QTqzK-qwOfc6~2Bv@g2e)&hjDWWW#Yi>^0M$>7haecZn2dRtTb!S%iR$i51%w>1UtD;dN`=Y_)SZB4=dreuK52ef3MH!1kvlnn6s'
    b'P{Hq=F_!9DZ|^ieIv*7L-Zi})T;Hn?G#3c&^VFO4wy%8fL?;0+ALva=`ZwhROxpl2ALx>j_VjturO&g1<qmYcG3|>7ci&qda9I#c'
    b'&Z{>m>EQZaeZV<Eu$r>oq@<H8#rve6hT#5By-7)D*Y`f@ry+=}_ddn&!hnCr9p)I6Aq|id5<lswywBI{Ny$>Tj5^rNn9;0%5gD2('
    b'aR5A&j|dU*QxT%?9x8!09?GDHKFb~al*{D1ho}_5L-mMUl0214`tG3`b>ksq7_aiq$LS>}0U_VLl_fztUN|K26#t&U)9gJV-tK?_'
    b'_Mbc))))BTcMq13ArI0a^0fR{sM9=zVLi0SkTBmF%C!2I2-6($eEnho(HET{N<;7hd*oX3k%M&#7>EGi1npXaIwbZOVHf>FZ+wQ@'
    b'*iMkRrDNzfAL&C!sun0|dV&TnL96DD1kOkG(6I#yU7Jpjzme}s3a><hNxtS}isvdy@R}ib&CE#@Ps)cM_`Mz>c_UY<r#|qz9wB$j'
    b't`v{Le$Vha`b?H&$2!XI!Ugc1bcD<eA#Av(a`O;2WLuFLh~F|y_4;`g&cKSfCveM-HPZ<nG7z(6n854vYRRx>#Z24gAz{e2`WV<H'
    b'7^XY<yo@ohI_}BZ*m2Hu5(ftM8-~e)KEX8}MtvUV4C0x3gq)2XYv#>+kJwX>kg^rWIm6?e`ThP~U{bD65Dk)iy{BUH5GWKou?kT5'
    b'LsOYE1sjsgoCw&y=Zw_BLr-ANXciI9?vw{2d&}Tg&Vs)lHt4ps2&5g4eI+f7=nkFxUYYtw36y**q3cd{K&+qWSIWbL$)6a0Jx%aK'
    b'-Vox%!bZ#sW78>KUk|EgNZUXNOl-s}-tH8euc!TXG`K?;0c^yTo+e4|!$M!0<ee`0H))c*2-f~4O(Op&Ns<>?+215dB4kZ;#pskA'
    b'`$dxEAEik0BGQU*T;7L-+0|mCcI^wm1vh~sj`TDca?i=@5hm;$nHfqiF*xEm^-vt&iN<6ZTraa+sxLu;$7C5^F*IGCgFCH}fGcSP'
    b'zcNo(=X8i|*TYTO#RnN0aRx`sv`dbx-<iQ#j&V`uMIO|{M0w$%1in+?@03kyWc^M7XL$i*v{`J^!#nw2lL7cn^vwB8ocq!x_(_4K'
    b'OLSR71tRr&wU=6tPBcXYeeIJCCp_AbzvEOYMF6K#;9Mh5Q%M{y!fRRu&NY5s#5`@M<v~rW!nwxJaM06kS|8N3Dop(UdFiRZ(wPp*'
    b'uNgv(nl~9jYzpggwqUrxXu~P5yiV(z(N|O_3;3isPKCZmkW;oo=YlS$SB3C(4R9tMhG^Pg*}4|%%O>>eDgK`7|7MEoa!MjoJXvp3'
    b'8)bP}AQ)+1n+JR3A#2GH(zhIuUGOlf*1_Nt0QbldxrORjRBztX-|y%G(|muX3d9j?$(#59_|9}hUctkpDi&-Z!K=Wu-f04Hv*SCn'
    b'eJ2CoS&qml2t?+6&-ChPg6^`p0-zw!_UBoW!PERK527rz?Rl1BP^c^DkNm6OBN;Ar+ucyW6HBHb7nySMg3i9wAFQdS@lR;0|NVEa'
    b'Z?^A09S;?liWu{SHf`UB+jq5ocsA|w`ueN2!~Ey=`pa#-vuX%%Ok&%*Hs#yRw!Z(JIA%aw)Y-t*OkJNdZnpM69UTH4#SGg*9&YXN'
    b'HTGaiXW6#r=AZJK7rfc@S4;5Nuzzm}0WI-~ia<8}WV&Y6f(L!ggO+<;>o~rnK*o{qZ;k?8Bq^|?AX4x8l~<;>?V8Cf{oj7E&)odH'
    b'2<eJdIF9;ETB#$B(osT3&gybR)<+#nO2>T!`A#_^=cACa!yVUlbdg%9Egl6HPlO3AW>KK%BD9Eu&;q$JMwrfGmIR6}I*WK=!zSo!'
    b'`G_D;e87c0-<qO}3p-wjF%a&;2y<c2M1j%8g&hYMHa4%&ep|U|O!aivy_v8H`r34aBrv*ou;bvtM&|;`gDuN`=<8dJ<Fvx&LODVa'
    b'7+oyb@xp?Q%>_9^5Exw?*l}=RW42B3I?K~K^L4SNN9!!X>x`#$mR#%X-FJ%FHvj+XzHL`_+{p6XpK;#X&ETEiG8h<n9UE}F3RR~Y'
    b'(-`!>4@HKUN=jRdT&dh;yHGCeTT+b0OE4I*)*;k@Bx1j&MOr0hTYm^KAc^W*sc~PUwvC6-0+J|wlNQyfh;0o#%X;nsBbsGqu?u_X'
    b'ef1%vfF$C*rp9}XjRgbK#Henb85s-1Tk{O%yzU7BNyK?gjq@5G3-J&_KoW_Zm-fIU9D)VTdon;0C4W*AICs#y>O+VCNhEGgEpanK'
    b'?`jVr0VGkKEG>l133^+92n8UCWX-8nxnjI57M@?en_pHmzibm(4p32*I)wg@MAfv^B+ap%!NGH^kEJ-#9CL5*ln^Xuo>s9GCz@ps'
    b'Idg1haPU0qqbW`_&s_5u6ZE$65UMf~rIOMknG_ni{xD)LFPdlmt#cWgR=O?;^`d#^+dNCq+uFlQL!Ibt?OP+kA5<dhMYGJm75(t='
    b'EbF5mUNp;m+s&{wEWq=ukADQwJPR#(+d^-v4=MMg%~ZUtx79Fz2SI6iTcw(`DQdFywif2zATZTqU1mw5JUwcu7!I0e0iI`l{3D3w'
    b'S$JzVi|{P#;~!Bp%i>$RS%ha<AN`1;Sr*@n=0~{TsE>a{(L8(P@M-96{UK$KBueR^mVJkv(j#1c)JH#}Xr9Hl=2?Qvkox#Xl5tYL'
    b'HO~@UjMPU!l4zc#H|JS`=UE>GNuqf+=XeCjS4i+Y>!Tn^G|$po@%;2gnV;%DDT&@TzQHJ};Cbddq7fySXS!*YV<T5@W`ZE)iFz~N'
    b'W9xnKY;?Vu34#<U>dkzQt+&N<(lwL`vQ?_6A?cDAiWL{_M3Gh6e1?RC6r3*XSM12@!)0JvlqI5@cuILEh@MCvQVyme60X+^!nBB_'
    b'OSgQK@?MZ#+#!Ww8p;(BmWD0b2qK%f_T(X(#6wCCG(_I@YVm;<QG4k{wh95UI}K8Nt&0#eluPnT8G;s)e=X?0pxsh~rSf_u0E{uE'
    b'zgCc-g#=-bTo#NZOoJuJdL=WAWSYEInxKUgVh<8A4M`Ciuozjdq>K?NvDb<ew1{L(w@eoe%1IiqBw4S#DgzZI3(FN2tvHcYT9!0$'
    b'cGO^wN~)-JpA^7VHuBt?wNq@n)o@)4QDl*Js{whl2J~k2iU8As<!^Ie>$57WZYbVtFC1${zU+f1-a@{th0EaV>U|A3MrJ)7#Tlt}'
    b'%`KwjT?-N~);2HJLSC$ei{W}QP78UlH4<ERn8ewGb2h+Q&BThlSlhf<3wf~?E{p5wIxScj=gJO4oZ%YShn#MEdX*R@vPW!B3DTlL'
    b'i{rxTeKi;@NR>yMvsx0Lh;13a)U_e;U|sWI9pu3}*n{mQz7alo&G(CuM@TAjsQ73svKzZLyvQbv;ui8>9qhlx)%#-kW!lUl!}Z)Z'
    b'&mFFi=-Nmkn}qg+_^%%JUwhxugH*Wn>`UyK)HTELj+?p`B;M=ti6Dz$-m6*Znt9NB4IDcOHP@5B6L|*;T^mkh6Vsk7WD^hCq*psb'
    b'Xslw{S3{XUHP#l&N=vJG=|z6)BO3>kbN8U%YF7RNk}30;9~>X49AjJ?GwnK|YlB2KnLXD4d9DHUT+K=!4I#98_-T%Jo2pAxBj)S1'
    b'Du{g7(0tbb`K|%<T}^ivt6{dQe!rQ|eD$WpbZrEYO<a5OkWC_J6Wgt>0gAwW?W>uG0_=j$UWsfH+f#y+1qrlCf7=yddWXRMw``%n'
    b'%5&37le#t}{%dUhYlQsQ2>P#Pb<>5=sRZ7;=3RKc@2WeDUqz6j$bXH^e~pm;8bSZntZurH44m0lvmEC)%>JgzdfP{&qsV)W4+#gz'
    b'drhGCYF2k#35>p0kHpnljItBg2vW_n>m@BD{%cx15o8n8f9>zM66C+eVh7@X4QtivcBAgPHk`;Nraf86CaC|~-*6>3pCECBQFDcV'
    b'<gDC6qusR;MK)=b8;}>9KrhyIcU%U_+|gV!;My&YD!a`bqo-9HB(h1Gg;F3zQ3ZOjw!7gn5Qj@BbEMu7*SS+Q&55fiscS(Z#4=|M'
    b'l{bPc;y{bgO0C$xwdWZ2<ty!&uRC<tLJ(QRwI>f*B!U*vo#2mxqOZ03C~#%C<s5>#?yBzeXEyVEwrmpH6Q&eRpiRt5PU)QptmczV'
    b'Y#x1O)aq?wB#PAR!IpP|Z1Vc<`B?L`chm39pQO`1@21Q1Tn%_P6C4sYLn^f+uOE}ZnV!>l6W~ZEI1Fq%s<!yiOGio4ZDI#HK_%!4'
    b'4*vFqTI!A9ujIN>PQ13HVEZoWwe@u)K?%37T{n^_7572!R^AD+i9h7Jk)UK;`E?_Sl5nXd;S!XDOK=jdUKO<=Nw}|FH%h76<|JH#'
    b'l5h!5!quzNIReAK^6N$ts^mTh;RqxxbBA0v;$&^|>qa?^n_CdNeHW42I)qP90`4o<jU?37rB*CWP~p6WgTHD;Xr@1W-6*GcqXpU9'
    b'caglUuNw(Uzm;A$k|^!=K_N#_+AYCpw`S!pAZfR+T{p_9-@<|f?z_m}*4K>$rro}B-AJOe+a<xAfqYj32Y$`!eeH*@8|AccW<e15'
    b'UBqzf>qdf-ZeP1@BvIP!l6=lU{;Pr07uHl>>ciKKQqnln{8tP4uNF>USQCbs4_`NuDE0P1PDfDcEy1a`W<^V8-wgeZt{df~a&AE{'
    b'_g%Dd>+42>6L00$jU-CGT~gOskOGVjxo*UW<zBmPlvB>pf_(0~NaxnqjRYm%zINS6qU75pv7LjwSTy<8ZcxR=4_`OR>FC0OnC`m>'
    b'>DJec1Sa3guNz5}eEXohBPjWn;N)AoL3(FDdfg}|sxu49y6>W@TVFR4lzRKxbt8!qa36Gd1SQ}SoPcXr^nKy22(09~QA%Rxn+F>}'
    b'sx>rq!LG>5&<L#J@uIoZw4NlZ|C5F^c3)HF5tM*Sa00H~AR_c{%pF@id#1H3o@_0O#whOGg6!_QNbc&)_d}Aqacr&7gp|{8<TXTb'
    b'v3vF2;*jL-Ya%^@5^xDlz_qIzuJ{H4!c1o3c(+mf6+!fOv>?L!F8aGl1*3=bcdy3?T)Aym<tww=b)v|Fjm?9NAZ;D$!NwJBT?BWX'
    b'O7xtVf~WrDIL<~8HC|Yd<b4-8UbV@X9PhQASo5kv9IY#vD?@U;uL<}FO28#J0oShL#tEiBSk9f;C?QzP7oyEG3j)3GBF^Io@{l<1'
    b'wJ1U43?$1GD_b^+FOc&Qlz>Zc0<K#X)hSs0w~wz;^G(dllzP<CZ#9&DtKsz9bs@e2eOO=ibj49uWoDX+REfNXlzLy&_Gu^qSHlUo'
    b'ZdF*PKt13_*kAssc@?R6ZDv&*q(ntzsuhu;)Qb_ciCIxErh{gVWpY5(jS>=-kS&BAp%OAQ0oSd{>IlvvSm)o&@g*Z5+S{TvqXiWn'
    b'ViOD6q%W%@I0`$@oT@>cILa34J=Kt8Z_6fjL4}9dB!D(q6G%q*q%-GM_+p7z*4%X&42ep}sFjcrR6?df57w=U>NJ>1Fy9BqCQqli'
    b'Y}>91m$j&bOg|CfAvQ6fO~UGZu@W-d@&_t`mnnOW=|+ea6_4pwJf@-IF%A2!aYg6&P7Xm`J?bftIKrk^vqp=G#~wnF8Y&*su<x48'
    b'`viKLDZltU)9MLobfi!M4ypCFY?2lPcnF;t=DqqAX{3R?*X0?<@(r=#Oq`NgKcv>%A~e$r`a8rX4z@{rn?7&$)HKsZ8otB##m`@p'
    b'-UX3G+=BiNu}B0hvL=i?rhF`LrnIdm-yyNymQCV<01qKFBhV&#MQHX80m4kUs+myJb41e&sr9x<&1gY^huFk|HtFdiEfj%`OeSi0'
    b'WijlzhB7yMk{K)VUTyPUE#$pg(0lb8gpm>2bre?*lyg(DM!h+&nHq6OuD4~Au%N+1NX-;%llV4`-Xo(v6%T&SfK_~R?S}MvTa;!?'
    b'5<J8r2DFG<QLth0SHo44#3$jJvo&Ws#v#4lmQBop1P`%^2W`?*Mmm^$cCPfZWwnjG#`x7*;zS<oL%7mG9;^dBSid5T^q>bD%1%<F'
    b'i-xmlLm7p3wO)CV2kV*#>md);!yas0y{~yAM=P`&(D~M{7WbPWz1|kFnO>0KAvSTaP2$@mdRrdsOla-8tO_j>qbxmI5aA&fK|R<t'
    b'WhCOk8op!mk4$~8N2#O44Jr1vY!VklcnGZ-=D~&)X=H#r*m|BbWe=}DYrXUHTzjB8dZr-qVMFs_1LVU7(1#7H8?FFGVCM*u;u-@o'
    b'a}`?=@)?rsZP~;wsPGV*1kfgH@<=3$AaNFKmAHQFKlM9i<+BBm7aN)v8z3(>f?jM`-EtwhJicY5yT!T3x7cHU^A|;aY<wcaLu_I|'
    b'oAkF_5%gngl-uy_MU7Mw%aNoNEua(G#4O105Sw_=CU!;H7l3h6)@zOqXcl~`d0>ufMQKR1w`CQ-AjCtgl0d6Ca|EHDY1K=KSt(|Z'
    b'&DEa`srI&Pk`{z`2)&sGZPMR#CCHbxJTekzN!2X1$TP*Qr~$2r-b^nD@erFh*e3C9LcNE7Z_S)PUvulLml9X^J4xivrsmHk$e&H1'
    b'KN~hkBoi2Et7qfH_0zW9jp{B+y-l{aWs|s|#6w8VP=7YANY2oF0>jdJsg0M&o~>H7VMHWnv>?SpY=U~T$-Gah7x?zqmpwR{IWHkK'
    b'ejGQX+uO2<UC`noHo?5vxIrR`<`V?I3-RUr<G)~#+NRsvvPf8v;vuwe3bsgmn^aG8o-%Q~q1I&hCV|z@P7-*srB4e|Jj5mjv`J4Q'
    b'iRARuDp}QdO=?DL&0(AO<^Fx0$SS5iS;#6Lw2EG#h=?lG{0hZ4718)6=t|wEN0BvrdkT;>5@?N{LQ+HVSi>jkXy&Rr%e*g@kx+GQ'
    b'kjN%89j%7wXf^1=#x8zrpp2ftIa<UO{EB0)mAfN!qeP47Xmz8b)es%620hr=-MbhltH&`fP>mwhvtMG5zP?*;^&ql|Yfm1sNd#@;'
    b'y44lQ>M@)z?YL?-^5~eOkfF1?5fRerMo6n6|J8v0YwYg343yRL$k}qtRHiuxl;)Fh*M`J@HO+rDkpF5x|21|uUIxnQ*~&bre4ByK'
    b'4W?_ui)>=slY?x6`meE@>quUYVR>+8eB-t>eCOoYJLyMC5?Lj*C&Y)fun!x%*>2yc>Z%zz#5}czBeH&VBDNwQ)-Ik1vI*+Lrf!wB'
    b'Z&h{8EPa}JUz(_R*M<|>#Iz?1*#z@o)9M6|WcC=|iD!Xq&0lMdqm*0Zu9YaVif>N=vPuH2Lfty+;JPluo}1-}Y~b2t>by25@?&lD'
    b'V;$tjI?#_z-JO?#a(guAHgV2VnKhm*Q^!l}+K_m%u6eQ!@?;(8$)=6>^<ac8v|U*7t!w4Qv7MN@+06RcvWaU?9<oUUZDP7L)<NQ6'
    b'itEe`bDNmP+d#b1^pQL-@@8H0W*y|sdeECq-L02_GJLA<syII>F^5v*N~sd7?%I%ev%Yz=9`a^A=*_0?&dWd<KF0W#9XpQ_&(^8)'
    b'Cv|OjkxguSa*#~|Xp=s^;osocn(Ms-SMhkRT~VvCm_#-S?FsQ^5r&^_8IHos)5~y7G8+#W4jah3_T&F~{O14br8}ObIp`4T9{nlW'
    b'o;~FeuXLb+@(97BGQQQlB`2+E3{7g@^{4NzyZ4N!OUY{hQF{pSkoy$r&_1Fjr2(So+WUNC>JHHiG0f_awukF8o?fY>06fDXq)G8p'
    b'gh~5&IvoahqWi}4eNud*{<UTcT8<jlo5iWqc8sW|0Ij*|AkruL4CT{4rrx>Xs;fX$(@Ll0bzeGi<c8WDtx;j(`@mG=ef!87i|wZ7'
    b'Ao42vDe9_yY(oq~Yz@TZuU2fTXcs-#n<}o}*PJ0}WUH_Z2}0H%M8Oq4MZmR>Y#OSx5p*wAUnIWSMcZm~97hHMSKd0_aKhGh(_`yN'
    b'L)fN6sKoT!l%8J_iS1%b%9$ay3B;CGyfxT~Rr8WmT?fY}w#w2cn6>%51t6<oYSOeSdHxU`+CH)r{Qy~{i!J-&?Jk;`+lcchh^v=v'
    b'`L2`rP!U>>HB3&`m%aE;k-F_8YbXtobs(~4RVRquaM(6n^&+2m-hqcF*t{@7>#>GOwrG`9{t<GzePpfELu4a}tX*Y@zm9BVB+H&!'
    b';_vhA#GElVUXO{O_1M5<VS1I|@*$GFeQaH{18k8l&e+B`yU1DF93dyZu_eCwZJE0J$m*ydWbGkjf#z+(voEOv_mK@0hR9kFS+}|)'
    b'!n)|W4$5(bhvj&;pKn+9k+ozXWWynphXziw9uOYx;~JeB;u=6)`;4u4ICm0Bc3B6l#TKTYd%oJUF!|h&ws9ZX6!kDxtUzR+!!dXl'
    b'71u5LR!w5KYGQNn_Q-n3H?}Z|p6j}8KSe&di>xMcLuAn?)N?on%ZRF(50A{SdesqG>Bvgf;z-!tjz5G%)526L0}9Q3T(yluTs@3y'
    b'e6xcygHYg$$;Utr9KYawd>`2aMUE{@Yv{XsJM}3l(0y!8R6}gh7*y)+?$jH#j*c&~T-j_aXA4MTQ2B$A)!4z*;{BDSIiApTA5%x8'
    b'xS|82Pkkk&0|RWezJmC&Qgd{In73veG1eMdhaDV!ie0z;r)XLCk@a?rtOJpK4#HqvOf9R{va3kUdr!=EpvTx^cX$qtKBcbX=~MKw'
    b'``CuyhuB6C+vhM0mg~4xp<?;I=Zg?qk1TeF=V7wX=c`Nqwp{3!B)R*@CN+u~docP$T^I&W=~`!0M2;#dfnTh#8$1tFma4AX?lV-s'
    b'ySN%<^$=GJ;`$tfK|1KUin$J7!<uw~lY+eHyrToO7JHa>mAY=nPZ1XHBTK;!kqscS&tVu3^2%2B>DbOX)p(Av7I?)mL@29G9YVYu'
    b'z|f3<c6lG!ydw-V+Z2fGa~KBi;v-!|&vEDnx8)F7qlh46%^~#B0Tgf$kVo$$Ypoh0Yd~b5!!TGE6E94}GdA)~ZR8t)@u|m<wGguY'
    b'5EASF1!qJQ*!#%3V1~$g7}@w{7iUMpmtZ(?-i+fl*$D3L^85)9uIUgW@A!ro+%ApxKB__aA*u;PHFQbT>J9EO$CW3Jv&TJW$_VDG'
    b'RmgcK!lcT5?zs6B8Tmf4c>y0F8{zm<pFeKiILX!&k;D}rrbVL!GuBxRA?pqyRgZ5FL+?_m@8g<=bvqG`K0OCvB9z`WSGY&cW3y!r'
    b'*NU!^EHcK`2M6IA521#SVC+di48M!4C1r-lVzDRP1z{qrK{NBb8|I}XKGubqMQ0z`sF3qcf@4q57nbRb%%=gp{XVjJZ5tq)z}S=S'
    b'f-ra&J)fQuXN_BqNR@NX7};bALe?Ha)1MBCJ*`Ok_i;5o4RN&~uFpZ31m``?(PG`wY;9v88P8a&f`xDmhlmX%C@>?E8rVnHDH<Xh'
    b'KxChTFbNK?EqP@WUrffD3n}oPa%*V)ojOD`fgrkCv1r0RzWG-Lb$ALy*mMPH3Mw{q%;l$e+i{JFI?e3d`v~Ww4~VciL;!*y@?D_-'
    b'#6G?u7y-Tp#MgFZX-GHcl%T|SdBit)fhz~b(PL`^I)nWoVip7u35&%n_7P4*0)#z`aD2O?>#*DWwPLo7afOfdWI>G6A<`TK6(kF#'
    b'Id&0t$|(WD2}JlgOoMfkI5wp@{mYkSYtDo#oK<6lgTv}B36@GQtFD_*361O{Ofe1-CNN5+Hwyj@xJt8@LOT_OnIuARGO{r#5MOtQ'
    b'XbM5a$zsuzeT0qn0)!oia9A-OU=gd>G8}p6w$f8IN3nM?c1i~j<9LV!41smnA_<s%gspc1gweQFPXIt5LtNy{3*v0##9?*EOz8rQ'
    b'QI04Li*op`^BM~7h$L<HG4^WgO=~!U6+4GRgIao)8B{GZ@e(JSC}Cz?ej5uSY!4CWA*gIwEYP!$aj+!77>#D7&gH;5>dHW_RhqhS'
    b'NI8yll^cdJ%GPQS<#34L5J4r(LcyVZjAK*+jIp?uS%r5r9NC%`KxdA6$G3uJ)-Tvc*hK>QhtwhRNdy%#3+0n`5%!9rfP+YZ2>0O~'
    b'tecPQbjR0ZHC&sRR!fqf?gAwcV{?cc6hS4;LOG~?jLCTc#s<W=5Ak5#Ow9UhxsWjy)T;_kIT?=;jxK@-`$NR72r6zCiCgXCtCJPr'
    b'>tTH3+nrozt9vHY(tNulz&9li;+qbU>LRGbSt!-Dk8t)%1qde);Xb@$p~zOfcTg>OXZSla*{l}$T0S=pVQgUuC0cdfd`^07A7wYZ'
    b'9mYCZQSO6077XHrRw6}=_{@ZoMBbLy!GIXMLxj`_DtsOasqJGMR1{$AKy2NL&=RQwtY@RpR_Da&NU7D_k5_4Li9mGYA;NG3l|BoF'
    b';r20()(9|;AjW>h=!p|<g~s0QS|xAXCZz50bq<S8J6Ni#zdS|CphY5g`{<@P-h&+&(=w~Tj)Q9gedEiRRUIQU2THhj^C%7=zV;Bw'
    b'J_3uOMUs8H2nQ0Jg&i2tGOM7D15?lp$Dth;pg)fPlG{TcwFB`DhsX~SR1htcAKb@R3(mm~j%M{C9S2iz&4l58uK47<Ez$mq=@`(a'
    b'#0?^)NKjd{P)czhUn4jNdpMTWhjTobj7E$x@xOt+=Q_m42nUr=PHl6DFeE_*(n4X#eT4IxCqNjBWZ6|X$3w|zkrVqZC!{&PVkc$*'
    b'wSseS$io7}*dHQvNl>Y@Sm<&e<vhd%D0>*?_;yF<(pSR;>Z#F8(A@Dc#wK_W<8+8@CqYHiLfOuJgriCVgcFExAJPeLR}u!kuS$)D'
    b'TN3FA4$Q?1a5O8ex^6xtLb{J|vSV$F0LHTHDxiaPQ}LQSug{K;4wn5cCCG{o9?ZrIurQ=rb>4qYRCO2SsG<{~>_C+Jzz$k3J{RcB'
    b'Bs7L^iqlt;4?V^q5r}a-L?V`;qH2*u>^{C)TLHci#MiFGTChUOc^E6sj<++n)q^H%AK#=gk2=DVcm1Vl1XGv<g17q!8$XU}MKG#m'
    b'SD~E<>XOdXr!!fbX<72M-f$fEh{^{LV|$2zFF|G2LIK}>jBQE+j4g<9AKpQ$$sH5PD^6~pMrL5Qlf!$2b4wt?;Sf1ug37I5kR#ql'
    b'IlF8Elmm!zALNN(p{3{Qhk2cLtQ#(6>CWTSf~r&M5OHOKO0R|D%KHe15CqCo3PiXM@*v$bO?k?*5};}hX5v+Qd~S+1qRL|C5V2^2'
    b'%CLoE(fb%DasrIe2v;BENpDCW2But09Hb>?1dvpkMz0A(*dHQ&O;9<uQ2Kfo;Uv?K^Dx5kpl)iuXi=QWY57jEUXzcR0Ag?n#5f%!'
    b'B#l*`17gxW#*|2aF&f`WE0w@^q!8!1Ys#F~e1?+5w_;2YQXErYe5)6h)=)_{ATHhGYxG!8PJz*_wP>D#`Lc+E@tz&b#5Ygn|A+Xd'
    b'?3IA{x<iDfHB^udiB0ziTki!3qbHqSI!{6QT3l_&SK)z!0kN&wQE)C!1o5?0ez_xLr!`cP4GK^9D0^iEC`b4_tKRPDqcA?q=P<4m'
    b'cVCzB^cWjRi%dh3;9K(38Y;?$1gLw2!!Rcg?`AKjhj!Dj^nh+@hk?1ZSP5s0uyq6?Y!8v4)?oEHBt+d~9EX{Cct?9-J*=a?d2X6z'
    b'5)}vIbqNJTL3}H@m_UrfL2}dtW^TPKNd1g(P->{Bj(4+{*wbM3dEjJ+x>g$&n@F73BdI4&0b&KvkWl!xEVYJWTYxZik1)9?(B4)c'
    b'!me{UG@QHTn*XeLJJOAAcgzWpBE$)xA;Iu%d1?(swjhD(9%G#(`sxP6*mo`mR%G7_`<S$3rpu1A5XA`NyjUp%V(bqRs@72M79>^O'
    b'W1OeF0Amkh9N+HfeEfG@msZQQ>MXVre>yK#mOzBlA#&9kD#?Zft9yK1umXG&h;JX>F;M0fC;XSWY?*q<H4>sQ=77&jRlp)!1`PW2'
    b'veg<Y$cBWgdxQh&A;JcZZS?^j1K(x%f@R|Hj&H>tC6YNt*pdekc83U9Yp5g}lCbU(9;<ZY-E^z)j)7_KH5UVfc1IlMY}+xu&RG!O'
    b'c!-R(h6=JFA?qIB6r%uNtebun+QGXyGvy_g)ifL)EPKcpVV|&F*uqh**md24;hvWTtviH?^w^U|yXjY<9i*G{RuuWE`qFjzstkT+'
    b'jBwNmMA#l8Y^|Y^Y*5;|$5?wSz}SKq_n{r6qsxQ`%iT7dq8uuz*cjvF1Bh`rMBrLOCE1X~b&s%BMu2bt5$;1f7G&3&qm_v{dMv90'
    b'*VL9_9zb5K6c+Pvu%usqf$BhZt(OI_dxV`GN2bwk`c-HLt3LPaO2&rpoJu^Ny`-%Hu{DPXUTdfz8<f26(e)t-&@~{seNe}N^kFrX'
    b'#d5BeX4y?<o*pA?z>~0p#r^cE<KcURuX}tWMFGAZ#y1|=&3czae5>S{zgAHFkQXUJ*XMMI{I!OPvLONN9^vG?0O158+=p~LB-uDu'
    b'JGhqm?|FR|sov#f%3*7?hvojvs^jK+gs?k&wMt_j8ttZE1#~=IY^hl;%r_^}wM{7r;*}I2&Ug(;ly3=QYp5U_lEm&Y)<z33b|A)m'
    b'P{%{XmXTc!YQs9U%7>a)JHA(<1fGUH80w+bwW)_?0ACcx?lCq&2{1+@T76i@L&cVflhAY}%-{or=kt>!W|<qpe60Y6dT4cN8lZ?4'
    b'Ad=l9?9|xT3UEZL59<Ula5pbkq3IqPJ|fy}YKtCWtVT^k;^kXX*%~Ux2E?*^e7*Goe9>rDAJPes`eBVt8V<he7DuT$A4;OXl$R=N'
    b'L4?C0ve_Cc$cBWodyGRg0*tY4hE-4}K*g4ZlUW=G;x*S3n?|MXBrCOzm`@$ym{xyr8sB2sdO<|HM>*+nObhL1ScP}c+Vj9p<xDaa'
    b'&CJPWMEAqmYZPH~h?us9O0pq2?G9n1ToNE`KwSFpPK31(6%(i1R=P8<(}EcsJc0Q7LnO5|RE!OYYWMh33IcpRjBh-!oAY)wD{N^N'
    b'{T0k$v^p)q5`q22X@ZHTUKH2v5jKJ>JhYo(72d&W&NT<y6UVq%z>06GjKJ42Xnk6OB?4*Hb@M$k+daZIjD0P%n_(5)!Md5aUWqtg'
    b'D{vW}pV>?W(MyBYrzKb<P_H`gzejMp$Ji4IFm@oueQ*csrfF&Znwh38CqJ+f(->j2IxWE>fo9e9^c`~BJ-)#v0lpE$w-4<kPzh0S'
    b'7OmqF%fLh1a#row*D_djnt^1{w*<EhRE!M>ZubbsIEs4Uo$SQ`u}<nH>litP>6vkBUaSQ8I_UPnKr-lCa@z(f#fIdzJA|#$Mu4z|'
    b'&#?ZGZW>M^HGH3`_$sZIX-T|kll^HB<8X-Jwt)(<A;Ik)V;XYg;oa<|01a4guFb4pUq2zRY)RdRm4rbpzY3I#XCNu`Ey-;Im0|;u'
    b'+daa1$dHG3vKIoxI$76g-DECe%ZRVBOf{}P%!?It`(Pj;^ew?{1C?Pzg4;d9dHoY0jCHdY0yJQ?d1%R_j{Sm}DKFMgz!+hIZXXOJ'
    b'guW%XZJ;u2P;k4)cwC!?ceED+#5(%WUz&wXY(ZGFyvaBxe)?<>;dF@Hwt>p9A-U}y-#|uyZvye9&fU<5u*R!KyIi|D-i57&lxhtm'
    b'gT5uUZJ;7-P;9%$IJ&W~g?6+T0>nB>oV!zJZr}q%JwDV-qp>$_oeLnw?hvtU0~KLIV%t5!DJcQM4n){=4u=NQ(gG6!#+KtzFI?>7'
    b'j&dJipB#vAJVb2UKxNpV*mj4pBOL`8M-byaxT8VA$HbW;fs?}xCzeJL3xLhP1|e)<kwD#b+(1z+Kx(_kSNkx;7wu+T1$PWc9#&Jq'
    b'btAFROvM{yT+?}}3JOHn9wN4FpfYSoY`aI;DknhLf(ZAa9RuZSSuVRXOx7AWq(jVvXhgS&j#LCu4u=SC8>ko?6x{A{cGd`R4j|5b'
    b'cn9lfjcu8BJ?i+7=s1L{L=jA<Erzp&B?E2OeGAqhzAU-jqwJ#|qKtMku7W%kjBnMuCCdf!iH{R=VoMN2xUwsXVr&kP-ZoH4HYmN_'
    b'qa3vopp3@2`aq9`__c^b0cxQWU^$dm{p_)C?VJuE%Ki}XZ3C5M1LE5~!pS88!X8FAzTHW^NH?U$R~wozq?7RE<xle-L^vHHz-^$i'
    b'Y)F8+!`Q3j1sJ1Iu0GV`pqfO@VuOhzAoIYk=jCyX%SDBqjvW~KF{`Uo2QtUMD8JpKo7cV}x@afUD#+u&ip0P{yqbGiPs+0lWE7l@'
    b'U9uX)*Bv6iZJ@$zKz_T&*8~#a>p*<_5RZf8P?iE0^KwPZo)$zmiC#qo;u{Z<-!@QLHYC5@BRsBD!@HSQAsz>1ZE5zW6w?mPnR(Rw'
    b'>>yaBy(Y|?_OM`Jf061T>M2NqyT^H4v4(dvtpYtBOi&9P+fprh$t<RGmgg8{<4~0CArjmMD$j-_xO<F4bOMYmh;bk0@o<uwXL7j2'
    b'O!lGGp^8>(n*xY%I7EWmK*iaR1b2^c66EKh-At<hkB8!0fhjzRbGBkDkq>-v8U&|epNAKOa)2cR`|H#IDkB0i+#SwA33Bw%j;2+R'
    b'CqTuQ#IcUZd|QfhZmUj!U_TB4Mc5o7!EN9Y?UyCEdwjK00(=dKZy(+Xpe|x)+47#3t?Gi*P{8;u!Y9%o!u}8uZUYr)Ln7Qg!g*c@'
    b'5cV*_@$GI>E9#l)52$f`L^Jczk8`+!atcH_9U{bSpaN}Bh`Yzx1~0%lfjIYJo(N}g1^(A?4lgH4)%>F|#st<xL@@YcSC^_0meP1p'
    b'h`UGF)7YzyaEz-D^h79!OYvZ?nU|iEA1v!aR5C~b$_A>6phHBs_4f#H_vprGhuWqXvONL9tDh1V^sKYHG1s$l+S(XVmyqmBdx+?^'
    b'`!2!l4%4WHnh!_^X(a^c-YAx?S(lMHP4(lNWsE7Ns}&9r*^b{Mu-zj{L+0TCBO2f8p5=_aS>V7h+hIHDN)V0CLF=wMNLHJ^OH{kZ'
    b'Rr@qteHDo8bI^vMGp=Jwbi?W2#2HzZrP3vw@F79$N(7&BQ`d3(J#yMTwqrhctc$b~`Xlgs>pAi`OGqWIJ*!Ej;|NA13J|jX5Gief'
    b'DVARp((aLU!|F4vi?kB>L%JCGo~Y$MbAp-W609<#$JlD<R7<c}*jhyUn<TV*biH6rP9VB=r6G-Y#g)5ZjxH1LwVoqY;}tm@#Da=<'
    b'$4F<J?-9=Kk&Oa{4h<t4-|V91?Zt3~ca18?nM_WkRv8@ykp2A_$!z~Ug4sQ?$w-*rF=W@g?^q&Ay%d?RIW^xHI8mKw^iF~7XUE87'
    b'r|%KT?r=@YOSlU$T>Xj|3cu3yOpu(I2`log!}z{F2Dk$F2zhKw`VkPv?vc&y3#xxHWW%a-4oOF-I<l&DR?T@gV@wk{FyHkEL2Lsi'
    b'CcG?%-D5iDDKv28DXuc9&{cS@6|4%iiRnfpC)uPddSiQp2)2R3Gk^qkkE`{PyF3)v_+}Tkq+=rc#kKHayuT(20g4l=L!_@Q%#-ty'
    b'@O6)?S2T<hqtU15APiPRv=qmk)tOvN!Ix-GW?xG|xSB&GuPqdq0R*pmWb=+SL>7xZ^>Tdn4Zi1SX6D+^Qb>%5WinYvsm{WYr`UBm'
    b'e2>g^k8AXPh^q&2eGb6bxAe<2AKs`eNA*}|MYlW2L0M52jyt99&Q5)YymgOj8ZwqyFy_<?@Hr^3_FSB-_<qN739H*a%=O3ys50BZ'
    b'f?oY)rTHFV>t}4E$`%`7>%gc}FTM9(eUN`*EQ{Pl2_tNZP<@btWxQ0^ZT~%j);+RgO=ky2oqEwdyo-r1u4aw0z#0otRQZ(>v>H2D'
    b'yo<VSr|*%m?vXV^O$7(WoqDM~2gaRVUY4Gb&C3$B8hco@>-oykgCsC7%UAcv=9d{D>%q8FFR+JnvBsG+8*FA@uq?^OUyrfXmLP2H'
    b'A=1^DJmX8k)jg`-n<1(eMD;lcgBLd`<{g`l?3Fm6ls1i5;=Ck5E3t<K=WW;R_#JZ9J+AoxKg2b_xW+d-XlMVrDPhbik&2b)v;<iP'
    b't;7Kqnt#5k3~woqy&zQGW1F-a=Cmmg+vhM$c#FX%a70mYoMNs55v;==@{0p3GVi)>+wTyl?r<gL;t*Ff_VgTv2~cX6XMIo0854&0'
    b'R>vnFw@v-fV~bU91z2F-cU=$PB~IPrOGC!b0LP%7gE0Z5<uT00965QK*f*x_#JwKb1jUR4EG++gU5S*qfRfZbvPRn>vRD+Vm&=Q9'
    b'NU8ZorxloHYnFr<-r(iM30jdO9E0k!$IbUhQTNE&;hG%57?fURkfX_6b4r(IJ!Zp2h;f^wwnvtr^*F*YsMvMee~$!pkE}~HMAm`G'
    b'J_lpaF3yBL#T(|MK;-*(E19zf@{c1NgGybu(|3ta_t=KvdK|$hR4<DcA<4Am1@xQ_m{`zB!0(usB`8jjV2Q2gtIGtj(SVZEJ+^VU'
    b'A}25o)eGV!Fx2Kb+!k4SN4Nd9)LM?wb-_UB+C#*qaVf<YrKWpi(=cX{z*tl-gqJ`%=~;5vaYaDls8slh5WYt?K*~c27S+;Sx8rw6'
    b'On10y(te0*fN_m)cF^*&H1jx`CI&KRqzZQ0{KsG&o;pNcnjrZ^NM5=}R}a@?w41aNzk8>f&ucQxNk?B5xAX|7ph1MqA@b4$$|nNy'
    b'(mlc^c>%%(MA&zwX$s7XnqwD%x1E})rM}vHI(#*e0`c{Sh)WYBod}9c_Xs;<1qgc(;m}p)sW(WYHOuMwS><MqMUD~HHh>7HL!_k%'
    b'DoKW<rF(pRFamth2-S0_2JPnd8f};vOmZsHSan{#iaJ7EnxMjDP+YplI1W|P(T>te{0{4==6l?FP|%HZg|?~fdUW%LfatnIgrx~8'
    b'PKJb~du)?a0&LM}Ra)^K_%}0?74s1prbN?{9oV}7;u{Z<l_sb>8I+ao5H>1C0m4|!%B;%&39i|DUZFjQ4{Elu0OOFb6<WiQtJrlN'
    b'D^!MLrF)F?=MFK}VC<@wy~8^CkO{8=byWtp;@nmvsmshCZ8V6nJw#ZVpps=sSh`2pcrQTMf(Yx*+0YPCR^Z#B%7Z|xG&CoA%6#ek'
    b'A_~Mf93m}EVEHm2E!|`6loencV2tD2-K+;d%R*Vim71Cp%DhaQHO~c=K=vVZh_p08h0K7obdRvNTEIV~K!p3S4&KR{VKrA;&m^->'
    b'6tT=^i6FY>5MgP8N}3^I=^oz@k^o-=;@gLH43ul78zE0<OuLrDcqN--jIfOkMA#o9D@{;wGbAhBBb+D*5cVL#eOSjpDP@(<q$Z_Q'
    b'a%j(+kok%Xyhqq;lpih~A}dW$nKL9S-63q1a{`1Dh;Sd)v9Ji5W364!b-J1(mQHl*V1g$IVGB#c+f~=icZf>&_);22EG-z#GONIj'
    b'1zD#!QH|L!BKyyYuffMR{U)Xa;_D6(l_sd{84{K55jI8%5OyHKVMS%>f$X}#hXu<eQ&ozihVX3Ns)iWbYz+|Oc!;btK_$?ztaOj_'
    b'm;(jvDy`)1(5@;jzfjDNp%+zxRqs!LGX)Rf>|lZT{_500As<jyy2sh8G0qN-ZuKD^2j*tYEWDK?Ju-nN&Bd={lnpr$WqXLMG(n}&'
    b'psaL{aj+7MvG|r<g?JpuRpr?M@tme)d1hOQ=5AiFoB<IIhe%2jR3Z&ZO7{rI7z79h7~yz8M`!v0!$q&NB${it663RzbxDB?%<2$X'
    b'X@bh7L0RbzWv8@+hgpFr_kkXyqmczVTstb(ihb7(5(12aP9VnS5Ls!0il+ft=^kJ5PJpig@$JJrNGA=4W1HG5yOfEg!v#8Ud9m^+'
    b'i@HBVSel?BYDieRN7yJWK-hx__hBCY24VbseMT({-mq^y&X;ydIS}D=h_p08rPPqLbdRvLN`P<z5$?l0NH<f{p{ap@S!sP1p>+ap'
    b'%aO&rtpE#W=~dUw_eo3lD7!HBr~?@1va4VZRzE%mcOqY)CeF+gC|yLSBZ2t3LnNgMDyjx0rF(P(Nzip5x_y`@z@faEx**O(PrO>I'
    b'Z84r6V@n>yI36M?O;C9?Bq`k^oG}(496^NrO132dtF+=oL(R{RqPuZa%Q=T-Y(-f9uD?KyP*e*PlkV|NY3xZyFsfx&p&hKNa~7Uv'
    b'&d{0F+3}T{nRokrq<u^v()JKJX@Ux_0XgXoV^2ncF&fqCgF8qkZOf&d?}<GVeJL*f7@vk+)F{5;5IJdrimo9!=^kMnv;g4%BOKrE'
    b'=3E32*qsa<rj1-FUXF=lj1zbwPOv0=f0dd*Nq9(5y2sg)5-3oiajibM^Ili0rVYz}%ynvCZ%iH1o|FfXHit+`6I6^1NlN!9J10RI'
    b'i*Bu@^002!Sf%3pkLqHUBVptC9{XNiTNGn|h^RC{h1syEbdR$a)I=mO#^qLl9;B;=KS}YvteQJA3pfchs$w>f1946VNlYtHQ14}#'
    b'=^o>#B^W0VW4%%hR8T@<JqrtvbQ;qKRIq%WT6NKUN?dx;#(GK2pXV<+=ASElnfuh9%-pi~xz$@<{;f~bdrj?6-<`&e?#HA%M4DMc'
    b'rOQHj=0zJpWE0n(JY<u2h^VoK%6-MM#;ujDQs6DC#P*Z`s}L-BraLJ+f+>H7g20P5jKC(jPwh!VHnE2Y>1wF3R4k>tXvK@HV%w90'
    b'tP&0qphb!?g%Y%jHj>CDp*=;wCK{Hi>ZMyXNEa*+Z(X#Z1vb%(CxUEZ4iY`pa0b9Y_H@yL6IsNxCkt7`A0!v5VFuozVCbTaD6)xf'
    b'PXV$?Iz(twL*-;csm;ZwlgJv0pYq!P)-bRS8&@jV<})IdixwmvtZ5#sfjn3Pd$4gOitRro@3?3qh-~88lZR{)4-rPxP<f9~8nLxu'
    b'MgFU4{;PrfR|^ZLsBWesB{3pV!9@!a@6|T%)k5B@g+)im^q=HDCC9gD!;5TU+mnNA5)Kiv(@?pESjukEN)lNmv?s)Sb+FWh?$%fb'
    b'=Hm)P;1+F2yjQn)BFHA@5b-n(CG!jA(-v(wkxfi{vXD*uA+lq7GyQ$*eXDQjAkP68Npq(Er1Uv4t=5Vc?USzUlMdP^ae*=4t$-es'
    b'wik#|E!vRml)mkh9@;72k>`rtC%MlFIW1c8BCFW;<RGhrLj;gCByS~@Kw7ksL^cWS3E3%eQK;ChfSB@?SUzacj%2qCizkBYVh$1A'
    b'(V%XWKz3)*f)iQ9v?mK$#2+G7qu)?l8p_oy+K3{X`1TYao1{ZzUNj`(BNTdBv_T@9%n_dmMSO7SoBlQ`f-DmPiIhbfl9*3yF`o!|'
    b'Zn$Vne-{<spyAw=7Fo0qL>6)F$wL;2hsbegNNhzY$kEzJB2P9pPc}lHEG|*f-$UUdB||BTMH>=NHZ@N+L7wb8;vPMQ?o%=li#EK-'
    b'Cbm5}$R^<s;RFpyV+e&47HuSvO+tHm-H$bIh)F!(L>Wj-LL@b?XkqNZmL9byf-GVVq2@QR_`;Byf6;;yS;Vv_3t7Y;LS}Cuu>v8P'
    b'{i2O1vWag`0kTOtg#6ur1pfo__r<4^$Qp^C2=HCa8&vqILyzFw$^l*aq6I6k2(jl{-UzaYJA_``fIRskdhtaYL1Yuxo;+lecnBT0'
    b'fhgC7blj~CE%04SpW0IbY=Tpi>uzmDD9XhI){9n*z$%)(*YZ}7RqP>@&jzCP7E?YiTJa*Q*!JWgtAs;nk_||NEucwWw2(v=3GE5-'
    b'UUA}R+pV$&io%MBg%@o|{8zJhBFHA@5Gq~+a!QM+co%Irkxfi{vXD*uA>_3Nq$d`U*Dl(KBAfX36d;?VLkM3D%v&rVd|k9bBAd*9'
    b'tcCnooCLQ&g;+>{Tu70+Xhq`7+UCnz$d|>5WBZYf5XXuMMHj6EkyTuK@{m>HA@rLDqFEKvZ?-m^$eXpzo3)TP>tON*)vdD*%)J}Z'
    b'RW4ePc(Sf}vJUcO-y!gf-6y%v(K{|$@gl3(_T(U|ghS{M4V2p>q(fY^kwi8L?FsQ^af(RYt+GgFkB~xe(T2pAT|N<H6LSdZo`EuZ'
    b'grs|mHk`;Nraf86CjJnbIs@hP2x;mTZA6hxe0vIzP0}HxZU)Tj8IZayKAl9?n7!Bld9gUfU5{RXG6_T^Xp1%^K5S?{Y=C@NoEWaZ'
    b'=R)#%hO}XePY)t%xc1~BYs5oHwhWZX^8(3MYbT2Q*U<de0Qs*t`B+@Nul^J<)uIiF2OFCQ8zB!CA?teBViKaY<$cO0=``Z7NJG^}'
    b'jNoDGl`5@58u3tg_Y%9g_t~Dxm)!1(ggN<Z$c=iPU#HAheKq-a@=x9D1^E1v{69Bg5~jb)ubDeA`Pm^qr~KE`oVWRzg5tlpO<#vJ'
    b'vD-{Lg*thi@xSM$&-v%m_cq&K5VagZ(xpE~(A7raXq<Dl%**539ztK`K1p50ZH&)l^-T8qc`O`4?i4>q?8GgMPhs^0_WJ3Iz_Zty'
    b'_=rA7d$f=-9nOaKUjl4l4j~94=*0Cz544cB828xle=X2sf5>)HZpHH&Jhf``e;@mRo!4P*<?^)lesDk7+iO!kt9+@xyS0h^u`j>c'
    b'l_9maeeZfSa(p*(;+vo5^^mzO<#lhw(D!bq?4g}<TEMuNUSq0X3`f@u$3JTJc=t6w=FZgrqvlJ<K!O(c{}dKCG)d41Ebjg(EN)bO'
    b'5B;z>KmG6dFMj-b`uW%C&2Rtr^dG<e{r3C6|MhRDznp*h<>&7|e>?s9@0Y*-?JxIVe*2Hp&p-e5_Uq5nk3TJd`%%6%{m!3%{qOuC'
    b'Gl)M<_n)`l7T?I<I{)|2+wb{X6k=MK@5k?dJ!$8sH#lV{i+nukON!}!y5G;i6P>d2;BS;olZVdvV%(W7+TQbukj)j(Av$%wJFhO`'
    b'$Dg`U_2YcYuYUXDJzQAItt{T-M)!MixBJ!VTRvZ0Yna1cZ_1u;F8b@~o*g8w>_y#Tyii`0&R3WGEnd$VJ6gZT?fSQ$Q=9*5INWWt'
    b'$&$NU?OcAkSUWvivc{gRv$sjetgeR{)oDyj$Emy4`jWq+^GZn5N|>DlH-9gfJYp_+j75JhuEhMi`AzevGQM0j=&PUpPS=q*{Z3tn'
    b'#s6r3&7WwdHu7gppM0&KJH@HW%ALQLe{#=9!xOi1o!=>cy?n3iw&cIR=M~+;pOt6DmMxvl-_bVM{H>)W!&K1X-JRQ+_LOt}_Z~u?'
    b'&)3{yhBw<f=I1ayePu=2U%q5py|loz3gmfk$@pF$7B6n+SGX?U;MumtO4&i2Z05Cc_u@q6F;z!`yDx2;zk2#)Hy!WuXXn4FBg`#!'
    b';q0!O)1sH<f3CQw`BT!gM&_r9S~IU_A(kFx4`W*I@^_X<syy;9cG~S#dGG9RmEMOu&eYR*zdpT3?#mQ<$p0;F@bu<+#k|!wdA!-v'
    b'-<0;I5fLV<YW_~lc)BpHyq-U`etns|l;(`9+N(1DZ)J`4#fp<PZgm~^*J*{H!yeLqrbtw4vm6FWU-E8|N7(eaaT>pQtUIU5=)TY6'
    b'UY9UL#r*LJ^;q!y*ZFU*d5yW{zso>7<LvX_F8aB6`}$_R1)p%Af72IBOmpq#r`TG4JH~U`<;Y(*M%QvZn%cSsRZ*Eo>OA+??LGgz'
    b'%<pNmr7~uoMprkgRBrX2?NrCsy|hfl_sF|N`D!`hrq9ZK57QXdoh4E|x|vfM{Ysz9f6ENbHaL|TnCHoA{G~c4cN`EKzEmgK@dNT-'
    b'y?RU$txUem=e#19kl(as=wh++JkE+oUgmc_$clEjG_8?4HlV0><sFWEb$3QLT6bM{;|UZ}#(V^o^0K)@%N<hJvABB8eoQa_W-)UY'
    b'YiXT1Q#)Z=pM9Babp_0`B)4tOb^et3^q9rhX$_oKooTF>mDJZW-E8=}H}2t{_65e@HBRZuG<k2lVW@5y`qEU3F8liT`KWrGmaY60'
    b'rr)lM=(O?H&nR1iDx2su4zF9Ce;zIQT=0p}va{|Mvy`w?*>$FlER6Me-)H>x=VI&yfJ;!HC+4$1Q~$!&oy|<Atb^ZdF;v{Nr^NDB'
    b'ZiYVZQIn@thr~2wHr^>*#c!p1Uv2goi+}d;nl};cmbwplo9=qBjhDS|YfoF}rWGpH^=6*1C8~5T6Zcjo@Z*~5-ba$A-wRU;RbKT9'
    b'Y2<y5MwOF!wahg3LfQG7g@ZYKly|4BeB{mEQ?YyYoQhBFYP(a<rxcduZ~A-nPaccT<2R=$>c`&npLJ#)JV!r@wF#<u$~M2rv?k~>'
    b'yF2G)d*#>*9Qv>2g!lHK7!UDS%GE|)Q>HO8ZI`yKTOmw-LWy%tzPrBWwdBb)tK(-{b;{Z@_1BoI$g{kZEq#i*O~_vI#(jNq@AiX#'
    b'KI}{MepgrD^GRPd!P5wE<mitW0nZ+Y6#p*Xv)OeZ_A?kId6Im3l#I<WjgjvRYkf7cjxg`@2sHLBKbRvb)v!~v=6S*?b1hN9t;p#k'
    b'nv(xJMc|(!KvUen-kNv8@uGE<XnpE8`)B@`7klZ5I-+~)z=S&+<*utvPL~=~gQy#SL0f;Z?&=e|*$-1kqWd&aTIZp&%L4tcjN76{'
    b'73VV=e-GEKI9iKZs_JQ$Q}nHPf92@9xi~1Guj)AxJOQ||HK~nQLXD8_-!1H~o-t{7tbZ@qJn}an{+9%AwC?8R+#j;@yXsF17OAj1'
    b'lER*upJTyC-D-^6J37`~k|ifk-@f)a<2S8?qi)okV*$1`UF$D@yEp<5Z10n6$*1!dPD}F%(p(pxHJ>Uk<p!xul;!U{O`sjbB;&BH'
    b'<KgZ5%~00;aLD~;*xw)a#-itVZE-Dg|Mte){JZatrTKGS87Cz=v%unM6g;E!2aKt`7`3yMkfXJU@zD70i}SmV?^tZ{DpI>veF2@a'
    b'nU$MLo!_@)8`pVr1TLQBj>SK#Ex)wU{?<JSZb_1Wp7MD%GJU4ppeZBhAE%#x`>&fk>BnR*$!;dws4!XUWL!SHXYcuXx!mtMoU;{A'
    b'_v~QZLkh~6nEOs4#*jB=x?WC~6J=0tH)~!?`k9hV{pNcFH?5Huiixf+ID1i~t~TENJ)M=hI5KoK=S#FEo!#}S+~q>SCuJ{&@_@L#'
    b'lk_7@0pO!WY41{o;3~8`|D@y=vol^i&B^^K;qB=VTAeGSn!9ewC(Hvj^v4)IF$rHv%cFxTxs>3WS*V}pyZZS&p{9Nw;tY53oxn*+'
    b'i=aXDde4n{b7@+(GiB*tHs9%GCvLTjJ%8HQ3z{wqn*MUpfBKwPmj66;Umlqsux-6YxRk^qj@$819u`~uPN}B(+E#<bf9m;LA(e-t'
    b'yfqWAJQMBish3Zi`c@BE`u1H1vw!{r*|)C&`$xGyd_{PD-h(67?Ty&aAD%vq`{LLIVfy6}?D=nAK8$^GB<v;+X&aG)St9Sn&hy$u'
    b'e)6M#{_@M;fB*OYbNk2bx6{wtU*_Mw{PK^Vzy0!exks&&)n?n1wc2Lm`RirkUW#;1lt=yj9^%=VaK5N;I|ouB`?EU6yivuZZfDY@'
    b'+&S8KdC{Ye!Me@&u-6;u`~94qEOPp4FXyWdDc#SP+wE@2-R#NQ%SGR>+N*S%itlZ>-O??F{GZ$X9gljEwiavZW*+tP&eP3V>9z6r'
    b'dT~E(Q$cB)>ZP>J{Lazd^V^vzjh9!Gv#H5Fru@`RslK&G(~d3g|Fl|i*}--yM=Udu)9=4t2c{}Vi8ZSyK2_UttDE=RlQ%HAK=Y+a'
    b'@FA|gF7>g~TTKOFUEl8c`EKpfUd!9?k|?9LZrGPU*}4HJ=Lo@7Px(zF43ivCW>MO+M;2R@PplQvrY3|=x4=_@PTir(JExL(^ho<J'
    b'NlVq1e9KZTet#NC#d9e?aU~(E6hf7n*vFpxd~-gZ3CpcxO_%2sncM#E5WYURBGc-P`kZw9bo=%im-MOWySGt?H_th%OQ`;P*_U2;'
    b'QlY>d!ocrvE{YGHo3GH0gC$3eGtw5#U*-v&$D+$ish>vcRK<}Ow~I|~THK~Z?=noR(1)g@vj-lyGQGTLez{a$l6RTum1}v#<N)NS'
    b')AR3?Zs`1V{$k2D;J6R9n2!9@qx{ncQ7-4BdN0V8-SA`0a?>m`GN)r4Y?zxUEat2^q|Agzj%47Mbk{t%C(j`-#Pvkm5BqlJqs6`c'
    b'=54;<H_Tvk_?YPB^sn#e@PX^dBe*(D=W$Rv4@bJ(d?qd#k6fs@zb2d0Ttv-0L#1<HaUa#B?uj(OUAIcxO3BjK9%Gwu?RQ1xO<Qq?'
    b';@PB<QmkC-k$uV!nTsJ;xg1-5(e*h=oy*@+iH_gP3FuOj$MsW;;p?<DN#8ch{~jJ;w$#_wbmvE#OEkJk(msvnquPz)EXI*O*O8Pz'
    b'MFSJBMkLP9Q^8Gcq3z#2TpuH2dOyz4T(tWX!LecTg-fEr+`Ie<Pb0G6SQEgf7)eF8qCXXIUMA{`WntlSzw7+jZqqyp6Q>-`G-8~{'
    b'zu|$C>{O$X1W}Z6fJ72cVafve1?5!A_Ei|;ZsRpC7gN!3K18VN?M7ay%Pp$xpJs@SI-j-6-mi|Q6i@CJlMi`*o<s8SwQx#)k1tpW'
    b'=oF?Bm1)Yvi@y7_4Pi<H$&KGHr|cRVMK+JwOFo2MiEjBfGU!)D=6pS0^|2R}x(xho59)V~x$@&*AR}>5D-m3Z;vM~8$2Oya!_sej'
    b'%0A}c#*FRe^<RGd>*@E~?=R4Z__(ZtUQCp{;a~EJne@%(H7{QM`RtRrnX|g*1N`Y0UH)5Ac?Wct{LOSf-@@q@ly%pb&&ugV8WEpA'
    b'ZktBrq;4Vaba|Ob#@*62Pr`{8Y>Lg^-0AG5EhFAF<@NiNH;Icj`Eabm{btSmPS+zQY`v8$N9pCgz;4MWhcMj6-w8_$M@76QdMrQc'
    b'nDo=FBlh!Q$@G5B?)_p~`=rnAu_(Ey?Z?deR-<y4V&|zqk>9Ow=}rID?2kOWw995cZjSGlIk!Q<eHopKlQ!tNXK4Ptmv|Z_&v!L%'
    b'pFp=Qp+}a;V1C>ZdSnS5;>Rsv4j<pPj_W^Qd_SCp?Vr03^woW?ubr1ag<|(T`{cf67WsphF7xQ_-iXf~6uT>5J0O3W|GZ3^AHUsx'
    b'p8oca+x0K!{0q$q`0>}<=~@yPFLcSC-tBsKF`vP*uVD2#_mjfy5?wsyL&N=k^0yze`}5mv`jj8n`z^V2G1>X>$vKzuvBF=^HtKjG'
    b'eR4^Kc)o|?j`T0`_g~JxKi*`Axoti*RqD3fsxc}1IhV`rW=_+MhxW><6FGmrSas9qymMdjS`+8Dm9oO+kB;|K_7rrwCw0ze4wdpT'
    b'`E*iK2+C`B(s%1F`MA;y(Q(K9P&c2QvHS_<mR;PNa^`09|LODHp3dRwPuZ*&a;G1|jMN{~ao8nuKF4s*Gey~WSC=s5i{4LXKl#w-'
    b'cs-x*KVG<$|8Z8Ae2~f~K%J)R9uxAhi<}{UnoeHo90H|ux}_iTlj)C`eLih2As^H3H+6R5oG$KmwimB-;g$0t#T&&RV&C~k%x`J#'
    b'*K|AQ(Ul#z^XZg<i7`$j2YTWrzUJ9^yFA9#@0Y*c{^Qg#82+3;{?C{H{Oz~fKYspOZsy-Ezf42m=k4GA_K#ox^Jn?;^xNNl|K%Tl'
    b'{xAAbKjD}E{Oxl4VuGX;qq$9oVnye?vfk-@B7MK!Qhu%bZK8F|W9}aM334HIiRy9+q;7dKgiAQ*Kk(^pLiV0-_Ug&SJc||`;n%>Y'
    b'hdZh3iK4Qn8g~mZ1ANLxjHgrfe)Ww~KCIb0Fg<RR`;aEqL7x$I*^h~rY#9~u49N$@JSX!}PhG#99^TxpCzBz(ra<>op1X9@R%M?n'
    b'A7(?|pU6yu^DdYk7rGlajfrqe>6#Y;f4SYYyTr?F;;qbmyr)al_ND1@y51CBHRaKl^32G4<uqM0+A-w!yIG%C#LGF*E7QZAuGf^|'
    b'pLV-Ti7wh}KDmYK?Vk67I7K#6y5*yie0u0~x#XoO<YV}W@{#Zs;>Aq!<mN8vn(QU7gEk-A%BcF&|NQCy1Aa~n;s'
)
_CURRENT_RELATION_ARCHIVE_PIN = {'bytes': 75349, 'sha256': '21b4b0d19d04ec3ecd5890742dd5153ee69d3ce4f116f94030ec8b1c47669375'}
_CURRENT_RELATION_PIN = {'bytes': 734077, 'sha256': 'a66ab22fddfeb07f69986886f51007198eb9a7b2f64214822a0084759e5ac3ff'}


def _canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()



def _decode_cli_relation(encoded, packed_pin, expected):
    require(type(encoded) is bytes and type(expected.get('bytes')) is int
            and 0 < expected['bytes'] <= 1 << 20,
            'complete current CLI relation exceeds its bounded source domain')
    packed = base64.b85decode(encoded)
    require(base64.b85encode(packed) == encoded and pin(packed) == packed_pin,
            'complete current CLI relation archive differs')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(packed, expected['bytes'] + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and pin(raw) == expected,
            'complete current CLI relation is changed, truncated or has trailing bytes')
    return raw


def current_cli_relation_bytes():
    return _decode_cli_relation(
        _CURRENT_RELATION_ARCHIVE, _CURRENT_RELATION_ARCHIVE_PIN, _CURRENT_RELATION_PIN)


def _unique(items):
    result = {}
    for name, value in items:
        require(name not in result, 'current CLI relation repeats a field')
        result[name] = value
    return result


def _current_relation(name, before, after):
    left, right = before.splitlines(keepends=True), after.splitlines(keepends=True)
    def offsets(lines):
        result = [0]
        for line in lines:
            result.append(result[-1] + len(line))
        return result
    a, b = offsets(left), offsets(right)
    edits = [
        {'old_offset': a[i], 'new_offset': b[k],
         'old_hex': before[a[i]:a[j]].hex(), 'new_hex': after[b[k]:b[l]].hex()}
        for kind, i, j, k, l in SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
        if kind != 'equal'
    ]
    row = {'path': name, 'before': pin(before), 'after': pin(after), 'edits': edits}
    require(splices.project(after, row, reverse=True) == before
            and splices.project(before, row, reverse=False) == after,
            'current CLI author did not replay both complete source directions')
    return row


def author_current_cli_relations():
    """Reproduce only the seven declared comparisons from public committed blobs."""
    git = ['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT)]
    environment = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'}
    def read_git(*args):
        return subprocess.check_output(git + list(args), env=environment, timeout=30)
    current = CURRENT_CLI_SOURCE_BASE
    require(read_git('rev-parse', current['head'] + '^{tree}').decode().strip() == current['tree'],
            'complete current CLI public source tree differs')
    retained = {
        'head': CURRENT_CLI_RETAINED_HEAD,
        'tree': read_git('rev-parse', CURRENT_CLI_RETAINED_HEAD + '^{tree}').decode().strip(),
    }
    profile_raw = (ROOT / comparison.PROFILE).read_bytes()
    require(history.pin(profile_raw) == comparison.PROFILE_PIN,
            'complete unchanged public CLI comparison profile differs')
    previous = json.loads(profile_raw)['source_relations']
    retained_inputs = reader.load_profile(ROOT)['current_input_sources']
    rows, source_blobs, retained_blobs = {}, {}, {}
    for name in CURRENT_CLI_PATHS:
        before = read_git('show', retained['head'] + ':' + name)
        after = read_git('show', current['head'] + ':' + name)
        expected = (previous[name]['current_source'] if name in previous else retained_inputs[name])
        require(history.pin(before) == expected
                and after == (ROOT / name).read_bytes(),
                'complete committed CLI source endpoint differs: ' + name)
        rows[name] = _current_relation(name, before, after)
        source_blobs[name] = history.pin(after)['git_blob']
        retained_blobs[name] = history.pin(before)['git_blob']
    return _canonical({
        'schema': CURRENT_CLI_SCHEMA, 'source_base': current, 'retained_base': retained,
        'source_blobs': source_blobs, 'retained_blobs': retained_blobs,
        'relations': rows, 'qualification': QUALIFICATION,
    })


def current_cli_relations(read):
    """Bind whole unchanged profiles and both complete seven-source endpoints."""
    require(read(SELF) == EXECUTED_SOURCE, 'current CLI executing comparison owner changed')
    engine = read(splices.SELF)
    require(pin(engine) == ENGINE_PIN and engine == splices.EXECUTED_SOURCE,
            'complete current CLI inverse engine changed')
    relation_raw = current_cli_relation_bytes()
    value = json.loads(relation_raw, object_pairs_hook=_unique)
    require(_canonical(value) == relation_raw
            and set(value) == {'schema', 'source_base', 'retained_base', 'source_blobs',
                               'retained_blobs', 'relations', 'qualification'}
            and value['schema'] == CURRENT_CLI_SCHEMA
            and value['source_base'] == CURRENT_CLI_SOURCE_BASE
            and value['retained_base']['head'] == CURRENT_CLI_RETAINED_HEAD
            and set(value['retained_base']) == {'head', 'tree'}
            and value['qualification'] == QUALIFICATION
            and set(value['relations']) == set(CURRENT_CLI_PATHS)
            and set(value['source_blobs']) == set(CURRENT_CLI_PATHS)
            and set(value['retained_blobs']) == set(CURRENT_CLI_PATHS),
            'current CLI relation changed its complete comparison-only scope')
    raw = read(comparison.PROFILE)
    require(history.pin(raw) == comparison.PROFILE_PIN,
            'complete unchanged public CLI comparison profile changed')
    original = json.loads(raw)['source_relations']
    retained_raw = read(reader.PROFILE)
    require(history.pin(retained_raw) == reader.PROFILE_PIN,
            'complete unchanged fourteen-input CLI profile changed')
    retained_inputs = json.loads(retained_raw)['current_input_sources']
    reader_raw = read(comparison.SELF)
    require(public.pin(reader_raw) == public.COMPARISON_PIN
            and reader_raw == comparison._EXECUTED_SOURCE,
            'complete unchanged public CLI comparison reader changed')
    for name, row in value['relations'].items():
        expected = (original[name]['current_source'] if name in original else retained_inputs[name])
        require(row['path'] == name
                and row['before'] == {key: expected[key] for key in ('bytes', 'sha256')}
                and value['retained_blobs'][name] == expected['git_blob'],
                'current CLI relation selected another retained complete source: ' + name)
    return value


def current_cli_predecessor(name, raw, value):
    require(name in CURRENT_CLI_PATHS and type(raw) is bytes,
            'current CLI predecessor requires one declared immutable complete input')
    require(value == json.loads(current_cli_relation_bytes(), object_pairs_hook=_unique),
            'current CLI predecessor selected modified relation data')
    row = value['relations'][name]
    require(history.pin(raw)['git_blob'] == value['source_blobs'][name],
            'complete current CLI Git blob differs: ' + name)
    before = splices.project(raw, row, reverse=True)
    require(splices.project(before, row, reverse=False) == raw
            and history.pin(before)['git_blob'] == value['retained_blobs'][name],
            'complete current CLI inverse or forward replay differs: ' + name)
    return before


class InputComparison:
    """Execute the unchanged comparison on separate complete predecessor inputs."""
    def __init__(self, current, inputs, retained_profile, *, support_root=ROOT):
        context = _CURRENT_CONTEXT.get()
        require(type(context) is list and type(current) is reader._Capture
                and type(inputs) is dict
                and tuple(inputs) == tuple(retained_profile['current_input_sources'])
                and len(inputs) == 14 and len(retained_profile['owner_files']) == 9,
                'current CLI comparison requires an explicit complete ordered actual domain')
        self.current, self.inputs = current, dict(inputs)
        self.support = reader._Capture(support_root)
        self.relation = current_cli_relations(self.support.take)
        self.closed = False
        for name, raw in inputs.items():
            require(type(raw) is bytes and current.take(name) == raw
                    and current.files.get(current.root / name) == history._read(current.root / name),
                    'current CLI input differs from actual physical capture: ' + name)
        prepared = dict(inputs)
        for name in CURRENT_CLI_PATHS:
            prepared[name] = current_cli_predecessor(name, inputs[name], self.relation)
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-complete-cli-comparison-')
        try:
            self.root = Path(self.temporary.name).resolve()
            for name, raw in prepared.items():
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                path.chmod(0o644)
            self.materialized = reader._Capture(self.root)
            selected = {name: self.materialized.take(name) for name in prepared}
            for name in prepared:
                require(selected[name] == prepared[name]
                        and self.materialized.files[self.root / name][1][:2]
                        != current.files[current.root / name][1][:2],
                        'CLI comparison inputs require separate complete physical inodes')
            self.legacy = comparison.InputComparison(
                self.materialized, selected, retained_profile, support_root=support_root)
            self.sources = self.legacy.sources
            self.review = {
                'schema': CURRENT_CLI_SCHEMA,
                'input_domain': 'ACTUAL_CURRENT_FOURTEEN_INPUT_NINE_OWNER_CLI_DOMAIN',
                'source_base': CURRENT_CLI_SOURCE_BASE,
                'retained_base': self.relation['retained_base'],
                'comparison_only_paths': list(CURRENT_CLI_PATHS),
                'actual_current_sources': {name: history.pin(raw) for name, raw in inputs.items()},
                'complete_component_predecessors': {
                    name: history.pin(prepared[name]) for name in CURRENT_CLI_PATHS},
                'original_comparison': self.legacy.review,
                'unchanged_original_comparison_executed': True,
                'complete_inverse_and_forward_replay_verified': True,
                'materialized_owners_use_actual_current_bytes': True,
                **QUALIFICATION,
            }
            self._review = _canonical(self.review)
            self.verify()
            context.append(self)
        except BaseException:
            self.temporary.cleanup()
            self.closed = True
            raise

    def verify(self):
        require(not self.closed and _canonical(self.review) == self._review,
                'current CLI comparison record changed')
        require(current_cli_relations(self.support.take) == self.relation,
                'complete current CLI relation changed during comparison')
        for name, raw in self.inputs.items():
            require(self.current.take(name) == raw
                    and self.current.files.get(self.current.root / name)
                    == history._read(self.current.root / name),
                    'current CLI physical input changed at terminal: ' + name)
        self.current.verify()
        self.support.verify()
        self.materialized.verify()
        self.legacy.verify()

    def close(self):
        if not self.closed:
            self.temporary.cleanup()
            self.closed = True


@contextmanager
def current_comparison_view(root=ROOT):
    """Select the complete current test comparator; preserve production sources."""
    require(Path(root).absolute() == ROOT and _CURRENT_CONTEXT.get() is None,
            'current CLI comparison requires its actual root and a fresh explicit scope')
    import tools
    module_name = 'tools.hia_native_package_cli_input_successor'
    selected = sys.modules[__name__]
    capture = reader._Capture(ROOT)
    require(capture.take(SELF) == EXECUTED_SOURCE, 'current CLI comparison source changed')
    created = []
    token = _CURRENT_CONTEXT.set(created)
    try:
        with public.comparison_view(root):
            require(sys.modules.get(module_name) is comparison
                    and tools.hia_native_package_cli_input_successor is comparison,
                    'original complete public CLI scope was not selected')
            selected_state = public.complete_namespace(selected)
            sys.modules[module_name] = selected
            tools.hia_native_package_cli_input_successor = selected
            try:
                yield
            finally:
                aliases_ok = (sys.modules.get(module_name) is selected
                              and tools.hia_native_package_cli_input_successor is selected)
                sys.modules[module_name] = comparison
                tools.hia_native_package_cli_input_successor = comparison
                require(aliases_ok and _CURRENT_CONTEXT.get() is created,
                        'current CLI comparison scope changed')
                public.verify_namespace(selected, selected_state)
                for instance in created:
                    instance.verify()
                capture.verify()
    finally:
        _CURRENT_CONTEXT.reset(token)
        for instance in created:
            instance.close()


@contextmanager
def original_control_comparison_view(root=ROOT):
    """Select one exact source domain for unchanged original historical controls."""
    capture = reader._Capture(root)
    value = current_cli_relations(capture.take)
    actual = {name: pin(capture.take(name)) for name in CURRENT_CLI_PATHS}
    rows = value['relations']
    if all(actual[name] == rows[name]['after'] for name in CURRENT_CLI_PATHS):
        context = current_comparison_view
    else:
        require(all(actual[name] == rows[name]['before'] for name in CURRENT_CLI_PATHS),
                'original CLI control inputs do not form one complete declared domain')
        context = public.comparison_view
    try:
        with context(root):
            yield
    finally:
        capture.verify()


class SourceFixture:
    """Own actual custody and an independent, named physical test tree."""
    def __init__(self, domain):
        require(domain in (SUPPORT_DOMAIN, PUBLIC_DOMAIN), 'unregistered CLI test input domain')
        self.domain = domain
        self.physical = physical_custody.Capture(ROOT)
        self.read = self.physical.read
        require(self.read(SELF) == EXECUTED_SOURCE, 'executing CLI test domain owner changed')
        require(pin(self.read(splices.SELF)) == ENGINE_PIN
                and self.read(splices.SELF) == splices.EXECUTED_SOURCE,
                'complete CLI test domain inverse engine changed')
        raw = self.read(reader.PROFILE)
        require(history.pin(raw) == reader.PROFILE_PIN, 'complete original CLI input profile changed')
        self.profile = json.loads(raw)
        self.inputs = {name: self.read(name) for name in self.profile['current_input_sources']}
        require(len(self.inputs) == 14 and len(self.profile['owner_files']) == 9,
                'complete original fourteen-input/nine-owner domain changed')
        source_map = self.read(history.PROFILE)
        require(history.pin(source_map) == history.PROFILE_PIN, 'complete original source map changed')
        self.python_names = python_sources(ROOT)
        names = set(self.python_names) | set(self.inputs) | {
            reader.PROFILE, history.PROFILE, additional.PROFILE, additional.PUBLIC_TYPED,
            additional.ORIGINAL_PROFILE, assembly.FIXTURE, assembly.DISCOVERY,
            public.COMPARISON_RELATION, public.WHEEL_FIXTURE, comparison.PROFILE,
        } | set(json.loads(source_map)['original_source_names']) | set(binder.PARTS.values()) | {
            binder.ADAPTER, binder.PACKER}
        self.names = tuple(sorted(names))
        actual = {name: self.read(name) for name in self.names}
        prepared = dict(actual)
        current_relation = current_cli_relations(self.read)
        for name in CURRENT_CLI_PATHS:
            prepared[name] = current_cli_predecessor(name, actual[name], current_relation)
        if domain == SUPPORT_DOMAIN:
            comparison_raw = self.read(comparison.PROFILE)
            require(history.pin(comparison_raw) == comparison.PROFILE_PIN,
                    'complete public CLI support relation changed')
            relation = json.loads(comparison_raw)['source_relations'][history.CONTROL]
            prepared[history.CONTROL] = history.original_source(actual[history.CONTROL], relation)
            require(history.pin(prepared[history.CONTROL]) == self.profile['current_input_sources'][history.CONTROL],
                    'original complete CLI control support differs')
            frozen = self.read(HISTORY)
            require(pin(frozen) == HISTORY_PIN, 'complete original public support history changed')
            relations = json.loads(gzip.decompress(frozen))['domains']['public']['relations']
            for name in (CALLER, assembly.SOURCE):
                component = actual[name]
                row = relations[name]
                require(row['path'] == name, 'public support relation path differs')
                if pin(component) != row['after']:
                    from tools import hia_current_generation_component_package as current_component
                    component = current_component.retained_component_source(ROOT, name, component, self.read)
                prepared[name] = splices.project(component, row, reverse=True)
                require(splices.project(prepared[name], row, reverse=False) == component,
                        'complete public support forward replay differs: ' + name)
            require(pin(prepared[CALLER]) == assembly.NATIVE_CAPTURE_PIN,
                    'original assembly custody reader differs')
            changed = (CALLER, assembly.SOURCE, history.CONTROL, *CURRENT_CLI_PATHS)
        else:
            source_capture = reader._Capture(ROOT)
            selected, _, engine = additional._load(source_capture)
            prepared[additional.ORIGINAL] = additional.original_source(
                additional.ORIGINAL, actual[additional.ORIGINAL], selected, engine)
            source_capture.verify()
            for path, (data, _) in source_capture.files.items():
                require(self.read(path.relative_to(ROOT).as_posix()) == data,
                        'public legacy inverse dependency differs from physical capture')
            require(public.pin(prepared[additional.ORIGINAL]) == public.LEGACY_PIN,
                    'complete original public comparison source differs')
            changed = (additional.ORIGINAL, *CURRENT_CLI_PATHS)
        require({name for name in prepared if prepared[name] != actual[name]} == set(changed),
                'CLI fixture changed an undeclared complete source')
        for name in self.profile['owner_files'] + [reader.PREFLIGHT]:
            expected = (current_cli_predecessor(name, self.inputs[name], current_relation)
                        if name in CURRENT_CLI_PATHS else self.inputs[name])
            require(prepared[name] == expected,
                    'CLI fixture changed an owner outside its complete declared predecessor domain')
        self.changes = {name: {'actual': pin(actual[name]), 'historical': pin(prepared[name])}
                        for name in changed}
        self.actual, self.prepared = actual, prepared
        self._prepared = dict(prepared)
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-declared-cli-source-domain-')
        self.root = Path(self.temporary.name) / 'source'
        self.root.mkdir(mode=0o700)
        self.closed = False
        try:
            for name, data in prepared.items():
                destination = self.root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                destination.chmod(self.physical.rows[name][1][2] & 0o777)
            self.materialized = physical_custody.Capture(self.root)
            for name, data in prepared.items():
                require(self.materialized.read(name) == data, 'complete CLI fixture publication differs')
                require(self.materialized.rows[name][1][:2] != self.physical.rows[name][1][:2],
                        'CLI fixture must own independent physical source inodes')
            self.verify()
        except BaseException:
            self.temporary.cleanup()
            self.closed = True
            raise

    def verify(self):
        require(not self.closed and python_sources(ROOT) == self.python_names
                and python_sources(self.root) == self.python_names and self.prepared == self._prepared,
                'CLI test domain inventory or prepared source map changed')
        self.physical.verify()
        self.materialized.verify()
        require(all(self.materialized.rows[name][0] == raw for name, raw in self.prepared.items()),
                'complete historical CLI fixture source changed')

    def observation(self):
        self.verify()
        return {'schema': 'hepta.hia.explicit-cli-source-test-domain.v1',
                'input_domain': self.domain, 'actual_input_count': len(self.inputs),
                'actual_input_sources': {name: history.pin(raw) for name, raw in self.inputs.items()},
                'current_owner_count': len(self.profile['owner_files']),
                'historical_cli_comparison_paths': list(CURRENT_CLI_PATHS),
                'historical_fixture_owner_sources': {
                    name: history.pin(self.prepared[name]) for name in self.profile['owner_files']},
                'historical_fixture_claimed_as_current_production': False,
                'complete_source_relations': self.changes,
                'physical_source_count': len(self.physical.rows),
                'fixture_source_count': len(self.prepared),
                'terminal_physical_readback_identical': True, **QUALIFICATION}

    def close(self):
        if not self.closed:
            self.closed = True
            self.temporary.cleanup()


CHILD = r'''
import importlib,json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True)
plan_path=Path(sys.argv[2])
result_path=Path(sys.argv[3])
specification=json.loads(plan_path.read_bytes())
sys.path.insert(0,str(root))
unittest.TestCase.maxDiff=None
loader=unittest.TestLoader()
suite=unittest.TestSuite()
def cases(group):
    for item in group:
        if isinstance(item,unittest.TestSuite):yield from cases(item)
        else:yield item
for name in specification['modules']:
    module=importlib.import_module(name)
    path=root/(name.replace('.','/')+'.py')
    assert Path(module.__file__).resolve()==path
    selected=loader.loadTestsFromModule(module)
    assert not loader.errors
    for case in cases(selected):
        method=getattr(case,case._testMethodName)
        assert method.__code__.co_filename==str(path)
    suite.addTests(selected)
planned=[case.id() for case in cases(suite)]
assert planned==specification['test_ids'] and len(planned)==len(set(planned))
class Recorded(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[]
    def startTest(self,test):
        self.started.append(test.id());super().startTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Recorded).run(suite)
failed={case.id():text for case,text in result.failures}
errors={case.id():text for case,text in result.errors}
skipped={case.id():reason for case,reason in result.skipped}
expected={case.id():text for case,text in result.expectedFailures}
unexpected=[case.id() for case in result.unexpectedSuccesses]
for collection,target in ((result.failures,failed),(result.errors,errors)):
    for case,text in collection:
        if case.id() not in planned:
            parent=getattr(case,'test_case',None)
            assert parent is not None and parent.id() in planned
            target[parent.id()]=target.get(parent.id(),'')+'\n'+case.id()+'\n'+text
outcomes=[]
for identity in planned:
    status,detail=('failure',failed[identity]) if identity in failed else \
        ('error',errors[identity]) if identity in errors else \
        ('skipped',skipped[identity]) if identity in skipped else \
        ('expected_failure',expected[identity]) if identity in expected else \
        ('unexpected_success','') if identity in unexpected else ('success','')
    outcomes.append({'id':identity,'status':status,'detail':detail})
complete=result.testsRun==len(planned) and result.started==planned
passed=complete and result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
result_path.write_text(json.dumps({'test_ids':planned,'started':result.started,'tests_run':result.testsRun,
 'outcomes':outcomes,'passed':passed,'complete':complete},sort_keys=True)+'\n')
raise SystemExit(0 if passed else 1)
'''


def execute_original_modules(modules, expected):
    require(type(modules) is tuple and modules and all(name in ORIGINALS for name in modules),
            'complete registered original CLI selectors required')
    domains = {ORIGINALS[name][2] for name in modules}
    require(len(domains) == 1, 'one explicit complete CLI source domain is required')
    fixture = SourceFixture(domains.pop())
    try:
        plan = tuple(identity for name in modules for identity in original_plan(
            name, fixture.actual[name.replace('.', '/') + '.py']))
        require(plan == tuple(expected), 'CLI source domain changed original methods, IDs or ordering')
        plan_path = fixture.root.parent / 'plan.json'
        result_path = fixture.root.parent / 'result.json'
        plan_path.write_text(json.dumps({'modules': modules, 'test_ids': plan}, sort_keys=True) + '\n')
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(('HEPTA_HIA_', 'HIA_', 'PYTHON'))}
        run = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD,
                              str(fixture.root), str(plan_path), str(result_path)],
                             cwd=fixture.root, env=environment, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=180)
        fixture.verify()
        require(result_path.is_file(), 'original CLI source test child has no terminal result:\n'
                + run.stderr.decode(errors='replace'))
        result = json.loads(result_path.read_bytes())
        require(result['test_ids'] == result['started'] == list(plan)
                and result['tests_run'] == len(plan) and result['complete'] is True
                and [row['id'] for row in result['outcomes']] == list(plan)
                and all(set(row) == {'id', 'status', 'detail'} for row in result['outcomes'])
                and result['passed'] == all(row['status'] == 'success' for row in result['outcomes'])
                and run.returncode == (0 if result['passed'] else 1),
                'original CLI source child did not preserve its complete control plan')
        return {**fixture.observation(), 'modules': list(modules), **result,
                'original_stdout': run.stdout.decode(errors='replace'),
                'original_stderr': run.stderr.decode(errors='replace')}
    finally:
        try:
            fixture.verify()
        finally:
            fixture.close()


class OriginalCliSourceDomainSuite(unittest.TestSuite):
    def __init__(self, suite, modules):
        super().__init__(suite)
        self.modules, self.observation = tuple(modules), None
        actual = tuple(case.id() for case in cases(self))
        expected = tuple(identity for name in self.modules for identity in original_plan(
            name, (ROOT / (name.replace('.', '/') + '.py')).read_bytes()))
        require(actual == expected, 'CLI source domain wrapper changed original test identities')

    def run(self, result, debug=False):
        require(not debug, 'CLI source-domain debug execution must retain its explicit child result')
        original = tuple(cases(self))
        if result.shouldStop:
            return result
        try:
            self.observation = execute_original_modules(self.modules, tuple(test.id() for test in original))
            outcomes = self.observation['outcomes']
        except BaseException:
            failure = sys.exc_info()
            for test in original:
                result.startTest(test)
                result.addError(test, failure)
                result.stopTest(test)
            return result
        for test, row in zip(original, outcomes, strict=True):
            result.startTest(test)
            status = row['status']
            if status == 'success':
                result.addSuccess(test)
            elif status == 'skipped':
                result.addSkip(test, row['detail'])
            elif status == 'unexpected_success':
                result.addUnexpectedSuccess(test)
            else:
                error = AssertionError(row['detail'])
                captured = (AssertionError, error, None)
                action = (result.addFailure if status == 'failure' else
                          result.addExpectedFailure if status == 'expected_failure' else result.addError)
                action(test, captured)
            result.stopTest(test)
        return result


def select_original_cli_controls():
    """Keep all 39 original IDs in order across two explicit source domains."""
    from tools.run_hia_unittest_gate import load_declared_suite
    result = unittest.TestSuite()
    for modules in (SELECTORS[:2], SELECTORS[2:3], SELECTORS[3:]):
        suite, _ = load_declared_suite(modules)
        result.addTest(OriginalCliSourceDomainSuite(suite, modules))
    require(result.countTestCases() == 39, 'complete original CLI/source-map domain count changed')
    return result


def wrap_original_cli_history(suite):
    """Keep all 77 IDs and name both complete CLI/source-map input domains.

    The source-map control intentionally invokes its inner historical suite
    directly, so it needs the same historical support as the CLI controls.
    Every method in both original classes runs from its unchanged physical file.
    """
    modules = ('tests.test_hia_native_package_source_history',
               'tests.test_hia_native_package_cli_history')
    expected = {original_plan(module, (ROOT / (module.replace('.', '/') + '.py')).read_bytes()): module
                for module in modules}
    before = tuple(test.id() for test in cases(suite))
    selected = []

    def visit(group):
        for index, item in enumerate(group):
            if isinstance(item, unittest.TestSuite):
                ids = tuple(test.id() for test in cases(item))
                if ids in expected:
                    wrapped = OriginalCliSourceDomainSuite(item, (expected[ids],))
                    group._tests[index] = wrapped
                    selected.append(wrapped)
                else:
                    visit(item)

    visit(suite)
    require(tuple(item.modules[0] for item in selected) == modules
            and tuple(test.id() for test in cases(suite)) == before,
            'CLI test domain changed the complete original package plan')
    return tuple(selected)
