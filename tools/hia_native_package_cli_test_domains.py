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
CURRENT_CLI_SOURCE_BASE = {
    'head': '8581a15c30d21cc0d5b791377ef7511a88c09d8b',
    'tree': '2cd129706f6483f99592492ec00e69a5da5fc65e',
}
CURRENT_CLI_RETAINED_HEAD = '0c1c524edf58e22bef42b12c17ec858a277ffa6e'
CURRENT_CLI_SCHEMA = 'hepta.hia.current-cli-complete-input-comparison.v1'
_CURRENT_CONTEXT = ContextVar('hia_current_cli_comparison_context', default=None)
_CURRENT_RELATION_ARCHIVE = (
    b'c-q{(?XD%cZYB7?pTel$Mq8hh)UVPQ6f#eqoLfNo*6phF*oNVEpV%RaQYiEljL1AWW5dp<z0X!qBt=ow($atZkAM27U;fX(efs^k'
    b'ufM&0`u5u&fB)rw{nLMKA8sGN{o9{^zW@E(umAY-k1zlB_U+gA|9F4<x7VNiia&V&vi<SbPrv{5{?G9jf8Sd8f8H1V@Q*)#`@ett'
    b'`={T3{r3LXw_pGD{oCLE`104Uf4=|wpTB+k_Wt+kumAD4|NLu{?)P8cKK<j{zy0~%{lkC%+aJHb|B6z4dH;R;=g<E<3$gw2f4_e5'
    b'%b)MR?|uF&cl!N5KK<)Iet-Y#U;g&nr(Zw+@yEBnzWw>>AOG_9`)|L#{qgs2fBy0N|NPtgKfZmUUu?hm^!3~OpT!5;N1y+5>)G~^'
    b'0u93dbN=G5zkN~`wr_s<Y~H_0`Tl0!!>2D=zJ>QspFq98ef|pX@cB*IH|70jfZ*N*=r2LO`7iQ|`25*H_~gC#1snbE)cP-<-@pFx'
    b'=X*yG3);A*ARs=gPhY-%bq*vrX}($mV7&I9rF#$RleNMc`L4dGukcm4FK-&&zq;`G>*u#OyM2Ea<o(NU-(D~M-}JgH(aTNV|NYm$'
    b'z5mDS-AX9oHXUiHKRK(lR!ZnEYU}VO%NuMe*uJ&esj&UsXQcp~-PEI<fdHGLl+vGGpKibOO1UrM(=Y#Azv_>#U;ldlw!KX{fWx<c'
    b'{Ql)T2;y3Tyk2z>gueXme_qv+(`q2x_P^?F|JUKaek!cda;h~YrJiW*dk7|`T6_t{(4ybO><jC3c*NI~acZKqCj^=M+Dj0ImZTP&'
    b'q59&zzE_WEN=qXqntDo@xwc-yu(TyNgN+1~+ZT^$%LFsk)-%E^XloOOr7bgb{Y^Y=AJLXkF!!xzgqdsWB@9bj<4H+w)6z4(Wt^RB'
    b'>ltAdw6zJt(v}}iMz5h^9?_QFx;oX?Gs4WZ^%91mEw%k`7zp_KUOu8N*z(Vbww@AZuC13aEN!{rG^CbNn-y(2H_aZN5@xQgmoN-%'
    b'=~ucu5K!;g=M&lrZaNa55@xQgmoN-%nLTul1Po8Df`m76qOPZ;Sy&3aq+#hx4-IOz0q{%?A*Hlos;_6HS<u%@8kWA?mL$I<+@6~f'
    b'+NA}DSkPApbN_lmnr*sR(AOr-RegbSYLjMrC-`07SMY$>=dbh!O96JX^cy~DdfKP+?eAieJ^9PA9u2_I?;es;UX}8w-<OmOf3&X%'
    b'GVp*`UmQx|mV5!nPSL(UwZHvhYt|^57#+OcxwUCuExpp)s*Ny_F`$fLrKoX`5VjE@E=w4y7Pe#@)b^{dn@qWlFHV5myu+$@ur66R'
    b'ptSp&Uv_PJ(cUV0k#5++7gkAqcj!;y$}hxA^0!S|4WAG1dr9z0n>YD4$;>991t7_{#oE?C>*~)<^K*#_I7Ck-&8gSlU-gcI?$v9C'
    b'T-5z82TG)}Bn{oa=832an{|=<o_m}7hq`~2*_MCN(0zKJ+SAIG?q4ZqOULRp(i)#@Oi*jx8^*|dX&VmuH;u75AK&iKhGmSvO{G;E'
    b'vT7r2Ett*vn?^Rzcz@;3n@0%Luc1+B^C-msR-Kk!mN1Q$JhddNmh>QQ?G~e7s>^Z9-X1%4VeGh9YpFLRt*QD63?J~7Ebfy1ES0m*'
    b'_VaA}xvHhGY`^RC&MO*R(SGP?9~NexEe29M7Tba0>;p9WxEzsk1j;cdM;VNOu8d)`Uo;|Mik~r;Z$&`ejdY>;xhZ@rYtFG|{yGA>'
    b'IQ!p<fDUKcI}y;uIeB>m?Q-w>aj|TFXvtg{LAxHQC0(^-ha*U%SMTq<ID#B)M{pzHs|B|_2KU~Ow9p+pd#gASWcKCkyV+Z_e^R@S'
    b'Mv++lZEF;zQ48H14mvp;baFV?$>BU>9@?_6LoD<SKbf^5sup1AX+W8mFP`Sr0H~t2Z>*PQlKQFzzbvUMBppA^`XS4e8Eo%=`FItt'
    b'fihO0xjswdni*^I)0gl1rl-BWX~ku?Zy2^e_sw{%8By{auXQ6UyOyoEy-;~KUh9+3kK?sQo9u6|^a7XSwMIL;xT$t%X;cl^Ek?hD'
    b'%kf%sY5`RX;X=ID6jxu7Gc<i)X7A13n*B3-B()Tpqad}T_MD<M3e=vboxT0Fq0;(X7uiYrq|EgC^N+^d?KNUasw_o*Z+=siyDj~q'
    b'p@sB5)766MXu))}P_7M2PX$&iFb8h}MkEkb3uZW83~3CCCw+0&aeLl=r$*)WNWLnmEhHU3-Jf-KU&+3ay&>Db>1pZLt~=|v&aC4*'
    b'vySh~I-XJCIL;PfSY_WOA{oNvs2UjS4^g$CmTPExZ&2Eh>m7|K6kdBUyR9JGD%&PoBkRAaUoQQk;Tu4b>W*)OW{&&%+%`V<hqYDq'
    b'4Nv=XS9EU+-TNKNakT|^m=!$%je7nSXv_v2+q>lSG@r@k!RP!TL*vZkuNK0x&v~k#?r%O=KrK{Jayt?;f>t}{DoXmV_uaD%wGprl'
    b'HK?HMEuugAh8@hwA|l4q{TE^R7jM+B)=2Ouv+Aq@U*G7a$E)TD@rN9|)SqGa@o_%(hdK=>lKEy$JCB6DSJ)4ufu7vO`Peh7-bY#O'
    b'a8@|V8VXs*Py87<MO{yM-tHaQAF>BDeJ$Xx<Jzd@Yq}F%_w`HTb5mqj=@Z-ZKFg`WRn|}!;)tO!Xa{rP-s-L$kE`TeJ6RjK|GCE)'
    b'1H6{Yzj&i}o$Zp}Y&)}|k2?ts{o9Vcpfejf#;7<(0MDq%!l?~899Ncn+LAsUjW8eALYHPk&sdAdss(+)`#k2!`<t8V+Uz}LZ_TOS'
    b'K;QaUxjlJLY6m*|k$$fXwY|hQKX=7Ukv{R~buCK8s4Z5StunOj^>*u{1?|#|p0Z3&wZUD=N)otaAzQTAj}IP^A|6-Ho{njFI;gR0'
    b'l3KGAAN2Y!8g^AAsq5I)ckJhz>neXhl4Q+=9o=%bY8MU&g7q0URBh;+RlBeQ)z_<bfe;5F!u<~|*$Y*>U60gKtzj5OJde?Bf9J*Z'
    b'WoWK0u0*#GR||_{XYUP3>$+oSZxwynWM9s{o4qyrXSKdu`bA^xq+dr|(s}HJxU+Z~BLR^@t<OVq>;NmPuE!2=ELe>lV66D+u>+_4'
    b'U_5qGJPQ#-U9@z@Esn<ykWWFZ-xe*6vV}mqr29KBj~#b2GYEUFb+zKX_lBfZgR!%<ioWc!FK6G)-kSaMG<Ft#(HJ|1MtN`SsLt3?'
    b'ow1`jW5=-ed5&IhIQu+R3)d?|u{xrvc7Tx?+o}zB6N?!dE9~(YHZ=0g0bLUsYv}P9PHV1RhC@r^m2{vTjQyRL$1rDY2~`X2wdJr4'
    b'i2t=^t5sWixv!d@3_e*Jsh0k31$!n-tu(6!f$Cy`_Kr$vR3{!did?1>4_tE<8sa*l@p-vsD7_@G@Q&u7{lHk^mQ^3QX9i<$bu?lE'
    b'<|O-jFV?8yn>ffMd1^&1$%}6+BpyHAuT<?`lf5MSMfQY-&!u0>9i7zPr;OjV=9~D9>U;yu-OBilytRuI+Zb5_B`ai+7h_%gmA>ua'
    b'5ka(;?_<9TsdYDR!M4$grnF*dwbD+dWhjHOmw)+IyuIa7rs#|9dK5GxR{X|wzH!Zpr`*vt;pS{E_jQMu_*BZm@tq8x;_Og{Qyc1%'
    b'Pldv2<v!&xj@Z&}rJYL4l(s0^R83FFExJx+C4T3-_70tIO5|Do%r789@Gnt9C?zZ<DrG3&N~e^>v3F~~ZRiLJE9tI|+IzI|8{7Ow'
    b'cJ^ua^Hq#I{5V!5bFWsPT5*#Rmv;TIuhctvc)q%88-I0g-!`@pE{sG;d#?EYftT)WqmTHGHcV49dG9pfKGc<8z7=n8`KzbCsBXR>'
    b'JL}W<jp}@(JNbfStvqW>nT7Km>0|&(Lz0=IZhefIq0~m%`?9}f4~sT!Q@^2*Ky~%2n>*F<8`Js56d6<gOfSXE{Vyr<iBiT=rc#RX'
    b'y+zcNmw#Kx+R)fh9@E*GiQl=dW_;%x+dMB8<CeHp4T){YOFn6Jmdq7+i_#~LIyU;y|FXwrAB$FHN5`^|!gqCSJ2SS#6F%*4{K+rj'
    b'5LZWj2|D|hDrGEXDy1mj+nCKS{I;p5EQ1@2U)LSKt~-8x6KxXbpu49IVk`FMYDexh<<WdDX_bm{7ti+cs$MovY|r!lb1VLm)b1el'
    b'$}@j`fAmdP#6wra%u+tz%*M-h;(xV$GoHY2d7z5>j?HgWXYN)p6S%e3SBTi^+egvPqFkipsn=yHV!v*Aze1eYYBs2f++ctIAkOV='
    b'lO3V7V`;b2Ql)K93=p&5w*3bR$!*tvRA*(cI;XYeu6x_@pZj(C*ovQckfKqomat=I58~k9Le+-7fZ)V_6;g+x2fgY$$&$XbWNEq5'
    b'R;6`{nKE4d?OP#1+q1GfafhMpS+*O0Y-c`Ihg##&vm9f-GnKs@YbWa5iko<+Eyky%xUY&TOvHL$T?H#VGjL~ZrLa!3?zOJ)57#-3'
    b'bo8`i|5Z~LQ2dQ+u3nFALbu+cI_Ey)H@5SQD`t@VnOVwX_rIhVElL?nnMx_j_nx?OuKc!;wW+gG9zVz%d^d0K-EkW_d4q18yS{ds'
    b'Ahuy|o+pT{z+`m#VkY(EothX<P?pQ1Q^zyex3Ur)&!R4m&b_~d)UGo+OHVuYUp921iW>ATQODDAo1wdUQn6Cn@u&8<)rXzC{F!cI'
    b'E#r6LW?a;mWsmTdC`BPrC?&3BlB_*UI7v0jrbD44$;hTP4_$a_!(5Vc<piE>NNO*=MHSEG=VF~puQ{4@>G`Fnm%iN@HJW@$b@y3x'
    b'hZ8A&Q&(+{ey8t5p;J#yDQziTDGxpC=Dx|X9o?-+=?)J{tdolFH?}h?85V<^s#df*t`#OR`K^c%hURQtB7Pc~#NIaP$d)=Pby8}f'
    b'?01n#z|wEqw#o19qY88vRiL|>zCLgx9c_aZ*)7Hf_i5AM5l6L+YF9?x^5TRqoAf4HYqMTLTGf#vp(A}d5%-d7`yaav>-Sv)63X^-'
    b'q;LmTrua#ZSF4uO74dgfPJNKG-?Cb5*?w*H`PCYH-MuyUS{{0xpY=%t=Jx#RE}_Pg)w4{do7<Fj6s5nG9$K_yJL4daAsCDU=#B$8'
    b'je}Z?a63PAC!W~8$H1~LZaqEx(oMNV=LFN1Rqr*oIXK}m2d8WDORn>B$_IEkWyMY?hUo4rD{^sOW)4-inM3sj_R55=gECKUGKcDm'
    b'%%R~jb7+__hng;PsO>O^LWeojbeKcoHgl-E#2jjf!48JZq3*;SYI5ImZ*%_|%%Rg?44FfHmpL?ac=JT(bKlgxeSkL)cxQG`%%SQ5'
    b'=1_f+c~X|FokK>>G4o`aXCt>}sF^v3ym_KzgS^Zf3b&a<-6ifyOVYxGtCPbV8ZO$;ckBn3P8A*P7tWlVOZEfCyaNkZ$gF)R{1qxG'
    b'^(E#|M>4A+bErNshx#0Wa?B}M4bRM>(_ajkLqjJ5nogu^vr-+|jl)g8&K7g1et<dDJir`kFEWSflC^Wl$T?#URn(HLT5`h?WD53D'
    b'U@(XJ+svWi5_4!~`1C{O&~Rc7%}k#ndu#U3g0=3<96I~$m^svRnL}-dITSj~p{Bze3J)-cy4%d5Gd@lro=qs2Ij=K^hMUZxW32vB'
    b'($L@#Z9hH39BQ&}WN*m!A2Nr^E?c1Num#EvTcGN&1!@*r?93c$A7BoJ2be?MMdnajvUUy`IcLnFnTyg@Erkhls4BTQFUD)bsRdLm'
    b'$V<$jftU!zggLZi36<GDvqu)}hGXVX)nyLV9d9=s=1_HF4%Lgyq58xentP)2d-Izb%%Rg?44Fe!mpN2-m_tp6IaGC+L(K!sq4qX&'
    b'=!}ok5YMJ5m^rUAhq~L$p?+CX*WeIsKRv@7s<LlnZ^-r^GKc!^tm8Ygj_=Gmp)>1*n>bKp<{UDIs*;QIGIOZD%^YejF^6Vp^^iH#'
    b'R7{>F=cmlp$ofAqhc5hL$Q)|B%%RZn0oP#;wH@YAcbhqsQ`Prp7S17asLlN=xF!n@&5K-V>gG(|X6hU<huSk+XXeDbz#JO7?dV13'
    b'P({3LYEVImtcx{sXto2KEFx$RyJQZX{o;-KHD(SqUFJ~RVGe~3%cJQqhx!MYL&Htx&^a4tW?b|IFXvU}P+rwroVhBOWVPgRC5LGH'
    b'=^5rwlf5JRL-v3Pb0~C~LtV$Ge1|y{PRyaM!yKw_Gl!Z>%%P5Kqle6)=ENLYXe0N(;Iln5ht7VHnIXr_p|;B$3LWOq9w%gbHuQ{9'
    b'VQzD9o|!}SggG>`zGmLI0~hCI=1_B+In-X_rPK{x${urQ?k$}94F$ucoiK;`E^}z;FocTE=e`=%{&05W#MgO~In+&=LsORNsW#|K'
    b'bbrC4xo#m>v^Zi8^(W>~pY@tGNv*jCbLjLJL*~%Xv1{nqFErOx{(vnBH~BhS%%SE1=1}_pb0}P74mBlf=a7+e#vH1tC8$~&^QDJ^'
    b'bJQ`IL&Ht>!z=9mfo|yuDXZ<UA1W<Q%%Pd{Q)F+={@Gv-o&KWB9Ev=k9p+HgVF=aD&t>zh7mu&A#T*)Lj~#dWcGnh5=ZrZtl&qaY'
    b'M$Q>?sHc`>)smhthw74x^D=X&xy>AEFENK^Y0Z#1)K<)WCFiHg-kSZh8aqqB7%+#b?$}YCv7<U;M|Z}KVeRvT+kBn+Hd|+#In+PE'
    b'92#yjhuSW>rpFxWOV-XIBj=1c)D`@fp=RbBvT5pqFY`KcsJ_h{Y93?`wTpc%nO31-2~AH~C*~36(2^xo<uRK_>4Z5Hy3C=j!yM{6'
    b'%%RZX+T-06Y#!j_6qngJeZj^l4$Pb!22uS8gQ&S6vp%tj&YquP5-q$Y`$_hUDU+xgFp26elc?!3LaHv4sD6M+)J&N~&5@In!6a%Q'
    b'U=oFkOroXKcEThI4JJ`lTCKEGX_+RI=-Mw!j>#F5s2ebe`mW!EF0-WTcvN`cjIEgLRibQ1PEH1ssD6M+)Ldi|RfW`gfl1Vrb}B7X'
    b'+Ty@WIAanGT~F|x6P=>VO>kt6eJgojmzYF@77ZrRlJ!%RGSu9$$Vs8E|8~M8Y6ncB&}9;JT_#c6WfFA{Fo}8wOM_@JaZZ>-OUBxg'
    b'hqL13yv!tecON%1W?o?u4F$)f7;@yL+ZT^aqNO&VshPZ&dSnt^`(??7Ib#x4113@3WfC=A4ouZ$5`~+bKa#Z;g_GBtDd$|t9I6hS'
    b'm`6^>>;7tPGxy7jOjSq5$&#t6&!<}UUN<#SGKjXhrH*{6X27RvyS@Zn)=<;nQ?<){s<z3eTK3MCQXJW6PjknG-%dDG`wU#NdoEvg'
    b'^Lp83;F8U%;dS0hPIXY6+OU(+Xb)_QN9M)ryp^1D+h^X&8E;rEH8lAmN6+_oD|P8pr4N-}Q~F8AH*-6_oBheoPFws&cE1T7b~sLz'
    b'qvov~pSVWJh~MS<sq6SFb(^>H%E@c&S0S|;@|uZ)H`<hTEbUfWs<cgm*KGXTw*Qzya?@p%5?y9D(Pgx3pU5T_%-g(`YRU{K4!n!N'
    b'Vm|e^c`MaL2EdXbQVscR_O=@gq@rN769uDPsSkOWDc$AYz7-P87*X|r8Bcea@pP9N&vY4eEn~hjC!SIJ0B@z8GUMrj8BQN~8%^<S'
    b'8N8MD=1rWj4S&gNtu7fyU6;4gb^0%xx-iAx*e<WQD>z^K%y_2DjAy!xmiEMqm-tjycq?rY-+d`#DN`xMfycAOD!cmIk^^+kDjNn|'
    b'pJK!v+xe!KH+V))Yb(FxAmQMYefTM}U1qmGvZwk&>wYB*JdI9&o0mvM%-My}>5E8S;>AX+vSt58Qx{PDjqh;Lm2J8Kf3fREd)FPe'
    b'B^va|r`qDJRLv8-SL5R8bZ&#U^2qM#3m$5Jz=qT;ul!snOtR@Cn{8la(}BaGa%w|gl2b8wD^>H(htXSPlT&i#4l`Y@Uk5C(?!dpS'
    b'j{L+!w%5e5+h#`-ow{^lw(YZ{$vaW#)Kk@E$SrwoGb1Q;dY#*m1GY}tW$Tn(MoZOMjp*h&g2P*>7BZ%iw^9`xscLY8d13%PGn&dm'
    b'zw)5pQ1-i6DVn9<&Y4uhfK#-`9ICrae!7FF(5V``$Xlr|aPXB3oU6Q*y5KlGVvUHgbBVXo7V&pgPPN2aY1bJsmw7Aofdw@jSRQK)'
    b'=-a%N*SN8g)w4{x%Uh{R|1JHs^w6Ruv%sy}9|t1_T{(=*_BI|u)9Q21TUo9!ukltQOVlqXV#*_LC4Kwf`49iArn)?GS;B;AB{7G%'
    b'h4~rtm;t-yE6sojyXKP;>6SzXy}gP$fuT3qWc5Gp^k$5Lc}RQSi;4E0mup3bTXQTO`pHeV8I$3bGQ_zKjkMNIb@;Sga~&FKv}gL^'
    b'Y!6oy`Hv`W%Mk^OwkYa9BJ!e4diBbaX4-!3iG>A^{iq(esa;;H23}kp^k<h+Eyx$<8a7)`rxEoDS^QjAn<(aruC`3*eUm3z;w4S5'
    b'c3sWkTfe^O?U&ncFq7R{!OZF<yL;u&*v{6%YjzFpHQR1$0-R~%FWz7O?Sk^4n)~+Rid2*ps9SY$eG}C&T94!SK%2k*zrI*ivp1RD'
    b'R=F+XXz!y%BTiHvdKK4R>iF3?uS7P6_BqLZwkU7p+hsP_l1U-rxrdhPOQmk^!En6I9a<RT$Wsqe6((iomutCq^K`gy!)=;rMp)(O'
    b'f4b^r^gvU8da}2sJfdxJKZq^zMrAPjVH*vXe6;O}YT$|LrY9<vC;CGR<4R;meZYSe{(IFI)lFYi7kn{gJ!;^K3VqR@`iUIo=g&`e'
    b'Pj7P_yZ8N3-(rc#{@6ZI1SnVAAN9Z=_3c@h<B#Fc!pI*}T_n{+(oU?t?2r1UKk5tqn6Q2NaQa=}<jp!UUY_=OQr#(Wrj+k5eJJi)'
    b'zqDq=ry{%b7xK8bLk9PD$jIIf`PFyKLq|812)i}YOZk~8^-tL8V|hzhX*ugK#p0E=hj=Y6p^6gbRSkKi74b^zV*e@Mz?b(cay2ut'
    b'h3KNb+WLiU|90Y40lb_p)j8w?M_7To1lZ1<f#J2n4iCVn@~W{VWvcRmF}^Y@Z}r>oyXvj2EECb$xm%X@k1XL5a~F=^CdEm5YO!zT'
    b'wxPTG38%f!a4;!6v^H|h-OAj*KB}RIX>ccWyz87Ia;)<du5#|yzT~lTD6_;_#w;5>&FkB~*bi?F36I)y&37l?@yn96ER)*~-L=eU'
    b'{pxS=(UiW^K983B=ew9&-$C4#Y*XnI-}D_0vZO{zh33ht(sz6zhs`o(+3;xvb29dwfG4#SA&QRgPV<mhmaJu&K&#CjlJI=PZaB=#'
    b'>Ji@|^mx5Wr~ZZRN<B335l7s9`lNOKM6u5EA6FWPCm;GwJ{1?xPZV(xWF&pW$zSjt{EfY}7p<CiTVGpKizzc)##?8!b;MeSrboD@'
    b'N61t?=_J;wb3cMQ)Y{S~rs)x!bDXZyhnhqaMO8UP9Qle^$ujO-rAh)jnkYK=sj===zdJ<}vn*N5GKzj}yOx2DW!%X!{`5&`+Ddbn'
    b'e5$(F`szXvmPn=5Zb#>uRu?wwCF>#gGxv||0K;Fn_HP>&N!IS2t5uCtwMX4P72kCyz8jLzbtP=acYTWQx)a|yl_XciM?Hz}`6P>?'
    b'd%7~}KV$yYQhlk8@A`Ip*SF)lUWo6yu!W_kc6`^J_)c}#ZhSYL_-;<|-E`u+WySZp20e@KhOBSM`i7#Y$(7~X@!e8<cg=UFxZ;;3'
    b'Ygq>9*S2dJ=vc;`EaOj~wBviY%~Yx)55{tYH#CyNfb}o3k?eam6lV>2z0tYvKKC%~Pf^@E{-UMzWKr9V;dU6q;jtJFofz&(Lf4hB'
    b'9mC-i!=V$yffd7bwd*sB;g&3K$!b7jh4$^2xSz%&7LdtY;~K1fck&alELqDkfh^Y>vFF?AO0BzF^G@kI?dnDDpX)|@*NOJ-6zyFn'
    b'+H<O7uG$-Q%`-@)?>MrCBR_EzQ(Yk?-1HrXw<#N13mxB`d`B%y*0M})+jlJ!2EKFe{88yU?dnDDUp#5o-ZeE%-|^K=2<lL2I`$$k'
    b'e8*O^kC^z5Cu{gZqAabWr*JuU47YGIz&r~jsuuJ#cMRmEfxI*nsQc0*Lh~e1o`*xHj;=b~R_eh2kao6P=dLxYQUcX(tC&WUpbLq!'
    b'j9E5%x))92xuvK*+kAJ5Ca^47%Q9(yxX1CW8yw%^u){7Mi6*+k50rY3XURGeh9L^WKO~{-#5<txbw@(kjCaTLZ|M`)^lr(DcX04-'
    b'HHmkcYDt=^T$(Bz`Lvc!HIW<MomlM+=F#=LlXv@N$y%04ZL6+#tD$%6hp>&hgW}2kQ=Q0&Cj%S4qfU`gcOoOFTI3G<ce=Whv*kNV'
    b'7ZPU~vuyOFZu(BT_tRh=UB5f}j>Q~yMY5J<0$I*<EOX{03kQsodB}I#>;Bw7-9>@5&wpuTs3?7>tkE2MVHv*TE3_9(d`FWt4Ec#6'
    b'+?S!TZx)zHe1!osH+e`ji<4edErcnK%jj$!M^C<q=E8HIBh-o%+bVkjwE{N}OTx`7&E@%6TZ7C13bacBy=W+BZ*K_Z_?}P+&edQw'
    b'RKho}dgMSQ{K8S6@pku%LgM>FB{GNwx|VSr%lMOJ!U>unI?#l0bAw7;LTtGLh7gAEH&MX=GBM!scpdfc1UqQ|!nc1r0I&3x@UpRl'
    b'Kk8OL1YT(`DNFE*?@HLFVF)L}me8T24G+-#v`gGa@QTk8XBo3>^kgnhei9elcj9}v9pA%3e9x4{nXou?;(Hi^W>j}6t2)<Jsl$~I'
    b'Zztf!@ra4M4M~xc_<jVPs4U|Nq9Jd__g$6>zHxkas2~J$$@*X+)g_Tp9SWHvMENa4jw=9y=zvAS?F}k@A;K%7mmxyJE(AeTKmef&'
    b'P2`^D9-g2e$6t&AIl2q`FvDX@`k_LxYR2#qnBuz<hNfSrDu%1WF{@)Q%ma`iJB19DkPnhE%SKP;a-mq=jNyt!E>vs4PYcD0;*!$Y'
    b'POe!fR?Qfm$Aj+1aNUXF`V_-;Cx#nV47b&Rx>*b_fh8)-c!FV=+cDfw47bg9*WjhOWFtV3?#6IEfWo)Q4!PS-b^=h*T^PhD-r2|E'
    b'o$bWC4Ak&l3ET0`p5mSD#5>E1cd~-e*eQgj1W%BRSvGnyw;?q41fe+tH%bW2OtLYU1G-QNHw1IQV_*&#f;pfY8KDyy;S?F66B#+R'
    b'oEm-wlY<^dxQ5CyX4&Y;-3D{`6X2qJcMay4OEv~`gzkpC7=k&%V_=Rj0dttHgti0ba3?T_?`+76+dv>ch3=Jb4Vz`mveAaTxSVJC'
    b'TYxNJQVWZ!1vAaFJb9@nFZG#nu9_>&{6wA)n#oNQ(m~orndO7e0!w4v%2{ClGj-u;8M*z=GMTR=chNJ{soTU~AgyB8z=zr}-f5;b'
    b'*wflr8zHP{!*MG{Lv2{8c%xQl?xr8b9W~OTl0lk<aT-2W=t}!R7{T(z5d+nnEwAQVx!0Pic1rKHrl*W-FIxwgj+lF5h(}c<A61c>'
    b'62)zvC9kpS72{g|RO4Dn>!;)T!-G++edP^P`|4-Xz6K#+LHqJ&(*CRH$73?#-Ctm)c-)#FP|+6M+WiG^!u&FBFTmnML~h5zkJ*>m'
    b'u%j<u|KrA}-cC<kiRNAF$;ju-w%9O}=-xI}U(Ip>Mhi~>t8pFfB8e*Q0NQvl-qeI+<w`~m7#By!Rqt$mG1fT29AowYwc34=zn`71'
    b'x(o|y4Yd3Z3rMiDTHPJB7VR()#rwG!af&%%sn^+={KZ~t);)=_*S=~;a$?s!YHah$Le#KJiqho)!OQLe4=AebW-VFaMug)yU?he1'
    b'`_$nOmMQjq8Od@=^8rp7DoDFv#rk3>j$<Ww4g<bsF_(DUnheOV1869>8ze?jS9RVj8OqZ+3C%E+Wh(f18!qpBj@!%1K?7w$79po$'
    b'--z6A_Bx;7ndn3lgl6rW&RHki_^&Eluwb3)*!jxv^tRi#EzRC<h4z99zbqG0u6#GrF4bk7aDY*wbIL}}RyW26F`F}ZgD{*X>9t`N'
    b'2iF_YKEn?gW`5t#j&WS!-hoBDUAzeVJcYwjPh>GnuJ^<}<OpKUCTKty?s{GSOzU;?N?jJ#>*{A(uWzsS&s0HIqo*I1_7-aTc+y4g'
    b'o8od`;>GnzT-YIacWfym&E*;<XUb$9+S)T^v5&&ABcNkG>i0==A63(==QXAoRy7YKblhA+$5zI6vqnwqW*(W=d67Jw9x;eJj~4To'
    b'4$Ardm;n<wqtQJuNqWZ0(9A6c(+i1s!XL+(zZZ_iHUY`KyNFXKbhx04g)7*z!+-@PTh$5WLcP<L_cvTf130&DNL-ZOy@kW!u{Mct'
    b'{TT5r-OKwLRCf8Ej_dbx!0r1vq9&|X^*tTe&wuYVV!!Lbp-0362x8ZYiYtZjD0E;KcDXs@P*o>IuFsq5bT#+fl<8l2*_8Ub7w=b`'
    b'(f@E))YVnbzzj}$@43YqQ$p73T{jDu2Ls#KX5Oa9>o}Z_GF_kA^*)8CqElqGw0OI@$W@)u7_>qvw{SJzGa;8#k_h{xqxTFnB2i<J'
    b'!eJ=(3v;Ct&a!qUB-^^aI^@6zKl_|3=N42Trd4kF$W)<NlkZA~>6Gv+3z-MfG{p{IZoWFO+kz=f?PHj;oPVSnu&{R9Mjvksxd$e2'
    b'#bx{*TgFULc3kmwb)MVvE=C$##2C%oLwI}>d#q=Wa-pWmS=-uustfz+7CG0LwT`7R^}z7ta1zJi>E|n2E1WP>9rL<jZeP-Mm=wnr'
    b'f@@XR8~1UAwd#%)Ua6^Od9Sxx%{Ag!H8alrVAGA<v7W+$2Rdd2%k3lGq*d8iW1i_l;ep{{Skcw(Z&wRCp3Yd@ZX6dR{BAT;qS``%'
    b'wc0Yw0Cr4b4I_Z5g$OLAw9_iEV%o;v?7-Y6e#?efHu;X*i(`FnNyt>+*M*B|&0aM?ipN-|a0{y#FF~_(=vag8HAs(x)_=c^9eT$c'
    b'!jo9W%w_nFWrm%XCj6lt`Te#^=pFNtprwE1WliV@!nkE_JiYpV+&!}kebxA{x!hNHAS_zOC^{B-ZDahLdkOfjyWGq0-HW`ifXA`v'
    b'p7+aG9PakBN%JSQqrP96m)<c)s;5KQu#Qrv*16+K>tj3i`;|oL9k8GYga6vgn&8e|<`AiX2|PV|e^}_L!+)>NO^&%0b>vER>@j2x'
    b'R&@)rkE4I(<-YP}AAcC<?)E({ZeiX@_Zqm%^A6{hh=>}E=uwTJw0KuZT%f*k2YYyjTj+trf8lZuJky(O<&}Y@iP&?%DnX>du?PnY'
    b'X+=w52(h3EkN;ksn>>45L4`Nr%uRZ?{j10J(AInoN|X!!@*L!un+CO2EK_f;Y6lkjYVcosxv!iue7!#6+)ttoh-ber!=wXR{_+g7'
    b'a)2$}^?E&f3+xecJf##^@WHUhg=hn_?<Z*7OAwgF9c7)5oJ3?AE{~kR&fboh73bVq#E3?sq=*z1)tYVPyjnUUbN#GZV2`9@&$;u?'
    b'5tX@eASj(tyM7o*G7kgQt6v`Rh^bmw0uU8XlF?iJ%qCjVqFJzyCz&-vX3MgWI_Vc!9%(DQsa!heBk7!vWSsMntaCo$w0e}yQ$8(O'
    b'{SB{@%&pnercKeJT#`B+W8|PjC9Bk4uSz8gnkVrzSuN2D8Z_fUIWRoQ98IR87MBZikSy*h_6$kg)1~>MZNDVFrYFacKRj|6Nv4~e'
    b'$9o-miqbO=osKdKXQRBbmU%YHq+>=0n*0xDbhE~Yuy967{~W^C*4X~$k<%I1D2J>XA9c9a+5!uR-BhJ7pW3)4hIzD8cFxLV{MIez'
    b'ShAHne%R=7PA`le^HJi~8sFMyY8-wJjc*Y;teokzKZnKvyywmrZh=Je?Qo>=?LepYK^6*H*%b@H|5v(qw5WH|SQf@=6jE32ete}T'
    b')0rZ?R<cu^)O}H49^bv+G|KdSzi=cw(eQtNk2c231&?+gD|D^>t!bwA!_A@j=4yI$d-yN-@EB!6Sjl?*|Nj(Gdx;M`W=zu|nfxhM'
    b'HDMEFWyFS`m!~?sSml_OAp*+g6>cp``ky1t`k?38bm4eEd-p1fDzD%Mp8X|g^Pbm*<(OZ{9D?_55ygH-6gSTtf_5wpl$7wd#j^|5'
    b'>J?2XA*`L9i+Dnm6-^n#%0|P`kl`VpQbKO6PBis|C@Y$>Rs_~L=Y-L03n=6DH;-uRRVbLANPb3~6^%Kic{e4%(4?>LpYkv5<jQ@_'
    b'Pl&UmF_1j&rZ5Z_d*%NjjTxi#RAbMGv!XGtB``H6hl^NGSM>U&1+7}qomH@)yJrQHD_S%%uudq8iJ`-De&>vxo;ZF+oF%^l%{z6U'
    b'4uQ5s#7jya(U^5YPBr$7I4c?pHkikF<Vz7(@PB6ECXD#Hn_TIu;>>TI*peTs>|;!~rHCuoCzCdG#u^JovN%7li=$UG<~8s9>Uh^a'
    b'^03ZDv<n*Z%FJ0(pAp9_XiRNEk*P5^6mbQEVHWl-H;ris3mSVu9J``1#XMDRhM{&xV>}f3y$SPk_s@vqRy3xWdsrq@t1gskKBiWv'
    b'L@*0Gir0#2A5$}YEg;#J`k9z}mE0nWU9ic|#N7Lu8mwoXfeypa=W!bWPA80e|IUYfm`5RL=S-m=A-Z3PSiu^OCG0TKF^EqrPd3MY'
    b'RrlYAEU`@p6H9!A=u4JxhKJA^IToNprHgCRwYBNe+Wfhvf1j}g7~!WltRFA>f+gg(wwA0)@u)i<#Y`8klqVK?|2|}iAj7n>{NqJm'
    b'vV@oFu{&4GQn_lLrN}1~(vx8!`Pb~S&6kRGf9sFz$cmMu1YY%94NvaMk}Q`_CrG-QO;JY`sX<Yf)xt^NMLTU#erl(W@5+*;tn$o#'
    b'igEWWiJh_YK%KJWbU>ZT&}ewfQr>yJu*dPyU0Jb|0>`WNk0({BGl8?Cvonqg?T$L?ioYwLp0QMrHcTz`@m*Q5lonPo_hs~C`y)AG'
    b'AV&<;DNl|VioYwL9<r33GHCq_U0Je}QJQHfH|ZXbu!f#&v3d1In=-AZhb*-%!51v`(Op@x6d2wup=ua1b`Bf_Iw=AqDmtO2=%!1B'
    b'fueqT#8OI_Fu$qx<GZqAsn?-EmZj{ZdxkodCS*nIVTz_<MWvFR1B;%XvXnG-z8CxPU0Jb|)rPl^3zJPPLvEFCeM||Hq5{g!LDhVE'
    b'$Wq|uW9s9(vScX>j>)1vc0{0%;fg0m9SHQ9Z$3R_so=!|qxwg8Wyw<B>BnxfuD90nJ@5G{@76`bt*2)!rHqj`??(O+U0Jcz_IKR<'
    b'@-W$MRd|#^E^Sqd1-<KSeYCI-{G?zVhp4pZgg30+0?*=8mKE=&(VswVzx%p%GPm-@36QT%D)kQ5N$h?~fcAI4Hl$wdfO>6Oy%YdG'
    b'xBB{gFE6KG0xAw6K@fw?`CCU%zWl|^y4L80JqmGKVS3+fy{<4Fcknt2+gjaK0(d5*r!c`+SnYL21C#H6JVXqMVM$0!LRz|r))s$P'
    b'K0Om<jWmAY?tqW(%1V^=!bs-14L$50P%v|JQLv*<0o|wVioYwL9<tON)%r7ZWyw-J9IRonWr?X~x4$#f9dypC<x~?v%FEgIDJ+_O'
    b'+vOGbEaF2nr8_zu&Dg&+&2Q7weD<(vd}{e|(ZW=J9++4T4#Qr}GjA_Uae?3!dt%v{;`UZ?ipvT!s3s`XWJpagx0`lz4>v6O#iL60'
    b'`y&`CG4bO2j!Is*i0CEmq!Np#f2S&`Jx4Kbdgk5lDi3Os{2M-sHVmT;QSlp^CL>n~Nf9^!>~EZ}F_fxWha03%u?4p*Uw+c~l(w7='
    b'ae)~sUdE^8+4)36B_k2l=I(FXFEo5UgfbJi&rio(&4I5jeNr4`KJ?x5CY_>%usk4lIY=Tu7?7{c<Jec5`<i=4Llc_cQlIB>%P!nl'
    b'!=e8(x^`3fz<^W_4M=^#;ja%!b9+Fp2aM9#=K-mUz_K1<D93CJNIMyj&>WB@NoBYhy!IWD%OUJaKssBLK^lE4NH}(oC^X&(5{GYR'
    b'^S2San~d}W;X*$UF7!j;LeC(jGzc{#T<F{3LQld)DPMj{;X+Z6(8ZG}p7`^(?t}{<$!s%Rl$WKZPuc-Qa{@@EJ$GSfD%^V5-#i$a'
    b'uLC7zLTzaC)}-y(BDJo+r9L;c=SaK0sXf!lbvSo}ZEvZTAK~`6w5;Oid0g7z0b^6Z?(G6qV?8b{BYKFc1-&SrDV{>HU`x{HCsjQ0'
    b'$EA%6|C47WZ`_YmH9ZTeaamH%hC|=4M>Sn(&t4dp`ACHwuKg{p{VkTa_rB)dQ58TmzokAmwHHXc?Ig%{Vi+)DSbgItux>u9+whN!'
    b'%kdpdhDz9G=?12HTsm%rvS>jr%a@<Be+Bw1J-K}A;SwoqZ(O>#VyiqWdt;l{$>^F~%^YB`;m~(=>lOnO3*gJ+5@=rAi`$2Gu15%4'
    b'Nn)9j)H;DvJL$jP;j2?*9ZfCRL5z9rCPusEcgt)kiZQDAwq<om?`>B(%G;E};RaC0h$ptXMbzJpC!Uonoa4!usK5{~#H<mCRPls!'
    b'Cr(|ZR?G6`C!eiIRqOmDizj|O331GwJS%ygKU2aT`o+2TAQZQ^9c9r?Su}kQU0H1N7LqIZgk{|_qN|%!1*=?9d$gS#`!Q6uw@b%('
    b'%<2AI#vQ;_3!J;)(jA=VdwB27*miPT$WdR0o-92%dh+xX(gDyLGqz1N){|GK??sbT(;n^u3WuKF-TSbyytz0pS}G>mSnTWqLte$i'
    b'*f*Q|MspbypHUB+nz5ugGZ^oRlc!XAP^>+m`hI6~(|5;5$1Ig*EgcTCRFkm;{_a2VeOEQBGuf81SzoYwL~Hr3V%@)_Ds8z7zN^UF'
    b')Sw!(w~Bppxo_mVzW9uK*wl=p_xgeFa%xh#@;l91&(&@Co4%`uD>+NGs=d$jl!0b`^2GOD-K>peTk2D0liq5YzH3;w&g<%)b$P*e'
    b'HH~631mu|tke7*iGYl_&Mm=n5CjHtBaz4wd&FN~sx2)Q|tJ+XEeRo`avjr7ICWFXy5VrWX{lxd(cJ(dW(lqNw_E5h)+Khv=F_pIL'
    b'1>ZF^ibvHpOVu`~^DlvXR~4U851X2iq`A==fpa6fKHN2JS+}v*z6&=I8CH)kF|t&lD(Uor@?9vtZ9nmS7n-%tY)k0myU@vZd3V0s'
    b'N?YNA?*fft7;LWYtzzGF?i=~8DL-rIBmKsmNtp`C9cxGC=qrv@WpNeu{_YCR4_9cGDx{VU>g<vehF?sc_#W$<E3|AuH(ZB!)_Sa6'
    b'1F?}(vmuM6?`?DR_)g>xw^44Eh0|13*3P*FSyU~+(0__MuW4-*DE4{ssZjh~`Na1hggTyV1|(T%+ALHUG<&EtrcYGIuI>Sw_zO`n'
    b'&}a)W!gr$Li~J|{-{t=2-cWq>jc@ZCWciDRZXHS0(k*nVC(x{`EgY+Ptz!z^L9>EZdSk#|0o9fu);liUAPTHH+wmq{U{%-DVdVlW'
    b'a9-GJH1Y0LwNvBnH`C*OMVt{-^%nJA-V&;}=v%P}Cb#q+t)HF}5D%!H1_a3i!p*`GeQPfkK?LtL#*4@AMRVUC4%PGYi9LM+%`qie'
    b'8FB4jupEnkYPgW#hRs;Cw~GA_x&Ih}Jg%mIXtK(7Q*9VxeZ8U4KpJ=5>;Rgzy{qF_G4~Wy)ygxGPYoj<5HxXr<Hel`Xp&w$5dn_g'
    b'#=#%X-y$ka>6`n8(8MS9bZzMg=*iPlib9&AkiN2SI7WyEH%Ex82cTu@0ce?i2wJ8m8%{?^<#ouXx()eUg`^(gglEX7ETF6FAl5!Y'
    b'Tz8;l8S-g5kWbeEc$(XXfix>j*PaCrd6t`4&XfSt%bw+L!tV5~OYI{(PAvB@KV|r<qtEh_r>AhkH%+rxlL577*khQ$O|L>4)lCRO'
    b'8&t{z&zhl?GVsx^+&FLo&)QoM1VgubJpn;5dzt4hnAb1ss|D9J^knHN14G>nueQyic?srq9WZa`KzGCKh#Skm>)_o`fGhjJx>vEa'
    b'2JgBCWY-m7>Jd=4abLj%#(E8czyqtQY9zSZ05vxOsFm=<7Nk{9p7_4&Iv|k@c(onCtLwm9^-Tx@0#h%*N*!rJ4?&^k1PZkcD5xy}'
    b'$74{a9r!MXkVjX3=UIi}x($2Ncm1$1Y=}30?=w9ada{!zzVG^G=^)$EHH(+#uvKywwkxX)!(S-+?vfP1)V}X}Ec#}!rlZq^piS`^'
    b'^>7IFJeSOmuv2#vf?#6t`=;-Po0+g}GMbdW>q%pQqDY`zHx%EtpSZq@(7i5f5uv{g-wn-U1+VtxZ3u$6z-(cP?Hw^-wumsq5_o6|'
    b'P86V3X`t8<I-s}=denpMLQWyQh9K}xxw|t2^d{tXTm%=i4JT<kM;1_0J$d5$uIvDuG6dCiAh)3dxwW?;2v-W+NAR&7LT;e~9*QF0'
    b'_2p*+u;QqMZCNF3bAq_S13+7M8))k%KwC%fPFui6-v}Z)e&TzqYOc_-1=V03Vp(<3J_JE^fRkYgoV1StCu<0TVF3nJ)y7@GpqT&$'
    b'GsM!+R<@zor^%;G@pt7D-+#;mFsM6#!Lru)c7g=IogltPyP5}VVlM$=9cjx90kJixumm566TEN+O%6lIVIPbc9s^^ZH{xuwf_8+j'
    b'LIJ@fnJz*QEUV6@s@c!7HXn7>hX3vm1k0*zU4<YZ2=XQXR4!XTKe@sW(q|c{8wmC&Zp0$!!08l0Q`-Pgdjda|)$q3yWcvsbRk!^M'
    b'E**->KyVlyiUK?ol>wi&0TP`7%=HjL3PXURW9i0L5K?^`f?!z(x?7RYO(I|R7k8O1&&I>v-x-2n<B{#}3_;+*hv(qoo~{)=X?n8s'
    b'1oY$zpf5kpxX!$s<B;zF%|jJc+zE*3niV)647$!`{iQ=daDYIMXv}2=6@~&vEh`%H^4t7|5`rx!Fl5z%A=?gIRXj5C!(`U;<b$CA'
    b'huh0JPhiE&x($6h?uOfkOT#2qmKswh0CfqfHq9sg_-)tGO4u}Xe5_ux_|uxjcXIFWKrS0D9YFOI?ZWT?YQO`iC2SfRVCg~&CuqCx'
    b'M8pi1_5-M*U>!=86<nE<=ff0Q&4Xx%2}suy#M55}D&D0mfC**6Q9fvZ$<M&z;}dseLWi=T1QDwah*+N>!y{O6xC#BPJ?9FoK?(aE'
    b'(Ha2J8k8VnRltPLaN_)J8(2Js6Pu=PWph6pSTqQ-g51uv<_h1)kkgUY6l%?DSwhqCGgW*>{cGqYYqd=^0Eb&}l3e2SiEQdl->yo-'
    b'C2~lh8-HO)4hcjK>2Zw*L_GkJdH}yQr*HEc6h#Bo9M9P@YOsC;78aGN%VYl7E#<hvAKP^f)nq+84vx3%?A0fx;~aNS&c$n4)}2F9'
    b';Lro0$lmJ7fHL>yG|0+tRn|lKi-B|KCcp*`h2m0ghIiA`Y5F$9?M0w+IuNi9mKY=I6IO-={jJ-8+owFt&Fw8{vbXj$mY)iH(r2#u'
    b'#6OkPKDD1cRCiACnNuh?Rgn-5+d4--ynk}eUH~ZqZTdih6?Vq2MUY|+?s-!phjdMWylhwIUN<$GTC{@=LtquT>r@|DOM0l<kdMR)'
    b'n4FWbq&HXqBi5-t+&(V|lUSDJvt)H3s{=)Cph$Oo;*U(|M1Mn)wWGhScz)rq#gjg1&k#HYjoNdroENkd<zRST5D-q`vCsts#)foB'
    b'+WsvxzRj9(<u4k#wWNF3)U9i>XF;><eJ#~@3tG#mz9SEGL#;W|n#(;SUHRfO>R(eYK<||uz0}#9J7sgOlg;_t92gLbn9DxrXw>@Q'
    b'Y!GNR2)X~cf2hYmxo-KbD*lf8-_)(6Uyn|!dKS>B4J3hBcx}ky>HD^web<I?)Bn!^+OYlJs8<_yOAOzgd)dbclCY4el4YE0d9spU'
    b'IR%?;g>C4t9Yd0@gpLkFbE6bkkk#YS4Tp@CtK%S$Z-&7**jq(U&%c!9{i^tkdf3oR9w(tQbA{8)6;3l(XwF=Y<$=fJSuXnE1?@$-'
    b'T>_JLwCAy4Aa}4UX(0D7_Y8F^_d-?v%a$%<OD=+UJ5j^2I4bl(Cz8b}C#p8&1ION6vk;j__O1)Gh`gLjIu`8KRV|puj=eb+w6)ed'
    b'Eb1$jtQ{4q9RY$Jfqxwp1ziNcGILuOFLG*lwIaz{5yBldF~Xsz?&i@Uhh@yQ(eJ3-?^1cRGx{YSzX-Vgb46h~Xj6PfJ#1=5ljg!;'
    b'ysO*HqmD%fU@Om4H;-SqCK*8KyOKOsktNb`c}K_P`%iq|)y*6^+fp@;U$_HUI~;l{Zyp_T2>f03T}9re2gfh=R<Un3_l<lPiqEKr'
    b'P0d)+oF4eDxp_p}v0%hd`JH*>h_;*5NFCkR<sv}%;#_4|tAScu@ZfB9w?^tFHPWNTBt0p5GW2BW3Fyh)81d~IX&wQ(SuJoKc(!BJ'
    b'KaU5l+@<=bql%>));}H9KLf5x_rB4H_r+(_!=`4^ukA29wYRfVPNfqLm1M`Pbe=~%OtMo;UJH!u6mB1mb}WwF{)mU$`6*2D)2uN|'
    b'{tJ|!0*!s3$N&@t;8uPLo&403WbORacJfnT<)^iuUdc}_jZqlpr$G5>$bBo;p`!e>p^-ou8|9@ONbPZ?bKtU2Ww!2-JB?fuYFhd&'
    b'khi+acN)1S8}HS*oyUAD@X)_I^;h2<>3)(8l^S#O<f*<Q=t<I(q9=W0r2A%7w)A{A%vztU%eqcoHdl@uk_4P1Pt92C4uITJ;=sD;'
    b'<7m$-Kubq}UpE9=Is#hC9iBz~&HX9jl4*b6)SV(Z`nM-|-fi+7OZs&Ab3+<U(zGn;56AIK`2@>uWnAzq5U4xY-m^iV;*i1m2?*2?'
    b'$kH=Fp#C-p)K5U5NBOet96g0>Pkc(XHGk{gD&GNt=2780Fi_utczWi|Ri@IHW*nQTb#5N<EjfhNdjf*`1bw{dTX5UA+_HT6Nz;?f'
    b'_N33Cc)H_T?tHoYkyZ31lkc&Lc7a5ygA&zU1gO5brFdqa9B(P=0<0!0S?q92G1Ix;xpEykSFV>}BtHdXg`40vS!vN++7v4RQ6m(s'
    b'Ar!66eLI0TO5mFqf?-St_ij!w1arc@n{HuN-`@JV1~WCZkR8EH9l=ZkY0nVgz?A)}inV=kT5iV=!D(=783(M>=DLDx*+;IrZbR+L'
    b'QEkZkEaMakr!?hmL-2a#8epBn7E`cYPhTy_RSP~R3m_f;R17o$2PGIxb)a&l1A{X+i){#{y8weTqzN;G!PyEnWa;9L4BxR74eSJT'
    b'1cOVtfO#t1RlqiTb2|}O=f3L}+|YMHLjlvu(7HE*(T$(@zUw-tYkY?KO(AzjoB5l|L_qe#>u@?ZxRh&e^#rFA4G^6uKy)L3l^<Ns'
    b'1*}WZbp=TaH@6dkdAj;MSB+0s1C_`kXz}V?6<EtZUA3VfoUQJju7=6!>QZB#<}FWiR0(EN1*|PSnHwX%2kFYtM$-XbLI*eqHy7`4'
    b'si0SaFT*g)PX)aU9Q1SuDgy^SMO@$6cFC|gKLoqM%}oYQd92<}6pv)5Zc-itDnB_!d5j0^I|HWVqi{EM8}6o;HC6!1h7dSefZ@0!'
    b'J_6{*a5vR~yO|E$&D`Ejlo#?-N2jD+V({$3-RueOrW$ZJH37N75aecVj&lxgCY)e$@W?n<!_3rCVb8^D(l3s4bvqk$Ob*N5W}?1X'
    b'n0J%=eU2J41vG61E~sy?GZ36^01Xrazt#_4R~o^4V=$iWfR<dfk*GV6d&7dHh%-#?0*uL(pt)`oGE^VSFs2N7^bJ7M;oBk9YXozE'
    b'M>m6^lP5ZYrL`?+I`*<Gd+7>xW^QgEI@bL%=S?2htVWh`AOivI0vM={oc1=L(M|x3rF@#63_TV0%<!V(i65tI$ICrQ7CP`I)$y$R'
    b'fJR_l{3jlO@|`_v2IVsa9PP(I`NR~+*OqS#oU=^`oxb5&=ouq!5oN7|OWY!`y;?xr+IYR@G>L9ve9_zAY~P}DZhyahv;B{KiSJ&C'
    b'<tFB)q}T9zZTp4o*RSDca0@X0;{EmCE+`KwZa5A1LAS>G`=D89{jow<+7A-k744(b>0z)<=~cRtFwt$NOX5<}rRneNGdEo7O(ZwD'
    b';qoIy_bt(nme_1{Z5$AKV9cmM*z7cYq=B9AatS+-@B$B6A_$=-miP$KS1ci&kqk@7=2bPhLy}5clFEpZ%7~Iqfl4|{DybML<6Z7g'
    b'SjI?W!^AQ_LswQTWn}OSOQ{39R4WLiQja1UHAU22im*3|sJj$#H>pUs_K2mF^s_PaGjwIiQb9?UrOa@7uP8t(f`=$N-=d1JZK!+4'
    b'r-v*B-cK#{@m*Q5lr_q+EHwsDD1xFWN;DNMbrdnQC|c?$THvT9$i<qaUht8rr9QqZE0zLbfMuyMExV#6fg<v0MVNd=ye5jKW<}*8'
    b'wM68;Xen>y)KVYcl_g8rAXt|2!*Z~qBuLSOtcVI)QEH@Ui>`ip#!}moHcTz`@m*Q6Q~=Lf4~a=|57dD`Vh0Kefm|}sf<xdh;?qNx'
    b'f*_{rqmS>(ily8(I9ZmG!{DxIb4wH2T2q>&32m)uV?k45rQ<n|M=WKv2vbXad{<U1<%QvmsWH%66HBV5%^OXdH@aBDYwEHhh3LoT'
    b'DeJACTI%DwvScY66tfxx!|quU7AO<|b;^?a0d)_GUp!PD+I|$wLUrh)yRu@buq7-kOS$1`RZWSirUHzn)JanTSyK{KKRsh9r=*-('
    b'>f^hzWT{{U%Tj(4G8{RWBe6ZXq^E%5i@&q<*;CPP`|&*beSB9IEM;D~3Byumk}zp1eQCOqMN^4PQ|hD%lBA2vp`XkByp*$Q($CP9'
    b'B};8fLzboF<O+I0*Ucx`m!Sfhq14F`^O+&=n7PJ*HntSVFtyajcV)#=TT7m~yJvr<-8~bOgN5Ba^E2)4ZH^%=bB#1A{->p0Dw(9^'
    b'IxWZ30x&K5o*5TbY&}|76a8q>SH^(~UNZBw(NbJgo0PiRoP^WA4_U%WSjf+QwCF3A(8_YggdKLLxJEi%1)47H>;C(UC8W@HVu_Cs'
    b'eaRBe8HOd?1lUanIntqobbm^MQ77nff_pw?i7k3hEb$SduUKO90l~r^j5#|J2SMU2NQ?!Er67HuSTY`}oxL#UW{N%d@uDwT!VAs9'
    b'9*E%*E0tnXTAq?}Nqi)dSSBQ0hZZ?R9<qsbFhw1FWG7avV>K(ElFiHC%CtlfI6@MzLK27~r7e;+?j=p2GF}??h>cz^pW5i-yRu{{'
    b'?|9=#4+DcFfS9DBtfVAH(k8v6L`D)!T`t{vwP>krc`&uq$9HALQeZR}{|P_S3ejqBS5}Djr&=L`4VJkxJp>&QSaSJBjiGKgFL4Vy'
    b'%+H9_8G@DOoc6$~L8)PZEo~&ELYhy-nN*rN{rgNrvBKzS&FROBz7j#4^NO{i8yC>hGDzaTs<TYW|2|}iIX?3vL|?Il=ixD7ICL{r'
    b'Od{Z*D`gWk#OdFMEa9hn@E;-ik|iu_&wa*an--q#0Kv`>?Qr_{8B2h)e!8Oj@uDwT!UqnXG7P(u7o_2#85Yd6qW7FgYcp(+*D7^I'
    b'lI4D?%n)pUZvA=E*;@OmoK^AZ|4P63<sYBE{p}_H`+t1;*MI!}{@1_!?YB?Ae*WW+Z-0IJ^V2{6<?Z+1etrAn@8ACX<M;phxA%X1'
    b'`}E8ID6Ba8)z?4%{MS$4@JIiPjQz`}uixJPEI!yi`uv~Y-v8P@+LkK87m@mxzy9`V)A~z13!mS<I3wQdtE%=zeR9%$efzwr_lx+f'
    b'y>xHl4L-Rb-qhRs8`$@E0h@l*r?1M2?QehiAC>$4^7(y}@Vz6*YxY)6LBgl-u0PAKpN;+uo3-9QLHMNJzPv8i{__5H%ftOw<6j#E'
    b'R=j^T@GhO#U%&XTpQO_7MxF(E|MJ_n*GvERdeYt>y|@COU&@@$FOD33Q|lZJ|AZ`h9z|ZVFc0$#&%dOK#X}kcp%>2NJSEYJ-hf?*'
    b'yv(IB(T>zMOiSymo9QM>h%aU>kFN`3rdrtM2QwX341%$#7G5uA`2y$Cx{{YhBKONOBScYe?D0YDZSE)BHPPrN7Aj2~Jo(IFm{`Tb'
    b'^q2yNzN}P3xJ1sQu{ho*<_Sp4qlo?^DL`dvi@pLX?|3QTs&_O*5?Q257~kYX#J@Z$={oCxZk=3jbFw9QLX(Fn+~ga(!nu~PS0lc)'
    b'#J2XTcx8=x`u)tW!<I5m{aW5sIge~m9DZMIsXD!-x^FQx#?A^<mc)M*nXNRr?m3w|-aH$M@FZ^17fHOab=B;SwzR|`z`eG^`lfe7'
    b'*Y*dxpU}LsOtR?NpbG5zLcjBtk{SkfjlBu@yFh_m99qH~j)!q=8vv4-0kN)6D561jOW9#ZOXifF3qtn&PhJjEw6M;`blij0L+3Qv'
    b'NR@eFE3Mv!80*IoOF6TUCBmb|fr)W!$2jiRbp|pLOI|RJCF8ic=W~u$9o5ph2(YxW?}Qa`J71KS)RF^>xE<hLZeq_t?$-2h;&wbu'
    b'Z<0{Gl1_Qa#4&lYjBGN1r%YHLu01OCp%_#Bu_x-nrL;$MfE+{<g_qL4QuiE9OwmfKw~D?Ghv`lp7EopXIk!I?Cp>*Ano7d9=wUQX'
    b'cRy%MR3e%p=>blyspicYsJ&TyHGU2{khe3U6OnAg<@3N5)U|R5A6>pXrJNS2#}MFe_at00xh<eEqbw)nL0c_cY3bVyz2&h1g5-2u'
    b'o<j;8DyNs1GyvrEV(9cTyDh<r&VwHc&`~GoRYA_&4Em+tsZOX>^u6wcT6;4$P#20OlECmX-Pk?O4S)d^J*uT`jQl-x)Z%ZeC0tSq'
    b'kXrl$1H&8`gC*;tcTu&Vrh!rw^N1+WUadgc=7`NRi|$xPGx#2lJuw%qua<NsK&A_)J7L0LO-UEaU`?sHZl>;e&a9blWrz7za(P}4'
    b'8h}efHskPMSm^|;bQ%hjneWzUb7~FwZbw;w5kj~Hkf^_%E`|l?&O_8S2J12GgkIuvO7M=(4Y!A>yJT8T#(?1*=<@J9C49PB&C-R*'
    b'&B?iK$GJHRA*h^NU($df=T<}K*67IjmzJDcDc=ibhyEGnLQgj5eA5Y`K;O5EHRk5^hVl}1wj>aq98zaXqRwuIP!lJTQNCb=RJ<yh'
    b'Vb=3~$1v@*ICsT#3<I|f<1QJ-kYQkGm^A!z70pnRZ|3!VBTSfYIU638bCK#CjSwbAXiu<~yQ^8WATJpqtuF0w9b#!6(l&yhj}9<`'
    b'H99OaY=x#_Y%^@-uGmi4;&8~<hPe{9EQKvQ3|kh%mMNCVh8AA7Sr9O%<sgs8yu7XMsN>LlYnG~)U5Z=#iZb$`U(m6q=~q0E3fL+h'
    b'!tI(UEYw7SJO!vG3Z0rLG#BbQXNHbt-0c;dyHpbevWy$nL><;dO_3TJN<pAm6V0muIMqa5rzRRWn;2DU7%pvN0Ig<m8?&Q<*EZj)'
    b'SC&%4e7B%Yso{8b1UE+<S>|4n?*s^#1Yz3=!tQ2(u$PQrsZMFL5pD!bb6N_E+W}%;LAJ#l9~uGg7$CY6#;E{s44D3QPr{|)VW}s6'
    b'xN-_P#GT3k?Tcn;MO9F*-U)wMzbb{ZRsgO7u6b}mcAc=Fzt^3xf44sCE){z+tj!IJJ&uY!t+4On<TuVnz2sqK9cw1&Eu!0Z;Fev1'
    b'j$!<5!-PwQ0Wypq8YUUT6^8LeE3?^X8<g|e$g|K`wqpd}8IwTYx03?TND_}r0)MGm<f*Lfht(oa)uNUW{PaM?W`v6em5UDX!j|e7'
    b'rX99&S9HfP_O@Z*l3_F%#tsdW!d6~HTS|I-D{R%HW1GPjMu&gY2!3J&*D*r4nX83MTP2?A;(oYQlHj*JBe?nK0BM-#EO=q74af@3'
    b'u$8+Kx@#GA+b~zcR-mv|!cpUY^P+{Rq_H<s&l8@xkwlj_zL?_fm(a8fG%X_&A6U~eiiKk=d!jDk7!`4qt09h25suLoNwn3bXr<NL'
    b'V-l@daKu(Rs}mG)94Vc23&)J?qXW`T2Bhf>NVo}K4VMb<r31q-Qo8K8Wl4cr={R}i)avFSFV|0Ph;Wihbs)mLp=ECkE&0gMn(sPE'
    b'$09OUyqnNxC%24JYJPI-p`&w^CX|wvsR{SQQL<VSMyLf%Tz|EjYhoLn%*(>e6GsbcO;|4$F88|rYCqS+HY8b^;9!=_TocaDj|+2N'
    b'9p;*FCNMSOd7*QxiEZv#(1hn+v^~~EU|#&i*{PqN`88Tfvv8#vCs&bEU1%wQc?p_&B6QWd*nYWiX&EP{P;*@<Zy&o5juE_ST^J`='
    b'7q~56Za&t90mIS-Fw)sD*9Dk)<OJR>)m#@~^zC!MYUez9C3vn#s2!!Q?Y&udN~j$Vrq)TQT{EH1Qn^k-?Km*5YPISvrPRk8?D{FS'
    b'!<5<;DYet%4H#E#z^GUsXK2}Wv>cjm&ENZ`mOTr9Ee~4u7cddWyXnM0%N_wiuGoTcSTa{>m*CW2TWQ&|1}qdi>!p@`v+k0m^3Bc5'
    b'_I-Ve(@D{Wzo6yvwm&!2vd2ESLd(8rrPW_oX*saQDm0;Os&jliOI6kvk5U-!L{+q5FK9W?jhG{f2t_0jt|$q6EZeA5wLJAVoa$SG'
    b'rDfl#akZ*yrBtos>g^j17pK6Y4RuM&bb~~3+9Lip&+kGdjk#47)n~5lQ+-zxo3<u4?RckPXxhe3>yLU~e^e~g#BnOeOI~l5jZfE$'
    b'ofM>qxUs%oHZ-TZ`5xn@pr=@uN<OV+MyTTG;uBSA*(%jlK4ImQXXM_Q(!;^@sRhiY59ZZUm#by*UTB<a%|0W=|B8`pp8q>x?7~G+'
    b'*GH4vG1u{$NgJ;<+y#thTIcI$;H{qx^8jWXb`lE$KHgj(56R4RD5n<_+z~5kFJjw0GCwS7a0?hL4Z0f|v^yR<iU_*{n1!0|7TD$*'
    b'bT>5U_LM*DsjAsisjyJ_ekH^#T4=^$gFQR2Ix;hdJ>Q620xxfz*EF1&*8T2?Wp{(xef+vzld5glT7xF=G^p94IutSPjHdPQyju98'
    b'N}Xy@-!SZcx#1pE6pm-HP*Vj^?jdUOg%$1|VDw%HRG51^T<I)maLWl8wBxH{DV*XI8aASZ7c}TBPlJJFY`>$m!mdGwF%foubPM}@'
    b'&a1f&?+E7i3C`f*1G9%3)!JC7wdlQL5wkN;F?c#@zn2;}^8G#m=#-?7br`IhlCJZ`ilf<M%C%qO{PNJL2Az;RYWwRO6mkC0`{<2n'
    b'Lo~lnV9lZayzq1VafMR2n09-S%3+>3_dh4iQx^lw2aDea2kdjN*zu47hmTy?gY#-ignmb?D3sexYxjReTHKE{sGMV6md9C_?4dc{'
    b'k&RQJ+gl3h{LWZ|+Q9T8Jib`5c<c9REso!p9_KTOGlHkV>&d^tStE|wsLSX!s=eh_YtXp42JeU^P%uOB5Ee4(?R7j2I%c>w`~Sw8'
    b'ncs&>%%~T95X4-Ae6h3!T)KzdA7e(n;Df+glW=xCVzOWmV&`ct#`W=BgKoMexhGbvGH6_(m_0>U@Ie=N8e~A-a4oza@Wx%gu#5ci'
    b'#rdkvdzfpGFIGI~7I2Mhu+}hN)j1x{gR?8;_Pp8c-Sqn`954tiYA}Sk2Kiz+olfbAy`XLvHRy$P4_%i!H+E#i+KIz(kXWqF_=RjH'
    b'NCk|mP*=r@r&1#|lB6_$p3Qjad6(jF6Mw)g#%sVbrrm3-^Yutjc78DqS1h{+6oF4}_d-Y~gvT1(mI5pdGEM>Q!b(h41)ebq`vhng'
    b's?^)KpKFjWR@$r<7-Hh=GRN|GV|W_$3}eTNzQWl9P*}5T)Gg#Q!7g0S<Qc2Fv`MS?v_Rur5|^C|k<hYMC6cuxyO({7ywL1r&45)e'
    b'xv(}4bG(#fZWg;;m{_)qbZ&ro;%k;!(4-TdsY%}EL_mS#7E!#LT<pc+u#g=F=U2G4`J$yQv49~v)*95p&WYa!HdB+1xhOTeka4@h'
    b'?BP5HrG?pLYj#18e8Kj!Hn@y(`}p>2(J^?zyz_-|i~+-r#T;Ag>tq|31oJG%3SsScVJ1#HctF)JgB<cZ4tuJ_Aek42OCFMN*O;T~'
    b't3rg4*yE#^>rn==phv!FapKz<@%9PO;u(iI+H_09xc<l^X)$=1UE%uA?(xy@LrBdvsTC|}k}sOWHK5-AJ1$fA4U4%Zc^4PU<_%;k'
    b'hIbT-B-RxD?vJle^jwn$)Pg4YqItynXsU|gXLC(%4Y4$-I3x+QM2HMnaZJYq4(7R!6*l+<-d3()ds&Xq4sn6n3Es69!Fr|^?F}vN'
    b'yD7V<F~yK86$vZ0IdnmbmaWCGk7$7<5{m`TdHxt&&`d3IH#6cEP~>BY0EIYr!(59V{CD9Hj)KKZQQ&?{JOQDX&OmMH7|$0qYdxb6'
    b'8$uEXPOO+s*VR^vg-av(f*IWW1{}+J58z>*J8tP1Xr>l<3kHYNqC<Fr#Eg7l&)&*ynqSZ&S1@r{wg%eRwR0`<E>k};mtWUnz@=BL'
    b'?!-iQo`Fl{R(#R1wWu+Fj0I$c=)^GB;`Uce{$arcPHHr|#r2Fx7|*#DjqnScyj;N~hV3+~IAoZUb1fS1OfB*@I3%uJ1P&a5xSW;M'
    b'pd4Jc{eWN+uRM^r7j3YNvfzu{J9RlM)Ed`;7PmSyrnx?5Jaa9ATk%D%U^@a4H^n9H8@$Y{=33lbn5jh`^h)EVWvVmA3DLC6^tBef'
    b'{5~w(Q810QvACyicCGrvS~b?9clw7hPsg+@;2strGSTeMdZ8{M!$RGbFPKNR$2ddVy$HISeX7MR1@lZTTE^CS#6M`<gORi&t=b^0'
    b'N{dQ(y`V*|U<R4m_f;RRWnQM9$3-a(*B3o|c5(ZDOkBA{_O6|&ajr!rSA5a4XO~ovm&GQVU&y+*6pZJKz*-`BJSAXp%f#baFeLi_'
    b'u@<-AO|{4u%;VlcTuvFRIogFx=S8;3)S_XOmn|YAEaD<83Jyz|jxydaXpt*eJa>`KuP7`#tz<e|3dZ$C$AT0&L}_~*Fc$au{R;No'
    b'Do`ul$Q3QZC^fER44QfgF}9^)UNbp)Ip8dX$CSv_xX{|G5_3H|J7?nL3+4zI9TCV1k&FwY+RMPyqGp!z0?so5jh~X;1ugnu7PQC}'
    b'%p-Cq;9gcp|9`H<U=34?z$`*VXx2^!jsZPxf6T}9>#XO37P*1}7LYZbC9n}Ou`r^yG>q$ufdzH*d!7yZ?{j>VORGRFVZ|4@g2lN7'
    b'u<D(64(98Z7o{GPjae~Lv$!|_+-B49R2qh(m0c{Y!U{(*U$j_kiYIn;flqdGO==sMnzYP79&3ymYmPwp&;>niJzdbFWlwz?S1%g('
    b'Q{$3#9vhVjmZ?S0N-Hd)$|Nlj;^0}*qIKfCFlHN!ihxHREY2@+RlP8(w;%p67U@`<jT=O6_eGC`2oeLySc^{B1vXu-V4BYD#?$u-'
    b'A%hDe+JR+i(XfE5fW>)@_=pVapJzMT8?m58u3(w~2oe_vrne}lwHO4~7ab#v10oqy2JTSwJ)F<A7~G04as>lKnZ%{4#QM$xd*Hs+'
    b'z+%kfFb5?qMkHebV%k(`oNCcXIp-GS3kEt}a2<EC1O}c3ElMYtTGVVU#{E=-_x#0Lty$5cnzEAI5e%@tW3Xr!;Tvj2i&}7f5!hOc'
    b'Lr3ApokmRAf)=%3@kL;3F<=!U;Au*+I7e$^xV{+JTJ)GyNX)-Q4Ciw#TDjtjT)`X$Y=Qdo$j`f=MeDe{+={vV>nZd|{5O_H=X10H'
    b'D;8M0xq<<vuLgw*yJi<oq;C0z6ihAhwmBsFU_elCgjI{BIoddH7qn>ET1-0!X_GCM@aDT%TMEYYMedQ4RE9E`J4%EP&THOgj+o~O'
    b'26O_(AX`bS-bS?Yf-mwA^O32FJE8$kRmMV81Xr(Q-FA+c=L!}#(*ok=fi^6|k}n#`ysv;mmG2PD?~$=Y;TC4x8JuIs>>Mx86D*DB'
    b'NC_8^C&DN0m$?>sX!*!`bA2j|E0=h^y+(pAfyc_`yZf8&SA5YiF%q75asbc3#OZIoi?xk^%e);xFb7V$<}!wHfknX;Wb!sii-o%b'
    b'czZ8_G-+`gBj9>)9v6*Of~iH#SoFuREzroZ3L(-2IoF~Mc0r4pIielz18Ssj^|-G(-!<4$Fs?5G)8q=HVnXcr$bz+S`o(V1YC(&f'
    b'y%)gUzZ9qqLfiDpDWWX}3tV3e%zRPe;ZRNWT1?R9TJ*5ui-C!$wYYDksn~?fFmo*iWtlgHC{_?RyQwvvJ2!M7bOo;iLWqTXM0nUS'
    b'k4AO4t8Z~KTwu1dFF5EAyKhBeeOn+V8F28#JlxE+D7F1Ax3L(EiV6paKz^O>QIcAVGH`v-GlO^nWeJ2NIK+j{GaXQF#TQxk`|Jy;'
    b'U6*s6X)TyHx?E2mA_o>6sI@H<*yWKbNTbeOLijA?>f0;A!o4w^#7#xvZg<hskv>3dhTmg}!x$~w+fuc4jpABYv#eWFuUjTHnZu&E'
    b'MZAZ_3`DI&c`M9<bv4tv;pD)aF1n&%WU=O|@PJ693!d*YzcN&&b>T7Bc0bCsYb%3Z8N<Ae?iu;*jyl{aQv{m}xH%e~d(W}vRtDDD'
    b'FYd)xEf)vYQjz82wUwRo-|2?0h}}}RI~v_Kbun?0E8L}zCovYrve%Azo0xjY#eoqLnJ!*iIV{};!tJQ4Zu0=v<c5a=5C)r$_a&yE'
    b'CDzO>UOQk~**@mt@S|M3va%Bv7OZU9R`$0$n(%TO_n$P8B8ALUGPN>r>(;#MZrUy$ew2&XR+bA@Gk!<)X=>tiG$tGg$QfAyG={Lw'
    b'Wg)edmF3<4=vZ4REf;sJQU%M!Yb$R*pIVvUQBzG#oQ^tNoC6{bCGMDrVrO)Ik_xytMLX73Ps_y}BP23iytcBLp5(vNQCm$-oQ@`F'
    b'9Nxl#7YtaeAH~(#!dTu!VOrTe=HmWGxp-}5kZQro+>XNOE;Y{zT9JNB>}6k#R?qh+EpYX2OGf5h=bl*#I=i@ML4a8<UR&8&Ikhss'
    b'qfkvvo>}t(;_T75&#e%p8>yn_Tq)q0I3Uj~37uWsGeRQM#cM131r!3mqpq5oI34xKl@Smoka$ci)%;gD3m}-lv@$&A;_gSecx7cj'
    b'KhJijqrRG&JhS$dkJn4Ar(0zF2$6MVYGo(9XIeQt<l=#~&%tu>+R76Af|a=)4b{{XSe&Q<4{#}DdoZ{$tLWmadG_U$;?=$ayChV*'
    b'cwpAP7%pC0d7C??R_1n;Zl=50(RheiA}77V5atj-tXEjAw<RM0)5`WS7l$9^;<c5HfdwmDww3+uj(Xg+k4%3Kk#dG8J=6-LtaX-o'
    b't|Bl?LM;~$Kgz{xE87KBH@~CuG&KcgDK}kd=<x(iz>^P%Fr8Z&SiI`o+t<%7j(4#C7#FXt?9{CGb*H1Mb=f>?$>?>ewWbYqT`V)^'
    b'=mF<gd?T7k_J4Nq#?AEK&&6vid(aD3=5|ycrY3Gj)BU}gZk>p?TKas_dT!;wVy@P#s|b27?thevS5^)}s0Ax?J8BM76R)ElDe^3l'
    b'Hd>@f5Ok03e1F*skSr@pW=ZJm;*wSSV!3#2WohKp%KVO+YHE@<c$Ndw7hC-Q9xpw#D>vd<uUO~QHS;2emWxYfNr>U%wUyQMl<b|3'
    b'+G=W&tV2cu3w(mE*zt60q>Z(?xs|uo2h+;%n2Wm~<>IxKjSLG`=5`dSsY$Ymd<L=KRs$Vpl(dZ0OUPVrSR9U;c>zYt#T5$<#d7i5'
    b'%GUY?D|0*Qs;P<B(U@F%D$#qoS6rqmF6UMT*4=%Ybv;Mh#T5$<#d7i5$`IVt%KVP{YHCs}o;*!AJt+)Q1`kC6^71Uq%UgR)E8E9h'
    b'9DbCG*H-q^+k@|P)K^oJV%5HS?hHf)HQ#yko^}32v#vMkxp??dE?!%C&N_6bqv13)1?IL)JT&I<e-$3v33#|{ZsoB38OzF=T@tEY'
    b'T(fFlEEhjo8HAMc+84K@wt^({I_i*|-(vwcmg!@8FC-Z2+{)5vrj^Y@F0NU)FP4kfR#sLoSlKYGEUT$Wvua=G%{N77f#Vk3yehK!'
    b'gJN3QJ?7&6N4a=yWgXOlmAM^N)zqZf05^+Ehk%Eu0WBU~dLd#P%d34EW=ZJm;)YfGV!3#2<xQBWmH8c2)zrl6sHKEb(q)^8L^7=1'
    b'uevQ6gJ4=&Kjh+uRT5&kcx`2HV!_JXj_PV^GAw{wA}2CP`()`VRlpL^y!I8G3QQ}*V=nG~l#AC^_984;ncGoQO-;OxYAntNgqtTm'
    b'^mudN+I@GygJ)VfJmlh><KIjdudO`4;pk3BZ8bGnW|2=KS3|sxErI6@-7Yt+ioDo3c(pIfED4=m+_K<MEElh=EQO!fzW5!5YHH$k'
    b'G!_NY)z_BD+C^fdo?BTOU|QKe=Hl?9T)eijQm|lU%eJz=-BBc=-8(Gs_U3ezZ$NffHMg?zmT6`Gn2U!W<>IxKHP{6!b35uzQxmty'
    b'=hGbqdlvy2b_4=r^xVou@oHbdE(z5x4out^!^LYW&v`}ebktW<6R)EJ&uY1XpIzhTp6gLr)>gKlnN~Irxj3+{O=r1yZDlZe!OGl@'
    b'hH7d8CcrH%8wC}8(pGw8WDIjFJE53Xc8|HZ|4}YpTiJQFU}auMp@JmyI-0j-Bwnc~aHm@0z1ManVtd1@eK~eXsCIG3JoC8Z;>BCe'
    b';c{yc-jv_I7wRqbik@V8H^BDZ_s!Y{!b`H31g}qD?^AVO^g}M;m}dl+T%vf3UDArCC&SVTu(jf=mfVuOfKQtzu;lejd24)f>$<a+'
    b'y#AKgagXJ~32DnYma8?;J@!tgOSLqfl!&L>7UtEU=5=Vt?&#T(<fU-1sfy)D>M=*sOY$m`*Rtd_4>=Ntt6|xZhJmG}6+=%vt#Idg'
    b't?vhxaY7Rb9yBZHxFY=g$e>e0f<1FjDBuDumQ?}oHuRVl=#?CocMpSn#2wW4bA@4~Rbb}#e{n7AZ*|Zi1jS=nEfP5cmd)dpXH(|x'
    b'EqNE5Duj8&o$Zfu<=U#w&8iRF4jy5@mIW<J+--mx)aky*NYlH3Y6rRf5yPtP5m)v<%9U%Y1~IEPa65Q}`TEBS;DCV%+Lz1JRt=z7'
    b'5m-Fp%#uYz!*b`!vae7+jl$ec9>Kkmxxl`^x1&UmEbHn=oSJ(ChvC+>btS;my4+44LA{c7->Jfh#UuHM!MlS3^20COdJ0M@-rceA'
    b'kXySC+RxdRB=dV{fo)xXvy*ihDBU`ru1?!aWpnFt@A?jpxHad<4b!b_>l$qq?#JbIvZl@!EQ+XrSH;BDa-=D6xH#}DH@Sl{Ox{ZM'
    b'h+E$~YIDi0YwOwt)+Amh-H9@rkEuvh=mBYW(_uNewA-$L$(Upxa%=ceZe3f~3AMln&$I5CDw}g)O5@Sxc+Hr=mNmk5?LyUJYn97W'
    b'`HWkKALZ7yb>}C=_?=WInjp^f6DhGHm@`tWYGlZ>Yd2<r;+_(dkGM7ONDa%aYwHHLaz3AHU4OHarF9LS77bXElSq|4pLexj<CC9o'
    b'Yt1Ulv)sC}u8|Aq7;Y!e;M`{x^#&~*$=&9Wd0X~r=5G2kZtZ`RTi4dz1X<X<<8{)UHYquadbf84@DQupmjjVB8E>?oTUQ0gsw;~}'
    b'+}b==tD3rXZC&luw6@Ic<PnU^>13v0j8}~qq&7E5ZEu&5Ft1m$tg9b!Ys0KnG2FVgt`#t~F1M3M5H7EicHa_F*r}LiM5-8t_g*hp'
    b'cWaJiU3kc?-H&qX+PYxG)Vjd7uD{vIyfBb>|2g0i-yw9#E#%A^LSR`pJmS{8BQh+vuC2SW>&NY+tM>f_lY}pJ#uQ!jNZ2M;*irVM'
    b'F|2FZWt^j1+goLvOKx3TH;7qQ#qZ=1Y-?E;s3*#RfHyjLq_>v4#ceA3jjbENv8-z!a%=ceZe3Z|3Ztgh<#zH2vgMuofxVLoi>(U('
    b'E0TA`n_A{$cU$&JmUaC@ZXJG<Ti4c=4yM-Sb<$U0Vau*n#o56X<S%hSze7&u+_0}@A1A8<b{XgB);tUq%dKncYB|fQxSjMBRu!0J'
    b'J}roX#PSWS+<LVw`yjBaYaVfHVArY^+?w7o2ap27M>&vME<ES#1pfOu0lgzE=)&Q@*CC@^@V2kO&@0gG1l%@^^9o$hwy!|Yj>Vg('
    b'5XWf<GZwIx9@l{jw<3cz#!RD=dBhm7aDW5|f9)9q2p%y8uy|S*jWHOcXI%gdr0co}OkEs-$Gm|U1FFW0$1D=WDFm<Xj1w0J>DC__'
    b'tUqp$9^tx<wYc+m$zG&Qi>s%2@r%W4HRq>jjTJmRt9{4`fPI1%a2HqY8I&nbPpgG$vfZZODW=u3t?O@gG93fAG1l#)ACgruu~@Kf'
    b'@PTDr|Bzb;HV08a7S}kuBP!0}T?+Gx6bLX=>vB73t3)8MtP4o7l;|zP-cdtaBlCSeD-~z#diIi_Mx%4~=q0XmqGcUUXaY|f*p-_S'
    b'wkE@@BE|1yjYwC_$ef786&{XJNVOz)_nz++SY;i{y5<qL_N;Z!IcV7(PX%~af?Bbzo?_DZojihfJuAY;V=^%-i-28;o0&RYgF3ga'
    b'W?|AjdnH%9wST1JQH2W8k1KqhV5XRKekYIMT}~%~;xFvkw!us1W1tFaH+6%xEKGV}uT76`9T>sS;2K@wZDRpXe+fjmiX~RKZQ`9}'
    b'Rs2pK!MlNVNIYKb;jkPd@t8$|-|q)4=GFxkCOt5>uWPpstfLlDVToJY<Gw+xKO**VZe2IUr1Lv@1n&m+9=$<WSiGKE;QVXTRW5Vu'
    b'Iu<59uuBBBTRYZXfxt5dVs~SU>mp5ja0_GCPciA-PKFA+8(4evQYVIH6KRF_=p4JQq7%=p8(5h1z%F`(>ZG4wZD5y6eUF8ufaylO'
    b'd2Eibar0Z`xZMmDe3#eFboEj^HWSBkz%){(WO8a@;N2l7Syx!LoIB#luO}W5`FHRx3%R$O&f1GzCG!aFwm(`p&&lnms?Pig<^h^$'
    b'Wltf?;FH9QALe_0uO%SU%JwlA=hUtY@@EU&@v}G&?|Ut~G8U|?oL{iAWn0-l($To}73kVxiySHz!Gd#C#;erBw6cH9#l!7WL>6%x'
    b'INL{y&#i2vTd*>>qxv*4UGFGfl!nkxgWc0e^o3*tb1NGMEGtW9k>~8<l2zt0RLe@+4~bL3N960=#@5bHX!E;is)>oy&Eu>bvucSc'
    b'XFM9`7P9KCP0O^gdC0*fldUs%-XY6P3}bQoQY=)o90apqWo}39iD$vGLRPFrN74bm&+P`IxX2qfV=Fsrm{xX=xwvPZ9CJ88(p{pF'
    b'$ssN;R?Y>wO-Bn>=5`dSiAl29I#c?ga2&@hJJQ0(h2uho?O7{i$vSA>c5%h3a0TRV&{z}@@kR?wQufu<+{(et8B_Qjg=%6_H*RSz'
    b'Gi;A&f%v&x$i3XA9j2A_LoTjZMWA@?UclSp(qh!a8DVLE$xA60Y|QPZt0pGJB3U(fA)eePp;*e(RE}4v;6JvpbdqUfc+9~avmT-`'
    b'*^Kvm0^U!9+`cPTRwgW1ncGocO-zb?E+ys$fG!;~b%(o)W?@#|CN{yea(KwaH6tJzyopE<cbUikAMo7KN`}4ph+nWWx1*t&m^dAc'
    b'*J%L}!p94j48i!<R#DEFz+|~n54pI$T@ErBqc!s6#Hn;)EL-Ikn65Y-jnok0!H%YNl%dNb0QaHhbuVYVXIj}l=HkFyUc{ACOls0i'
    b'pB{HA%);KWhb2BU%eJz=-O-q1dAt=iUV#|z+mO3^`*s3STiGecw6cH9#RHpdGQpT6t)ATO?sn-kq4&ZrSee^Vd77HS17%#JQ#CH`'
    b'EQghdz4<fC%7#@CYPq<%RS?P%JMyl`-Qscy2jYX7*F^XoRVNBYbt3`Mm~cphAbO;vPzyLNFN9@U**xUphIxHUnuVjq164-!p03Po'
    b'9E8^kHs*FyR}+(A75K~^uq0hY9nn6K(jep{XKZ6>4AaK$F$d>e-l8zOj<rmM`^=Gh*d*l1*vd-D1uJtqYEC?(JbD?x?KO`WFF@yZ'
    b'c$#9t%F6TVUY1o3YPq;&mV*RhxFY6Olg$OLp685(+k`e}8|8P@R1=eBu>}V#`NX}(v~u=1Md>B>ByW^rT3J8j;+7E-J;rE27^=bI'
    b'pG3ASx^Hr9WfQ`JmAM_QX|F9C<rVKD2?#<Bn0Cr^_GNBm%S4G-Rzaxk;*NFqg2s^x5!H)xaztF4c4@b^GHAbGWo}1n`fJNXdl@|9'
    b'gNNPeL>=JDYF@+kP6(!z!$U3(jF1S#?cngpfI)l53hMsd+{(_m1uJtqTGL<ylYYkGG6IOGgvc6WxnOSPZNM`bz|})84y*%w35{zK'
    b'BM4SV1j1OuLVYs?2@5RX+>X{P@4z}voDc&}r`sgsC>BU=uT~;<aGq&p`<RRK3PK9q+GBYj(3BOSt5asfEsR;aU}ej;vcKKYc*Te-'
    b't}C!ezUpxuy>eGWkkT=&>>qRSa05OOqjbV>rhAdpN=?KGxquVlcQl-)rf_>K$I~*Yo4$9=UTtM%d6h56E(o13G~gk=EbcE`ED^*a'
    b'70?+dF}Jc_z=?1>Do<c!$2_KKh>%91Ya66<j9AWvv8;n-TG>40;_epHFkrDj;%(eIRzy~~d7Ll{I1z3~<q3@J*qE<~<4Z&}8oL}j'
    b'zmj8zEq`HJ**)gs9A27O;4>J=;%ppgDJ<T^66RKh1*8bSqcs@WvA}K7Um{CH+=h`zGo|q)`odTS$E$sLW=ZJm;=Eg7BgbvLdqv|W'
    b'jYBAU+`ut&D?2-{eepY5gONRpVp*f73EVW7IEp3CCSqYnDtM`wR@M)>c<X3)P1&-)51%;KhDzqa@3ygcYXU)-)8p+TF{!HOF~4x*'
    b'^xi9a0+v=hQ!Dx;FOLjR>|<4;D+jD&Iz)WQ1JRLe9wlyR#nV$@XeF>yu^O8kn3s_{JQig!FL9`;IDLm|1cil5n)hDOlVWLwo4V9k'
    b'-oV<O42b_r+jn}O!!y#roZbRUS~2uwSz6&v^>DHxcdA$EPKJbp#F;OiA$8ST!je`TJzbBsigg%Nmb=VFOOjPH_jp#oqQ?k~F$S;0'
    b'uHT}jTG@L=Pm-k-?wsjP*SB%@izKEB5n5_+9V>7%eE+}dEp|yOnw|_xE5Ou>ukMEuto@aQDmFS5!qPp+7LPmW>MedrD?m?<rIo<c'
    b'N~o?2ldLkmLKuw3YBiST5h7z#nZ9_7T+&LwC&?h+Q>^1`67vjEwZtRflZX410r%i6Az16Tm<6qDy`m@0(u!qk#aAr>`!*1RhY>vT'
    b'zG}>0Oj>RhZ*fanvGfEit$3zZWEE}Yjhp8@(s&A7iYMOoeI;{vi(1HS_g>LcU}!}#b6Zv6j}+^=%JSAHk6Q-;=U<B}BB<V?7qp@<'
    b'x80>;X~i(LqIKPpW#uaYk6mh{MTq+eY5V*CCGKm`B{_8^w*&}*w4V3P{<kp4g`lz^yU>ZG`;I?P=kv8I6Nw)og(7%br^yl9zD6~k'
    b'7_v$Qt&*pGFo8<;!J1&i>fvGV%t=d5Pj69|RqA*`Vp{@Z+q8Tyf%z>q)~<JUy7Pw^z18#<Pi#w<rwCbvK&$Yy;t7gv-|YIy3Xy7L'
    b'L1J@gmdIt7RcJhA$SMW2N?E?Qf_fp<n%det$wna^jag`Zi@2;(##4o?qM%jkwA*GVw(b38Z?>##bQZ<-nmoNFx~$S;+YH6F8IEmd'
    b'1@jEWwrOz0^+F)o*xB+>ae9j<w#_59%}{Kc;n;S*<7W`!kZqP^W5OiUb{}!?^p@(f3Xi7(Sp|)4XT|IcK?3e}+h|~+rmFlI@v|$o'
    b'%_FwWP;AR!Y)gyMG=n6-z3IMCC-~rz<EG_i&aT*&M{LVbY|CJ5ON;P0LwVbK%p2L66g%ea@|NPVN*+%PS*3zjnFYHU%-aTw<D%ii'
    b'I(xG8-FJG6x~x*i6B64NFt(+sN|qoQA~AhQ8U(G4g{@cWU+Zdmizl|dK1IkX1X_ib@6BL?X|?{lWc9LSeI1Rlm#4R|%PKUUGGvtk'
    b'T4g>n3l!V3-3;T%Jau0MV+@#WFD|Q;@l+wJC}<U)cH0WVtGkv$i_n6BKX@=Z^YoVJvPzF_D-_#SFt(*7ql&2;bruP=xzZTn)N&lL'
    b'BY!S$@x-=u#I_ZRZ7Uet(o!X>P;A?7Kn;4Ihp-MA4QpQZ^y-Rj>xgYD6x&uXwxwmoS17jS*3WF6HgB|s*o{c0bt<mdwvO1gLb0vD'
    b'vF&`v7btH_FKYx-?r8V2YW8XP1fAaEiEU-XwgSbr0>`$xc#&arFxd%Bmfw%oNL-gaU0kuPjM!G7*jB*UHZN5&d62iwy))hBP0zEZ'
    b'38|58u|s!OspAQWZ551d^HL>Ks8ux>9*8a1)S|&=rzY`6(_1{TtzMoYWEBFfGFQnk0{`!K=G;Mym$$IXDm0!lWR(J1Wv-Gbh)HPG'
    b'_t-Sw2S(w|89jfmxU5pfQ-!RepjAGrWCY=ZWRR|8t96h?`)o)?`N&YxEq3V6Drz#30f=o0Bv)@|MVNkxAO$9|`l*pu7<z>)?ynya'
    b'Kiy)7W~;nLHJ%8v3d2^B>6Z$42DM5@Hrz%r5>)LdsOc@$WfdMz1+t2OR{5-w5y(=WIuW~(Rs}nggJpv0qjpHQ*r7YC$aqq~DiMrr'
    b'^He1xkkz|a$;kQx$bj_i-db<0LJq4$i)~+D1z9D7R;e`q5<iIe%fM2$6S|X)%Ct_SBes2wYCJJy6*RV$X}66Ktqj@z+U`8rvMp@P'
    b'(PfH?=oUM4XO%jh1h7hiW82w_35;!%RlDQh;%#TNSOaUB-jW<vNtdSxSp|)4b@|@>h`A%%Z75jHBN-k!OmAVARcJhA$SPQD%Ttw%'
    b'Abb#62hBUqC#xH>@r~6fic5~z_BE>UR3WP<Xq7nawgl#F)hZt?=C4Lr)yZy(r_WeK9bId5tmP+zAqbmN8;=e}G5Nujd{i8Z;@Tc2'
    b'z@osKy6#(k1S)2{Tg!t9_r=lVlHLqQUmLgXtWw5Pg{-2-T7Ciu&F>AI^zLdLAxN66qK*q+YYOYlEdgrzNyl1#2vo(3Lv*G=QToiG'
    b'w`SVc#;v=SpERBbvI-w*`H4{SMGU4y<0?}I4M%Mv0E_Lb%PKsc3S<>I(()6b<V)AbB$JaH<yRAJ&P&oUxEd^VG*~KB%m{FU<=XO-'
    b'9=4r|S)-LKs=)!nwsGsOxh0OL1X(2?YWWEuH-wl5ay02OwzRBVd0xIYZrxcWk0*w#QV+HK1dud>4caCqa~>>Ss0PE<ZR6IRRqA*W'
    b'sJSH^Yx#*VBqiB@-&6J365f2%LX%w0E$^oYS%r?Z{N!WpVaB-8+JUx>TX$BW@suH}ltV2)5sYm=3t!Qi`;)cghNV4BTvjRLsX|uK'
    b'V=X`7LDDf>TA<p^D2}<q+s3UstLSKM2~f*VI@a=o@dg%KM+QK#1c4ZXAk)5a>#pS|jVFSv!iQRZ5*XXI2EsDhAUY%@TGUdujazqC'
    b';qg=;tH`02p9D5o_PcT?$5q=;YM0pEHg4TnMaGjt%`Nd*%TEF$etnIfZO2uM>r%ftZyUGnnp@&{N|06Zp_U&y2tx0~tF)YS<ce)+'
    b'#I^**wgktvbIT7wv28HAVKH9qmRAZxVQ!9X$ranuh;0dqZ8IF(t}Q<i%22kPN-`ETvPi#ynq&b0W>;*RFHaG&3LR_t$;X-Y@7}^L'
    b'tI&ALkX6c|mLEi~A{lh6!?}{d{(2#e7ocu-#kP6Gwi$|TGYmpsTYka=N|j=Hxnd$C^<}5DkcY4<w#_59Whk~~7=*sI{Llef=uVo!'
    b'c7vYd6?Vn8JYrjhVq1nm=<D~Ezel6|wQ=jtDm<PFWEDBo^21PU+gg3ZG7)N}QSO9<Q;z?>aqG@1GM*G_Zi&ZQe$pYBL9#W}8UX6H'
    b'aqF(RC61>AStTE8`6(cI$Zuc<_l;Y3R>|XuA*<9wEk6YU>O`XmVFMSC0W8TNU9>dKsmm&LJPFj?5{|X}#J>kK_}aL2*WB`cijY<4'
    b'Sj$g_Pv&am4_z9bEbAgu_5Hqa>&_}Po-$;Wa;W8}g2F@ZrnyEws-vaD)bh5CTX$9|<EcVc(PJ$?;U6^3i7U3PBeoSNwiOtJzP9|('
    b'KWUoFu9lxPo(QrEA8PqQ@Im{gIhyW4;)-o$#I^#(wgQ9D=PH>%vF&f0=F}D2%7|?Rift7Jp|34J=~2^M8Z7R?<O+=Bc-y#j*W41v'
    b'Q-Z9LkF@+Gko5WYO>@O%l{}spvPwPD@{>T)=ifKYsmm&LJPFj?5{|X}#Dh(9YJb<I<tMqCTi#C*vI-q*`N{vJX^vf1q4AU<tCT}6'
    b'KLG-vtK|)<X?&-FM<^zQT(^x|cUCFmsX|uKV=X`7A2iK*NS|qtJ`+UxOfc#5UCR&slcu@sYWYdyi6E=+p_U(v^!c-CE?RE8Blc**'
    b'W|NEbnFi@IL8Q+FlRmF4KM@i%`EAo&ay3}S(O?;&21}Im`L5+B{ez~t<Z7@?qroyk4VEbB^V;&0z}WWBO>;)#v~AqFvq~OM3|Xau'
    b'R!K`co3C-JKFBjaY1~SaeUZj3HCZRJJ+Imsp{CGB_maM|3YRjXO->L*=-yfMprpA?oPO<Et5tT|<WB}l)80ZLF0o_d+wCt}u1k$n'
    b'nfDr~wFn2$%Y1B#mjj95Y$YeLFeu;23C>>DR2^PM2b!mIilCS#j?+3Cc}ACTNQQNBcv(e3FUzqh?&&$F3nLj4YN0T#)mhnfjmRI#'
    b'a^!o_Ere<QB?1L@lU=H!u~rsqJ<3b*nq2(aH2Ad%;@2jaUz?{=Awf{Au4X{CrM9^nZL4i_d#{x)p%lm7B8S{hFj~0|y6kH5Tge*V'
    b'!x95$*Uf;&&49o~5s$e)xu$D;bdy0*kTVj`zr5(t9Rpupb(s(4@Es$(GsRy|v>KB@Ct8M=-0CcZ?MSTHrUR1rZhUQg+n>x>>{@bp'
    b'EV&F#VTPC7JSEt*<ajJOg3@mcFFBdcd3G&19!rj(6OG{|r!@akIRu;NunYqtO>e0#tMGU#kX5j?SSEk~xtQqb0yV^<OO%PeOr?9e'
    b'1ud@MTOLN21&l7&<X3@M0QXRXFuf(atdhnPK~`bVDs!o!xRPJx0*zqkdn@?8Gs9(h$ebGuZp)?&#|Gw{=eD}6QpXcg*sbtdoEa{w'
    b'Yc1ACoVEnB&6lMRU0sRjHxK-;*k-@qX*h-LodyrEWVwRtFG3$QSIcn9U_F{6j0vtrnwsqIU|Zx1We){d*HG)<1z2}S^KSwy46Ta?'
    b'SnJWuu1%dUf&v-(-g@Y0X0Xe04G6PIt<_iki=hCkUP7&Z8DOnP^X~#IfvzEVfVCdY^o!63!=4h{6|x?h<q>`Bp98`K1z7nKYW>Rq'
    b'D=(ps{37(hP@x3N`IH5{RbfO<M?2<=>|PwQuSkGZ1|p|IYY`8yX7twY11v@ZtU0U2l7OsMJTe{9QB8neb(L*Ysgh{R5Q+_O=4tqA'
    b'sMfDu6%hu!nvYCp{(JDu?_O0-8?T}R{6x_4v1!{9vAIcBZ@sD^X27fU$W%s}55<~-qHWTRI*yE}<3%X9^Qwd(apTnrdsQ9{5S+HN'
    b'S7Rn<2M$Lja|9bGT@cyto=q`qcVTppI`M`^2pz4X7o~NG7OPTr0lhsALQ}=gS2{AOBMg>zKz+Y^mvY{E7aL@q@R%4&AvA?&@8(b-'
    b'@0LT;x*pK^s6zohTM~%&-py6E-YuYa<HVX>|J4+py~{a3-qj=18X;74L$AMkx5TvdE;`7x@X<a;-S>XmCJ_8$_Sk#3R3w^0sUhn^'
    b'Dnx$|LjK*mKUc+#ckw~4Y=i%33eVn^Adq+Y(6lbc^<%UvMt=9MNZ5K89pozH{g0;b>|M<X@~#}3*82AdYQB0m{#*gK-bDwQm)`2%'
    b'4>D63ayBME{`#kpdbjpAs`|O|)dC@{;*n`hP;*Zlv=3#F_jZJMYu?_+%rWMD4*)tyUb=OD`#X*Aq!=T9vU51TaGV{yTK3-kx%PoL'
    b'x)akHCr*8+OC<5<_Z_utY>;KCfud`d%)e?AnoW{wunc|o?$5Ok@@_pet>u5yzaufnJ^H%B-j#=g?1~L7V<pBW5v-0ajXQ7e-Jfe8'
    b'lvfT%rgetWI2~Kxh<Wrv@|$|A+TOd&VVhe<2l)wT%}_#)tfJX_n@0_GD0k@IyFb@H$h&l8S|fzKY^{dH^2wd}yIOGh-~YyY?-t2h'
    b'@1leJ#2DpAiW=1hNaOUSu8p?$?$5Ok@@_datt&{k+&r4BFNUo>jl1vn-u?M&>s@q^pNK4EklC`3Edj)akx}c639pG=_ul=v_Cem&'
    b'Bh#9}vc8Gry#DU>p_X8;Z))A|-t|=dutCa%EW-xbkWXrPN1@JeqL$AHj&nC+l|P2lIG@v+!Diu>pld|n#iUD`xSBMPq^);TkX=-T'
    b'4pJr@9?oW+?5w2`NRsiD1y8T+>)Ho-mk&*Aq`#vWMNr#|i_s6OkyZy+Z8xPYx)&ehCu$KHWU_2k<IT#ZPZWliUwN#(cN2uLK|58}'
    b'X{|t1)r29F<sFOR@5v-(v{x#=dzUzGy^9VqO~;Qyp<}e*qTP8r%B<Kvt^4Zz>)Ho+7X=v2(;9~u^?0gK7e~{9&!~=ERmxkw3Ve{C'
    b's7wqf*0ULEYqh>SoI79Qe}~cDy9{wvpg^N}TBBGhwaBWINu)ud-^{YF5v7vS*1PB+Kasu2Ag`IoIFfVOYWn4^UHaX-Ki59UyY<kt'
    b'mPZ0Kom99*S!|Fp*UtR&dt2{T*t_y@kZYbf8RN`b?K$ne`|}rsmJ3IwH9}0!Mnym-N);@;6x+P`{wg?oS2S!9bLb#H0lXDdmP!Mg'
    b'(eW7VILcQx`|sZUx%NTcr6be2Lb$4a7?Cw0gdu9uDhbhXBchP<*1PB+KY_gHAg|Xxwi<$|K)&^pzk2t-Yais@a%fstD4Z0V#B4?F'
    b'JY;pln}+kdcO%QzyXYW40lgJU$hEUJUo-@}(s8g}u6@k>-?b0&t{$1zh~U9H&)jZ6JzLdFDA^S=|JOjZ^)5QdPgt)&;IT9=ePUJn'
    b'mj=Mg$1Q2IuOj?+?E}0ka2jXEsnbJ(^<=v-8yUZ}slE4ZPP?cIALNWxCrHCR8<T!{?a(qZ8f^Iuhj)LjeUNwg(6lb#v~CHx-q0Eh'
    b'0Gut|zQ<J&m$3CNI>=90uR!229y(xe?O(QvufElWzkB!R+6Q@84oz$QSJQg-ZqdB;E;dM=V7-`HNH2snO};o3F#>fh6Nh(yeh=`j'
    b'!fBk(X^jbjG~ie=APQUbT+9ICLcG$?ooM4-bdWm1dKFakdmlgj7Sy!kqCo^5JM+)A5Atq4GObZz6CF@}wz5eup%)WS+Iv?^+Iklq'
    b'<R`3GVenWP1dnQH$cFSVjO5n4|6Tha@76=pT0l@rv_{rq>y>P`Zbk0>+RZ`B*1Hw<t~?y1815!nPeL|;Q5pI_>ZlR@ckKgv0K<`q'
    b'9U-xqG~g%2Dn{B*bxQ!S<IbCZKE=@ohz^vdmMLVQ-}23km?}FEIR9P$Krhpg2_7NwoNAT(YLe$=kZ5Fs6ne6f`6tA3co`jNo;m`t'
    b'fzn_Kd4-LZoqR=Cb{6k*SO0D6pqI<BDPBP+L$KdVMnS-qf^W1Ndn8@vAPz611LdhRFo24lWW8c!>o*KFwRTr>oX1=P=w&@L#Umu#'
    b'xi)CLk&|tc+t-hB$<^Uybf9HvP!CW;h8mQNtS7(skZD)9+<UnOg}jW4HLX(|X_B6E(aBT_x`3c`^xk(b*Ddzy$w13=G(`|(rkAzc'
    b'avfcDwXxgnv6CcOKri#LDUJ#?M00|eJZrHGh`yzXzk68|JG_hzv@Sdh1<ZaF0}eKfEL(bqZA05v9Z02uUY2819BZj#qXa5ed`T8_'
    b'CqwM)qc096JG_hzRF<PjAEkPFM_JbfNWCb&^>U60V`NBh0%)G%34$y25@|JfQn=KM+ab2kQS;CHwqC{us?*Vwpj=n7dvUb#XgiIA'
    b'b$zp|hcKtYpqKNZDV`u~R<NRJ^D-M+w$l>6(gu4k|Gd%RWn`d@03;k3XfjSDwZvY#Q@vyF;MlQq4jJ@vJvPM!ye~)V-e*I;htabl'
    b'E^IXCE$<aN(B@@%JWv|3R<L4eF~+1O^Ybc@@4d_*{}n+gp}Q$gP|ICEu9}B??km`N&92-RmlPZ<N$5c1bTnZD)iK0utvVf)*1#1m'
    b'FBd_1u;|bfN1Cf!?U?N}7VGY3LwvOVZJ)#D%IfekI?yy7O$6b#ns3Ew6J0NrP3eicOw4yLONyYE%dsh5A4}emb+hz))hkD`_p+!s'
    b'yo?T%rlX0#BwsX~mY4!p8s(V$ZXWsWWi0{pvL2e^8EVCAYga5`z>VY5_*WXu-~L=KKPR5U%jiJ!bTnZDRqGONm&Q0GpxQC@YO&mU'
    b'nS)}vFHB+ZZi?q4DIu~*I}JGb{=Qsd-RHjWf#!vzk>I-WOS60Qy5xZf39cQRfBsd_%Y1B#7nn_{cN|88Jmr@;S|;1!Ws2<ZGCEM6'
    b'jwWQFYWj4^E{f6W6gnU<!O;uxUx5zvvK*V@h>(1>iQT@WG4GHy=e4}HW5>>%9bQHUT9%^;)5R2Hg=VWmRYO#3Z^7JqnIo3_!nFAA'
    b'rZ_{~SskC*`B|!Ey@Eky9Lma4SogUve4uqYni$G`brLBaX<Z%2g8Zh4{O;w#40<^qn&J$?pn~D%vn8l{lAztzJWMU+#}5uKqXV6('
    b'v5|qcSeiR2<ZJCFyFiki(t8vESIwZ8>#-@0wC=I#J2G|HPBy-fVn>+cT$UOgUaqj0<?%q-T5LNoMy#2uS{<d{gWF~=|4aptKRO(m'
    b';st8q6BBXn*U83L+BUNGzwW(UgM<GaALvY#T_D_7wQGZpBZ;kZkxiU%e=e5*a=;fjB{Wa*0`kD?rDsBnL#@%8ls_f@W-rIA4liQ^'
    b'jSCZefdOu5;Oe7^Bg<%}_jI+D6eH;6a%_s%gFALh4V8PK%<SbP9zOU2dU<AqFL3W-H4H*+1VoK1+(MD$IG2CS6+kcRp($P=+!u{K'
    b'n=FCf_=lVD;tRdI_i|3v;bnB7Gb9<)3JV5olacQ0_<>^SpndMEWWjP@6-)`m8_@%T@5{;P#gZ}kG*DxBGaY~TGM9bs3m@nVNv;sU'
    b't(8-I8$mF}cpaF(;<!nbk_7ZJADiL@PVcG}XBtg!$6_0{VDIG`*x_Y#ptJ~;6u`^H+6jyd(9*Zv^SLLPzI(Zr3VK<NO>rb8)YCv@'
    b'r*b==t8uR7dm@F|%i>Vs!3Ua`qY2^RN_HmqvTdihsa?0!(fw8wRN@gZCA3a)fl@->up+IKb&vb1D*N0QKF}GGEMSuFO~cI8vn##4'
    b'T3r~<8Zv`k&WEPBz_>59)l8<j)SC|SpF|xeFH20x;bnB7GbCBSBwroe5nZjN)1Mdv`QFP>GU(-cY>ErSiCG8aE!p%|>$YgX$Njl1'
    b'sYHjDE9_-?JkZWHAl4wHM(5fZ3%Jo$?Y;c-Ux4ab;m{OU2o5C{aaF5ZL^DIRB)$iAFF6E<!WKHv8Ir6Jaef?C3ALW|*6G>_2GtRL'
    b')m#$jWjZv)^+78jbyTPYpxONX2f~Hf%Rg(w;bnB7GbCA|Bww-Pi3Y1}GS;qSsNH?^RZEDVm&>s!UV$mz^VMuXirxVk-r7BTFBgXv'
    b'B0kU=lB_W9>rHT!tyaN?5h52JyH;2aQIAaV1hs*`Q3Sz2QEU^tSpLhyL+}%RRfm_cfu;$Pj1IKN*u|um(`Ca-Z;`t1UjDgGK-y{n'
    b'P6_Fxj2J);uQ23`^5D@_`@6a_oT9wfMnngiCP*?i(9TL8t<oq)4_Zxv?7y>q&p06=3g~4%HpL56kn6RlXhiJYCD{NTd(8+9$__81'
    b'1C5hPVt~aUgVikBO^SwsZ6hGu$Ji3Nf?k$mQ(XU5L2mZ)kF^|LMhBXfqe($!pJ4rt)qLFd{{~pz$Jjr=ULY?=FeS83@d)O=fP&oY'
    b'<)8m@>t%ePG#yRxQSM8J{HKxQ*gqkUmoqWw<$P$0BW>Vph}@1Fh=wR2Qy=()B<SpA-YQZ*8EBr4rU;Xnb;x;(t6LVWcUDA4j4ceR'
    b'Qb#Z)bT`EX6tUvLHW3Us9c@diE_GWi935V+u$SfWK-c>68=akv$ZntElo|=t9uJ46c!J<i9V^o4U0TCuM|HOTsr^k#s|JVuI66?C'
    b'j-~`9`5N(l?{aJjpgMRsi!1l_vzQa;WjZv)6O<DA-ld*gUFxby9bQHUTBf538E7_yeHWu_zsuGJ*r-PL_vN3FM$pUU*c7i&hO<xS'
    b'U~zRcP<oe$-R7}1gdz?vqXVte(S!}OT2Y=&r>zX7r)d23`}?x~?0BG;_0SY2C?!-ZB+=0d*y$LGwfxfF%Rj&E@G?43nT{rcdmfA7'
    b'2ck8G1ygQ|&KO%$!E#>&r-bGyP7oX_4a#roxvp0TTI~NXp0!MQpZmfGD$~(K50ZRwfETN^f<@cEJ?bKwgMeP<V^h39Uhd*K(IAaH'
    b'up@>E+j}_+JG_hzRHvhfpytkO;HS<skuCAp_wwpsbyLn2^s*eA;tI<FN4rB+YxN8k<fuo#O+!i9;bm-~G(nQFf%a%R*w!Vc@l_2-'
    b'QC!iN7Qu2~8BPh!Q#?a_U-Y^YlV!lzU{JwO1?9f2clPqn`?p?32TBtp86D`GS0r0HSM0*5_Rk$_SrUU@&WEOWhHzhWq04DUlnkb?'
    b'#>5%-UjB){99~8Tnx>;EgSfBn342eUlxoSKm+P@9E{C}LvKd$2BG8w&tlQ<!FP8sH^7Frk^nZO+<7vFRl%Mzhzn}G!i~jdz|9!!K'
    b'|MWk%rO&Z2m_k{n1cND*V3j!&2D5IWWC5GiV=r$>4y*9xDMD5u*eWvp62d3d3iCS1JA#pRw9;+utYMe8u*)hmo-$;W0$PQp(-3LP'
    b'U3COHZn9Vk&iI!uZxNSO%6O`fRTQ*Jo=%SfwlY;qDTg5}5iAI9^|CU(CAzGl_VnLB`@K~Pcm<>hWt*V3&->ov&IQxjMRa;gc39=-'
    b'@9{*CRT#8NnO1y(u1sVZ_|}*ljjK*91yVcdz~wE~WfdMz1+t33R*~tK&d{oK@-uBn(P^&SwH)4AMaGi?R;h4EUZ)jbp^&_jvv!T}'
    b'LOu3T%m2#s7IIkSXH?@UK~_OS*cl~QVanP(gnY<?*<iQt7anwaOL18xk0*w#g2uKps;)w@ZLod1-&c}FaBO>x0Y@)yQI}QfctT=Z'
    b'0b|>|pwI+@#wV+Ui2*D7)izkGBTrTlS8OYnrwCbvV5`XVOIY2ogA#d&VRhd6maLtv!Y-@Oc*>Af3TTxX<s_ioOk2f08&5{vrq%{W'
    b'%ZwD4Rmym(kX014%8Uw9D7Nhq@NKT?P|dD(GS9oMx?)=yv8_U}t%9*_UQjd&l{e<zqTcA<1rXviSJV~T>WFO>ift8)ZS#UU(Fai2'
    b'U<u-$D&~tE`TV`rWfdMz1+t33R*~tK6pr|dMQmiPJjE)2uPo!`Ep*#baAy@6Prr|C36j@qR{2CV5CpT=p~v2kO5shpW?Jp>BkM%B'
    b'5d7IHuThPs1X(46R{2B$&@C+e?t5F*`D&|&z85_+KkM0aE75lMy=8oFhQ1eFi?XZ|eFX4jyI0A8AJD?oM7NS=cUF<{gsjB~uf@+w'
    b'CPA?0ccvzq%5NUrCE2)3=I`~a#W>btgw|q&*W&6$K2qG~3j;*Dv3+q_C66bDtb*M$d8(8V2&;7#gD-DUmsRR`62K}b43($K5<xIj'
    b'ck%S{mgKNXx;#b5Dg;_3O<qin`1SQZi%9|y)e|IP)W27zUn;KeWjoC(5Lpr|>%&tuhHhnj?!LE<?^Wn~75v^j?H%-}zjtK`C+iYS'
    b'(_5m;Dr!#z%{mk+$5WkzK&V{XDS`pkvt{c#98#y;H{Hs{tX3hrOSVVED(G4))80YgU9wlD8{S3?{!K>p8b9(5bStxRXB8e#1+t33'
    b'R*~tKP$*V5nvYf=A={mk<<mc{l3npDjrf(IeFcRs@l+=v2)eZ9sB{P-aTlAN-r|X0^N3$F6u+WSAD-$Y1Y(+6zJd(97OZZR2A8`|'
    b'>omL0%sk@P48^Y*J~Nf(UlLd+j0TD$+B_lahSMoh%dYq}kN7o1@hge}DpQ?=APmr3i>LSKN84lH8F8N8;)!4R@)RMf5Ns8heklW8'
    b'biue~TDNo8t4X%k)McHrE9cWOKm=ic2*v=FsZK%=2B`0^okETb`_iJg#&$ZtMO;=X<EcVcQP3)B@?wE`n~Ozk)%3nQ*;+$0#OW>3'
    b'WtAS=7AUqwF+gR>`4lL&eM?2ZC1z#d<6j*x(_1{TZ5gp`fnr+}15~Cu2|*a3m6orJMrG>(T5MlkR^jnfAgc&$6`6iXVU~&3CL}gn'
    b'y7*3f3uukER99?UMr>Q4*cQbAm1Q5ShqyPYWhO(1Y)^0T#I|+BwiSwPQ4CO7>Le9{vG;rdQLo|V!QI+&3t@UoaakpgCx)z2L95hd'
    b'Zp(vALbXOaGH&@+1LbA+s;=0!j@Y(Bu`PlDdVgms{NKOVe<|sv3nPXc9bFjp5V$<MKp=S}?g|6~$uPiqg?)#=M-B6}5#i1%dTACw'
    b'VBhHw>>IggxT#dWHX_`?zSE^y0I>=mf_*b6_^Ebn?2Kr^w&-MGx@;Q}?ySO>W&y-1atQX#5C|lha&u!-k7NCG_My1IzJtpua%mPo'
    b'VBhf=>^nVRNbDSX)qrcAUW^v2kPG%5FU<moRq`R&cY%VN-lUv{idh;>6ODmRwv7mPR>_xU0mLfx5bPVdXe3L%2cz7m21}Je=^dsv'
    b'wc-LemjQ4t5Wu;@&3h~C`|l_2?i&&AVBgnf0mLeF2=-n7CNa|2Mua=7(4|=bu}V1v`>ubJNa$-L!ktyhrC9*6iXMY~|3%`RuZ;+I'
    b'R?$nd00R3?hhX3GH;HP#HX_`?zSE^y0I>=mf_=;1BzF1Qh;U~WzBCIUR*^%nZ~2=<C|?^9?yMr0W&s5D9go4j(<9h-HXfv8O%v@D'
    b's>@r*1^bSdW&y-1`3USAYc>$eA4IzYRU@a&Hj7p|4|T=1I$~ReVp|1c+q{s!Dcro*X=Z}W!DN~vt*K<+h;V0>dTACwz}n#$xIBXC'
    b'OfpVDwU#w2(Oa1$Y#R~oz}nYl0mLeF48oot0~mr4y(YWyXxC@^bt3{@S`z+cBf<=$4v;`hw+dU9mR>6{*eZJ6&9{vRe{OepeHCOC'
    b'JqBS956K4d(3E*gk){dO5nV;;FpAO<DoRHfaJfR*35@uA#?u-*ji`eSimTg3ggXd(8czgSg%3g4Bb2vg+o$s@HYr1UC|mqemUf5g'
    b'vI>u<0$D{4LD(Z4+jhkkv2vvjp4zhPUddIIj-x0YK_GWL29!sMDcU;DmbI-NX!&}_T;xrzqI4QX=>!#}6AZXq;rJ-GTCwJ`V0yg`'
    b'(!y3JQm9EGU)mM^Ws^c)yohR0>g&9%V+AG4;~Gc%wn^d7tq`xTf`HuN80bHOxj5<a#0CaR7x}`pz{Qgb$o+nbkX7gy=s!QuQj$*X'
    b'XxYkQR6u!(SI8CH(ui#difsvuZSO$;720i+)jJyOG8h?Muc_w6_TsWi8BZ0miXH>~2M~tJMxfOxl6ro--n7kRS8Piow#`s%o8j1Y'
    b'1^v@w{m8c%eKO{ET^dBP3*Mf_6G2wtW1#=?pzZrj1=M$2GRmm1ZBn?i3Xi7(Sw#+k{t<jouc&rSG%?U}w14`-D{Pw-?yMr?Ng*J2'
    b'JO=v50GH8lD{P3BbOE``0z+k2Y|A6IWhk~~7;w3Q{uu;v$5+HJb}wxC%4G3ep0ZBtifwtswhYC#3<ECHGPmVHj=$J*94hNQuMoCP'
    b'3U^ki<4GVOcQ^+6k5Jo8wcAe`6k{@CI9ZyBiYvCgK1IkXbPV*5ViLrtVH@I0EMf^pM_so~3U^ka@suH}lw+WOEN|O^(|sn0okwi@'
    b'jBcA0?yOSAQ-!Re$3Xu9%sPqDDu>su(nYYT-=eoo3U^k~0pt!4ygeNQ{S$O&Ze)dG)v-KOI(t4rwoM9m@b)yG2(k(v1N|519@I(a'
    b'@*q@5*1XuH{_?g-;m#^No(g0YG`1B-lY%enl&vn+?2wK2vgMr0w1UJH+tv}=Vgwul$F_5xSwMZ;M!L~k(8y}3Wbw*;{);QNl@Z$t'
    b'6x$*srhjS>$!mkir+S5k7!Xa*cw{=KzgO`6+7<J2K<v6=&;iaeJ7{DSMoV!t%5Sp9zqHpR(Vt0xs7U1_%MnpqRttu6YZMtW({UXB'
    b'd%eG!^G=}^8(^I(tqfx2nj&j5j5-^hCv<Avy;o~MRHN#VsVu<NN34G}3@w#1bX6Mrw8N`hc8aVO^y+7&Sin3$SLJNk#$Z@Ku{tU3'
    b'y(*AGdIYbv^JI?jrM82(v%$2;t}E7sy7z2R+3v#VAV2Hf5u{81(`}4wZ?1dqV(L&4yq?dKIzj@&Y8;qkEfm!N1IhO3=s9D5Y_;_+'
    b'!QPdJgDkc!bv#2h8p~ivk8m$OI(fGS70A2g(6p}L#jyiTdlONxG+=z6=HI=mrEI;64)PO!fDMw3cCr)tXA`ee6SQ;a_i6n(sv+;{'
    b'k!hVEhWgGM(N!<%;6rOY?+&edl^DX-yXYY2Zez6CnJjE<cerRBlf}^4`*Zi_-z}gv_K9hoprj95@YvKk*g%TGnk#)OtMW4;9J<)p'
    b'AbAmnM(Hf%HCKY=gV{1drIE$#y~_bpKIcQzx*Tgs%hoKdu6X$;=H6@Dqk~*Uzp$vPz6RUrq-jti>7O>J*}FflguE+<rnNrMuj<TC'
    b'J=7>xW(|&*S=gbfDzJCu@gT|S#lg4_f?+SzP+RKRnQK9!Dgu)>b%AT82U?KT061;0?r^`?xxDx8&zm;h#RpjzR3}CO*t`DNLXA8q'
    b'@}(ovzI#_gg1noLOlyS6mu%g>l@ZvA3B83adc0d}*m@To<VwDHzDnSUs^sTCguGi1O=|?WP%Q0ArsdSZxY61m;@z~Ky{jQ_y^9V~'
    b'mr4X)?I`Buej}pMjk!N}CDs7tmBW!~ouM?25lvaav>2F)tfBn{TG@J6f6lXQZW$Y-Ot=_ikZgh+GVsD;=Pudil^xlPpZ_{T-lZec'
    b'IzvE`)Pa$&)k*^>Sq8KIe(h?kY3p5ry(<p~*;6)Z>h#eV2%=$${xHbdyFdRL<lS;;TGxjlhjxeVd8(es+2^W$&h4`GE;`6hJRvej'
    b'wlY`CK^jhepb1+KmE+vynjr7$k!j7anqszf8m++DT8hc8f)4L`s($Do(^U5h;C(j@iR)muA{w%z`7W70dl#$xp_G90v_=R4JD{3O'
    b'n>df>&Sh(WpYPt~x{IptL4M*p7);1@@?zs6vm`5xw7O$wmK-4O@}X&sDz~eZ!_r_{?F_{u+xgwQHOSVx=pa9FstlpYq$h5N{2ALo'
    b'I}?S&yIM2kT{$$Z6->d#fdfzj;AW!=(5_AN-Mf<0*1H0GR~`>??hcB!J$0Uh;K(y;3`kUk0*vNqU7)6pYl1x)fT5B16$7i+y?3?l'
    b'qAGllpSWRckYRLs#gU>9#-~}|><Qn!n{tA@n~zLu1Zvchbe#>oDKiJ#$lAbpdm~CA#2B{TMF;tbe=eY$Pw%;J=+C~AqitQu<6Wu+'
    b'@@_pet>qDkNwumUTRRe2T_Nqgn{wWI7aim$jvL2S-3w(@!_e)|UF8@cv|Knctt+gY*}U3*fsLGoO?@YAD}X=Vr7By*96HEP053Ag'
    b'-m6T;hTSAV+kJ?Pophgx)RHsgT{<$YD+D>}8SAECA!dYVn(%+P3eMi;n6};}*t_z0ke@Z8Wc-Ka?OV^zT&qCdEr+Hx205x@FK%kL'
    b'JX(hviM8&%TXNZY7aim$ptnNo3$5#ydM~YQPSI|`BRu`?U5yFyt{$1z0_CcRI^BKf6lzAu+#1q?C#tFvw%)}CsS~Uh8)O(VGJTs;'
    b'lRfW3*SlQR&mcoaqAG#YI5SQiA@~ipcDr1Kn96D}%}n*2yBc><6*@>=u<8VAQB>nNP}`c=a?R?x5&d^DkN|m?4^3+na+Imlv@msH'
    b'ke0h52l6I`7_w}=iw^P=)+-=*tYckuaP7Vs$>@HAn!QUgL*A7`(^_FUo?vy|cJVKkq-*$({mvYtq^)-a_O3h}WbX<SOU8*+0s8^;'
    b';+)%iH)kZOLaC$YX{}HiM@(^)t$&CO&s?at8#~r6#a&c|5AqY%i?U;P-h*iM`)m_hETyY^@3JJwyZOkpRtQ)1E{@efYaFa0L;eI?'
    b'n7x}hY`u#P@)Opp5UxtBdY`Pdri^-iGI2WEd$+~{dAA;#)&fRVWyDpjyF?B8+XOZC_ua^nx86ku`3dXA*vfk*GT1=HZokzsSjltl'
    b'3J0(UFdUiK5hNvFODJJ9V_4C9ddr^NCJs{a2$7OUn3Q~;5D_9J?^!$^Vmrx#Y_`axEVgHtRcJhA$SMW2N}0OO0+b)oA=?#<lB3vu'
    b'5ZmQrnJeP5N*PZTvWmi1k*UQrfH}cToqVt-&!R!*wP$=UZ;39es68R1<Pjz%*9ngsK~nNgQJ9Bncrc2NmRGAw4|8@{rIV6Jh?G3S'
    b'q~to`SR>RN$+mAdBzgm9t9AHwfy()NtIH}po(g0Y^kSsT_p0lA8|@4t`4XXq!)W!FF#Qr<{7^$f1uI!L_KWluWBVQx)#&M*568Cq'
    b'_=`gu(VV#t46toDfE!Nd6qbR+3<JufH-}Sp*(6;KZ^SBmXd4a?$gB5GS7UM)gNOv%oWlnn-F;wiXBEC2-iTG?&^C-5{$wlxbp*M|'
    b'ZgRalbtTvcF007p@J6=bcx)R^pjF6vIC(HE_jZd{?s*#++->&pa(E+F$%nT42;o%3v;)Jy|BCfyRJ$IRZD4R`m3%q85vx?#D)RX7'
    b'r%^8qgTRZ8eKT2ou|k1Cy@Uw=GBk*j7Za%PB_p?+?K;}kGRj-M{(B}t1>>7Z(4F~iN+jscOrut-R&?xbOw~|q`?x68x{r(Sfu?C+'
    b'Pf#z<waYSEp9fp(gI#&HUQQvSUM|O`I7)C^tfHE%0+g+qe(5{-?q!YD;bnB7MCr&tgV8Z{sJt4tBUu@8zm`)J0==w<rZ~YljZS#o'
    b'!Y;P(x<S5ai!c6pS>WREGCI&ao$drF%0<&?5i32uxrRE6^**!zpSlys5S9*2af09kWWuG@eBD_&vmJn*x+_Ix2TNFjy)2IhdR0>t'
    b'W42J!%wQ{HguRz@iJ+JH*c301(B!SlCtGO$Za9{`mubs5^kkqs9Zdw?bw88#!J_1BLw{l3_FgU_fL@kkQ~YTwOzXysgX<#x3D!4z'
    b'IahLc869X@jwU^VUo6&D-MDJhful&36!LP0uIP7DJcHE2YUSv*nWX`*57sL((<*wd=y_bxGjv7I@D+WY5*aGb-_wm1+waP9T4vW3'
    b'J&!AThOX!tzM|LVdlBy5JSb0TpdjCp_OFJF=`HHAN*zzg6`kQLx=g1bLsxXQFfUlYTtkhf-XYMT9GACv>fL;KijY+Zwu(%@l!3Zb'
    b'HGA^7w|5L}hq}b+E$p%iji(G*1-%05wA(UN?-omlS0kn@)OYT70i<d7VpqMJN4=Y&dN+etrnscF3v@ROgW4hv=6<$IQ{$xN=`GP^'
    b'm0s^IP`$f=SB$vuEf)xXUK-nlRdmHNB4qa{nxx6&ZS&=7l`_gt1u8!kFeHx)PjP`D&A*c^iMLIQcUIx?R3NJeY!#V)Nx|!A9MpSa'
    b'BtV@4s@!ly2bWc3JR#+$3dXkahVB^?;a0n`yh_5avpO5cOe;dg=`EhvwvO1gLa}WHW81jk^C}eEs+~PugqsI*Qt2X>(_4zmDtSCH'
    b'WR(h9Wya@KD7NjAd>wOKEEejLQE}RBt1GsxBetzjY%5@F8yCO^BCPagFfF#b^zwgwm!+n+cw$?*JVnSV1Y1R>U&?U5eQQ(JA>mj|'
    b'ro1c>zqn#s8L_QEv8{lyZCrpM0=0qGfklfK1%WH4@oW`wS*47p3Rwk>ZD(MJLhX}c1#uaSvB?PPqjjt3^p@zdN{?+7ift8+ZD(MJ'
    b'!Xn)Da{kEZ3?OSitkYXOv8|5SR-xEd!Pqt}zz~IE+qu}!)=1r1@aDX(x?)=$v8_U}t%9*_T2KHA(}$}y$5e}G=`~}b^<aldJR-QP'
    b'BID`zv2B8SBcg%B%JfU=A^m3<4fn;^r{g3yoo*qJvsGTB8czwbN(QZx76}kOG*`ka#~y4|&EH#GR>|XuA*)o-DztpBfC?ee6uIg}'
    b'8AL}GN2j-_%PMs|31F27#<ppyVkQXY*mL~UcUCJB_UAlhozg7?a<xjlJVnSV1Y1R>U&@b2v^wt)S&vS(JU2~mVV6~CJY~o#1+)rJ'
    b'yKRJG+i3OfY<Z?+xu$n1Sf{s$%PM6&Rmds|TBS_8Z31K4#zfWO@x|s$Fy6p4StU7Q+t;Y<DFLx<0)>hiY-9c<f<Oa?XR<q4wme^='
    b'4g;;zTe8C{$zt2rS3y=mW7}Du7t=B7#6S%_lC5T%Y_ADRypkNT?Q2xysX$f{*eWvplERsUVo_YNbGdOOmn9FHZXs!RR*~_9#I^*-'
    b'wz_<8`U}0Xb$N>?wxto<5)|7K7~9fRB})*j$qiGvyrsCTlE)K6R;i#>;vx$t5MR6+JA7M1WbpXTEMBH4j$E-Vjo6l;*fxW)Elri0'
    b'1mT0~g@&zB|FqQ;ta_%)9W=XQ+kAP7kW~n_icG(h{{jG8rgfTKv27l)ZH8jo492#!oDSJ_X68#q75iQRzc(-TRoC~*gA8zj@j<jG'
    b'{4vDe+C?3Lb@YmzXx1k))!UK_ACv|@C_(t31mlC&d>eynk?qEC<#SR)2h}Af!LGH)V=Xc?w;5iGvrr;}59%7~GLTbj=ULB<({!4#'
    b'>z>Kup2^?}QqU@Mq*kDo3NksIcBe|CcEYxYc)0q0?6TJ$$HBNOz%u;;CM!@8CqIDrg~xDP8v1b!*rx*o$~G}qo3P6!bb-qvRw;*o'
    b'j~Pl8^=qwm4!+mcm4`TrE&ye5S*2XyvWQjm81NBq|B42m?#)5hP(5#<xOZ033tScfKBhy!M+Q?xy)+YT1+gj72WpJ2Wedf<13sn;'
    b'To$nk9|Ary*k05R!C-o4!Js*v9DNVPy|W5m;IfES<Ph)?Q>N)f9I@-qTRTjwT{dl@xOY~O3tScfKE`9f#{^z<qw!OSwUbtBOlX(8'
    b'xP{{00UzT9E{j+t9|ArWShcs8fW#UwtEKs+rFynd+&in}3tSelN<9R8#1uptpduPWZl@9;E91NpBwHx%omJ`uE{gyk!!h6^Rt9a&'
    b'Ut&>8w&INray8mQaqobSSGX)<6*>fbtPmqZS0j0==;}C^S|pRUP~1DK&;>4wSfv~SK4MA_pMdIO#Xo%maV9WZb;Y)I#I_ZRZ7U4%'
    b'TY-<^K`(f*2rgPWx~XW#h2=<Gv27i(Ep|H;IJTXEj{;Hw=pgwG2A^Qtee0VF;42jO4)~ZZa9PAEd<gi6$_}srlhl|4v<oA@ZUel4'
    b'WUI?6e1Xd%R*^%%M}gZ{*h)BE5LSlfVqUnP)D_#xC2_0}@G%|(KH?1UWc&V`SuPngVTPHjE4I}U+hSyy3Pb$ndz->4e?3>H1GE)v'
    b'=UQ75)D_$6h;1>hN`)bQX@Qv|>}f4;5Uk}m3>X)Wmi4-Y;@(-MUf{9_@G%?%K1S#s)Jh52$_#N3O{r<S<}DQW4)}P5%OX~xL%_%I'
    b'0OD7yG}ZRmR<ce;^Ix}6+&in#1ulzNr5pl2VpQa0EnvMc989KwjNd0OAX#x)rCi{$h*k6$@G(F+{%pPx13(t)3}~q}JZ+)4cUI90'
    b'TowU7rbEC-jEbBrm(T>?vc)NEEtF+}S40=YFAj)bgdlzqhWO3E#|T0Eg2g4Bg{=WkdOO(b&n*=9&MJI?%OX~hL%_!fsx<Xx^=$2M'
    b'!6*-sK?A}TihE}jxxi%+;A1=nd`uAAtBf0RCyVRrN?-q+wou$V;A6bNWf807L%_!b=WTn9qgve7BL8BvOnWHqomKJ$E{j;D9s)il'
    b'C~q5VuMoR8R|Cif6M&EfX09%))C*h|0X~Lfz{dy@cZt#Bwnkgy88-pL6%LwQz{e|G7O@H)0zMKH+jj2gV9?lNw+Xf8<QYgvuGp4F'
    b'Y)epVOE9cx{az$*%NN=3F0IxTnHzdz55>K+O1Z#g5v%Ai;Nz3nwym13i<zt~tWIQ1_fXtBtLOzTi@+<>F?c0`RWceicQPrWt_n~W'
    b'P-J$+wt2+18H#N)7~9g#_ZBdd&<OB&02Q;{qgxA0f}ps30p<QnC~jF`=1(a?gGq2^vs1fA(-w;RXTb04t01^yJO<)SU|U?YDr(o8'
    b'-~m2=HTrC!xOX7VIGz$@m3#=q$zc1+XEvKg+aQ_v(H@F>XO%pj7_tf)+s@4bUMOyTkY|1Z#ns8a2o$$#An~C5%yveop|#kdZ24ml'
    b'L~}U7jC`xJ3P}204DPD7#U%q_wJS-wql2Ds$UncW8yqq|&^*=Suz}X0C!LMUTumc`4M9^K9QKlH2EEM3rg#C1k-?a0f&t3diU-sV'
    b'?Y)<2s|=41G*9)#1X3xIwYAeg{$xW!iODnUd9S5J0=+E9rno|VgJcj}GS4<1h-k2<=+L9kEY;y<bf9r*o=`|_O6~M*%{J9kD5Bj3'
    b'lY_%vDksRxC<Ej=#VaU4)@7u`QZJ$PgmwvakC#g-TQB1SookR!s4k;r-^FOO)P`GJ=dy@K(98MI6tAFSJliQ>tW?Lw;}Q(ynf6|;'
    b'g&kf-2RhfYD-=T)JBFIhV6_cQOg=RC>eg2;>(BlPdbu8(;_?7c)=IU#^Q-f&zvR{TUe=HuUPcEx*XJvg@9v`5(P#oYrlV6@$(_8)'
    b'?B!S#@-oUex=wL{(%LittDV^(7_6-HBJ|G7F@#K8FXIE9@dg57Q`(8Frg2D?$?xA*9Xs}qc?9$_9h%|-3f?6%oLajR8;?+WO@H2N'
    b'zQqtFIlPPxbjD8zOgTU%q!J80T@3Bm@M?R_H_f?%UM|O`cm=0;H4t!@P3oyAQ$5&wnNoCk86D`12N6)&uZ!7<WexLdvnnR7Mvj}5'
    b'vJ}wEdT5Gc47YuM?o38v8U<uvJKF0+#gI#Ico`k&jBimG=ijdqT_!16{<cw}>E6pVG2~^1Q$q6;R|w9Z>~7q68ak^p8)V^?3fy~{'
    b'b)Wmf2Rh?*6wH0GWxcCq;#v<wwQRmC`jV1CFY~b}Uch8Qu$H@EiQOh)NoG*qd-*3yb$FR!FU#YBvJpv$5nCq1erD4ve-Tsfy!;bp'
    b'1_He-$ELXcJ($sVFH5ZsFQWt1<!DmC%fafA#dd7DuvT0|9lm=xW+eATFhle_#R+7HcEYB<diiJcyWAH(P@eE%*g)A<uUgHy+ECd#'
    b's<d~6eD`va2zogmnc@U8Uf;pMqM4#KA?{=B7?~Yj&Y+h+@ov~a+0aUzFtpP_c8u|h=x*=jpBI8&uE(ah{5@FPcP}T+4lknv{lxEK'
    b'1I^a06ECuo<rR`7OZb)jefcNMWQDwpGLo-TJVLoICrt0Vmw&c^t(WnErs-&kaPF&RMA)A5Slf-}O!i(bDxjC?&=ij#ZPpHUxR1Uf'
    b'*W~arI#8O9CTyT_a3yrOM2oJINsy_>%RdJ?=;d;3ir2pfqx|mW8l%I@=s@#yG-1^E#X1Pd!p&^ht!#+5>^YaU7SPLjXo_PD_-|Nf'
    b'=Ott-)3CMoIL>9^;P5g!P@aya1m?cjs#0te?$PjHUB+sQ2#Wv3nUI%JM*nq+Cs?h@0dxKCWfk3e86RkwjwVdH;7wJlgLy3*6v}d8'
    b'doL%>pqKgB6fb`dw)@q~KYxkC%M5#29uM^G<!Jn1IxZ4w0yqvY|NOh4m*v<L*JCi`mN;m4=KYSHQmGCvqXVtW(WH-J?3Tcd#`7AC'
    b'w<$QHulO_nAuki05}Kztfp91nNyv9E=djOx;RBWFXd(#U_UFq)@7k|>FP9oYFXuy3oFLqnSQezwuXV+1G6?I7kaT*>zNLVMA_hT<'
    b'7z8U~+)WAj>!c^-QpBL4h(VAd2EmFLJfXS?BI*7u=?S?AylE(65TuAfFok!SP|yTXcwb3R)LQXnsK12<UD)rFoY}EY=0ooHbnMba'
    b')&}V}B)DUDbqqaXqsfNZZhSN}LejV#lj5>Uxh!YIDhgXgw%fto_del?A(+p9W^nOu2k`-e%aiS3-qiE))MQI%<$W|E5v#G}2TN|A'
    b'T=lP09g&N;p9XP1LB#z86ZfxEnBgXQKh+Vri2G>}_Y*|iPcU)+x=<L*2>qGrsHMB-@68UYbmD%3i2Dg9?k^K|n;_zTH`USCXo6zc'
    b'=e+T)f|g*i{$dfM(FEG3UnaOUfqnY#XrfqpIt-@#c6AEdt>Vrqa#_yEbd9i8WV;>QEwA_}nqc^J=4F%gZ3pxyn!vY%vTTy&cr@`+'
    b'KiNhT|1nlU(F7k`atu)#$5F>GCV11~g}s{adEYFqCC6jQF|_2$u_aerORkJ1r{MRVT5`p;<ccl17ZeTp-cw7iKqqjvPW5UKxXx5i'
    b'UjHO4S&rg5{)*AmyuJ#u3c406&A+4&u7-?~M~qzXttr=JVm{weU2Cz7wOF9JUE#GT(+-8T3<qm<tkysphn?7}U~zg2IjmA`#lOA^'
    b'vPy=nBGWJNBblYXk0hf4X4}PQs}z@2@_1s%DiyTKj55VqQsZcKDF)pkJJ$KNzId6D>at25Pe@J~Y2kc-XDa;Pzt?{$>F#Fo^Y3qO'
    b'CVXtGW0wi}!j(nP)*KFPLIqSG>NgX$V=G#p<Q=b?KkT>$ApbJ#kR?p|P1u3nOz^NnmoTaPA|OC-Ca4lvUEtIOQcL)DGqF{*4Lk0v'
    b'QZJzavdIU~Dv|b~#ohKB9_<}S*m1x8zCwlFO;8lU6~!YHEy1ET!O$hC)3BHnUv>4k=c=+*Eye~o^X=k$cUMU$)_9Wa@>?C%f}cYb'
    b'!35?b3x&Z*s8|b1w2}=E`N<asVeeH<yGSC#UX@1!beBQCd$kI(R_l?ejKsISb3GcCq+CEWt@m}07vjJ>ybwCTPq4E5y)w>suPVg#'
    b'7U5%UmWYi9ScAy!x@pJ@*S%+>@OBqQ2RUn-#^dpf^!)x;@8$sYxuQ)bb&<NwaK(vVKJHAM+L{gw2j%cCMcsNA9ptRhn*UWR$?V+-'
    b'by%RyCF`_CD)N=OJVJg=;$j%x^2(p5`zHO_yP0Y0U38GE)-0Z~Z7_2-{f1uUEcZpz*}DW`F3_ful>{E8Q)xNbViP$U^J+H!uYDxN'
    b'yk+3T2U!+fF^pq1j>@YJ@<}qLli-Mv^Uwc-cqY=3X^r*Fw9cq%6yM1hpQJOm-cv8k-mMPqCv=cAt2zBEO2XN@46<SKp=pgGJ!lA6'
    b'lF80=rkLvCVvH=jXWT>wxe|V3rGR2bPa71QuCnxAxV?94OdzY*nQ5&L1|Dp%y(6m8nfbaJdEf7b4^kJhqu>5cF|ycd6S*3TNCQJV'
    b'Ioo2EjP|XbnAS+kNNWI66S{0?tr*!twqAjKR8?Z~unZuBlm$VJ7B|(@3CMu$!J0PnpPKn*@2a3k))Uj3p!`&|^OmjnP)3h(G-{kZ'
    b'Pg_ZjN>_%xD-Q?Ra*LgcE?Mi08rNo{cHj4$bBtJ@YCSZqQEK2~3{KJRy}?M#8h^xoXZ~6JdxRxA$Qcfd7Mq(#JN*e6`|;SN_ufre'
    b'puBQ8GOaUI3=PKF6|4+Z?WP+CBh0=V=jX?Gn_ET)`3auJ2B`x?kS(Z4#=A;JA-ca2{a5vdyh}%>b%t_P*+e$_fV1T@`kw8{Rh7cJ'
    b'^)5QdPZ$(B$YKFS8DcqIvrilRW$#^%1@dk=G_5Oi?y5z{)fm~5L9H9VqKDO|RHdzV(LsK~S~J*{7Oi=n4DCQh23rjbw2!KOel0-W'
    b')g#jy>4LdV>umiUV%d$}^Wj*#o~ob1-j&CLyfXQu(YDbQWu=3>zIzv|{Gt6k^R!00d4lDcgRv+E`%5h8zUOMHq3oh6e2|}DW^|A;'
    b'vQwR&sNt!yg&K~XS))MS<wMiDfZ=4c9Hd(DvoU=XE067C<{Fi^-bDxb3H`<gSu8u%S(>UfytPJz{f(#usMi98Jg(DPAMlb_YwzMA'
    b'E8l7O_c8O&`qr&?(LvVf_)(CWhzyI-y0g@dq+a#iGxn4S=?fG%jq^FJF^JK8-<4PBk;d*^9OrJ$WfxW9gZxCn7ARNM*xiB^!Mc1^'
    b'BQU9Nt={k6C5YL!z-gS%X<b0>;`{3T`+~S<sIIJa>)i}{R~`<stE7sNuZZbBW>a$dZ#D0;86`uUY6VW?%+p$q(Q?<pv*oGp)}NDY'
    b'>s@q^pV(&%ICi}eW!s+0&~mCSmaW1f5LzxAnbt@j5=h5Adsnuad*~o_0`OKSSJksq*=PovF6z5|%oSDDlpycYk!g+eQ?YeCHGol5'
    b'1Zld8ZMus~?WO8g?FAjAPC(uY;i`gN2goFCvi-AaN!Q@nnS~4F-EwGJSHQc)SP!ew6b6&TU}KZdjvJB0EzdYU$WK6Tg>Y4MFekBr'
    b'@6*Uf8VqIcUDW`2SC33<q`!>~nO>~lJQ&$_u~3p+3W~C4xWotf3F{RISEaTXbSSS?+pJ2T+FS3|n2@MSz%-67ICTtiBn=eU72NFq'
    b'YQmA~su4-va;)HkoU!TzMpel=4y2pTVk>d7TGqq@d6y4OYlJeRlkJl+IMHAqX4|VBYxgHo*?Jcp<R`3GAn@3G3Ri2ZuAL9WWU2Ns'
    b'^UrEekay+Kv_^Rdy0A$#D2g_$bcgEiy<3WIy^9W#r{hOq?-m1kwkI9=j8~uU-n*QTs7k>!&OEIZ>i6sDsSY1&poL;G-QvnKi-cWN'
    b'g%9!*)~jI8U%LQQ<Ao1~Z6-rEljqzmB|zTIN2awt)R>P0q7qG8&5Kr-pT)lQZic-p4+r@!gmtarX!+)9r4tYTW35o1u7YWtby~{<'
    b'd5dg_DjK5AWUNhlOr(Yyx86ku`3dV)NJNarfQm^nt974<RRH%lqN+*29>8#9Vn;}B@Omu0x2jHr*EY0$WcBmgo<2Zypfa^gVFMi^'
    b'MyBCWjDoStmUz%}5=sKSOh+bogyaVAc{!6YVYOY_v5qNchnLZT>eLY!Ae`0xS}xX96<yVQNg;w>F2|;L{U7m+Y8G;M85w9RScb;~'
    b'eV@n0h`OQ)ee!^t?PKX5lLyetdT5GASX--FgO!>rcQu~+MufVLxU{6?@Up^Qmd69_sP%R?5?94Ya#hHu5lZXaP3ZVPQ_|A9MOtA4'
    b'&30jXKF~Poy~#?RLl@w?UrRv!%EzYg|4KVcH3WxW8TRY*fu_-?9fo*_Cu)|OBj{HF{TiouDnh`cKk=Mft>QmF@BEs=kM$jX70|Es'
    b'z(A8BaH?%lZM`}oD5)4DN`jI&O~>amf=UiTyx05eDF7-25o(X_*|7PSG8hYp?ImjEcrq+!ZX##XTi9h48c!Lr3K|~f>5xed9^Tjc'
    b'><OXWi(tcT`(BxTNnPJ7<9iG6y#!sQUrTq|6bS6cy5Ifk>z}`Xwfo&K);)t8vK_SDPaNC9e)nrQ@Wuzp)&Wqr8^E`1CIRHX*yfNe'
    b'SDCgOz}^noP(2+XkS3j_`z3#8hdiDbvO@*z5O2bCWXUH(!^D9|9o+%H-T>-lEBH4XK(~WD-T;!-CZioXtzBSW-}s4R8D!EzPuVhU'
    b'1LUBceZB8dR6y{pqtg6K1&j*RuFo=nwmkZ^V$11X-cnsw;qio>TIeY&)8Zx9BBRSGi$nz(K4oQEWZ6MG8;52h8Wm(XhoKAO+)3>x'
    b'u{KxU*LnY=zYPw~IRbaTxP(6$*!_w%TBy;5&?E^EU0RISZHAyQ8`&J19n!KbR>%$=H`ur(@+1NfUFwT*s4qrHeKA7ni=7tY`I0At'
    b'0jsf>wdz9xHh`|`*tUXyvjODZ-1&F|AZt&_<023{eB^sn@UuHWQ9%Yz**IZ^<8AZ!-TusvqJj(+xh-is{gS{@f#o&_?QJ7fZ2V+#'
    b'dW*WOQpXb#$})J$#tAhVT?&h@_dSXV7(8X;!rIHOt7F$bM56+RfHSr&Prt+mqXHewAKRK_imB|YRT;{F$D1Th1|h0!c?PjFNv1G6'
    b'yTa`EHj}|HP(VBI5(X-ib)a$Sh=#U^+a-Tz2N_QaP5cPjVZJmnbguRkY?CxF*c7w@#LHIjZ#IBzmHG5|1LzpYWK!y_M!&7jrw|HO'
    b'8DjX9&5PT`<(~Q|Dqyh49v2Gj0-*^SBS7s*oTdd~kc!rT9jCYWPT3yH7ATZ0@F_c&sSDIia;J>fyAN6u22XGC<dw=e%L^2H6gc9Y'
    b'i@XJFP>9Cj)Ec(gcz$|wFHgzw;yUokIPeN|;1w{h6qgcdffP+U8+))7!-l_V*W<F-zPgUTGLF9j9e)+9q{gLmQXxQmYc>mp3~x=O'
    b'4M$AY>8{gTJcnT&hhc>d!wN^kb0Gy&Q4}McsRl^oL9$ycky59(6qi-<cw)#Z*qND@vI?f67)C;^-w@P_3~Yhq{JrY3N*zzg%~Zgf'
    b'X<CXb@(`Kb&K|KQzs4Fdi<8IO*2L8+a(Rl7RS2}ooO~4!$s7k6Od0=owHC-1XmNTAyR1UvDMMB%pjGBntULt7lHvHfkbE$b=lOfZ'
    b'WtB3XDr6M}tuiNO6^w18trRt04zm1Lv9l;lZ;39e^w?IR*jB;VHZ5sd1)GS2K`*;zNwBWzXgb65TRgF?j@VYA*jB;VHZAEJg=(f`'
    b'DG-B?+v&`9LdOM3rLNdkM{KK5Y^z{wo0epbf=#Q@npB(Er&wGkM(v}MszPwZwmM>41!CI-H2_5;y2#TnAswxqE;3lG-@B&NXa#w('
    b'%09MzjcPn4$SN7MN?lZo_%9Gx^T(Yz-8PZjStXArhOC0dwlb;x1gN>tN&I|yi@K~*$CCh7iEwNylS&SzK6quP)Nulpp}Ucnw<L#E'
    b';^iqqRzYLic^||C?f$G$(e{wkKvtKxu*)iM5$z0F1&eKI(F%@^GxPO66Jo|@wt!z7Y5t`rysK(GTEPGpWfVp}eV804=4({r2{|!Q'
    b'Ts<vv$O+5_#c_kxcc#|lSL<|ZOD<S#8nD^~!D<r(tL;{i>6aJ;Opr0#B$M=L($O8$AE&nzmsRq3V#q2Lv<gkTV1hUYcKOt>tRQt+'
    b'rH&_LUqLbVG}V<7jJfX=6l}aWZ8vFuzgR@4w|GuWx;#b5Dg;_(R>~x>-8){GDe{o@WmCH4MX`}xR-y5fA*-M#=BhARAMh!$t(s&x'
    b'Q?+b}O#6xlrk4gxFF`Q91i|#WRX%sy3}%CpwUmg7C{^RU&&G0+rnf|wRn(pk&|ZR3yR;}8W{@|pK_$vygs65uY2U_+?X$xw*|I^e'
    b'uY#<?pjBpp%M2pu)vOZjOcuM_sx>gj=`Gb|6&_CovI-j8u5%mB22pD*HNevw3@xwO@)^akE4Ixew#`s%%V2Dqr|MOLfIdBQ7)F+('
    b'^U=QZh;@34C${Ag+cFf}qPV|2Rj(2R`?)9Y4+bo1dO>NA`;)L|oME^pOcnqsf}E>n>^g)sR@{{S3P{9Ixw61LVX}Zj;zMSKL4Cdj'
    b'_1pm;-cJ#-1KJ&;3mhaLU_zh{as3M8xw8X}rwrKv>ke7r@dfG*S(yXsG9ScchcccjWCsQ95Es}%IMPF`3&<n7?4SeA5Fn680_~6%'
    b'kOv*<A(jOgm0hroG@b~u1H*QZEjZ`*J;bu?lhsvPtfRD8q0(XnapG%ZK!un^<{skMIa0p@aPI6N<4GZqLImxQ7wASh&`r2D;)n|x'
    b'Cj%NM5HwCeocIbv7KmeD?Ix7P4#j1MJf0Y`Lj~<n7C@H3-GnVUAx2~$wy>HzJJj(c5cD9xc91Qs#@kIuL&G31UAF3qC-w3aAv+Lg'
    b'hq^#8GTc`bj107KKkybhb7uz{PZ_cU8c)uEVue;%yI{8xNj4aI*n(y5>`=y2h3tUFle)kx0^C>h0<Rh5aZWG<S3IdBaT%b*WdP&J'
    b'w4_}Ew8F{-h|_o5um!~2K`GLBBFGL5+d;N~7;pX|8c0i9foltaxw8Y0rvlkQKs&?*E`?C?C4<zo<Z-n0V>R~ByoJBqSwzN@LQsSV'
    b'S|lysi>x&s6foIxGQpUSGVOsccOZl~o)Tn_4BCU1?`3F)1iN(<li4LpXNQ|N6qiNvcw)#R6|_j6_PPi)UffxPt%Er(b5LCtsTar!'
    b'0zL?^MdUH$B^$t{N1tkfy_Ut=0%7i82UoBPVh;lC!3!88Lo-CJg+C7^?P#%Bc7R~+EJ7Ec3SyB0T4V<QCaBe7UNfc;VfU1<1;E@{'
    b'q+CEMh(#2%NTof<<?eg+(f1O3F3JLr@PS<7!|x^ddu0o9`365hzZZ>2XBaEFPC*)xV*)`$*eSRIObLW&XUop>%LYw>T5eW{x~x&h'
    b'lR!oO09qqD04%<8whTe)INI$Rf5{%aa#!GgKSjtQ1X^SUuV&~BBx`AC_9zBt4VIfLTj0u_MQA)_$RY){h-`r?9-w+OYtm@gr6IhT'
    b'x1g0fi<I$HA&V$zkr}kg(E6L>#$qt%|Mru-g{$1zLkIjLK=6+Q+9NOD>w~MLM^PQhQnLa{8G??f<&o;B+*bpD>0TEq1r|h~BEf7m'
    b'c}bcubO9v8o2#L^#0u5P(hz03^sws)<Z%QtbOaU<Yn_+GNr8?)u|zW&e@C+7f3>8}+=o+K$KdrTLRKNrDsyt9z{j9kPi))#*}AHO'
    b'sm1LPT_vZT(qn=VT`PQ=U1twpS_3MycPae6vYq&M-}^or7@9~C{N5RI?49_}?q3Ct|76(?5JXoRGI?qzMb~5&2a_3xEYR6dz%GKk'
    b'BnJ!BMexZ#QhG<y>&R{CAKkBa*=hzR7^$|xnlYpr+eXhu$|EMhHPjxy`!~b>RoK6u+Xezm6Wh6aAG-lT2dhf$SDWwt)va1!f)RKt'
    b'KpR8giM2SqW#sFib)da}Su*6`3U+qnC3Rb2KK5uAlVk*xY#=;s3ux=#8n-%u2}TyKQ1c4$PB&WPjsTFMy#3#;RQLX^DS-ZE(7*E)'
    b'xk5cEgB!Z-#da;PCWT3T7Jc_`+G++S7%{nCQYy65f8MPd%|_$7b**3F0{T}#|ITT$3U%9L>cJ%&39Z=a+xbdA7mv7t$2yAI6)I{A'
    b'+-)-_?*-ysxzg#@*O{djps7J2XnKn$eIX-66{xf=aJP*tUSzOeEt~ppHnuo2j?Shx8K<`tmsRq3V#q3Jc4IC?2&i6PEnv@G4R7e+'
    b'a0A{>Z&8<3>Ucu38wzGOcqw-%l-*e8iW*C&_RiSpEuKrBUY;Uk6#}g?mp#-~WYdv?N4?14_s+8p0amhsU|K1@%a8E%yVYd}9!~|b'
    b'gB%eQP7tv2i=eRmF1a|#(%>XZ5GNTyoMd+byaWL&zX<SNes_No(qJJYh=q(G7P33RT7rO;Uj%C}zgt{($m5A2JJci6l>`AR_tKT*'
    b'Vj82tG)5597(q;9chZ#v!72CBmE__Uqrojk5VsgX++ugql?1^k_tKT*ViTjmCPomO7(r}echZ#vfhWI6S6+TsTy`kqsX}(pBO-PL'
    b'K_>Sic61A%yt9MaQvwRr1o4U8iP#YYmE4Qi(JgRtwL`K3`0G0$JMa+^JAwd`dl5TwX>q^CF`f!!2RR~QM-VLXi-_I$T@Of-hQ{~n'
    b'I{-TnEMJtTeUhL&%TCUUZefwD9caXp1jUmC%NOyqPhzmhotzc9K$5R<j3<WdP>;x25d@O_B4_nIznnvG<d+4^FQ+AuuD?owVpt^s'
    b'5t=IyL!i#sjxY-r&}A#-y*fd+Db~A$)-?@^*n>cO<Rt-@Av*5PWAmo9C%a0;ZF2R_9&|~7BK9b-J!G3ez5Cv0{R0B8KVH(b$dOBi'
    b'sAVI9&X&}gWw!29r+4;{@uW~nD}weYOM*5Xs&~oDCS@vasH?c4qqw0^aYMl)crApfYyIhkz&1nQi>^OeQj)$DYI(GOD!l&Y;*q+}'
    b'KfSDv45hZv^G}x)Uv#CQ!h`*d;7;|q;6h-hI@_LB4VA#wHx{RqJ-Is8X>_a;)Ui%*$NF4q@uyPxL6<C=N{vgY<vx}A=aeVb!%9&9'
    b'djDS8CQt9aS0D6W5!|QFQ}2X7l^P%H?|3Sem#chqt+)87ACI7J^=$FbK6!fgz5MWd(e+lARJAXaS|5I|!rv>~RO+8op6K@`c)isn'
    b'^_yI&sQ74qNbq`-B}JRT{!F!$?@P+gu$-0lDbzb_(0Iy_H411AbtF_hZ5Y{L1Z<_=V#U5$K9pSj=QR4y37*f``ddr&1QENJPCotm'
    b'#cD`>?o{U6wCbHjbR_Enl&njzMP!>~^$7_D1N*9Ve6)N>m;iF*>Pc_O+x|q5MHsY5T++C{bnCM-5KXt1r7T4djI{S7%0+TKSfS2='
    b'c~wmS=9S>)^RR5j89L;QtKO)+nl@0Je%Ev4<;xRt<Yl;8FVmKmq2$SqRGeIm<}@1332HPaxY2wj6(^|Cd`~J)uJ&>o?d1fumlNDx'
    b'9+s2`L)H2nsW`dX%4xKf6Vz5ta9ep?QYj2o>vyE$blXV2+JVP$#?W!bFp2b>LScwR`j4dI->PvGV%c?T;YUDOfC$++C7)&YG8}8='
    b'Wviwm*?KZzl;SuF?(C5+n>S()hV3ES&HwIu`B63}!;#ip;Li|HvUh*V>$cD~7qP}j+8zRT_Ne1YpsfX6e`VQX<AZLxY%@AqUu~JH'
    b'srQG$-B$a4ijX}Bv`1aGTHn#|EZfKM`jh2IFAvZG$zVId*c@XA@O-^F{8$3JIWR0Ikd|TVUyzp|7rDY~9ODVWZ53EfAT8gU{(`&&'
    b'-O?$nb|?e4RUq6}f#n3|qC$cC0Cw^cbW1yMXNNqV7_vh>A}>L=ayifCCFr(2|IQ9|JR!$gh2;e1B1nb$0Cw^cblb+h+M!;aB4mf('
    b'A7}6VF%|yr-|N4WbQkd}^ETo~w(k2+deJ>?P8j8i^xMZHq8#a@AjenB$Dg^d)viP11bH;1yE}_9KD)AuT0;apn2*Sb@JT6=?;eyQ'
    b'8xLmCgP%zu{yV(P-+d^l0zRxqq)_Cf49a&Os_yW|*pTX!(2~PAKi+##IYawsI3(i||B8r<N7ASNiOBiT5%CsG%3vqm5?w+*UB(9!'
    b'g*+kIf&oN!f-TV}2ie8mAnBe{LM?woro|=N(*;Q&n)oyFEcBPfSv>3wootpMy2dl2Eak6CvUq^UJ@Hx~(Ek}J7X7P2EIvVk!Q23W'
    b'$4&^a5TqRLmtXPq+VzZ0g3|COWLGelhgWpP2mR>z8isD?C&X3=6yxzqt&l5Y)AKdI&(>sEgy*vafe8@!1y(#*kUaj3fF0<Fu!^Vf'
    b'*O407ck&TI6;Hvhm;12qtVe`YJeZGOhQq#7j|ix+<Mg^9GJgG?3==tjUS1JY$5uAw>%Bb1n6}xm0N%`J-S+6dQX+c63H-`gRh{6@'
    b'*G7&~?26TNN@k62kFt6i7tG&Vfnh7i!waguj)*YnY($raI*&^wq7(i55z|6r6G0MaeR)}yONmD@UB+b+Q7ptp9Tzpa-~LW{Z8Y>j'
    b'LXmvBmE+Qg=*nQ@O^b@k@4ZZhM=6_Y=Z$*IxFG(1#1$Oz%5CsuUenTv>)>@5*FmIb4;yt}I-Z`5nl_ipo9@4H`9o0d=&0r4<*|)A'
    b'*xnsBSI8TD|G4ZSC3$Sr^Cho79Cg}U8E=a4<7)T&Q7bs=`AQcaj(T@NTt}_rBKP}1K7pg2FL3l|U1#7rn8vm6-&_Z2X<o>X07<nN'
    b'G)#nY*%6VwFP8-vwZNm6hnK%-sY`7oj$dB^Wn2aS%@vTA#smh%D*6oPea)Fd5Cr*wOT&F$1Q{x{JLE9G-gNWNs5duV2BXZlT;my<'
    b'xyithVPAEoC{iFF)*}+0sLI_|!1KEgV-8y%R?vs@Bo)YqtwBh8Jo?p#DFj5Vu)xB!pO<`0lg}YJ`rU`A?lMjVyamh<<^tUU`U&zP'
    b'Ki>QB=cSMj>4;1!27TI!q<;5c4teWAf;}h?hxfS(9Ue@~kO#{VVb|ga$I7^H{QgQ^zzXv$=!&VNZRK1C_$xT9Aol0)!?Ox!=s$6*'
    b'9&B>8L>E%=sPMk<iO#H!t4+1bJ7!NlB3)S>X|(#F(pBMj=MxQ6A<X|)uyXvmI;>Fb&)@F>0!Iv=Xgh%r|65td@$37wCF9QsSb>hn'
    b'9}2|#zZE|mzs?RTko}nfE0iN5frzG*Ln3hex;U&*?9U2VL61o3=>d`Y8zH^%>(OC_mX=c>EvK+x<Y!sMLw~BHomznJ%twfx73x~>'
    b'(mbo<EbEl23Y3HtJj-T!XN7S8UUFv-^{Lufrodc?4`@&GRPqfzNWuf;QiMrQXHw?~k)Aq8oxk7pe*UxVU9W(5z4<CzA7ws;cGsRi'
    b'U8@RkfE2KfGq;l>?U*gYIA5TmW4vl1WB>x`1djLf8d;$Vj)h5+<vdrMG_E@T=88j0t78S_<KOdIHW!*dU6?9Ry{TaJCN3AyXLuU@'
    b'I8;26x?N2Ik<%5hdb2jvrAJj+o<eMLgn!ZgOu(qodWTFscl>D7Wx8G!$EdUY$-t=53c-9CmWQL>T}akZSNjtQp|PC$+;XOmkTtse'
    b'T5<%7{m%%Dn&45(!wbl}0{?1T++0J}QPa3E{C?C09QAy;t&i#_d9tB6MqS1Q;rF9faMWo+tOgic)8=?w0{7?`xn8at|LU4SOCuR}'
    b'&A3*t%bvO5zr>$_J=1(d5+>eCCLEB2`FfiwKhATY?HTlBo{;PT#0~Z8nL4l}q!K_+$`LV}=+e)9y${YmMYstfFTK^iHi$U31%|#h'
    b'9TBpLx9t#jUz;A}b0VDG(`lpi_3cLs9<h8*glXr)!rM^)qKHj&_VK?v`LSMpT=ZdX5ArolynF8zY7&Y^By6Hf@*$3<2c#D`J`jAE'
    b'+j)|&@o2!gu?8$YB3~0-%@y&Ya4XQ))+6FI(IxH>M_UB8>m+!UG0nUy!S%KJ;A;t9Wo2o`^Q<y@fVhZY`^73-6I~JxaWqY!U&}{C'
    b'Yoe=*KMny0Y)>F~mCY<iNH4!vvL?DZ`Qzy2kKmqz_Ve=%>rwoxk~PuQ(;r7ye*|Z9hDn8ICL~1P;Wv^s(WUed2Y*0>lpZ3i^iY<D'
    b')(puS`6X+jtN%X^&4&nSK17%Wpe%_PcAb6s(b>l^o#dQ`!dgMLf;E@l_uTE+&eqrWK=#N-WDMeMTgBb?=11NuM??%F*ofd2F^IPf'
    b'3U}5h<EcXS&?6!S(Z%}xdf$VX9;b4hu@*Szw@1Pty12jN;Qo#f_je?m7<JB;VtlV&34`e30FQ$MJQ79`QecUTIbJM2j>JcIz5=g3'
    b'Sy&>&-w-gk{C;#<qn9`;RN|<xz|5T0tcL_<CbH(s?|bfnbr8K&i0Y-n0vB`Mw7OPbeUxvhhX{Tn2vPYZ$?sgb`8h`&l^cO8H?l2h'
    b'{HF3+rpsJ(9ll{O(gY~E8bK6IT8`fcg}&9QXaCi2D^$jamx9K>DrC??*B2okr&hI-Mp(ElS^T*y5+QYXw46Z;NneCGo!Z5R?Lx2C'
    b'QXIFXiaR^h@q{IoQKZdE!Hu-r1nSp=W`{aq>HMXOYZ2pL6)$KZ8T@VW0{0tQch^Vd3;cVr^+wBqig83)&;0UR`io*ngjk{?%o9aR'
    b'(UG7v)>35gl_X=kAYg@yYYF3Dl`d$ZbNFrP0-du2t}$8)ngn56+I6%{iCuDW6w+9)1o0FS7#*%0lHOv4Jepe>USo5CG`p^c`Emkd'
    b'#gznpFVns#areFH(R|2Yv`9-T&|8?u59dRHzjt4l_*OPR=L5Rl>cZKouJ3)e-WXnQvJ?)YE7kgJy)nGrbV=;{3K8j{eX;eHmr~>J'
    b'3K6({3;eyZEk%4Q6`=MN@O#%Xow~kP9@!UV8Olq{Tb$|7@aViK;CjnTA<bKSc(&dOyx!(gT5+wn@^HNsc)hKquIl>U@^C(&>uoJ|'
    b'DJW=~mbF`5nZ`2KZh<n570fiQZ2%RLqD-%JHZN&^a;4GZr2v489bH#*o~=SfJ++)ifJzAYQcU<)MFhHm;a7+R;gzX<<tH1n_Nzy8'
    b'+ar-<z`9-JnDm0Ujwl&azXB2QpORpZzbwKau4IRd15lv)oE#Hlkb`mz;yRpUBs&BYWjH0vAV-B6;%y`B-S}lZDWq_CMxY@=96fgu'
    b'4bjEY^ZN4fl%SEHk!pw#ThF~%Lv(TT#KF!J!M-a!B-#)mj-EfuHbfUIPaM2F5$fbhAT!S@-;i!wW^n<BblV=g3Ri^7Q-sEUM#v$('
    b'{>eEhhjiOidN+O=PZ=8j8A*rqTEXW;9nvi{<8J(AJXL7?XT%*6)NlG{d57fcI(>bAm+FC(ZQ~)ChXl!R{aNTCxrDdU=wnTg_*Met'
    b'w^qT21a+DIS@I#dWVq50;!2PdS9&1EC5s00N%4o|>Mcz}k}H9tT<MSqM1q95Ze$=XzvmI?x=3_EB3<c_fI<R=x)uqA%kLG}`15#T'
    b'X#8iy2NDR$SmXyTzo)M8*YSkJe{_hrKY;>X3w8hH_dM|*U7jK|{xh`q36%0$i0?1I$FA|yc*@ZD&rm_82clkgWRS@v>y?JESAwLy'
    b'5-jdDlR_p4d~rt$nOxwDG{n6UB=41A@Wo6InLvrJJA%mM68K63$dMqCuLR3{%|ww26#DuTRb+AjEz%JCN|4-Ff`Jw@Wn=;+zy3rT'
    b'nOyyzX#h78B>a_N>94p*it<tV$m9Z6q|xD-pbpRUKsHMjan_SWlIa#gaX0=U(+Wj>e27pofud7?qLfT7AjRwZ#}g9ul|$5$2^4Jl'
    b'6S-u%g-opDzdl81{AWle6D)UhPcxZZz=_xQkEaZc{|wz^0x7^3!pX0lT*{74E`hN@vXrkPMB3iEn0lRg7KVr}v6Oc~H$s9b5tK}!'
    b'8)`O$Yq(*T_*D#PcKFZ9v@NpU*@4DWhU|b%@s;$=TYi0p#Y4-ld;=WNUzJNS>=nvRywb9%3+SK^v3LqzcUEFHjG>rc9;T(pnO$Q~'
    b'<B6cLGdOkvi?aM^Eucl&mFP`fP5=6^e-Py{=H)6KTu_HM^RPnK-vC~JcnR0NMcVjaKHx=KUaqUbm0k#sdZrT02h7X$GPtfo;ZdIx'
    b'R=RE9J6{KpetNbPk}LoKb&b7_CxHrJ=sBiK!7>74f61sV$@J)2SMl-`p|NA@sw~$wq>sKOKmR)!>$W6&H+C9N85(<m$1dAK?Vhx)'
    b'&2L?b{^A;Y8BY}&yMkknOVQI;q}50JKU$=n3EGmYkN#a$Mfd*%uPdT`dG_vm>Cyg=_R*J{qGbUnKiSTpeQEY?>^z>Zu?swQ*%oZ~'
    b'kl%*GUyGl?HFg<K3KhT5b;V2Z&sVH{76%f%u4b?nxz-gui~|W?SC#f<+Pm+476%d-2bKj4g>=r>SI*|Yh#+oDw0C2#<4K^BSb)ba'
    b'K>0R5;*r41w`Bn?Wmn1R-8&ya`(h=hx&V!`D?YsT&SNFg0)B5?%HzJ0Zh3T$p(WkA+&!{uz2%2z5869l7vK%M*4wpr9xE9p@Ox<~'
    b'8T(4S&(<5m>n%G<ynimqV%$>+?wzko4vk&wjURDUB)E6J-juw3C0}{;y#-!xWhr^aUzBJg2uv*SdaFx`l3d@L9-YSpUT<>_&07M_'
    b'59b5A-sZd)Rsz-*<+io(wHLSkgmgeJZh{4$(~>r*N96^Ri+wi@_T2=r?<QCPIxT64dPZRI@_U}^R~;z73Y9tPAz8iz3PLZke3##='
    b'uJQADD$w}PklQ9u8v0M<w#g+9orXMgf&`)yED@cS^oATIw@ogY=rn|)6C@R#V6o`5q)X%=xovXEMW-Pcogm5R1dB$eCHW$Mh1@o|'
    b'fEsB?NGC`{Iz5n)o|8KISIBLXOHw)w07!ylrPBjp={dopuG33LfeQ888FJg?0&S!L+Q7f}47qIrJL&JpZIi2uJ`Dg!g1YDl?xLT`'
    b'Z3%*A?8$A(1=OI?O;1oaJ;6YYncS9KKn=QdzYFNMGvu}e3OC=8+tMu@<8JIco(eSfGvv190&37j%^90p@esK!xjO6V0<OU3Ry;&*'
    b'OD-t{8lCXye29n0ZOH}Tpdns>&xbSQw&d!xrwix;oeyWoZOJ8yK%+ArwQo8^ZcDfDjrDue!}XR9k=v51^Zxa|hxR=~ZcDfDjl1v7'
    b'5AAz~+?HIxj@SDh+V>2(Ex9`J=>o>U>`RBpZRr-)v3@UIPUZrA?-_Dix`lPzeebjNMu*64$<>+vdf&tOaE9ELTw)0{I_dHG@cZ@l'
    b'wreW<-@n&?De3o~u%Cf)-SmXv1pry_t<{yVEDv#xC`Ya=nAGY@snmx!#|mEe<fb6vD+s*X9_v3W2*^!AsQe;<kI#n+e(zeq5!d(D'
    b'hw}klZ*#%LTOfG0-UME6c}Z!fUnKNV`wG0?)`CWMeJ?$<FS_2=0)($*zz^+<t~XD~;LoXj+`i~~TT}bN^}YJYz6!6mH3jc08N^5D'
    b'g~ID?O~L=BWPr{Gv}B++Dfr)%4Dk6-!S9_hmg-t>?=(L;9~AuFHN72N->VNa7YOe2)SL9SuYB-CCjl=X=uJxcH{}CN+W;>g=#rB5'
    b'^m)>y&$EK%4s^XS?TZI@-&-GWSrAOlt2Zg>;QC&Dz&Sy%nzG)cq?0Sf`=p<S;Qmj&Nl9nd_de;TA&9K^KE?3DfPcpw<`|SA4UiKO'
    b'Kk2Ew&)4ip$x^qBI@rvZ(X4+F8Ja0^06dhB2odp95u)!NDuFg0%Akin%N_ib%jCO<s1(3M^@v=OJe5lN?x7lW;~``iuky~v=_Mxt'
    b'A>X}~B|$r0I3)2D|DM3p>^&jg?tlUIpFAAa7x>_J50;Q257Hs>wES17(>#P>J+#P>Fy9%<wEC9_(;V`A{bB&o7o8wVL+}E7<XZBP'
    b'gLMiRhydUO?OK95B=#6#7yUzTe1_WCPLQ~zW9T;@=|e}V7AR?Yf(9-@tLBab&PVmou>}fUn@*6wk?%?huS9}LzUE|#=PF9@njv`2'
    b'%t;ha%7-8Ly&fTXBUh@YKJdF9A$QBJ6pzAw&+t0>OqOKFI?C_D1@N78gv<>gY`CX#^AI*<Tag)v-!e?~`gs-3z>2viaLbN0(+M9k'
    b'5VK{N!0YpB$*^X{OxxxmVaT@n7}zBkraSq(j4`k}?#bHNan5uS2L|>VhRK6I!8IO6eIDlw;+cAcoQ)l8=FNML*i(;?vK7ZU!{eO!'
    b'{r+8GQm#)B4U&Alr(*LEC=@%f3Q+h%Q<*ab8<NbN2-v>ojMTwHPhiey77@<wlm{Yv%iveeg1;U%=(e>8q#ciaB`u8T4xRg6nfgZw'
    b'lzc0p>rQn*te@yt%EN@opBR2UP4GkB5aPtbM$8Li(<xqG52|KJ+dv3RY{V<x?i8D^r~P&`xI-8LY{ZqGCQ0tYLSLHXoi6z|X_CAM'
    b'*8V0<BL65!k{4Oo-y}&QWKDF%=#(7$MUvznrAYE3(u#0g-iL(Q)ncS}?F+yKH-RIL^fVcA&&lf%ChQ!U8A>lPIN~|=P#oWh#$*{>'
    b'FSA^#FF}IGWEoyDG+my9JFSs`D`^D3GEZ0Mbck)&!%f-62N@c121m@aOOCAHnZa3(aZ%<)9@N7`dEuc1zEj}uluc@6{Z0XAc>!az'
    b'S!~n8JNaId0r*bz%=t{5`_d)&Nr9zHbXh|MBK3N;ms*cbG(`n{?UM~BJlc`J<5Vg|0H;#mTq93YNgOW1Ygz@)HGW>iJZ-1tK~1Z|'
    b'xyH|M(9>>OAJnueO#J_O>8ZfdnGVXY8A6SkHyJ`~3hQ#VV7S0&!zr)4PV1Y|S5zkp_@p>ag}z9TQ?^3qf-a|5h46I^a3&pwXxd=e'
    b'x)$rpCiLqm{+{apW{T@_N+MG{S#MJtWqDa37-?Ud2YcipYsnDOw;YjO@Gz>@!Qc}B_s9{sh3Z&TZ{E}2@8|;4e1E12#1U-CoA?0u'
    b'&U8dx!Na5~7HlEGtH8A0X##Px<2$o`Cj;MEj>stpMCN_Z^y+DX?y|W8pdirp=UI}$)BG$CqAaxSd6r^Os4M7?{Hxz187_6(-B7?2'
    b'OQs+fnR4=i&c4(itf{8)PiU+E{dcZ!w(mb34;7e-81scTZQqC6ceQ?aHtq8I`m43W{O9)i%Wb{0Y6x&lV%xel<=f4+zW<##W<Xoi'
    b'*}&CIU7s^<w)Q_A9ReN24BJ8;Ztd|k_Fzh9*|z8ApYoa)yxH_uOYqpRe{Tr^E%AwpKsNkjx@Oga2Yt<hmU~_6IKHDm#*y%EjsjgI'
    b'DX^m;Qt$eeSEje^n#nBv-+r;r-2A)<>55f2j`~bmsUwckQ9?(~>T*QZM;%K_$9)9(PB|jyqmZ)09oKerky@xN9t9Rpgb6KXQK0A|'
    b'w1|Vy0=Y3pn9gFB1d1*?i+EwfCg^MVh#*jWz=b{EnxcyfJ6?z}5bnYVb79X!fzic<9S0XSHm}frTe)dW^>o+0nXn1^+H`~@FuHiK'
    b'<KV$Y=K{)uEz5rB>syWEw8G{>IYJQ_T`bt~!h(&>1vx?x7+oCLad2Q`woULl%hNjZb+M*L>ny?RjHh*$T<h%JcZ%6IAE5?}F81qq'
    b'fmLF*Ek}p}qpQC)4(@BzwsM3PFuLHI@zR}&*p}c`HggY<Yn9RE6fV&BrX!?)(Zzcm2k$jD7YL?_3DY_w9}B~yb%t_Y&xC-{#d#eE'
    b'=QTbT<Om^Pbcvk5-UotkA}nw|lL1B-_%jZHbB4Y(9U%gYE^+fXfSUq+Yd%5(7+rm`@gi&<p|34RC;+2N);x|bSB#e>!|SU|>npp~'
    b'*Z;5X%XTHnjV#~w8TsC7ZpP(X1_L41kpQ)-P?g=7#-RUw=%hKrgYMU9al+%4q(mt_?-F#{;bJtJo#UFwa)64e)FJeLT2xJ|o1{6m'
    b'GY~w-`dA8y<`})fQ=(xx^R$YkkZ6`Y<jk?1f#7-8M^i{N&!~Bf33}Uj2vwODrIPALGAT52{b9shUNq1ATjw$~t#n-y>P7R+w|SPJ'
    b'w{?e=hLY%Q-CHBUA5<dhMYGJm75(t=EbF5mUNp;m+s&{wEWq=ukADQwJPR#(+d*$@4k`E4o2htPZ);%w4h^O0ZIx>3O;MArw{<Z0'
    b'h6YnT)@7Djl&7a#Dh5IGEWq=ukADQwJPU8_W)Yrcef%SeW?6h|H;eEr>!Tl0G|S?f(fkM(9QE;!D4J)F96kfRtv{sfQHxSKbj!ZO'
    b'PU#UYKkB0&Q8druTk|ZzWk`MeBgr@^-<oF$E=KAjAW1aO(wp-v!Sk$-f+W#An{zw@<SQh2p7l|XB${XGt$2QVqs&irpOi#z8{c3Q'
    b'Rq#CX9npvq%rnz8%dwGbHZwtx@<g+l@3Hm1cs9D(%mhJ-6wPM7$JX28Iq3$<1lcN8G>~-33&o0ycB05CZ9YRnLJCe7_A7Q|_2Duw'
    b'BgzsnO+2N%6GTsB4k-sS5DC}o1z|=+(q&pcN_j8HE_6s?n1OOdgr#ANHiF0|)Sf(KlXyt!fq}@oUM)T_B5E(Q$X3xn?9PA`U+W?S'
    b'1LcyuQifoJ<X;Q=FKD+kV5z)W2>@eE>8}+e7$HH}BbNmu2{T{`vRTOtBbg?zl_nS=h1i2c%s^6v7A!_KD=A}yO6;{F1tTIEGcD7_'
    b'fO3)+EJ-#iugXG2$-;7lMJpt-O3RW4&W;AmQAriG?vnzz%0`}hvv!JWw;I&75JeVgw;GT)Ye8?;tOzh2SpGKmwLYt|>W1RY_QJ7F'
    b'<jX#I;vMA6I=BqZt=`vyV`SFTQJj%l*W4mX-nAg{VqNoM9puG2xEQV{<8+W0TO+}Bhe@10IA;T_)l8hoi*?P5b&wb9;Ig=$uG4{q'
    b'aa48~%^9wNeaPvyr&ozlB74O4lprk{v^XxT-q(Q9f>e35Ijbe{iP)9#tGhNN9xOEvmLLz7U=OyJ_(u5T4c{+D9wDjBq2i;l$ZqV~'
    b'@FJTuid)EkCD?zBtM|q7%Z!~xhU>X+o;zG2(Y298HVN$s@n1dczxKYR2dQxD*;lh?Qr8UP9XE9?NW9nOlZGsUd9QY*Yvw`kHE`@C'
    b')Lc*gO5`0VbZwBxCbm5}$R-}NNw0Q>&{)N?uZA*zYOF1kl~%9jr5E|Fk8B)F&fSB4t6ljENT$qVesFxGa*T0p%(Ux-t_>}+$?UlX'
    b'$a4*#=W18_Xb7Rz!%rjLZK^I&jhL_3svz=RL-Sn&<husYceUMJtby6C`u%1;^VORY+qDryHlg<9A)7?dCazmu0~CS%+E=p=1=t0h'
    b'y%O0Zwx<Ls3u@3N{cTr-=^X<1-?4=PE6+_UP3qc^_^+|~uMzTJBj~@{)lC;drxJMYns?#(zN_vqeicEABL6iu|20DXYXtpQySnK@'
    b'GH_;J&2gOHGW(k<>un#Ajw0_hJ|r9<?=^wmt6kl3B{2G0Jrb(57-c7}5u}=D*GpPR{MWR2(vVG1|Fys4N|65=iybuoXIZP(v>SEm'
    b'+8~ilY<qH$O;G=}zu`)7K0)FLqu~nw$XU6CM!Rbxifqy<Hy|%IfnKcZ?zk+JxnsCyfZ8pND!a`bqt~l8w8$oD7D|B>MHT49y6%R{'
    b'LL4rk%#nIST<1>JG}l~Bsk;^=LM(IEP<bQBA_Q7QuhfeDTYHXWU%t|g`MN`QEd-H8s6BbeA`!HR=>&fi6n(ALM}aHD9p@0#bysz#'
    b'Kf9Udvt^Umo-n0o4cf%6<doitz#2Z;#OBdgMy=i^R-#DF9&C9h$R@Avo{u%pc$$80{v?z3c{eG~b2Z@IOmIlp4yn|RynajqXL?TK'
    b'O@Jev;4rZ3sM_L3FC8UGw}~C-1eKsGIQZKaYN<DZzmn@lIq}+(g6+Gg*VfmK8cMi*?YdEmQgI*jZsnaIoA^Vn8#R=SE5B~kq9k11'
    b'l5jPYgsb5sT(c@_Ly~Y`yKa<HwarPm8cM>|a1yRrmCk7}{42k1)Iycq2O*pWNz3Sv>qeZcO@7@dr*WeNq1$&6xvfL^8cM)@<+@P|'
    b'b#-+smex?=yn%ziYDH*fK78FMr+Cu~vbXOdd0SsMYAF3ydfli+X}1pwISr-VYB=rIuKWcg?e?|nMmhCcSdhSd7x~-zx>18^x363`'
    b'YEjzll3>n4zN>`;zjpP$?!(uOa#}dMAc*@eVz~8nqlS`hU%PJ9qO{v3`J9FPR|}^vtf{=zhp!u@q;a<SuMYBG9h|<fCJeJ5zHZc_'
    b')Y}I+orY3xHJo~DSF~jA&Cu`Yx=~IlM+<tn@1m7kUpHzv@m7A_s71-QOX@lYQh@10t{X98x!0~6<&<-JK|c3gq;u=*Mhzw3zINTH'
    b'Maj2IVmpGoSTy<8ZBWI<4_`OR>FC0OnC`m>>DJec8ce>GUpHz|^6i82PD9DJ8cx1-8>Dycqt}gcqB^^vtotsiy7hIVhEi`|yKdB?'
    b'1l$K5o`w=|HJpI!R`h-0tq82-x=~7E=bHx`K&mw~b-}I3%g_j{;_+g*)U=)?tN)XRG<IK8<!LAZSHlUoZi9%>zcF`Q@$8w_u6VMw'
    b'C>o=<qXpUBcahxHneT@rcjMSvp$RFc;mB)<;$rvey~QEP-Pc5V8cM*`a00Gd-EhS>2oPp66XM-Q@xL@gf2S8jc;7{TSE*pkkpAxV'
    b'7y*^rc2)jmSG!IWd9bm0uo0xKLp|8IqOFVIu2YGg6I1ZiKg4l14N>ET1xem_k>gdHjLGp{+ldXYDw?BpC39s+j`uYIpN0}}HJpI!'
    b'R&nD5(;qD7PHdDAEanT*=Gg^--ggn_aRhltocCIkAaVwhV~Uk6o5UB$`81S(tKkG(S{2nPSpBz;uj%HS*q15wbW6WAQ2MQb({I;>'
    b'_zLu4ec96$M_rYjX)01B@)}a=eNEeEpafh4C*abmuug$`z>ToK{Hb{rsd#O6RUD*5MP#ZKk)hO!5wwY2Q7@*0W{zWWK-G;BEh-^f'
    b'2s=V0WM~2|t;*^&oJFwCznSApRzS43MQf%PRCtI@9B7litWLvG*m>qu4eG>Ewovb>h9rAiHgO9oJj5mew8@%4GQuaFIk&<WOT@C~'
    b'uFGJwsDw<n5;6^ykQvZ}rBzX#0W%5a`{3B*=?s@`yH(+`5tWdcCn7w=CKj|wSiLV+LgrfjKqc_9WzVtQ2r;7KG1H323{*U3VBa;a'
    b'=p5h4A*icIJq2oxu$k4YF{0wJhft(}ipLD>yC(ZSfu3Q?FFwz-dV(4qDU^UiYP~I+qy+&ULT83~uYN@uX(8`*dB$;kL##Lxr)1U-'
    b'sr9x9&CG)S4zUTrHi>W3=gpp)VcJN`clf^e`D@a<AhHN8=<g7VM9?B@!pLLF#{y?cyL$2+66<Z*BrXW>5JEEz+Qh5~&E6qEm<d-6'
    b'6KZ;nXxbsQ-WI8uUQpm6HgTX$db&slMPMV7iCSJ+EPJk@%*~!;#)-UF*SuE;d9M!iUi}7PWQ2Ad#nl7l+*GVlZ_aC`MjVpsZP_F&'
    b'Xz&nHGX>iuzD=X|$f!@ngP${C72jObkX~<#(rihBhgigd7NHdd8y0`HTs5irBwTa0=4{6}q}SWBiCvK3AvW=#O?t{mg2`v+N<UXt'
    b'+sJE-U#%r1@?amrl>~XP1bVQ3MH=Zr4>pvYq(&DlXVZo<3f*eG@*)qGng{D457xsTY+SvseIrLJv>VX*)~^=#+abN)7O|OGkl-OU'
    b'A=oDIZ4$jL4|XQBrY@_(h{PyMj}}CDh(%Bjc1;<Hc(9i5*!&|?pX*WTD4`+6-j+?`f(Q?xHN!mEup*5NkOy1ObGGc^)n~1Dex7R&'
    b'R7cMgL_Tb2K5T$|*Z}&lVRge5zzFOdK~h{}pzU16R)l<pBzs#naSJLu#3li>$(lS8$s$Oc1zRPqANx=Jie33^LFC1T=EVlci;bWc'
    b'8&<bmNG^|W8R@h*_xKij>~H>}$d8RrWO#^8ENGMdmMemOY>jeTzP+fCYRz&aX+;Z2BAeI+86IL258A}7DEk61PRe@C(E-DPPc;vW'
    b'xK>mTiT1Xv;unN?h*c736|zSV>e*Jkl$e!b_SmR?Z%DPbWs|fZ#6#%K3}}=7rYk|dtmBc9I7_N#sYRYCw4w%dB6>5kAjCs#La<HZ'
    b'+k|=#|K8a-f4=6{S1%>5?st;NpH0o5O^`pEKz}xDkVqyl(pJyLiR-6byBjrKlzN+NZ_6feL5YWuoT2_~T#=li`2?1w^->!zkv&_r'
    b'YQu_1&h&y553vdA%_jRksb1jQUtjj%Waqqu)cA2|NVm6T6SttnLu`V1vvGq&63r(Fd>7)&`Nx03Ahk`mw`GyAAjLyy-xO?-_%^AY'
    b';XGx{@rGKH;hO|jKRdO+lP!H(km4aWv7k+Q5=kVdr&h_T#%oeDVrvfDyf63fOCqb-_T(U|c+e_lg(4!VQ1dGk-&92Fo1m-iK0S)8'
    b';oDPytdT%#^c0c?ipN?$QAayh-8trcsf>iGYeS1{GSkr-h>q5PK5Xpb#}>-y37n&)xq@GD%(ZfNgl?1=5gn~*bhHMdqcxxh8@qcK'
    b'3uW~X^8(c<Qa$@6_UP-o^;Qoen^1f5kWC_J6Y5r1B&)}AzBF;wY~;}~M<GLJcPk>KHI0zgK>n)*{nyytcUdT_=aI8T%v5GL2UO1|'
    b'<E{;f|7x56Y9asCg8pmlZoDj%)w7j(Qu#ImpBrq~h8NkywI_mXg8Hwqo9jqkk7apqvc7R!TE254_D=edl0;Ss?FsQ=9qhx#ZnnEO'
    b's=8`Mj%J=(%Mn?>IuSdO59=0B8nOxM!=`SPb#GO5%`AO}d0(2Sc-IDrY+~D!gKUC%uxWLIM>2aX@5Hk}w&8ypj-!-Y<gS${vWjm{'
    b'0kTR0t)jbimf*TB%buI#h-~26WZijfB=Tcj^J59}V+r(QQ+MZOq1+zBxlNq&RA!B5%hd4_yEY`AEHzJ-AWxP+Pd075uLmP+q3yzo'
    b'Z(S=dj_btK?Pk``mQAQVdB`Raw2AH3Sc1gC6xW$s<~Fg7w?Xqt(?{~W$eX3+%@X9zdeECq-L02}GJLA<syII>F^5v*N~sd7?%I%e'
    b'v%Yz=9`a^A=*_0?&dWj>KGyn{9XpQ_&(^8)Cv|Ojkxg8CBFH8Iv`HV|@NaNz&Gp`at9U%uuBg>mOd^|v_JsJd2*b~|3`gPR>18-3'
    b'nT>}GhYQ+M`}Y4le)9kI(jCvz9QqLI9`h;Mo;~FeuT0Pb<q-{!%J^3ImYlS<F*K=p*Pp(=?%p$^l#(|9qV5plA^H^Q&_1Fzr2(So'
    b'+WUNCN{48MSY~xd+r#x4Pp?!`0G{Cx(xmt)!lZpX$%Fx(=)UoMpA_Gyf34Yqj-!V4W^wAY8zX9TfYw}f5b2Zt4CT{4rk-fH>M9V`'
    b'w9+Yg-ItCWxzTNo)~K-N`@mG=ef!8-hwY~JAo42rDe9_yY(oq~Y%Rp(uU2fTXcs-#n<}o}H=H48Wvj3Y2}0H%M8Oq4MZmR>Y#OSx'
    b'Y3N?6zDRtti>}q?5Jv_ASKbnDIALqM>9O_NK-i{3sKm_Ml%8J_iS1&m71<%S3B*>fcx$i|tKlW7x(>uAw#w2cn6>%51t4o+YSOeS'
    b'dHxU`+CH*6`T?>?7hCql+g-FXw-M)2Xs%v%<*Ov|p(3;%8<?D`FMIKyB6ZtG*6K7wmOy0fs!kBQ;c#uZnngbGyaNwUuz6vE)?)*c'
    b'Z0S`}`A5j<_K|gDhR8+`S+~j%e;wJ#NR~ad#NX%Ji8*6#ydG-}t;ZH73p1+(mk*Kb?PE*P4X{PJIAa^%>>_7vbA(*;jjiUJ-<GMn'
    b'kF1FbLe?EZ7HHolJo}O=a39&A!w^{qB1@|~BCLy^>!64$JRHZn{d~K+kF3)cLN**id1&D@>jB~6KCY3}5Z3_W+GlLV!?}~RWS1pq'
    b'Ep{;d-1F6*gURQHw2k}7rf7z-Vg(}m9FD=esJL#?w`vm0RTG<ow@21PzOjQz^r-8$`xN=)F0w{z8X}8Ep`ODrSVmOMe0XGr)vJ!k'
    b'N=Htz7DtWU?f64TG#yN(GN91h$JMwv#MQ&N#y2}SGYAE~n0yT6!0`*-$M=y<P~_Obw1&RBw^N^@0^P^fMm5A1jX|aE?oPc?>qvZ&'
    b'MP;*boGl=ULFErdR%3#x#rrEudpx1(KBlBcaYX{7PkkjNfdRH!U!nQ3(r|P_GjGi}Vr&ew4ig-Gie0z;r)XLCk@aqjEP=>A2Vt--'
    b'rj}Lf*j3cbd#{=8z>KlQ?(hhXKBcbX=~MKw``CuyhuB6C+vhM0mg~4xq2l<y=Zg?qk1TeF=V7wX=c`Nqwp{3!B)R*@CN+u~docQ>'
    b'yD$u%(zVX0h#XZ^0>9W`H+UYVELB~%=`&QnySQ5A%n(-x;`$tfK|1KUin$J7%bIk7lY+eHyki2i7JHa>Rd?NvpCT;YM^*<nL^goP'
    b'K8ImE$SYgfr(-+oRO1n2E%1tCh)`CWI)r#RfT0-y?eaddc}Ey#wkZ(V=P(T3#Yeh`nd8t8Zp$IER%s0(YY(B14xoU8fINC1S?AOc'
    b'Sqmcj9EQQVn0R5*JYyr@)JDD$7@vBqb`C<;A3}m1px}&%0(&1>3U-LBhmnnMc5!wjd<lkY&YK}#lda(HF3+C;;hGL1@{Vta!R^v`'
    b'@1q)&AEKH-R700Ut=`}sBd$Cl&K~!iDI=J#P9f)=2$L%Jx#RXzWaRtE<^_C!Y=q-aeg3$8<0M;CL=sng*cOcv%vf>;LY598RgZ5F'
    b'L+?_m@8g<=bvqG`K0OCvB9z`WSGY&cV{>H=*NU!^EHcK`2ZC^ohfu>uF!m%MhTlcjX=R7VVzDRF1z{qrK{NBbTjr(Ie5?yIi_Si>'
    b'Q6cA@1jnA9FD%m=nNI_H`+a2d+BQHofw3pk1!3?mdOkfR&Kh?dkt*k&F|x^N2w8UsO@BHl_Ov4D-^bPZG{n_`xIPDA5}fxmM~h8M'
    b'vvrMuWISV?3J$_G93nQ5pumhsYG5B(QhJDN0FiwT!X!Anw&ayjd@&hoE~LPF%B`XGcj^$)1P#&EibWIl@y$OfsKZkr!nP|&Q&6!X'
    b'F_)j>ZHF2Yb(-0^_YuxV9}r=Chya9!$ajST5c~LsU<LSE5MS4or6Jv%Q-TuT<!Qdj3tTxcjvhM~&>8Fx5wp+`k+4|IVjtn8wE$rc'
    b'BOKrE=sN5+|64KJ#<;@AdF?=q(;?Cv8Y)N@N^|TYOp25M;RGW59Hzm#sW~=fIQ`3)WoyoaE1Xqhgacu9ml~Ezu&b`yPYI3eBdlW_'
    b'BCNqEmDwoxx8N$xS_<t{6lRhL!O6(Qq(FS>5YZG36(@^DQ}z+I#tRT85aF<5JisDWv1K^&&~2rsYK~&>Vob^e5aW1=1dImjutgFu'
    b'`v^Nv0))}HRZjq*L58@<nHQR~krRj2iJ8&`7^56f1{US;UFQuH+!0CI>|^ZJ*qb(R1S@t9hXJ+p95bjoX5!VHY@&pjartc=h_E|E'
    b'phrVx%VL3^eT;+C0*ujUR_a_1tfN#0a;?%djYEn!(p7F4#wa^yK$OEFf<qcAVHOGw?PDCH5@3wQwd^XqW8lcvtN=Q5)Dzzd+F8F~'
    b'A7P3b<R4Op$R}y2kXb07w2QD;Itn<56o_yi-od*0$WAA|CadAv#I#zH{B#OBff(CE<e)TE(kzsN+Q(Rv7hr5bjQbD|*3HDM&yEWj'
    b'V?n*D;FOc`7~x0}MA#o9Zl$5(W|6qnKE5V70lpr_H@@A;b+)=^LM_9$O9FgT@*uwH5UDN=l{gEfy7m#yUa0`#1R~srcN`Sis`n16'
    b'1@A0>WhR?70$<DL#vzOyETN=VowuKp9@|HmhPT65M=Q#GkjH^RywFOdG$TGUp(K&F<xQ|4#&n2~nuZFWheB%m*aj5^*b;~>tq3iV'
    b'I>3513T<^xoQ{-Q&HZ?l_D*XM-FS#FoQ6uDg~D+A7)NIX7)KCezhd;n3AaLHZ>Ltt8@CB*dwhwo=rqAnUH#=LQU)y&x!XrK#ql0Y'
    b'U`)%d0y_lP1p3C8F{?U8W)75a@#aw+Kz!XHl6@L1h89Wo?IIks;4DmFM9Z#%Is~SmS&l;!7ob0m|B~B79}R){hC}2BHB=BSlpoy3'
    b'*9gwR1V^*_kPg8VTr**~pDR8&Z%efQVmbzTQ{o1ZQq)jcv`|WMA73jt2YWb{)rWIDn2e?wW6l2s_MYnyA0r%8LOHeVA;ORvDv%Zm'
    b'L+&G-*E|8jSR~7>!Z{vFMvI)-?>Hfi_=;UK1E>?6gF_w`AjbX>p-T;wN{fXq_fgJ6T!6BNQI2nSbS{0hT%evB&4iviKE~Jv4`Q4S'
    b'k?qt_(X>#ub06WTk^tcZBHV{`!rPUEf$ytQW8s!WIs$>Ycma-PrB&DMr$k8i5l(KbZ4tm&mRkjMux=_|ljrrB_~_u+?^1%S_~5~8'
    b'yZ{SBs#WLx=R{R^QI0B-0A&JE?gKk$z4%<9Gn3F*z9~*$Nj~%#honJ_;~^5U8Y-$5NyP5sYm5`%8$o>CN~{Gdq@0Jb;_P@gb6Y)V'
    b'!uIh^2J@&REP2;onno~%Ng#N;kFfRQs8$4{T5c8EiJ&g&Ono|&wb_;>U+WFWagV5c05Nul2>5EK%vvbmyN|I;Nr15fG48`VXf-)8'
    b'k-XyM2HnUE+;(z!k8o}YL^vEGN35Z8>lfsR_fgI+n*ikiqTC00B3NkYx%y#Vr-^mLr7YcfoH|f-N*yAutfA6tp}6us!XX5K@{|G*'
    b'?t?r?H*Hg%@~i}?nuD2m)gGUlqKl}qm_0-+T0>>nLb2$5jFTn-#%P4A5Avipqz?mAE+!7rYGwqGRGLO_G>EW2MEY7o<=8^$>s^GC'
    b'Oh3-U2*-oEY51Z=aVDqZJH>iUK4t=lff9&uI!H(wt2_t9q<f5Y(gKXp_*Pn}1imAMIL}>M=Ct86lq9|tV~UXCm;&Qly|A=_O0ofQ'
    b'=^kHe#(HuJjBc$(^AyaNr8yYy*}+VF^HlzSh;PbX35YKpA~bEFf^0}^x<}Y~FF+VQ>GaZh3d+~wYD2yX4;&1LZOx8?b8*rTUrXhe'
    b'J3@BaKqc9r@N|!|S5AO(gwM0;?T$VQ<HLLo<4SS*x{RmC*g{%l29gBdlAktEQ8pw%-6I@^IeB<DdpSL{o0g>qOiMcq%&o;rIAeqz'
    b'X%Jy|hzzv>tIr`J>K@}b%*?|(+6(Jp9rev~Gc1#+I2dnAC?E>rTZv)<F%AdGQEM=B>t#XeXM}@NLp^o8o4v%I0jtjgCp*-&+OpV0'
    b';=CS7J#h*UD}aH7!nb9q4HVk~gsFRkHAR8;wgM5R&gC$0?iMxwS@Cvc8r|-g6Cg#16Tm=%;oI`m28wJ!0@XdnCQ0<wEr_x2Tn?<r'
    b'z7_T{X~|5N9cLkm5ypA3QWnJ6A0$+5pxiA;s=CKGPk8~x9>zGn-O>5@Ph6K)%eCq(b`pO&FIG;22&Y5jstr_<4GC8F_)>5Jd=rRo'
    b'AKtN0<`yUXm$~eidWaecQ5bW;=cOuOku3`beR|ny0~KUL!qq*(L7O4M7LIN80UitAW%z<+;_!}d#U3S+IY!uN4<by52v{4aBpZ^j'
    b'?hziVbmQHmRd~n3wD*RK0YbYY4s*8c7+)d>;u{Z<u{KaaHY8--<C|g>;EQ$BuR=R`H)p22#Il-}!-HiH86)fywhKErsujDgJ22ey'
    b'vY>T`u-0bmNu%BLtI!V8&3P+|{8WAEx_ngzKRZS^ngk;34iUCCP)Rl@ZQWyRyc1yTK#cp)4${$O!h_>(TTW39l~inuaq<DgI2<By'
    b'ZJ?5DNaDIj*eNSOIDiQEp&bXZYt7Nh#2h`2)q!hj%P<chFIEbRc@Qk=*I%F#$gcIW;B}8Mxp8C~?WSLacChMm&#q)_2+yg+<Jqf?'
    b'vmmzi5W#B$6=Z{w*FCyEBmue>M7Iy>5J(?ZQ&}A6Y8jT@WajBH!WKLU6D;m$Rvi!DBYfTC8+8=m>tTH3f!(ZkNt$n!JoDEIsvq(q'
    b'rP1{{9U^~iprUL@0J}#xkryDGK!p2{j)x>0=V}LPssEnWXOZe%UZx0JqdhG5XICA!-y?+G;cHYH`_O1N{VJg2;bKd}a$&wXk<>P&'
    b'B#2k)0CC0}NTPg85Zgcn*^nf5kFl{vfH8p>_dy*G6<bDjIdmJ=sZ~DIyxQ@-l1|`h*n^=Sy}CB_ungdf;@CaLHYfqcXhf?I>v*Wx'
    b'GI0``se~DPfbe{NlEf@?Lzu4>z)+7~U77|cq6LU#_Xv|3`&t2xX!T*800!>n<tjAYL(4}*w@q!)BaGFk8A!Z*ODfwy<=B8&c8{-j'
    b'UVtwe&FVus0a8D#u}RCpchll1HRnS~^q2Bd<s67`I7BwvKn2;5aCVPzh*p3x*3GaA>IA6R(sD8jaUkAsJ+W<6>LgjIUBrCq2*<Sg'
    b'i_`cP%hn4b+C9q2jAL48H^VBtgVvr0b}DC*sc2_THY>UxHr}8J+e5^(4OEg1$!T{8TSZBLumy4H!#feyLR3tg?po>2yiN;daPS($'
    b'*B>IOZJ=UoNL0JWSEnGr*TeY61G_nIN3+6~VbNc~3`VQdA}kTuUz{eGc<M!Q?H*w($ihRr8CKyPtmfQsusv~%iv_IsrpgL@EsNHt'
    b'C0HU*uexr(M`pW6*oCpLg?2Nnf;(6@6W1$g&esZDhUaHCQ$h67qV;JB76~+~&in5X-0m^<S_?2H5aT|$gLTukG=IZP(~grLScz$j'
    b'Fj}3KV39z(>U#PPx$Pd`;F18}2;$p^b`q$Bs5pz3xWqE>&~}_vJNC6KR-I-c8T2i|Z3`7+1A^N<!ZD7b9(X5vF+i-7rpY=+j$wLc'
    b'+?p3F0loy?K3GTweM@fJLZ#S{+;)esQ^pDqcJLY2AJR?BNu-wVGZkN@)iN!KH*K>&4PqP)5!|*=AvPqq-D9kW9C>&*dnrH*)|(qU'
    b'>(|#$2rOGt_hBVrP|L3Z<>FaL3Vlm*+d`$-faG?Muo*Js;hpS-0I^Qib=owUi`X*aYb;ZZs}J*H1>HVaNC<sPaN9y<*pT3Mk8oc9'
    b'1PEi@?1ca=SZy9!@+h%iFf--F8VVRAtfAWn3kjib32s}c3>y^O?lB(Mrr{m!#Q?F6KJ=GnArn^+HY{&4&WWEs8$>uABDZa!GHgh0'
    b'yT><ZE5J8_`0CExFo&?lt46zAyE)#4or9EWEhK}!CAMv$B5Y7>yT>@v*w;ck+6w_<9o3w>Q)h1A14KPO)J&tXH|>Z5h%p@^wr!yz'
    b'Y)EXoM>r)VK$t*;ZRc<pFfA=G5nyaN9`(Y-J?<#?5%!5dgySJ%+ZHOr2F12Jj7gg)z&L^!_rV<l3O**z6bYOhZaJ|uidX<#{xJw)'
    b'3yTDruHzPpY5`K)J-)_=A--rg<0`mgLGrMg3T_&Sg<&e*Amf_OOI1)H!tM~UZ3~rQLt@)K!cLI@VFx1IhjuKKujRPx&N5kR;E;}H'
    b'CPXW`MI@~vh;leYaN9z~*r4Eck25(dz&U_8_u(C^qcyf=+w~~%A(1$Qt3(k@G7iJp!IFWl>%If)5MP$u?osy93{ghA8CO9b2gbMR'
    b'-IC)1`NYSGIk6=OB3#)OMKQLANN-!HBpa08?op0L2~b93Tz#O&LHt^pLjh``6W}<MSN-g<Z%t$Zh_XLKeA_~0*?{<Vk8q+SK-j|w'
    b'$G1Ca7U_n%@zsVV3`r86y!>h2g9xWX1h_3!mJJDTcNlw>yZ~b~%GHN@2&zdmEH;=p0x}QmdR`vKxF{;@bWC9A$F8nY31p6cQGUBe'
    b'H?Ms|bkR<xRgj0kip0P{yqbGiPs+0lWE7l@DLDh;ONYpBTc|J_kl*g{wLuH;B@o{}#6yrA%2MEBUamB=rv=eXqE}IY_{Kxzw=Gnb'
    b'4asl!2#+h(@NTA6h=-u8EyMnlV%niOGfy`^I|x>3Z#3pjdsr~Azex2E^%Nw*-Qzs2Si?J-R)HQ5Ca49DZK)Q$WERso%X5sfB@|_M'
    b'hy=HV%CjK}?jGY1Nr15fG48`W9!^s8Ob(Zr$v(6?RMBefQUDPShe&W+s5l#v;O-Glg8V$Rn`sr`@lbp#Fomb)oUPbO<O5%v2EnP='
    b'=ivpR9AL@7{yH^)%7}mrcZYLOf*d`xqiGf72~hE+=2%B$zAeQ$w^b)VupftjB5V(l;I?py_RA97J-$XM0lpT*w-4_GP!}<@Y<bVi'
    b'R&_yYC}4aS;gdEX!u}8uZVMG?Ln7Qg!g*c@5cV*_@$GKvR@5`oALz#M5$()JKhEI_iWG=)Iz))uLIv8O5O<HW3toV80&(ucJQ2>~'
    b'3jCkt99~Y8s`*D_j5Syj5y9Y(TV1L~SW4qXA?_Ywug6|>gkxNNpeI5(T#5&C&AjxS{NPv@qLM)hP_|H2gg!)s+kB4zcaLt2Zm4aF'
    b'A=?umy!t6|LC-q78*@D?r>%_<rG#W(x<f>_>AM8CJ4~Y*YCa$x)GHxCdZSpnW?e?+G&PTFmNBN7u2wiiWIKM3z;=(Q9x@LH7}5Av'
    b'_Z(;J%>oCO*$&%DSAu9Hg4SJikgT@;E>Z0sSL4%g^;ICU&p{gvopFgN(JiNcYtG1WER`<dgbxW~SJLn)H+3C%-y^5pV>{-9$GWIj'
    b'LVp@O-+GQb&Jt3IYtL#@={SNBwGI%n{tzi`4O1+?D5TvZOT+3jtc!Xj@P~9U@;y<@edYu+$0b;0Mvt*I(5Y6#Vqt3$?QfFM?$Pyv'
    b'H93Lkx|N1B;uTl!hB>;dd9U>xsT!}y*&q&7ygNoZ+kTI5c8_cnD0CPY+4yD`4R0@&E4*t|InHEqBDKm$I)Lo&$4F-T?-9)Ikxf>@'
    b'{Ei{J=6%N!QR=10e9dY2#(+e1qS2EA+0TxV$xh!RlHK8&l$UT9Vz~MhF%*8K>6suoF%wqgTZi#|eGG5~@DcLZnDiqcj@=`h+ZR;-'
    b'V#tP7=^T=dP<3Qg>#UmdZpN4<O<=z35rWtjOiXxL4!g&6%u{IL$WvTpQlYExTq{@=Y7^6qNKUdzIrPT%2oY=xg=YW>>>gL=C3kr!'
    b'uJO$-Zb`>P_KR!b#dv>BIs_<AtPYXBb}&!QOTyPZu3qV3oEVKhJqKa18lt5*?ySy4Ed^hqIhlPe1>tHBk-T<LU<MGp?vc$q)(}}N'
    b'_SDPqxi|Qpqn(*+LrWpCB9_VIAf-A7N1kHW>F_-=*FCP$`ys9##PvA<<KEIQGkkc{WjU(HIw!i_Nd#p@IXLc=x;s1d9rD&au4%|v'
    b'=D?U!FTh7oVC}g$S@Hdj;}TZdKFsyV2B<QdU_r0`veJH!u=O*xQDut_uq80+)JyNZS0Ch`7|SAeQNjqDB2*tlu#A`Ly6wM5(7H!<'
    b'tm#Z()TtNU!@HRH;%e3?3#_paMU`JEL8~#r;$6DycKRL}>mFG<)Knla?$k@|5g2!Rd0Bc!HZM!iYV2XruIDRD50b#VEMMItn_p&t'
    b'tOw&xy}%yQ#TsWaY_OSq!LcM8|9gzBaT>zb9U@(g$uqtrT-~GUy&a<JKvbWDFnDp3V&1X&$X<y9N@>%0CC*C{v=Vz*aNc#@j^80y'
    b'-Q$`M@Izb!jB9+egKqY(n-a#X5~)~u&Pb3YXeAD?(ERgNWq3<@>;<9f9@}JSnA4^}Y@fq0;VlN6z!62oaf-PLM6eEf$S)4C$UJr3'
    b'cHbdT-QlVg#UZX}?CCiS6QI;C&-$K@GbSwWt;8oE+NOT!vBj#l0xU4^yRL`t5~uF*)kDV50LP%7gE0Z5<+04h965Pfvu~`o6Zd*#'
    b'6BIKJu(15|btO{b0!mW%$Xeru$YN2bUM?@bA*JRUomOC)tyvOcc!QT0Cul{Ea15%?9=G2kMcpIohHG*JV^C(5L5?PO%_&`;^_VRe'
    b'A;xWz+8$XAt;Z3LLB+1y{(B^-dt@o;A+iJ_`y7lxyEqg26mOW10+H|Eon+2h$Uly73@UZqPTwUy-D4Yu>v065P`xZ(ge23J7tnJ$'
    b'U}8Zh0l#BjmY_IAf+e<|uPzhBMgvMt_t?haik!eWR4<5^z)+j#a9d>Q9n<#PQfoOzmx6`Rb%%&e<5G$*N=^63reVw?fw8Dw2rq$j'
    b'(zE0+aYaDls8slh5WYt?K*~c27S%Fcx8rw6On0~%ZTt||0OK0p?4aXiY36aXO$=ntNEPg~`Io^uJave?w1(spA$jQ@T{B#d(QfLM'
    b'_}x3*d|s3FoOJY6aZ8VI3I;^j9wINTLHR^LUb;uvCNDtPf(ZMrG);kdQFH7f@U~MkwbWOePlvD3T7mfbL&T*uB%KI~OZNzqbpnJv'
    b'h;ZmC^VA!p(T3&p{H$^_$0ElF8y7%?(;?E*8Y)SKq@{a&eXs(2(FoOZs0Quk_8M)O8BB62GFWw9y^1<QTv|hg$)LD&k8vETq@x|x'
    b'EAcz5qlWKs>p{UZ(iOc;ZP%llKLkXV4iT2tP;oLOEZt+9NC~h-qg83eci`X5OjgWCWSJ7pNOoXP0mL^RA}g(-@?=m}x<lBi7zGGp'
    b'F)O<&|JQKM-t!9WIebvFl?51wgssp9j$FmA>sX;OBrDxxoIiJnu>oUOz3d&<(T7ZU4XCR!xE1HNT1j1I{%C7JjNKu^(i$pRhJ>Yi'
    b'gst}igdK>m>6{G%5oHCwEvh^Snw5s;L{FJ7onJ(O7>7for8QW-3`k4&7?W}Wj022ue7l?V0O(jKOLL{B;e;|T(`L<cK_!rVNF5?A'
    b't)W6@Kw7#-*gGTOA5tK~eOL$YWX-UeE3IdeSrSDovsogDu02FpT0<qxkg#-*ZwN_%uLbe#!#WnqwK9#6Cp4yA$6>sZ%`ryUMFJ7_'
    b'hsa86sJI!DmF^KvItUQ<Ai{lE$3iJ(mCvLmrBrfg&zq3_iVVC**c+4|E*&B(t)Vh!NLIQ-*eN0b!U;sU59>Hs1dUj0*K?h&;fN)P'
    b'ZXIm!8ba8?((rE8b^9Hn(mlR9jU$#0jAq$YV8?;1Q=F*AY#5RK=fv0G<C}gPQv&g&Lqw%DRQ3#sO7{p`s{{xWh;Ud@S$ZJ5F7RQ&'
    b'amiGb;;11!SGTGm#x7d}#5f)zE3KgtXjoRd$9c?wf_7D}<nGX}DlWfJ%#UFfRf1LTPk^%y9>SSmf%yLFl%S9gC@bCL?9~`&f}>k~'
    b'h=;)3teJ(ka->Hl(A0DB>lkIL2}Ic)A}g(-(r8dty2m&;3C37_%dJ8@1aeh*c0fF*DLJ0mPNKP+7c8<M!r>4}X$_S~gObuc!Z8K`'
    b'!U0A&9?;R5e!z0k>nw>z?N(xZc5;*y$iS=)k(Jg^xily%-Jwj%NO+hPh;kq3K{^^)po7{`u~zI;J4gsH4km#Z+e2ifHB>we$V&J4'
    b'YEJ@uEr@R)=0Q4XIUL*6UfHEgEFCV;fy;}PM_JVUA;QucDx!vjrF(>}G6IA>h;Sd~@ox~u&(~+VWx-qat;hM&q!fV&r$eNrHB?Fs'
    b'NlW(#JEsH)ClKL2%!70@H65B72$+@DXAxQwcw3|$=4}O7ILoZMZof}jx<{G9*rN_$oXf3(Jy`wt9NdX~ftoloPoQ)W$wUp}ONU5G'
    b'YpAFil$7q#4O)UOf#~*Oo&bmPX6k}C6Fu>2t+vH@dW@a+Aja_!Noft0S3{E0J;E7d0m2bP*so+;60k}uPBb+9{3yB`N41Cu%h-yr'
    b'{9S*68lk8bC??(Go6^{mj$l;FtwK9kSLZA|!<?Zrt26PHnw@w1eWZO%Akyv-IcW_QTmy2_9mZZ;3C3tts}JrVopddicD^U}O!TF='
    b'_+xw;rf5)n!y$6g8Y;Sm<fMCqO)vt41B`HdyPI<nKwx(=aF{l7rFc0ejxkQ)i8#TM@cmV40wv)gLFpc6r<Fi~3XN;^!JYTIS~YE0'
    b'_G7M7`+8&QkoH=65NUgeq_l>Lu^~z69%Uj4%2;%3EtQ9Lv&JeF=YLcevm6N<$M@Lx^2VVU`$I&fHB^`li%R!6dqGV^0%KgX3iKdd'
    b'wfsqn_hr@Gky*e=pivdGfe6Go9V9WWKta8iWu|+Kqmf{oK#a{wHBdnbiS;ZjK#~lm52#@IJhkeg{gk-$qK);Em_N^7Ow8X`<}&xG'
    b'J=wWs?{llSy!<<#ruUlKpT0Vc9n+6VIz*b;K&8t<dFDkML1YtZPad*KJVeykK;^z-S>x8qRw?k7RbqQefK@ascxE~&I}KC*3<ZG~'
    b'ZCHU#a-Z6hfo$Rq5z;kKVX0V3chQO$S;e&{f~*n_5}-wjF@+Mei#C$TCZRn=z$ONks_La%4M-O(5N}<yVFWfYizf})#2zGiYTyij'
    b'f$Zs`1rk}rwkHQ!#2+LVYG4N5p<w8ujVQ8-Z%+ZTNjgMm(?I29L#fThr)!Zl5<lg)0jyzRA2zO3uI*<;Di<wCJXqU2SPOZu7WQD{'
    b'N)+3FO5SnNMiAMA+LMQD5)TnZG*EeuP#Uqd;Y9wcZT_o;{8tAHr>JhGBPB5+QNcwE67SVD@6|!xtAj;HwCz8MJ|)MuXv2$a;@T5I'
    b'HVKCa*%_$ZLM&ysXeEiP6512uy%H>SVY)Szz<gYR2;8C#iT6s2Ck@%e9wMG*pk#ibeA=Q764}JICkNTYA0j(uHq+m?-naUe1bGg)'
    b'NE+GxlhWtJv|1}(v`<poCkfgoae*=4t$-eswik#|E!vRml)mkh9@;72k>`rtC(-AGoEEKkkyTuKBFHM?5CJ3u$y*5}kQQwukxfE-'
    b'LUu}A6e@NrAf|jJmJeFABiSv(;z>hxv4@E67*ID#AiJ|@fkYOu?a4tF@rQ`jm^ajxhH^EFHloNTzC8uVCg~8F7XwN72!&o2ZD^5A'
    b'=7>*(B0jkEO@A8|L6!-DM9QKKNz5m<m`{W}H(WHPzl(}*&~WZbi!53QB8yOa@{mR1A#xlB5?c`pa<n#*$dirDlZ}uki%XRB_fWV<'
    b'$xzB-(T2p6P0f={kSF_&xJQp6eM$ym(S{e<#I+}aY!VI;PB4%(hEO<R(MA&4B($g3{aE{kn8fo<l!e43L{bBb7RDZI=}~*qkVWhv'
    b')ch6}Ul>yJFIpgxMQnR=kVX6<WcC&kD-e>|FWQJAoA~w=Ae*E^$lonU@IN4bUwpb2StIe227Fih1{Hql(9`g3<$x}I(Sj3LM6>5w'
    b'-UzY?9YQZ|L7sdOz4)SyAhHRyClA>q9zw@$A<A_j9d~QP2z=Mlr}mTpo8T1XrdwMPigGc5^`aFku!>>twY(K%6?X{bvxR8A#gxyB'
    b'R=mh6u00WCm2e16vIU8-1vJTv7Lv#!p*<nqD^48kx>eRfQCJbN@S+Wg|7sUc8nTH!go@XKoYEpH-bEWEvWaa^4zh_qguK>*^u!|a'
    b'+C>{tWE0<>0%VhP2;r-Rd5Z;vuZuRc$R@KN>mWZCC&BGcAr2BC7gD4yT9Np&uKBVK@?~-2*nVUq#Ia&R(M2mkWEE;p9<oY2gnrXP'
    b'G^;}T&DI8qyjj=0SqFKu1d}(YZk;7C_ijj6xoAP+$x`!V3G!s$A@GddC(-BV9T%;5kyTuKBFHM?5IRH)<@N~a5EpGEkxfE-LVQ`A'
    b'BGPoLERxwHq!3)RA@OCGPa3j`J%n`6LYX~6(!E6+B(jNZPY$w)KZK^vLU}zxnz}_BQDhU}o&sc(bO@=N1@n3aq;88(*CK1oUTlE8'
    b'Se)XnM=wB`1R@f&MH><yHZ&hLKt3!^4A<XtA^AK*+OWl^2az?XJ$c9)@eq<N3uW@WK(f`^i6Z|sH2*a~{wq#C7FX|UK1EEmXhY(`'
    b'#^%9B$b&`5x*oQeglJuPpYlm2jW{gQQ1uZbc-VTSN~@4YJQSW@VmJ3b+f(_H+g*{cCw~pOQE&3=l=*6|HvdfiF3nzm&)>=aqY0BR'
    b'{a${}+=0o@4*5Cd-=5~Y%g;I}{*Bx8?~o>Tn`x&|CvP(T_uTY3e}DSgX8Q}GmLo{I%;yNY+9({2bIz7|d3?J==&R_H)K%QZ_*_=c'
    b'WUrsc!Xe~N@pHsZ+`{-2R!?BBpT0DB_F5Ak>Ce#~Eo4lGv!VU10bAHZ2!b?p;(DS7T1Z=rdu;h{2lUt<vYnJ$@w^64t-Ad8V;^wy'
    b'I?SzHp4Q$E?gx8&ZOUhrFV%OqHnBhU<yX5hr1rM&U5`eN??z61^V7T;GPk9??u{7w-tCk-v{PgRjEm_truxNjq;5F=QM1R>*Zi0}'
    b'Q~!^eFCha7THOCrSlsGKf<|C*`lqnCRrx*4!{Yq(zvtih@$2d5U#B;}{om7n{QCFX@BjYSzn%Va{^ggSzyJL0^y|N0{{FYW+<*D)'
    b'KTbdY{MXyBKTkjYv;gi$`O@?=fByBq^M}kJ{y5!#-hNwrA%E%o-#>4^=P&7y)PkD%$M1hV8S>K`gm6!{`#qe@G?^Xc{r0YdyWY}S'
    b'#dEw|F76WT<#zM_bn!an-S2#%nEWLVZo1HqKXs$($N83D{r1IsP*}>XEZ*a$@ApKv`_-9SK3`mGm?OW3a_1XGe?8r^gXERFs9TH|'
    b'ofoC^m6E^3>p5em*Y9z={_W?~=KmTFcNbl9n(odJ<)@2t)3ejgy0as9n}p2jdYDn2#>8}-x*KCI`70)`gnC*Dvy(vc*MiL>=90%)'
    b'^!MUQ%s-poG><Cl%T<H9`sw#f9f{M=)OA?=$M|dhL_4*SKWqBrYyI3QPE}U!{I&d@dp;VTxRvYtPWj)<_sVWd{{8zj2;k4kvtrAZ'
    b'<nmXH3od_YX~{4Zw0OF6JJX(W&i~y*$n*J{Tg>ogTgUtyrl+s0DErNqY-^Slm{x(jgkCbf*N4T6+xZo)%QtwoZLv~z5GR{?qv&3o'
    b'$ULU%NTB=Drukn_pG?#7K7V%ptvbSJu?uH+)t(l;EdQh8qUKLY(;AtdCTh*Ro`qO?ls$}Ty~|%&BB}Dozqo0)SLMC4zg2o4@;FmZ'
    b'<Nf;d9=R`5=pp}I+~DcW^NM+^Z}NDvr{5{<O(P;qRyF*UnDL}At-PK;wf_4uc`3~qSG8AV{NKtN?TZyBYuxHO?yu7dKZiY}f2K%O'
    b'YqJ~%N?-DBkw@6{xp5l5d8`wuGP>{cxHlyXQ89mfLOm8d|91YJYhGh+`S&u=WXV1M?xLTIx36#3Tkr|@`6qp`#5C7#eu}N-w_`k~'
    b'T~7P!#^_qEM^jtZpeic!NS){Yy1nP`m-#)7wp7N<)9C6(mCCK&vz_YLx|f!9@jdcxQU0|YanonzzK3ZHo6Zuc9^LGzjDBU#<?k{>'
    b'vkgvV2IhIP8h@$I$sGs8g)h}fcKm?+Tdy8dL@Sdo^Et1`CFD1)8Kzk5Jdd;Dk(c>h53-^iE=_CXjtz8FyYdc4zB--Jjh3$KZajga'
    b'm9-y1rMztJ&~k?~bu6x4vmevT-&xGu#adct&eTqr)@NU4TU`P3EXi%#bDckBK0Rjfby@?bRc9LOWhM3XOg9_8?u~o6r+tC(ca2lJ'
    b'GELqaZy2guhQ2h_qRYPiem<&Rr)4WYh3Tj3B06on^)t%WpvopXjl=6!=buMQJ{NpqwCt?A#VjT4RCb-IBMW1F-uD^5{ka%>0pJqU'
    b'=ZX33&(z;=b!W5FDeK@jTMQMN_LNxOie~8Z9yNJdbx2G@X5*d0Rs2?__tj>fvG`{XuXz*EZmIi_w@KH7ZM^J#TYK6%H?2^qt~c|9'
    b'Em5U&nYgzyfgjgY_db#|{alz*sPd{;NF(oaG^(7;t7WFK7s}4xEFA3Nqr5w1g*bUn#qQa2Dn2#UcBh_CDJ;vM^!MtYJQkhDPfk(P'
    b'kG<(X>&!fOj(!wt8&va@U4D~kO)zD4ch1Z9%CQ$X^k2&f@9jY`9^$c-tBty*Ok-r)E?rx<LYVx766czHcXQ2a$&+hV$IrCtl(l8*'
    b'ueDc^XL%`G`V@7WkiF!M`}*YG?FavS*q7-2uCBi4lfG(#rx8G!^dB(-o;?sL{$0Fhv+F?YXD~|gB>D6x8JlAoBi|X;`f6kyVczEv'
    b'Xx&?WFh^9XVXe76nNrzni3wuf?IYUKKE0dHkGMjOf}PO_ZMbelT3TF7RbQl>vu?#dD2JQP;iG`Qs^?hY6fxOYywt{Nv&PW&qtE;E'
    b'D<&&G{r|CG8(lwt4e`Guc%zw_C%ivoZ=mXN?U|OL3%esJ?3wvFT6k34d)(g9(a@4kH~E6@wa*#9X&oGODd$^wu&wFhclpz0t9W30'
    b'pPUaqzrEm3&u0vKU3}Jj?zogYhBi@_Kl3z!b`X<{!?uoxw{O5gS@**sH(+6Zf7ly~o+En2`N;j-8*lT^zB`uY&v|8>l=J%ni>FcW'
    b'jM5)4ruL$klwDNh@MU8>Gy?eI{I26W7F)cE)UH)uK&NbG<u1$Q_bvITb>19-%Sbi)U%{4N+Gv04o+OzhX(CS<9~-$KQ})P|GxCqq'
    b'&%gcGO`aBFvzO#H(=k+-taY-Kk9XO7zFsc(y9wuP#nU}ISoe^EvNq<v>kwne8?(M%PM4F;pxkcGzLpj;r6c<7^c0%b$cv6iUn!8g'
    b'D6R6D^X~8Itki|H)mMAIL}$~Pu2)5uiw-_1cd<GTh}%19A;L>yK3bIaE@cR=f`9XOO7<x`<HggQ+@BHvodToPxw5Lc>$ZHtJYYkA'
    b'j4>0}?4`6^F8+5Hzm(uf2KCc^S3jR8)YQ*IoZ&745IAjRaVa0Y*>hvwT$+~cOnKaw&3Ag)iCZmW&!6`7f@aEsX1-kXpFZc6<v&l|'
    b'mq+FYY+D1(my&wIksbcd!(ywSDfJd#+iI}*Pd$Gtr1Ef-w`Ss%XQJCZ_3~-c-0A_#+`j8z_RoJH`}Q?p|0wr|uL!TtdvL_k-iZDD'
    b';px-3FOFRhre7Yxo`2`%!`LTB!ftwraS=I~CGEY~d0xB7Pk!{zUw--f@BjXPZvVLbcKUhy%ly-qU;gp)w_pA)_oz*JI%O_AS&DgM'
    b'IN$RhI^BG_U-k7I^Vja-8r&r>u{I@bZ*;xro4>_uKo@n)p0_(+W4P%TJ?i`c+wbA7H*N0sb9S;cnX9{;uRf%7KVNRQyVG=YC+98~'
    b'bH5s|(rqfwcHwqQ`IYitxBELD^&+t;*5tlC>gS!Oo3ql3#qkByeqx`368qFkiGBH<qr2y~vs0ocuO??((?4waE=|dxwMWyAE${!d'
    b'T5@9g_GN!8Gm#Utzg`EXIyi|nt0z9yV{)sTH=vU@Fu6eUrAqK2uKryrD5tlYN`|_=-ShL^xuw09_oXG3LT%l_F2A#N15nNpf~%hL'
    b'lU5ieIUo_gwC9dY$1k5)YiMmv8JzA3%~bYYcBt~ssidYn62nVcOSL86vQ&%TpGH#gT*`N-r0kSZnNl_R*mIxnR_8NeNe8Y8)tp3e'
    b'+ut3+*9TW*TD?)hk&d5k-(CfgJ~e&!HtO)^IcIeV)qgGf(hE;26u3he_#H%1exbSb3hg*pvY0q$Y0>;;p3r$LQeH~^G+L)T|Gc<e'
    b'T%u`ln-;yx@ao+hlm1gZZ^>(ybhi9z)4HFhQ9Y0JFWo$Ly||U#yo(k5gdIe%d`z#WcYH^O4;%%L(AXf%^(re#7s#jiL{l=FxDaW7'
    b'M%mL`B*{D?rE_0#o7AMusVJDPTcs<dB;o7*KFy<|{j8{bVe8ab_N7!(1{Jj)xu@Ixx!7rS6Th{qU7wRsxx6Kn*yg?Xua}w}YMxGr'
    b'a~adRcuCT?&GMedex5D$wKeJdXmg21H%Z#3@qARfXYj>1GUqyy@~0SJ;??uy`FSePw5hxP-NW@UGN$+A46H@FPv>tJCQqhZ6VJWN'
    b'pYSvy3yw9xb2{NxWGnhpf!1XzZC@4+J@>oLpY1m7qwr|T(MqF=^86FX8F<RUPJ%P=_;@Qh4RcAd{Ca6BRr%@=dUx@fmy4;WFuQ>2'
    b'db??_)a4dc_AWBSR-Mm=vhQNzDa8}rV)7x+&vQsVzIGVS@9{;|u|9<<1$~+_F&}yT*@ZA&;^)Tims56ZtkN!z*-LhzuUg;oPh`-q'
    b'O55}Gd^N{jFPSp%yFIAiHRjCje}R0mK`wNl6vaFGzm9E21x2Ob_>_Ij!HpT)&FjDX`q$I%x8Gl&3Gi`Q=eU?CdBeZt^Nuz*m)E>_'
    b'_2;us>SoXCo{wLrTcrHETIC&(F8Pb;e!hj%EhtCVm`^(CMVbJgKW>{Q;G}LL?{s;YNS1EtnkV7J`;)g3f1}fxrY$4hjn3=$DQ^-N'
    b'WAo9*g!|3e`(0m;n6ULur5uEoQQh5=E<S+L#_tJBh(<+vHhL_(<(TBbtpieEcBHb?=gxP2&F<|`TKlBW?y)E}r0vJd>QrMYmtyCs'
    b'0EyqNaAi$@8}>&YUfN}|A2;ILLB5$*a9{M`+>?ye;JIgL{=JuY8YRz>_P0-<+m<jROJp!VZV5B8gbDHEmavD9Z&%0lA27Zj&cgQh'
    b'=>vVG&-JzQ@~1%BzGt84YvzDIc<Hi_?(U8F+(EIs^0fo<r}@{*r1|mN?dR!l|F~WMa?U@{oPZyHy`8Ql{p_MI+0(mS?-cVHEc*)1'
    b'oO3^QxLqQ}Q$94@?<arzF}pv%-KJ0ZalPLXrHjqZhfhS5^0C5S&n}vH(dI-+g?PS);*Rt$^7miPzdzn&hnZ<UHC1Y++^V%H`#G1('
    b'?PgC?yxMr>)Jc;+U!1y`bKbcxd98`_+e%rV@<+$}DSHYg-IF@!Glxp~n0z{^DFo#Woy^_QB_CIsAv$iTAL{0_GnPNW-m;5(Q)F*0'
    b'|DQSE-RT^z{*=vn(RBJT%qRRY9fv8|^Erldo+--3ySjua+wXol`^kqs$Lslg|M9|=>W{O!<bzZ`0h%-g>ut!#E=^YZ({%Du=MZ#C'
    b'r(60VKbiiB+2=F%67n(aep6=(=X9al*<HLcg*VEF6mL5I5c|$QVtz||zoy$ckFM;%olmC>OpI|VVm1@^=rzyI+vPE?e!u+n_8+Hq'
    b'|NQ6t@qfPj=WoB={_*qQax?#S`DGdcKX3o`w}1TlpFhh#Prv=`_h0_;=l{|_>L>j2pTAvhUrdlZ33N8p#j0!W(?wmg-<xzk=-%#u'
    b'v_8dnQRy1b{RA<Wt2SwhXXR6qy{9}|j7#QrQF)}K6J1Yqzj(SWI>N7kPmilhr|bQq-6^=+Iky$_JRz^IiK4&R>nWYX<kkbz<EB-}'
    b'{ifWZj3{M4CSFpED&!fG4~ltC=A)jvemOm&R~I$ar{C>;Dy8#zT{-1N^L*DjzjEH!rc=K&g6VP5cT3Zl2)C53c_HwZ+uhJ5UTzaF'
    b'olfqaF44Fbr^mz<bjfDB2A|P!_x$lz<+b1v^f~1Dccr}I-(Hy>_H?}_t!~q9cPY_Dcg-iaaJ}90UJ$3qMoPDQRFY2*lkyPE{#ibT'
    b'pL9MF-a@?CX`bBZlCH^J@;d19v8{}%KmE_2{y$UooI('
)
_CURRENT_RELATION_ARCHIVE_PIN = {'bytes': 75074, 'sha256': 'dd43e9dd101584ac92dffedceb7936b04859f5e21bdacd9b4e67516f23797e0c'}
_CURRENT_RELATION_PIN = {'bytes': 732387, 'sha256': '137109819d358f3b36ccde403f6961f0f3427f668a2206d176d840658a8d4cc1'}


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
