"""Source/recipe admission controls; these do not execute a native release."""
from __future__ import annotations

import base64
from contextlib import contextmanager
import copy
from hashlib import sha1, sha256
import json
import sys
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import zlib

from tools import generate_hia_job_control_v1_release as author
from tools import generate_hia_release_extension_catalog as catalog
from tools.hia_native_release_dependencies import read_recipe
from tools.hia_mcp_job_control_v1_profile import (
    WORKER_KINDS, admit_installed_selection, admit_profile, bound_file,
    exact_value, validate_worker_install_record,
)
from tools import generate_hia_worker_install_mcp_profile as installed


ROOT = Path(__file__).resolve().parents[1]

LEGACY_HIA_TOOLS = ('hia_describe', 'hia_artifact', 'hia_read', 'hia_context',
                    'hia_inspect', 'hia_candidate', 'hia_verify', 'hia_emit',
                    'hia_evaluate', 'hia_adopt', 'hia_rollback')
SLOT_HIA_TOOLS = (*LEGACY_HIA_TOOLS, 'hia_slot_status')
RETAINED_CATALOG_PINS = {
    '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68',
    'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29',
}


@contextmanager
def public_catalog_scope(names):
    """Supply actual catalog bytes to the existing closed service-role reader."""
    from tools import generate_hia_mcp_request as request
    value = json.loads((ROOT / author.ORIGINAL_CATALOG).read_bytes())
    rows = {row['name']: row for row in value['tools']}
    value['tools'] = [rows.get(name, {'name': name}) for name in names]
    raw = (json.dumps(value, indent=2) + '\n').encode()
    with tempfile.TemporaryDirectory(prefix='hia-public-count-catalog-') as folder:
        path = Path(folder) / 'catalog.json'
        path.write_bytes(raw)
        with patch.object(request, 'CATALOG', path):
            yield raw


@contextmanager
def retained_public_catalog_scope():
    # Keep the full old catalog, not only its length, for the fixed historical
    # entry-recipe controls. New-count current entries have their own control.
    with public_catalog_scope(LEGACY_HIA_TOOLS) as raw:
        if sha256(raw).hexdigest() not in RETAINED_CATALOG_PINS:
            raise ValueError('retained complete public catalog differs')
        yield raw

# Complete independent ce9 input bytes remain available after a source-only
# checkout. These are comparison fixtures, never inherited qualification.
ORIGINAL_ENTRY_HEAD = 'ce9b4f6ce75949e4d9c7b3a9ca02e76ecdd4dc70'
ORIGINAL_ENTRY_INPUTS = {
    "examples/hia_bootstrap/worker_install_entry.hiastd": {
        "bytes": 4082,
        "git_blob": "4437464d934c312720a9dd156414f45df1eb32c9",
        "sha256": "cc7831a3abe8cfadd4336980d9c84bde1023bbe7ea70671c7705cfbd6303d65f",
        "zlib_base85": "c-oy;SyS3j6gJ{6Dx#veflJ+L6s8ZI>619^jI`5bYNtLjAzURINhV8M{&9as6LXKqhsO)$<#Ne)zWbf+a&l3vT>f}pDxVJ}pJBPC<*E%m|H;8#WA+;G(*8=W7uCv_%I8v9gLB`=HEdadUOH(CH!#E><KDG}f7-N+THSF1Kky9q)N1*GVcVin`|Wsl!mEi^;I$JIIyS|~q~{~BrWo9yVL;wdhCjvdOv`l)p40D%$0xVG)1sfo0a}!+_+{9k5eWS{v~4{x)J?<nLtC8Gtw;L_#y$$VZrnt%)w`K&BW#&X;gS6$*spX+)vZQEVFhj7jq>*N+$pfjblZ7xzMtZ!nN&!;YnXSD-1wN-N@MDJM0>2mPhZbJmMIZ=xxSUF?}VNyYW2{v8#ULlEwlY%QA)h5NLiw_NJt|wo0Yt;h+o*(O~(&jChY=|#L}}8Bln}i=tE*Jo?<Y=6m=SkdX_2T^nW(ZEbz}M__YD~=YT(>;2$24KLh;p4F3$nqvD?j{;Yx@?_#oBP}mI*sA~Z_a}l0rvDU5os6*rKoKRf1Szyd5@QYwanOtJ-wy68Bs^_ILMq&&io?|>m+%kh32iyvSn*dy%!A$~gmBCE`ZjHfBLj|uhoty)|m%+ak@FNd;S3%broS#$NBx}HvhjW*K2mfOxLEkv|L;i0t^|b`?QPtx**wHzgiVjSHj+|m_*Z})9<h{V;eG~jHGW?@}FEF}BVP60{9D{J`++zA6?$Zz7N@enAoAIXz{_HURYynTP&wOr!J=NDP<99qeJ&vg~dp(S)4|B>G3<D?=X?OaRxeIs-(;n=@PI$jpt~$dw*}aqN^OJTzvqm45^sltf1YwVvCP?f7?0+&&twRoDq0B49W#Bk=;tGc#)rXAg14cDf`Vn)pk=nn#U&!<|GiY<4DW<8gdQwo0MM%scoPWerBff|r{t!a64~Z^9a~(57LEK#TrmNpNb-nIcjT=GNpUzwl$IO6&*Dc}Bv~E7riIVR`)!?1>9<FLiy-yJtNW&R;(Rm+BDpEC_5zjx}{W5a"
    },
    "examples/hia_bootstrap/worker_install_v1_entry.hiastd": {
        "bytes": 4085,
        "git_blob": "5dd61e2197908a003f457cf9c0fa12bca6f133e1",
        "sha256": "075a6e80630b2114964c6c76843aac9c7d32321cd920569194ee62c7bc379b79",
        "zlib_base85": "c-oy;TT|LV6gE-?6%|oYyn&Z`t5KM~^+}v|M%!ua)J}cOgs@69l1whP{^S0PCT5Syr^kizvMl+|x8J!fC&wp^v!5Sp^`n9GGbq=*T(yChKPA{}%w7Xt+Mmny_@wcz@wHah;N16ejXHLy*Y?}O3r+FIyzv|n9JFoIXu56~gudw=*qtCW9Y?f`->!cxd_#0X|1LG5V>66Qdj1C141?=849Gjg@MjpFF}V)IbNW5?c>gMJJM>c)pjEkwThocmQ0Nzt<LIfOZkb*XIby$QKiKCO`#9*jc^Su6?`Cq$sAIK-Pxd2VKi?%)w_7oV9p33)oVTavj)GmG+s;q&{S-gOq(b67)4Go3CdVXJ8dKL<?V%38oF09yQzFW8{UF!CjeJWO&B%6IhUYrAb@ysfO1!K{S)xWPq-EUJQ_BfS{g#dp&PCe|!q<7bK%}zvqRKb|ac%UV@;RQuFwWF<9_o66spI^A_RR$FPb&DeKKUnszo6hB?32F${8J47IK!jjp921(f*-GAvYS@e4fd&P8k%zko)@v!?VGqslLpNxZrma;mK69Iu%k@QGS^#t0i2&4)#@0DVTgE%@f>k;3@!_}c?OpQT$#a*0B(W7jRJ0w!Hq!$FEO250>9_Lzj^SZ40;zp*CL!>Qrskqz*B~E=YR+QW=23?7W^UqmznySh4`rIaS80`oE1d}W<W<tF*z)QeID{&Ve-BLepea(A;4D{T|=<1fE`XkIC!oy{gCwOr|-2o`Lo9OQw4w48GlxRr`lsa*TA0YYlHDS8J`{|RT{tUC)N8=Wf+D5l!>(KJ<8kwJcVf!_R(W_e>Bb?=kaxzgI*rCdzm$Qu%v&bEhY$?%rrq_w_*Q_acT*2m<VOwBF;kBby8P21gYL(RBtn?snU0un~l`|eg1_^-!Zc`_ZelH3acjr)mVkZ?7;cEOf}-W2;z4jL|c&PDm2#~GZZAvbz^z@mD|*tzTLVMbp7ef^{~ebD0tlx?ojLIv)nlOZd?ui!SlmaO{w=Nq5x?)1TP+6$<m5cO=raO4_iGme*"
    },
    "examples/hia_bootstrap/worker_install_v2_entry.hiastd": {
        "bytes": 4082,
        "git_blob": "4437464d934c312720a9dd156414f45df1eb32c9",
        "sha256": "cc7831a3abe8cfadd4336980d9c84bde1023bbe7ea70671c7705cfbd6303d65f",
        "zlib_base85": "c-oy;SyS3j6gJ{6Dx#veflJ+L6s8ZI>619^jI`5bYNtLjAzURINhV8M{&9as6LXKqhsO)$<#Ne)zWbf+a&l3vT>f}pDxVJ}pJBPC<*E%m|H;8#WA+;G(*8=W7uCv_%I8v9gLB`=HEdadUOH(CH!#E><KDG}f7-N+THSF1Kky9q)N1*GVcVin`|Wsl!mEi^;I$JIIyS|~q~{~BrWo9yVL;wdhCjvdOv`l)p40D%$0xVG)1sfo0a}!+_+{9k5eWS{v~4{x)J?<nLtC8Gtw;L_#y$$VZrnt%)w`K&BW#&X;gS6$*spX+)vZQEVFhj7jq>*N+$pfjblZ7xzMtZ!nN&!;YnXSD-1wN-N@MDJM0>2mPhZbJmMIZ=xxSUF?}VNyYW2{v8#ULlEwlY%QA)h5NLiw_NJt|wo0Yt;h+o*(O~(&jChY=|#L}}8Bln}i=tE*Jo?<Y=6m=SkdX_2T^nW(ZEbz}M__YD~=YT(>;2$24KLh;p4F3$nqvD?j{;Yx@?_#oBP}mI*sA~Z_a}l0rvDU5os6*rKoKRf1Szyd5@QYwanOtJ-wy68Bs^_ILMq&&io?|>m+%kh32iyvSn*dy%!A$~gmBCE`ZjHfBLj|uhoty)|m%+ak@FNd;S3%broS#$NBx}HvhjW*K2mfOxLEkv|L;i0t^|b`?QPtx**wHzgiVjSHj+|m_*Z})9<h{V;eG~jHGW?@}FEF}BVP60{9D{J`++zA6?$Zz7N@enAoAIXz{_HURYynTP&wOr!J=NDP<99qeJ&vg~dp(S)4|B>G3<D?=X?OaRxeIs-(;n=@PI$jpt~$dw*}aqN^OJTzvqm45^sltf1YwVvCP?f7?0+&&twRoDq0B49W#Bk=;tGc#)rXAg14cDf`Vn)pk=nn#U&!<|GiY<4DW<8gdQwo0MM%scoPWerBff|r{t!a64~Z^9a~(57LEK#TrmNpNb-nIcjT=GNpUzwl$IO6&*Dc}Bv~E7riIVR`)!?1>9<FLiy-yJtNW&R;(Rm+BDpEC_5zjx}{W5a"
    },
    "tools/generate_hia_worker_install_recipes.py": {
        "bytes": 15963,
        "git_blob": "c46e8aa13dff8c515f02e86e9e1a6c9156f61458",
        "sha256": "1d92408b1c31a1bde1cbb7ae9bbc9b9ebc0ae914f6d3157ff60bbd47a6e845c5",
        "zlib_base85": "c-pl)*>c;+weR{0#CZT9HEEJw#zO|Tu54>2t~iz>t8N|?778Mo62>5a0YEL8nt#t(x*Ls6Vy5c)!8U=j_35*B<Hd^?r~CRgFP&}jAY<pBdHG$IPLfr1l%`Rg<e5{-O;X6p*#cC3E1e7;-%01MpH7{Rr$0OSeJ0E4ix)4Bwq?F^im1L#lWQm06?s`ZU*YGG`hQg36j5185mmMLrOGo=)#ZLuGvaMj*@)F`w0QHDU)6b@R?`~^jG|hGw@DP1GL=y!!%bewkR{ZZAK=jiJ+ZM7>7G^>7G+-Nn>-D7c`Q?nre4ysXAmomqaQd?<y0Wirk1gR5=wI+szf+nFU~K|Kb(L5Ho7LoMJYcd#cEF9E>C|xI~esk$zrnu7w12H`g|6C`a4n(7iT}6U7UUS@I0|iR8;#ERD3Hp-!-+refsk8+tJ1O`DK7x>xJPq0hrLAma@vzJL&mT*kqa2)zy4`^xgov@*&z4sjOZii|ahEVe_NH^^Z1bR8`9Ic;CEc3;pGh1Ak(<bwXHPQiq`jn%)Yd`@o&Oaupc<srH2|K?(!zH?IJ3YVdj+=IQ_VhGz!W!2I$86$Jhuz>KTF^F<Lorg;<x*RIVz**XRk{K)YZGqIS9#lnIyvLN|t8Wn}iV$W+>%tXBhU3tjL7uS!qtUSfe_x)8V>wTFyGeb~4&`T$&+X8E8o26+Fie(gscZs~OXrY#v47HW8n;Q@yFNjiS9kgCvsCXq_i}@=thri#5`46yef2l-6%&R3>#4zqV@nZ|L4;BP(TC`p-*F!*WH4y3UYPKesuNG^62>OS%c#A=j^H~dOu^d~({H>V(NIU(^N*1%jq|`voQ*f0!_$`USzmocKnNUzpgcl0^OoSrzQ5>1=cjVJvV`@H1pdo)ZRHHNjOQ<Zudb@}|Y`mdPwiF`$hHBpi-uMl1B_R+A752DzZPP-`+bD}ui3rbHqEawpEJ;;Y{9_&Lq6g1@AQJy*m`w#yPR5>6i74frgp?IrmU}rM9)~)_QwW;DlDP3}i@kavY*`vf<U^5^GWhNH0oeqEboqds5O<o?a#wl&l2N9WtifBOeOh}2C$84Mjw_7ca3NI(SL@CW;o}20rWLmEN84;Mq6A8hO1>Kjf(g&}+Y0UJGa_A<QFbG}nMh^kAu(Uf7w`OKJ6bLlCQKsCRa7sd`UC*i5HTSncfvlen*KH+u-IRxNp;HsK8toz+(qeL3akNwS^j!96Cgh&iC|`@7)=m^yVu|tXrHJ}!CDarA~t6pW+!8#Ismc*avddESD0b8bItZZPVWD@Cv9#J{I?A+6S5dRPm|3fi6`7D-<KO1Uhk6>Qf0J(EIqxIMIE^ov4Tk*gMHUko7g7LHc{;zduX!SX=s}Xn5_?AVf-Kr*!CN!81OY_S@_#;Slxp;F|%EClWYVOD{&>p`7%XdP)4aoC?{NXPH`=s`xp1b{fB#urbeWEam@evf>8@kt*Vh>7iGy-R<)7?cfQQQMfLLSVj#<FEN!E@E*ae2mY~-XY6hauzXG*z*b}OjT9wLF^9y+|Ai<lh9OY6+*HCO}F8qtRFp)791nKuG3j{9rY@JGG){ohbhE^$m-6JX9Ag|F6Dw$PuGWUhjtFQ#LHyUf$Kc-;BY!uADECp+e9;lhayScJ$q}*N=gvD#11Lfx2b!1ve=LteB4;j@Xi)QKZ+J&y_pP$|Xi($R_qHBvfGh3=UOiLOuM5SnDwH`jNGYx*&a$CgvtNz%m`l$uq$_HKn)~s!pH@aBxOB*LnZj8tFF*VVt0wah9|KGplIx=^4`*f&FgbsF1T4f6DxYrI-*Y3Y&t_porv9Y}ortobi+2p$d`ma)z?k#0d!-maG4ABmD5FXy<SUP}TO0+#IfG61<s4g!b4<N)gFky?B7|aeujIO}vaC!=1QY2Z2R74XBW8>71g4<l@@go~N#OoxBQfpU$NMP?L!Zy~4Ru_yWiFSH;S1tbG3O3OXAJ9ZwEOnOPltpX=Fc)ox&>I(dRw<_F5PA_P%0Q(84Uwmj#Hgf7s&kNvxcYw21L5h>5xYPN4PoV#VyE;}PL=i0fTHrQZm*P^yIl9*qG|4~T!rec*ZxZ92~$800$Mc-5fo%|L8)>Nx0^P<wJ_4et>=ail{-Me<leaeI1G>OTG(6~N+s4qMqphEaaCo<Mxdhtnv8APSxI_3H1Ur4A~L=qCAw>S3)=WxuMOd2Hh0%2?nKKv#o?H1lS2RR3Z|=9i^5Cyq$3aO#6JMF&0JV&YT)$_D;R4xuoy3=+UcQ)GJ1zq9C3Mz>$dDq*#a3~a5XX?dZ{uFW2-zP#(+_*5M4?Eu2)?nx0#MuGxRA``I<Q%0(W}We<y|Kxm+iMILH!Q(8My97G9u06ZN*mTFmYIth~c`0K%+|bhg#M5{c-z5dj}&`}%<uCYrrvp<i;NK(?ecaN=4?Ls``73CxZuwYgsJu^qM7^crl(vX=qM9fC}vXPnALdbat7Y_pqoTBhu4noJaeLfNhS{zR2uvuT|XF{I{X8*P9AI-jvxdoZm8C5R?dSr5I^A0tn5Zroc~6x#Sx^bxj4A0Hxp^2G|$PrOGfDaAJ0CF!HGM&*qAPA1r+^)uj=yU&uk(xI7MAmDe@=DU!o>LlCK>@hShGUBlVz^!7k>%a8($rVF(^3jScv*pVu>wxTs<tGFlNl~3winDgJPRt$h<F|rI{DB14cjD^^N(;S26VO>l;FZj&$q@t2j}#Q#K=xR50Np1YJi1PdCOs_`JPftE{8c{&{2(->(g+~56k$h*j^mH5{E4VR9c-(bm^~>#tSwF)^H%%HU9gB#3+pa=$Qua$KyOGgh(H@zRh_8|v!>=cP!-_U*@8OOQO4--JHUnZm8f7$nesv2#0H!grqjEHYI6;bIa>}@&!sL%%l2@^2c4PujinsyW~`rrHbB|S%}pt9AgcmVER9QUIY-w5kuj^m5nR#fN_(m{8nepmC(Opiw-cTbP;0*L&hNU`!^YOOU_%G9k!iU6XXP?`G8y$dis}G`hjDg^rQ>{P#mQbO+#bM-`_-)~^hv}-nk=CBB-xFvlphE4uAQa9s|Q5vsK>4c474sm8_r6Na@$G(T**N&L&=-7Ppea8x%iNhDm|L6t;*;==n1d>#S^%#iN^rhp2Yz=6brwAZ9<0#R$0~VvRMP21_O?m<!@#)#=I|)Rva{|`F|`!kXfe&!Q^KigZ*^1`UeXVBH5}&^g_)WU{;u9se3#c{mnZag+dj_UT<4y97@|A^5mQjsM-hLU~0H&y`qr?Z#O;UP1hK&vRDNyJZmA;x|A}&6BxS6;CXly{*r?#1#^(;24Y*t!F5_Zx_C4m#bGTUYVGXXEXeR@#x{!5BHbxY4QSv~QA3(RF3Iq=#Pp|qw!yIUQEq)F%3>!YD}`_#CYVTe;4K{Y@EV1xozgrndVIFo6I}9AM<aEB2@h3x4<#taLy~y*qzg$iacg3Znex#{w@Hf6G<e;SBG-FpYE>Pp1?g)TNrtYeS<l<?LbL_YiMni>JXpHR+oLu&G!rJ50^F!~DJ&&N7g?MA`_m79JNxo6{CNKN(@$Rvtv@@Lw~{7ysjQ_F#k-`gWvoh2NGk=+yekJ!$R71I8}%0N062F^WKn}k*4ab_Y!ndTIoHaGa~k#XS&|ds!f~#VIym~9q)~RW2Y1p`(O9M(0p&wdK^nXPfi|~ECMN}83Fq|vC&A@3<G!Q>Nw#R`O^X;V2I+vc>?-G4run@Sm3YQj;|Apr9MeaLzp|3$os6eeID*ZZg5A<NUsGVT_3Dep97NffohmbKk4<zwz&-AJ_ZZjK`PzvZ%{Erep07^V#^mU1{p<OJyHB06omi&HHH{WPC9o^7iAMj#8x_eHR`PP%n6$}37GG7?b<zJdBY_wfw$v`+n)&#%?yAU!NTR8)Z2n8qk4>^$0@#-I(*9x3rhUtE2ezfRPQ>T2Ioj*UMo<w$^;NHuxtcGnzOY?AvylYjH7Q<xA{Z#juEt(<Zg=$moQ%`o!w)FY`qb5nwKXhk*TE22vF01t;=<>oNmn<97Tio<zk@G#I?UDcecrPk?IGP0cLG?DCc93?9oXPLnrea8ra^4=b<$!QK>&h|K^cvEqB!5pEyiuT1@_MvGSe7tH+{c-!Q$CTM6;v;MYZP*BLbVvXhZw|)hhbqf`Pe!?~j-p7zCe{jqJ)$Qz{N`Nyj&9Y*nNE%wgywEg@hZ_q=S~HO(eC<ME;m?;qeAZBz9JQV?sJd5xwXmFQq&%u@9+r8-$%!H+1-Z)^~q1mb*Cy@d8ZgcAD8W%%Xv^3(sFg_q~&pTiHQm#3f4f7a?;sZ?fD89wRL7)R=$u4*!ol0+z>?F_HTV>hTS%IIOcuJ`cdu;Pv#|EG@~pdYVjJ5_x;exn$Qbam%dS8^BUpU=MG<=%_4(~r+$=UMvLxjfq<B$WF22lT;d^cb4T^-1!ID%Rk8e3nMg5ZpG`gWFV8^^QVgu}i@_a8X1x(&2TrU!nBswJoOw#RjQhtcu$L(E?7k`!rRM-GzEk07l<s&_&_LuG%-HKxiziy;G;I0o_8L(oHws+LQT8ou~%o;EjdWW#*85YD$u!nNJ`Hg|2_%>WXGn=J%aLAze8(hd`ETwT^SJzY2z%)D`zG&53sFFneKNOGF8p2x3aLU%kYdv6%yB-M8iUVGK^xxYRMyA-+{G=8*#~WJiVnIv6NXpkxeC;2Bwn+Pl953uP8#!Vsbo0$BnLxhv|&m7Z;w2Q+>#KXq@X82!(Du#IcERh(3t9J{Tiz@@_0baK$#f4jUm{TkvV;ahVvI^U>{vK+lOpl=O)eE$>P8o(<p9ddrRMhK0Obs#%e$2;R@-Wb(_th8)aPWjbC?)2KS9X*&GX?660rIoAHZfMKWocyll7j_-3w&<`a0PIDwO=y;jc(y%pV56I5dPMYA%qY|gG8x}C5FRA=&is;S0y#XZCuZj{lQLDIhH*UkBL;8uJr8E1(-W~1ETTZA2+dh&2gE$p_i`Nj%?%$jgi^JrvVRq-IFp&-;s~@k?Id}BF!Ca&r`B%@V4X>*qA=4oeP|D$r9IqH$9-eFXs%J1goXGjsP@j{%_-iIDkHbajn@3D!P#-EfEak+N<TyT^q*8p8@;8O!vm){B(Sw~t(G6RPE~pbPpqHDefc*OUSsDmd~S30m2L-FXfgQw#$4K#>Gnx?F<YwDNn1*{wOl?|(e}&-JkPuOu#t2QxmHme6?Kao#c!fDVrJh|q`=o0i=oiQaAhj$c7%rbJf~v%LB4bS<5$|v=)TT;Cg@uRx^IT}y;wS-q!N_Yz(i-hu(|1)yG&v_P99R|Zc|Kt$*(62<n{*A*e5_`k;?Mr0Jz|P`S3uPTAQEx{rft`wpmjytw^0bsB1a&b)Ppf5DmWMnH0|P@b^}`!2W8EX5nIlkhxA1n6Io>r3A;U_4f{#0l(9SYnl4o&AMe7w7w5(f2gIhkE$p2CA6h|<ITEAWmmm)OJ`}_Od5n!t%tj`57-7FbvSUBt-<&pEZMBPY$EI+6wXEy&|{V6bx0p<xt*_24*MdoPse;{*?ZIZPObZTTv!fCd;aXqU8;^(_F<dKJA}%6;?nIZD(aW*y1xh5xe{kzWTBIe?Z`PLosM6*V5fULpAD${u&+x_2fl}EUEl;uy+WjQP})rvzhPh6VOy#*WuQNIot~CAdz?gl#b2ct%W6|51&vF>5Xy%zg!+6M#c>!ZNa#o=R5Q3DqR0Y<P~(9cL>dSg1JG(%pf2S$=NY1YEF>Ln4q<6Oa>eF0PjJL(zETzHdm?uCRTLC_;)VF28Svc=ekNh}NT?lA^0!(XRP;dSiD(d+15V$3)YPb5mtqn2nX4Lj%Q~PVH|yJ4uc5)sq8$~YDJin|(IV60qdES-(*IKc{FY^ufOC9%tU#EvheVHpoH*HTF|KqhP|>-ERY^stbs((tq&vCaTqNf%Nmnj?j^r+}Ixp3iR>I})wJJO_Mw1Tt_hc?y^I4BZF%JNZc&is6fN=Q>YIn*1(nD+F1pxWJF7|b09Zt*mca_Ua=*B&)v!?NWSHPNh8T1ueRtF1kodiG0#g-uq@f<Ql>kmVB$zE{uAM$PSiv"
    }
}


def original_entry_input(name):
    row = ORIGINAL_ENTRY_INPUTS[name]
    raw = zlib.decompress(base64.b85decode(row["zlib_base85"]))
    assert len(raw) == row["bytes"] and sha256(raw).hexdigest() == row["sha256"]
    assert sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest() == row["git_blob"]
    return raw


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


# This explicit successor leaves the complete D3468 entry domain available to
# the original five-publication control. These pins are full Git file bytes,
# not a projected publication list or inherited native execution evidence.
ENTRY_PREDECESSOR = "3468b306640f490e3b673a44117db00fc349d7ae"
ENTRY_AUTHOR = "tools/generate_hia_worker_install_recipes.py"
ENTRY_RECIPE = "examples/hia_bootstrap/worker_install_entry.hiastd"
ENTRY_DOMAINS = {
    "legacy_author": (16881, "8725422fe84a979423657d37df9b387e25d047ef3b653c293d89c2df8821f916",
                      "ba87ce7add0e815f365652450699ca28e944247d"),
    "workspace_author": (17092, "6b97b67fe020eb8f57ee5bced3420e9214355ea3a401f3b4797ecc5e5a71d1c7",
                         "2c0b748f8b9c89ec2015717d285ab30690c40def"),
    "legacy_recipe": (8933, "07ab2c12f01a915be7e909bf34ff4ce9563ff510745d36c1fc69c8179cbe6345",
                      "6e287ce2e35a56fa275deca7af9515136b2b505e"),
    "workspace_recipe": (14311, "ad448306b1c8f1b117948df5b8851bd1c5415b8b5bc08e2759325083fae608f3",
                         "6dfcb22cca675305b506fd2b81399630a77390ed"),
}
WORKSPACE_PUBLICATIONS = ["hia-workspace-compile", "workspace-toolchain.json"]
ENTRY_INVERSE = (
    (b"        from tools.generate_hia_worker_install_workspace import WORKSPACE_ALIASES\n", b""),
    (b"not in (*RELEASE_ALIASES,*WORKSPACE_ALIASES)", b"not in RELEASE_ALIASES"),
    (b"unregistered native release alias", b"unregistered native MCP release alias"),
    (b"        from tools.generate_hia_worker_install_workspace import publish_workspace\n"
     b"        publish_workspace(r)\n", b""),
)


def entry_bytes(raw, domain):
    size, digest, blob = ENTRY_DOMAINS[domain]
    if (len(raw), sha256(raw).hexdigest(),
            sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()) != (size, digest, blob):
        raise ValueError("entry bytes are outside the complete " + domain + " domain")
    return raw


def predecessor_entry_author(raw):
    if sha256(raw).hexdigest() == ENTRY_DOMAINS["legacy_author"][1]:
        return entry_bytes(raw, "legacy_author")
    current = entry_bytes(raw, "workspace_author")
    for new, old in ENTRY_INVERSE:
        if current.count(new) != 1:
            raise ValueError("workspace entry inverse does not have one exact input")
        current = current.replace(new, old, 1)
    return entry_bytes(current, "legacy_author")


def predecessor_entry_module():
    path = ROOT / ENTRY_AUTHOR
    raw = predecessor_entry_author(path.read_bytes())
    module = types.ModuleType("_complete_D3468_worker_entry_fixture")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


@contextmanager
def predecessor_entry_scope():
    """Run the unchanged historical method against its complete original input."""
    from tools import generate_hia_worker_install_recipes as current
    previous = predecessor_entry_module()
    recipe = previous.WorkerRecipe("03")
    previous.entry(recipe, None)
    recipe.release_dead_views()
    raw = entry_bytes(recipe.binary(), "legacy_recipe")
    with tempfile.TemporaryDirectory(prefix="hia-entry-original-domain-") as folder:
        root = Path(folder)
        path = root / ENTRY_RECIPE
        path.parent.mkdir(parents=True)
        path.write_bytes(raw)
        with patch.object(current, "WorkerRecipe", previous.WorkerRecipe), \
             patch.object(current, "entry", previous.entry), patch.dict(globals(), {"ROOT": root}):
            yield


def current_workspace_entry():
    from tools import generate_hia_worker_install_recipes as current
    from tools import generate_hia_worker_install_workspace as workspace
    previous = predecessor_entry_module()
    legacy = previous.WorkerRecipe("03")
    previous.entry(legacy, None)
    observed = []
    publish = workspace.publish_workspace
    def observe(recipe):
        # Observe every builder field before the actual production extension;
        # the real extension still runs and produces the complete current DAG.
        observed.append(copy.deepcopy(vars(recipe)))
        return publish(recipe)
    recipe = current.WorkerRecipe("03")
    with patch.object(workspace, "publish_workspace", observe):
        current.entry(recipe, None)
    return recipe, legacy, observed


def validate_workspace_entry(recipe, legacy, observed, raw):
    if observed != [vars(legacy)] or recipe.nodes[:len(legacy.nodes)] != legacy.nodes:
        raise ValueError("workspace entry changed the complete original construction")
    if recipe.published != legacy.published + WORKSPACE_PUBLICATIONS:
        raise ValueError("workspace entry does not append exactly its two fixed publications")
    if (len(legacy.nodes), legacy.next_handle, len(recipe.nodes), recipe.next_handle) != (97, 88, 153, 142):
        raise ValueError("workspace entry graph is outside its explicit source domain")
    final = copy.deepcopy(recipe)
    final.release_dead_views()
    entry_bytes(raw, "workspace_recipe")
    publications = []
    for operation, _identity, _arguments, payload in final.nodes:
        if operation in (20, 21):
            publications.append(("@" if operation == 21 else "") + payload.decode("ascii"))
        elif operation == 23:
            fields = payload.split(b"\0")
            if len(fields) != 2 or not all(fields):
                raise ValueError("workspace entry has an incomplete native alias publication")
            publications.append(fields[1].decode("ascii"))
    if final.binary() != raw or publications != recipe.published:
        raise ValueError("actual current entry differs from the complete checked-in native recipe")
    if len(final.nodes) > 8192 or final.next_handle - 1 > 2048 or len(raw) > 1048576:
        raise ValueError("workspace entry exceeds the original native bounds")


# Complete retained inputs are explicit comparison fixtures. They are written
# into a private test root; no historical byte is presented as a current
# physical source or as an inherited native execution receipt.
RETAINED_WORKSPACE_INPUTS = {
  "tools/generate_hia_worker_install_recipes.py": {
    "bytes": 17092,
    "sha256": "6b97b67fe020eb8f57ee5bced3420e9214355ea3a401f3b4797ecc5e5a71d1c7",
    "git_blob": "2c0b748f8b9c89ec2015717d285ab30690c40def",
    "base64": "IiIiQXV0aG9yIGZpeGVkIFdvcmtlciBpbnN0YWxsYXRpb24gcmVjaXBlcyBmb3IgdGhlIG5hdGl2ZSBISUEgREFHIG93bmVyLiIiIgpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKaW1wb3J0IGFyZ3BhcnNlLGFzdCxqc29uLHN0cnVjdApmcm9tIGhhc2hsaWIgaW1wb3J0IHNoYTI1Ngpmcm9tIHRvb2xzLmdlbmVyYXRlX2hpYV9yZWxlYXNlX2NvcmVfcmVjaXBlIGltcG9ydCBDb3JlUmVjaXBlCmZyb20gdG9vbHMuaGlhX3dvcmtlcl9wcm90b2NvbF9tb2RlbCBpbXBvcnQgd29ya2VyX21vZGVsCmZyb20gdG9vbHMuaGlhX3dvcmtlcl9wcm90b2NvbHMgaW1wb3J0IHByb3RvY29sIGFzIHNlbGVjdGVkX3Byb3RvY29sLCByZWNpcGVfcGF0aCwgUFJPVE9DT0xTCmZyb20gdG9vbHMuZ2VuZXJhdGVfaGlhX3dvcmtlcl9pbnN0YWxsX293bmVyIGltcG9ydCBTVEFHRVMKZnJvbSB0b29scy5nZW5lcmF0ZV9oaWFfd29ya2VyX2luc3RhbGxfYmluZCBpbXBvcnQgUFJPRklMRV9JTUFHRVMsUkVGRVJFTkNFUwpmcm9tIHRvb2xzLmdlbmVyYXRlX2hpYV93b3JrZXJfY2Fwc3VsZV9jaGVjayBpbXBvcnQgS0lORFMKUk9PVD1QYXRoKF9fZmlsZV9fKS5yZXNvbHZlKCkucGFyZW50c1sxXQpCT09UPVBhdGgoJ2V4YW1wbGVzL2hpYV9ib290c3RyYXAnKQpjbGFzcyBXb3JrZXJSZWNpcGUoQ29yZVJlY2lwZSk6CiAgICBkZWYgX19pbml0X18oc2VsZiwgcHJvdG9jb2w9JzAzJyk6CiAgICAgICAgc3VwZXIoKS5fX2luaXRfXygpCiAgICAgICAgc2VsZi5wcm90b2NvbD1zZWxlY3RlZF9wcm90b2NvbChwcm90b2NvbCkKICAgIGRlZiBub2RlKHNlbGYsb3BlcmF0aW9uLGFyZ3M9KCkscGF5bG9hZD1iJycpOgogICAgICAgIGlmIG9wZXJhdGlvbj09MjMgYW5kIHNlbGYucHJvdG9jb2wubnVtYmVyIT0nMDMnOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCdyZWxlYXNlIGFsaWFzIHB1YmxpY2F0aW9uIGJlbG9uZ3Mgb25seSB0byBXb3JrZXIgcHJvdG9jb2wgMDMnKQogICAgICAgIGlmIG9wZXJhdGlvbiBpbiAoMjAsMjEsMjIsMjMpOgogICAgICAgICAgICBzZWxmLm5vZGVzLmFwcGVuZCgob3BlcmF0aW9uLDAsdHVwbGUoYXJncyksYnl0ZXMocGF5bG9hZCkpKTtyZXR1cm4gMAogICAgICAgIHJldHVybiBzdXBlcigpLm5vZGUob3BlcmF0aW9uLGFyZ3MscGF5bG9hZCkKICAgIGRlZiByZWxlYXNlX2RlYWRfdmlld3Moc2VsZik6CiAgICAgICAgZGVmIHJlZmVyZW5jZXMob3AsYXJncyk6CiAgICAgICAgICAgIGlmIG9wIGluICgyLDMsNCwxMywxNCwxNSwxNywyMSk6cmV0dXJuIGFyZ3NbOjFdCiAgICAgICAgICAgIGlmIG9wIGluICg4LDkpOnJldHVybiBhcmdzCiAgICAgICAgICAgIGlmIG9wPT01OnJldHVybiBhcmdzWzQ6XQogICAgICAgICAgICBpZiBvcD09NjpyZXR1cm4gKGFyZ3NbMF0sYXJnc1syXSkKICAgICAgICAgICAgaWYgb3A9PTc6cmV0dXJuIGFyZ3NbOjJdCiAgICAgICAgICAgIGlmIG9wPT0xMDpyZXR1cm4gYXJnc1syOl0KICAgICAgICAgICAgaWYgb3AgaW4gKDE2LDE5LDIyKTpyZXR1cm4gYXJncwogICAgICAgICAgICBpZiBvcCBpbiAoMjAsMjMpOnJldHVybiAoYXJnc1swXSxhcmdzWzJdKQogICAgICAgICAgICByZXR1cm4gKCkKICAgICAgICBsYXN0PXtpZGVudGl0eTppIGZvciBpLChfLGlkZW50aXR5LF8sXykgaW4gZW51bWVyYXRlKHNlbGYubm9kZXMpIGlmIGlkZW50aXR5fQogICAgICAgIGFsaWFzZXM9e2lkZW50aXR5OmFyZ3NbOjFdIGZvciBvcCxpZGVudGl0eSxhcmdzLF8gaW4gc2VsZi5ub2RlcyBpZiBvcCBpbiAoMiwzLDQsMTUpfQogICAgICAgIGZvciBpLChvcCxfLGFyZ3MsXykgaW4gZW51bWVyYXRlKHNlbGYubm9kZXMpOgogICAgICAgICAgICBmb3IgaGFuZGxlIGluIHJlZmVyZW5jZXMob3AsYXJncyk6CiAgICAgICAgICAgICAgICBpZiBoYW5kbGU6IGxhc3RbaGFuZGxlXT1tYXgobGFzdFtoYW5kbGVdLGkpCiAgICAgICAgZm9yIGhhbmRsZSBpbiBzb3J0ZWQoYWxpYXNlcyxyZXZlcnNlPVRydWUpOgogICAgICAgICAgICBmb3IgcGFyZW50IGluIGFsaWFzZXNbaGFuZGxlXTpsYXN0W3BhcmVudF09bWF4KGxhc3RbcGFyZW50XSxsYXN0W2hhbmRsZV0pCiAgICAgICAgZXhwaXJlPXt9CiAgICAgICAgZm9yIGhhbmRsZSxpbmRleCBpbiBsYXN0Lml0ZW1zKCk6ZXhwaXJlLnNldGRlZmF1bHQoaW5kZXgsW10pLmFwcGVuZChoYW5kbGUpCiAgICAgICAgbm9kZXM9W10KICAgICAgICBmb3IgaSxub2RlIGluIGVudW1lcmF0ZShzZWxmLm5vZGVzKToKICAgICAgICAgICAgbm9kZXMuYXBwZW5kKG5vZGUpCiAgICAgICAgICAgIGRlYWQ9c29ydGVkKGV4cGlyZS5nZXQoaSwoKSkscmV2ZXJzZT1UcnVlKQogICAgICAgICAgICBmb3IgYXQgaW4gcmFuZ2UoMCxsZW4oZGVhZCksMTI4KTpub2Rlcy5hcHBlbmQoKDIyLDAsdHVwbGUoZGVhZFthdDphdCsxMjhdKSxiJycpKQogICAgICAgIHNlbGYubm9kZXM9bm9kZXMKICAgIGRlZiBwdWJsaXNoKHNlbGYsbmFtZSx2YWx1ZSxtb2RlPTBvNDAwLGV4cGVjdGVkPTApOgogICAgICAgIHNlbGYubm9kZSgyMCwodmFsdWUsbW9kZSxleHBlY3RlZCksbmFtZS5lbmNvZGUoKSk7c2VsZi5wdWJsaXNoZWQuYXBwZW5kKG5hbWUpCiAgICBkZWYgcHVibGlzaF9yZWxlYXNlX2FsaWFzKHNlbGYsc291cmNlLG5hbWUsdmFsdWUsbW9kZSxleHBlY3RlZCk6CiAgICAgICAgZnJvbSB0b29scy5nZW5lcmF0ZV9oaWFfd29ya2VyX2luc3RhbGxfbWNwX3Byb2ZpbGUgaW1wb3J0IFJFTEVBU0VfQUxJQVNFUwogICAgICAgIGZyb20gdG9vbHMuZ2VuZXJhdGVfaGlhX3dvcmtlcl9pbnN0YWxsX3dvcmtzcGFjZSBpbXBvcnQgV09SS1NQQUNFX0FMSUFTRVMKICAgICAgICBpZiBzZWxmLnByb3RvY29sLm51bWJlciE9JzAzJyBvciAoc291cmNlLG5hbWUsbW9kZSkgbm90IGluICgqUkVMRUFTRV9BTElBU0VTLCpXT1JLU1BBQ0VfQUxJQVNFUykgb3Igbm90IGV4cGVjdGVkOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCd1bnJlZ2lzdGVyZWQgbmF0aXZlIHJlbGVhc2UgYWxpYXMnKQogICAgICAgIHNlbGYubm9kZSgyMywodmFsdWUsbW9kZSxleHBlY3RlZCksc291cmNlLmVuY29kZSgnYXNjaWknKStiJ1wwJytuYW1lLmVuY29kZSgnYXNjaWknKSkKICAgICAgICBzZWxmLnB1Ymxpc2hlZC5hcHBlbmQobmFtZSkKICAgIGRlZiByZXRhaW4oc2VsZixuYW1lLHZhbHVlKToKICAgICAgICBzZWxmLm5vZGUoMjEsKHZhbHVlLCksbmFtZS5lbmNvZGUoKSk7c2VsZi5wdWJsaXNoZWQuYXBwZW5kKCdAJytuYW1lKQogICAgZGVmIGxlYWYoc2VsZixuYW1lKTpyZXR1cm4gc2VsZi5wb2xpY3kobmFtZSwnc291cmNlX2J1aWxkX3BhY2tlci5oZXB0YScpCiAgICBkZWYgbHAoc2VsZiwqcGFydHMpOnJldHVybiBzZWxmLmNvbmNhdCgqKGl0ZW0gZm9yIHBhcnQgaW4gcGFydHMgZm9yIGl0ZW0gaW4gKHNlbGYubGVuZ3RoKHBhcnQpLHBhcnQpKSkKICAgIGRlZiB3aXJlKHNlbGYsbWFnaWMsd29yZHMscGFydHMpOnJldHVybiBzZWxmLmNvbmNhdChzZWxmLmxpdGVyYWwobWFnaWMrc3RydWN0LnBhY2soJzwnKydRJypsZW4od29yZHMpLCp3b3JkcykpLHNlbGYubHAoKnBhcnRzKSkKICAgIGRlZiBtYW5pZmVzdChzZWxmLG1vZGUscm9sZSwqcGFydHMpOgogICAgICAgIGlmIG5vdCBoYXNhdHRyKHNlbGYsJ2ZyYW1lcicpOnNlbGYuZnJhbWVyPXNlbGYubGVhZihQYXRoKHNlbGYucHJvdG9jb2wubWFuaWZlc3Rfc291cmNlKS5uYW1lKQogICAgICAgIGlmIG5vdCBoYXNhdHRyKHNlbGYsJ3RhYmxlcycpOnNlbGYudGFibGVzPXNlbGYuc291cmNlKHNlbGYucHJvdG9jb2wubWFuaWZlc3RfdGFibGUpCiAgICAgICAgcmV0dXJuIHNlbGYucnVuKHNlbGYuZnJhbWVyLHNlbGYud2lyZShzZWxmLnByb3RvY29sLnJlcXVlc3RfbWFnaWMsKG1vZGUscm9sZSxsZW4ocGFydHMpKzEpLCgqcGFydHMsc2VsZi50YWJsZXMpKSkKICAgIGRlZiBiaW5kKHNlbGYsbW9kZSxyb2xlLCpwYXJ0cyk6CiAgICAgICAgaWYgbm90IGhhc2F0dHIoc2VsZiwnYmluZGVyJyk6c2VsZi5iaW5kZXI9c2VsZi5sZWFmKCdzb3VyY2Vfd29ya2VyX2luc3RhbGxfYmluZF92MS5oZXB0YScgaWYgc2VsZi5wcm90b2NvbC5udW1iZXI9PScwMScgZWxzZSAnc291cmNlX3dvcmtlcl9pbnN0YWxsX2JpbmQuaGVwdGEnKQogICAgICAgIHJldHVybiBzZWxmLnJ1bihzZWxmLmJpbmRlcixzZWxmLndpcmUoYidISUFXSUIwMScsKG1vZGUscm9sZSxsZW4ocGFydHMpKSxwYXJ0cykpCiAgICBkZWYgaWRlbnRpdHkoc2VsZixtb2RlLCpwYXJ0cyk6CiAgICAgICAgaWYgbm90IGhhc2F0dHIoc2VsZiwnaWRlbnRpdHlfbGVhZicpOnNlbGYuaWRlbnRpdHlfbGVhZj1zZWxmLmxlYWYoJ3NvdXJjZV93b3JrZXJfaW5zdGFsbF9pZGVudGl0eS5oZXB0YScpCiAgICAgICAgcmV0dXJuIHNlbGYucnVuKHNlbGYuaWRlbnRpdHlfbGVhZixzZWxmLndpcmUoYidISUFXSUQwMScsKG1vZGUsbGVuKHBhcnRzKSkscGFydHMpKQogICAgZGVmIGhleChzZWxmLHZpZXcpOnJldHVybiBzZWxmLmlkZW50aXR5KDIsdmlldykKICAgIGRlZiBoZXhkaWdlc3Qoc2VsZix2aWV3KTpyZXR1cm4gc2VsZi5oZXgoc2VsZi5kaWdlc3QodmlldykpCiAgICBkZWYgempvaW4oc2VsZixwYXJ0cyk6CiAgICAgICAgcmV0dXJuIHNlbGYuY29uY2F0KCooaXRlbSBmb3IgaSxwYXJ0IGluIGVudW1lcmF0ZShwYXJ0cykgZm9yIGl0ZW0gaW4gKChzZWxmLmxpdGVyYWwoYidcMCcpLHBhcnQpIGlmIGkgZWxzZSAocGFydCwpKSkpCiAgICBkZWYgY29tcGlsZXIoc2VsZik6cmV0dXJuIHNlbGYuaW1wb3J0X3Byb2R1Y3QoJ3NlbGZob3N0LmltYWdlLmJpbicpCiAgICBkZWYgaW52ZW50b3J5KHNlbGYpOnJldHVybiBzZWxmLmltcG9ydF9wcm9kdWN0KCd3b3JrZXItc291cmNlLWludmVudG9yeS5iaW4nKQogICAgZGVmIHBhY2thZ2Uoc2VsZik6cmV0dXJuIHNlbGYuaW1wb3J0X3Byb2R1Y3QoJ3dvcmtlci1wYWNrYWdlLXBpbi5iaW4nKQogICAgZGVmIGF1dGhvcml0eShzZWxmLGNoZWNrZXIsYm9keSxtb2RlLG9yZGluYWwpOgogICAgICAgIHBpbj1zZWxmLmRpZ2VzdChib2R5KQogICAgICAgIHdpcmU9c2VsZi5jb25jYXQoc2VsZi5saXRlcmFsKHN0cnVjdC5wYWNrKCc8OHMyUScsYidISUFXQ0MwMScsbW9kZSxvcmRpbmFsKSksc2VsZi5sZW5ndGgoYm9keSkscGluLGJvZHkpCiAgICAgICAgcmVzcG9uc2U9c2VsZi5ydW4oY2hlY2tlcix3aXJlKQogICAgICAgIHNlbGYubm9kZSg4LChyZXNwb25zZSxzZWxmLmNvbmNhdChzZWxmLmxpdGVyYWwoYidISUFXQ08wMScpLHBpbikpKQogICAgICAgIHJldHVybiBwaW4KCmRlZiBoZWxwZXJzKHIsbSk6CiAgICByLmNvbXBpbGVfcGF0aHMoW2hbJ3NvdXJjZSddIGZvciBoIGluIG1bJ2hlbHBlcnMnXV0pO21hbmlmZXN0cz1bXQogICAgZm9yIGggaW4gbVsnaGVscGVycyddOgogICAgICAgIHNvdXJjZSxpbWFnZT1yLnNvdXJjZV92aWV3c1toWydzb3VyY2UnXV0sci5jb21waWxlZFtoWydzb3VyY2UnXV0KICAgICAgICB2YWx1ZT1yLm1hbmlmZXN0KDEsaFsncm9sZSddLHNvdXJjZSxpbWFnZSxyLmNvbXBpbGVyKCkpO21hbmlmZXN0cy5hcHBlbmQodmFsdWUpCiAgICAgICAgaWYgaFsnaW5zdGFsbGVkJ106CiAgICAgICAgICAgIHIubm9kZSg4LChpbWFnZSxyLmltcG9ydF9wcm9kdWN0KGhbJ2ltYWdlX3BhdGgnXSkpKQogICAgICAgICAgICByLm5vZGUoOCwodmFsdWUsci5pbXBvcnRfcHJvZHVjdChoWyduYW1lJ10rJy1tYW5pZmVzdC5qc29uJykpKQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIHIucHVibGlzaChoWyduYW1lJ10rJy8nK2hbJ2ltYWdlX3BhdGgnXSxpbWFnZSkKICAgICAgICAgICAgci5wdWJsaXNoKGhbJ25hbWUnXSsnL21hbmlmZXN0Lmpzb24nLHZhbHVlKQogICAgci5wdWJsaXNoKCdoZWxwZXJzLmpzb24nLHIubWFuaWZlc3QoMiwwLHIucGFja2FnZSgpLCptYW5pZmVzdHMpKQoKZGVmIHJlcG9ydChyLG0pOgogICAgc291cmNlX3BhdGhzPVsnZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC93b3JrZXJfcmVwb3J0LmhlcHRhJywnZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC9qc29uX3dpcmUuaGVwdGEnXTtyLmNvbXBpbGVfcGF0aHMoc291cmNlX3BhdGhzKTttYW5pZmVzdHM9W10KICAgIGZvciBpLChuYW1lLHByb3RvY29sLHBhdGgpIGluIGVudW1lcmF0ZSh6aXAoKCdwb2xpY3knLCd3aXJlJyksKCd3b3JrZXItcmVwb3J0JywnanNvbi13aXJlJyksc291cmNlX3BhdGhzKSwxKToKICAgICAgICBpbWFnZT1yLmNvbXBpbGVkW3BhdGhdO21hbmlmZXN0PXIubWFuaWZlc3QoMyxpLHIuc291cmNlX3ZpZXdzW3BhdGhdLGltYWdlLHIuY29tcGlsZXIoKSk7bWFuaWZlc3RzLmFwcGVuZChtYW5pZmVzdCkKICAgICAgICByLnB1Ymxpc2goJ3JlcG9ydC8nK25hbWUrJy8nK3Byb3RvY29sKycuaW1hZ2UuYmluJyxpbWFnZSk7ci5wdWJsaXNoKCdyZXBvcnQvJytuYW1lKycvbWFuaWZlc3QuanNvbicsbWFuaWZlc3QpCiAgICBidW5kbGU9ci5tYW5pZmVzdCg0LDAsKm1hbmlmZXN0cyk7ci5wdWJsaXNoKCdyZXBvcnQvbWFuaWZlc3QuanNvbicsYnVuZGxlKQogICAgci5wdWJsaXNoKCdyZXBvcnQuanNvbicsci5tYW5pZmVzdCg1LDAsci5pbXBvcnRfcHJvZHVjdCgnaGVscGVycy5qc29uJyksYnVuZGxlKSkKICAgIGlmIHIucHJvdG9jb2wubnVtYmVyIT0nMDEnOgogICAgICAgIGZyb20gdG9vbHMuaGlhX2FydGlmYWN0X3BhZ2Vfd29ya2VyX3JlY2lwZSBpbXBvcnQgcHVibGlzaF9wYWdlCiAgICAgICAgcHVibGlzaF9wYWdlKHIpCiAgICAgICAgZnJvbSB0b29scy5oaWFfY29yZV9jb21wYW5pb25fd29ya2VyX3JlY2lwZSBpbXBvcnQgcHVibGlzaF9jb3JlCiAgICAgICAgcHVibGlzaF9jb3JlKHIpCgpkZWYgc2NoZWR1bGVyKHIsZmFtaWx5KToKICAgIHBhdGhzPVt1Wydzb3VyY2UnXSBmb3IgdSBpbiBmYW1pbHlbJ3VuaXRzJ11dCiAgICBwb2xpY3k9ZmFtaWx5LmdldCgnY29udGludWF0aW9uX3BvbGljeScsJ2V4YW1wbGVzL2hpYV9ib290c3RyYXAvY29udGludWF0aW9uX3BvbGljeS5oZXB0YScpCiAgICByLmNvbXBpbGVfcGF0aHMocGF0aHMrW3BvbGljeV0pO21hbmlmZXN0cz1bXTtpbWFnZXM9W10KICAgIGZvciB1bml0IGluIGZhbWlseVsndW5pdHMnXToKICAgICAgICBzb3VyY2UsaW1hZ2U9ci5zb3VyY2Vfdmlld3NbdW5pdFsnc291cmNlJ11dLHIuY29tcGlsZWRbdW5pdFsnc291cmNlJ11dO2ltYWdlcy5hcHBlbmQoaW1hZ2UpCiAgICAgICAgbWFuaWZlc3Q9ci5tYW5pZmVzdCg2LHVuaXRbJ3JvbGUnXSxzb3VyY2UsaW1hZ2Usci5jb21waWxlcigpKTttYW5pZmVzdHMuYXBwZW5kKG1hbmlmZXN0KQogICAgICAgIGJhc2U9ZmFtaWx5WyduYW1lJ10rJy9wb2xpY3kvJyt1bml0WyduYW1lJ10rJy8nCiAgICAgICAgci5wdWJsaXNoKGJhc2UrdW5pdFsnaW1hZ2VfcGF0aCddLGltYWdlKTtyLnB1Ymxpc2goYmFzZSsnbWFuaWZlc3QuanNvbicsbWFuaWZlc3QpCiAgICBhYmk9ci5zb3VyY2UoZmFtaWx5WydhYmlfc291cmNlJ10pO2J1bmRsZT1yLm1hbmlmZXN0KDcsZmFtaWx5Wydyb2xlJ10sYWJpLHIuY29tcGlsZXIoKSwqbWFuaWZlc3RzKQogICAgci5wdWJsaXNoKGZhbWlseVsnbmFtZSddKycvcG9saWN5L21hbmlmZXN0Lmpzb24nLGJ1bmRsZSkKICAgIGZyYW1lPXIubWFuaWZlc3QoMTAsZmFtaWx5Wydyb2xlJ10sYWJpLHIuY29tcGlsZWRbcG9saWN5XSwqaW1hZ2VzKQogICAgcGFja2VyX3NvdXJjZT1yLnNvdXJjZShmYW1pbHkuZ2V0KCdjb250aW51YXRpb25fcGFja2VyJywnZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC9jb250aW51YXRpb25faW5wcm9jZXNzX3BhY2tlci5oZXB0YScpKQogICAgbWFnaWM9YidISUFXQ1AwMicgaWYgZmFtaWx5LmdldCgnY29udGludWF0aW9uX3NjaGVtYScpPT0naGVwdGEuaGlhLm5hdGl2ZS1jb250aW51YXRpb24taW5wcm9jZXNzLnYyJyBlbHNlIGInSElBV0NQMDEnCiAgICB3aXJlPXIuY29uY2F0KHIubGl0ZXJhbChtYWdpYyksci5sZW5ndGgocGFja2VyX3NvdXJjZSkscGFja2VyX3NvdXJjZSxmcmFtZSkKICAgIGFnZ3JlZ2F0ZT1yLnJ1bihyLmxlYWYoZmFtaWx5LmdldCgnY29udGludWF0aW9uX2Zyb250ZW5kJywnc291cmNlX3dvcmtlcl9jb250aW51YXRpb25fcGFjay5oZXB0YScpKSx3aXJlKQogICAgci5wdWJsaXNoKGZhbWlseVsnbmFtZSddKycvY29udGludWF0aW9uLmltYWdlLmJpbicsYWdncmVnYXRlKQogICAgbWFuaWZlc3Q9ci5tYW5pZmVzdCg4LGZhbWlseVsncm9sZSddLGJ1bmRsZSxyLmNvbXBpbGVyKCksYWdncmVnYXRlLHIuaW52ZW50b3J5KCkpCiAgICByLnB1Ymxpc2goZmFtaWx5WyduYW1lJ10rJy9pbnByb2Nlc3MtbWFuaWZlc3QuanNvbicsbWFuaWZlc3QpCgpkZWYgcHJvZmlsZShyLG0pOgogICAgc2NoZWR1bGVyX21hbmlmZXN0cz1bci5pbXBvcnRfcHJvZHVjdChmWyduYW1lJ10rJy9pbnByb2Nlc3MtbWFuaWZlc3QuanNvbicpIGZvciBmIGluIG1bJ2ZhbWlsaWVzJ11dCiAgICBzY2hlZHVsaW5nPXIubWFuaWZlc3QoOSwwLHIuaW1wb3J0X3Byb2R1Y3QoJ3JlcG9ydC5qc29uJyksKnNjaGVkdWxlcl9tYW5pZmVzdHMsci5pbnZlbnRvcnkoKSk7ci5wdWJsaXNoKCdzY2hlZHVsZXJzLmpzb24nLHNjaGVkdWxpbmcpCiAgICByZWZzPVtdCiAgICBmb3IgbmFtZSxwYXRoIGluIFJFRkVSRU5DRVM6CiAgICAgICAgcHJvZHVjdD1QYXRoKHBhdGgpLm5hbWU7cmF3PXIuaW1wb3J0X3Byb2R1Y3QocHJvZHVjdCk7cmVmcy5hcHBlbmQocmF3KQogICAgICAgIGlmIG5hbWUhPSdqb3VybmFsX2Nvc3QnOnIucHVibGlzaChwYXRoLHJhdywwbzUwMCkKICAgIHdyYXBwZWQ9c2NoZWR1bGluZwogICAgaWYgci5wcm90b2NvbC5udW1iZXIhPScwMSc6CiAgICAgICAgZnJvbSB0b29scy5oaWFfYXJ0aWZhY3RfcGFnZV93b3JrZXJfcmVjaXBlIGltcG9ydCB3cmFwX3BhZ2UsIExFR0FDWV9QUk9GSUxFLCBDVVJSRU5UX1BST0ZJTEUKICAgICAgICBzb3VyY2VfcHJvZmlsZT1DVVJSRU5UX1BST0ZJTEUgaWYgJ25hdGl2ZV9zb3VyY2VfYXV0aG9yaXR5JyBpbiBtIGVsc2UgTEVHQUNZX1BST0ZJTEUKICAgICAgICBwYWdlPXdyYXBfcGFnZShyLHNjaGVkdWxpbmcsc291cmNlX3Byb2ZpbGU9c291cmNlX3Byb2ZpbGUpCiAgICAgICAgZnJvbSB0b29scy5oaWFfY29yZV9jb21wYW5pb25fd29ya2VyX3JlY2lwZSBpbXBvcnQgd3JhcF9jb3JlCiAgICAgICAgd3JhcHBlZD13cmFwX2NvcmUocixwYWdlKQogICAgdmFsdWU9ci5iaW5kKDEsMCxyLnBhY2thZ2UoKSx3cmFwcGVkLCooci5pbXBvcnRfcHJvZHVjdChuYW1lKSBmb3IgXyxuYW1lLF8gaW4gUFJPRklMRV9JTUFHRVMpLCpyZWZzKQogICAgci5wdWJsaXNoKCd3b3JrZXIuanNvbicsdmFsdWUpCgpkZWYgYmFja2VuZF9zb3VyY2VzKCk6CiAgICB0cmVlPWFzdC5wYXJzZSgoUk9PVC8naGVwdGEvaGlhX3Byb2dyYW1fbmF0aXZlLnB5JykucmVhZF90ZXh0KCkpCiAgICBmbj1uZXh0KG4gZm9yIG4gaW4gdHJlZS5ib2R5IGlmIGlzaW5zdGFuY2Uobixhc3QuRnVuY3Rpb25EZWYpIGFuZCBuLm5hbWU9PSdfaW1wbGVtZW50YXRpb25faGFzaCcpCiAgICBsb29wPW5leHQobiBmb3IgbiBpbiBmbi5ib2R5IGlmIGlzaW5zdGFuY2Uobixhc3QuRm9yKSkKICAgIHJldHVybiBhc3QubGl0ZXJhbF9ldmFsKGxvb3AuaXRlcikKCmRlZiBpZGVudGl0eShyLG0pOgogICAgaWRlbnRpdHlfdGFibGU9ci5zb3VyY2UoJ2V4YW1wbGVzL2hpYV9ib290c3RyYXAvd29ya2VyX2luc3RhbGxfaWRlbnRpdHlfcGF0aHMuaGlhc3RkJykKICAgIHdvcmtlcl9waW49ci5pZGVudGl0eSgxLHIuaW52ZW50b3J5KCksaWRlbnRpdHlfdGFibGUpCiAgICBwYXJ0cz1bXQogICAgaWYgJ25hdGl2ZV9zb3VyY2VfYXV0aG9yaXR5JyBpbiBtOgogICAgICAgIGZyb20gdG9vbHMuaGlhX25hdGl2ZV93b3JrZXJfc291cmNlX2F1dGhvcml0eSBpbXBvcnQgQkFDS0VORF9ET01BSU4KICAgICAgICAjIFRoZSBjb21wbGV0ZSBhZG1pdHRlZCBzb3VyY2UgbWFwIGJpbmRzIGV2ZXJ5IG5hdGl2ZSBzb3VyY2UgYnl0ZSB2aWEKICAgICAgICAjIGl0cyBjYXB0dXJlZCBkaWdlc3Q7IGRvIG5vdCByZXRhaW4gYSBwYXJhbGxlbCBob3N0LWxhbmd1YWdlIHNvdXJjZSBoYXNoLgogICAgICAgICMgVGhlIGV4aXN0aW5nIG1hY2hpbmUtcGxhbiwgQUJJLCB1bml0IHNvdXJjZS9pbWFnZSBhbmQgY29udGludWF0aW9uCiAgICAgICAgIyBiaW5kaW5nIHRlcm1zIGJlbG93IGFyZSBpbnRlbnRpb25hbGx5IHByZXNlcnZlZC4KICAgICAgICBwYXJ0cy5leHRlbmQoKHIubGl0ZXJhbChCQUNLRU5EX0RPTUFJTiksd29ya2VyX3BpbixyLmxpdGVyYWwoYidcMCcpKSkKICAgIGVsc2U6CiAgICAgICAgZm9yIG5hbWUgaW4gYmFja2VuZF9zb3VyY2VzKCk6cGFydHMuZXh0ZW5kKChyLmxpdGVyYWwobmFtZS5lbmNvZGUoKStiJ1wwJyksci5zb3VyY2UoJ2hlcHRhLycrbmFtZSksci5saXRlcmFsKGInXDAnKSkpCiAgICAjIFRoZSBjb21wbGV0ZSA0MS1oZWxwZXIgcHJvZmlsZSBkZWxpYmVyYXRlbHkgaGFzIG5vIG1hY2hpbmUtZW5jb2Rpbmcgc2VsZWN0b3IuCiAgICBwYXJ0cy5hcHBlbmQoci5saXRlcmFsKGInbmF0aXZlLW1hY2hpbmUtZW5jb2RpbmdcMFwwJykpCiAgICBwbGFuPXIuY29uY2F0KHIuaGV4ZGlnZXN0KHIuc291cmNlKCdleGFtcGxlcy9oaWFfYm9vdHN0cmFwL21hY2hpbmVfcGxhbi5oZXB0YScpKSxyLmxpdGVyYWwoYic6Jyksci5oZXhkaWdlc3Qoci5pbXBvcnRfcHJvZHVjdCgnbWFjaGluZS1wbGFuL21hY2hpbmUtcGxhbi5pbWFnZS5iaW4nKSkpCiAgICBwYXJ0cy5leHRlbmQoKHIubGl0ZXJhbChiJ25hdGl2ZS1tYWNoaW5lLXBsYW5cMCcpLHBsYW4sci5saXRlcmFsKGInXDAnKSkpCiAgICBmb3IgZmFtaWx5IGluIG1bJ2ZhbWlsaWVzJ11bMTpdOgogICAgICAgIGNvbnRpbnVhdGlvbl9zb3VyY2VzPShmYW1pbHkuZ2V0KCdjb250aW51YXRpb25fcmVzb3VyY2VzJyxtWydjb250aW51YXRpb25fcmVzb3VyY2VzJ10pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICtmYW1pbHkuZ2V0KCdjb250aW51YXRpb25fcnVudGltZScsbVsnY29udGludWF0aW9uX3J1bnRpbWUnXSkpCiAgICAgICAgY29udGludWF0aW9uX3BpbnM9W3IuaGV4ZGlnZXN0KHIuc291cmNlKHApKSBmb3IgcCBpbiBjb250aW51YXRpb25fc291cmNlc10KICAgICAgICBraW5kPWZhbWlseVsnbmFtZSddO2FiaT1yLnNvdXJjZShmYW1pbHlbJ2FiaV9zb3VyY2UnXSkKICAgICAgICBwYXJ0cy5leHRlbmQoKHIubGl0ZXJhbCgoa2luZCsnLWFiaScpLmVuY29kZSgpK2InXDAnKSxhYmksci5saXRlcmFsKGInXDAnKSkpCiAgICAgICAgdmFsdWVzPVtyLmxpdGVyYWwoZmFtaWx5LmdldCgnaW1wbGVtZW50YXRpb25fbGFiZWwnLCduYXRpdmUtJytraW5kKyctdjEnKS5lbmNvZGUoKSksci5oZXhkaWdlc3QoYWJpKSxyLmhleGRpZ2VzdChyLmltcG9ydF9wcm9kdWN0KGtpbmQrJy9wb2xpY3kvbWFuaWZlc3QuanNvbicpKV0KICAgICAgICBmb3IgdW5pdCBpbiBmYW1pbHlbJ3VuaXRzJ106CiAgICAgICAgICAgIHZhbHVlcy5leHRlbmQoKHIubGl0ZXJhbCh1bml0Wydzb3VyY2UnXS5lbmNvZGUoKSksci5oZXhkaWdlc3Qoci5zb3VyY2UodW5pdFsnc291cmNlJ10pKSxyLmhleGRpZ2VzdChyLmltcG9ydF9wcm9kdWN0KGtpbmQrJy9wb2xpY3kvJyt1bml0WyduYW1lJ10rJy8nK3VuaXRbJ2ltYWdlX3BhdGgnXSkpKSkKICAgICAgICBjb250aW51YXRpb249ci56am9pbihbci5saXRlcmFsKGZhbWlseS5nZXQoJ2NvbnRpbnVhdGlvbl9zY2hlbWEnLCdoZXB0YS5oaWEubmF0aXZlLWNvbnRpbnVhdGlvbi1pbnByb2Nlc3MudjEnKS5lbmNvZGUoKSksci5oZXhkaWdlc3Qoci5pbXBvcnRfcHJvZHVjdChraW5kKycvaW5wcm9jZXNzLW1hbmlmZXN0Lmpzb24nKSksci5oZXhkaWdlc3Qoci5pbXBvcnRfcHJvZHVjdChraW5kKycvY29udGludWF0aW9uLmltYWdlLmJpbicpKSwqY29udGludWF0aW9uX3BpbnNdKQogICAgICAgIHZhbHVlcy5hcHBlbmQoci5oZXgoY29udGludWF0aW9uKSkKICAgICAgICBwYXJ0cy5leHRlbmQoKHIubGl0ZXJhbCgoJ25hdGl2ZS0nK2tpbmQpLmVuY29kZSgpK2InXDAnKSxyLnpqb2luKHZhbHVlcyksci5saXRlcmFsKGInXDAnKSkpCiAgICBiYWNrZW5kPXIuZGlnZXN0KHIuY29uY2F0KCpwYXJ0cykpO2NhdGFsb2c9ci5kaWdlc3Qoci5zb3VyY2UoJ2RvY3MvSElBX0FHRU5UX05BVElWRV9UT09MX0NBVEFMT0cuanNvbicpKTtwcm9maWxlPXIuZGlnZXN0KHIuaW1wb3J0X3Byb2R1Y3QoJ3dvcmtlci5qc29uJykpCiAgICBwaW5zPXIuY29uY2F0KGNhdGFsb2csYmFja2VuZCx3b3JrZXJfcGluLHByb2ZpbGUpO3IucmV0YWluKCd3b3JrZXItaWRlbnRpdHktcGlucy5iaW4nLHBpbnMpCgpkZWYgcm9sZXMoa2luZCk6CiAgICBmcm9tIHRvb2xzLmdlbmVyYXRlX2hpYV9yZWFkX2NhcHN1bGUgaW1wb3J0IFJPTEVTIGFzIFJFQUQKICAgIGZyb20gdG9vbHMuZ2VuZXJhdGVfaGlhX3JlYWRvbmx5X3dvcmtlcl9jYXBzdWxlIGltcG9ydCBST0xFUyxOQVRJVkVfUk9MRVMscmVwbGF5X2ludmVudG9yeQogICAgZnJvbSB0b29scy5nZW5lcmF0ZV9oaWFfd29ya2VyX2V2YWx1YXRlX2xhdW5jaGVyIGltcG9ydCBpbnZlbnRvcnkKICAgIHJldHVybiBSRUFEIGlmIGtpbmQ9PSdyZWFkJyBlbHNlIFJPTEVTIGlmIGtpbmQ9PSdyZWFkb25seScgZWxzZSBOQVRJVkVfUk9MRVMgaWYga2luZD09J25hdGl2ZScgZWxzZSBpbnZlbnRvcnkoKSBpZiBraW5kPT0nZXZhbHVhdGUtZnVsbCcgZWxzZSByZXBsYXlfaW52ZW50b3J5KGludGFrZT1raW5kPT0nZXZhbHVhdGUtaW50YWtlJykKCmRlZiBjYXBzdWxlKHIsa2luZCk6CiAgICBvcmRpbmFsPUtJTkRTLmluZGV4KGtpbmQpKzE7Y2hlY2tlcj1yLmxlYWYoJ3NvdXJjZV93b3JrZXJfY2Fwc3VsZV9jaGVja18nK2tpbmQucmVwbGFjZSgnLScsJ18nKSsnLmhlcHRhJyk7cm93cz1bXQogICAgZm9yIGksbmFtZSBpbiBlbnVtZXJhdGUocm9sZXMoa2luZCksMSk6CiAgICAgICAgYm9keT1yLmltcG9ydF9wcm9kdWN0KG5hbWUpO3Bpbj1yLmF1dGhvcml0eShjaGVja2VyLGJvZHksMixpKQogICAgICAgIHJvd3MuYXBwZW5kKHIuY29uY2F0KHIucShpKSxyLmxlbmd0aChib2R5KSxwaW4pKQogICAgcm93X2RhdGE9ci5jb25jYXQoKnJvd3MpO3BpbnM9ci5pbXBvcnRfcHJvZHVjdCgnd29ya2VyLWlkZW50aXR5LXBpbnMuYmluJyk7Y2F0YWxvZz1yLnNvdXJjZSgnZG9jcy9ISUFfQUdFTlRfTkFUSVZFX1RPT0xfQ0FUQUxPRy5qc29uJykKICAgIHJvb3RzPXIucSgwKSBpZiBvcmRpbmFsPD0yIGVsc2Ugci5pbXBvcnRfcHJvZHVjdCgnd29ya2VyLXJvb3RzLmJpbicpO2RvY3M9ci5lbXB0eTthcnRpZmFjdD1yLmVtcHR5O2NvbXBhdD1yLmVtcHR5CiAgICBpZiBvcmRpbmFsPjE6CiAgICAgICAgZnJvbSB0b29scy5nZW5lcmF0ZV9oaWFfZGlzY292ZXJ5X2Jvb3RzdHJhcF9wbGFuIGltcG9ydCBCT09UU1RSQVBfRklMRVMKICAgICAgICBkb2NwYXJ0cz1bci5saXRlcmFsKHN0cnVjdC5wYWNrKCc8OHNRJyxiJ0hJQURCRjAxJyxsZW4oQk9PVFNUUkFQX0ZJTEVTKSkpXQogICAgICAgIGZvciBfLG5hbWUgaW4gQk9PVFNUUkFQX0ZJTEVTOgogICAgICAgICAgICBzb3VyY2U9ci5zb3VyY2UoJ2RvY3MvJytuYW1lKTtkb2NwYXJ0cy5leHRlbmQoKHIucShsZW4obmFtZSkpLHIubGVuZ3RoKHNvdXJjZSksci5saXRlcmFsKG5hbWUuZW5jb2RlKCkpLHNvdXJjZSkpCiAgICAgICAgZG9jcz1yLmNvbmNhdCgqZG9jcGFydHMpCiAgICBpZiBvcmRpbmFsPjI6CiAgICAgICAgY29tcGF0PXIuc291cmNlKCdleGFtcGxlcy9oaWFfYm9vdHN0cmFwL3dvcmtlcl92ZXJpZmllcl9jb21wYXQuanNvbicpCiAgICAgICAgcmVxdWVzdD1yLmJpbmQoNiwwLHBpbnMscm9vdHMpO2FydGlmYWN0PXIucnVuKHIuaW1wb3J0X3Byb2R1Y3QoJ2hpYS1hZ2VudC1kaXNjb3ZlcnknKSxyZXF1ZXN0LDApCiAgICByYXc9ci5iaW5kKDUsb3JkaW5hbCxwaW5zLGNhdGFsb2cscm9vdHMsY29tcGF0LGRvY3MsYXJ0aWZhY3Qscm93X2RhdGEpO3IuYXV0aG9yaXR5KGNoZWNrZXIscmF3LDEsMCkKICAgIHIucHVibGlzaChraW5kKyctd29ya2VyLWNhcHN1bGUuYmluJyxyYXcpCiAgICByLnB1Ymxpc2goa2luZCsnLXdvcmtlci5qc29uJyxyLmJpbmQoNyxvcmRpbmFsLHJhdyxyLmltcG9ydF9wcm9kdWN0KCdoaWEtYWdlbnQtJytraW5kKyctbGF1bmNoZXInKSxyLnBhY2thZ2UoKSkpCgpkZWYgZW50cnkocixtKToKICAgIHBvbGljeT0nZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC9pbnN0YWxsZWRfd29ya2VyX2VudHJ5LmhlcHRhJztyLmNvbXBpbGVfcGF0aHMoW3BvbGljeV0pCiAgICBjb25maWc9ci5iaW5kKDMsMCxyLmltcG9ydF9wcm9kdWN0KCd3b3JrZXIuanNvbicpLHIuaW1wb3J0X3Byb2R1Y3QoJ2V2YWx1YXRlLWZ1bGwtd29ya2VyLWNhcHN1bGUuYmluJyksci5pbXBvcnRfcHJvZHVjdCgnaGlhLWFnZW50LWV2YWx1YXRlLWZ1bGwtbGF1bmNoZXInKSxyLmltcG9ydF9wcm9kdWN0KCd3b3JrZXItaWRlbnRpdHktcGlucy5iaW4nKSxyLmltcG9ydF9wcm9kdWN0KCd3b3JrZXItcm9vdHMuYmluJyksci5wYWNrYWdlKCkpCiAgICBjb2RlPXIuY29uY2F0KHIuY29tcGlsZWRbcG9saWN5XSxjb25maWcsci5sZW5ndGgoY29uZmlnKSk7d2lyZT1yLmNvbmNhdChyLmxpdGVyYWwoYidISUFXRVAwMScpLHIubGVuZ3RoKGNvZGUpLGNvZGUpCiAgICBlbGY9ci5ydW4oci5pbXBvcnRfcHJvZHVjdCgnaGlhLWluc3RhbGxlZC13b3JrZXItZW50cnktcGFjaycpLHdpcmUsMCkKICAgIHBhY2tlcj1yLnNvdXJjZSgnZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC9pbnN0YWxsZWRfd29ya2VyX2VudHJ5X3BhY2tlci5oZXB0YScpO2FkYXB0ZXI9ci5zb3VyY2UoJ3Rvb2xzL2hpYV9pbnN0YWxsZWRfd29ya2VyX2VudHJ5LlMnKQogICAgaW5zdHJ1Y3Rpb25zPXIubGl0ZXJhbCgoc3RydWN0LnBhY2soJzxRJywxKStiJ1x4ZTgnKSozKQogICAgci5ub2RlKDEwLCgyLDMsZWxmLGNvZGUscGFja2VyLGFkYXB0ZXIsci5xKDAsMCwwKSxpbnN0cnVjdGlvbnMpKQogICAgYnJpZGdlPXIuaW1wb3J0X3Byb2R1Y3QoJ2hpYS1tY3Atam9iLWJyaWRnZScpCiAgICByLnB1Ymxpc2goJ2NvbnRyb2xsZXIvaGlhLW1jcC1qb2ItYnJpZGdlJyxicmlkZ2UsMG81MDAsci5kaWdlc3QoYnJpZGdlKSkKICAgIHIucHVibGlzaCgnaGlhLWFnZW50LXdvcmtlcicsZWxmLDBvNTAwKQogICAgaWYgci5wcm90b2NvbC5udW1iZXIgPT0gJzAzJzoKICAgICAgICBmcm9tIHRvb2xzLmdlbmVyYXRlX2hpYV93b3JrZXJfaW5zdGFsbF9tY3BfcHJvZmlsZSBpbXBvcnQgcHVibGlzaF9kZWZhdWx0X21jcAogICAgICAgIHB1Ymxpc2hfZGVmYXVsdF9tY3AocikKICAgICAgICBmcm9tIHRvb2xzLmdlbmVyYXRlX2hpYV93b3JrZXJfaW5zdGFsbF93b3Jrc3BhY2UgaW1wb3J0IHB1Ymxpc2hfd29ya3NwYWNlCiAgICAgICAgcHVibGlzaF93b3Jrc3BhY2UocikKCmRlZiByZWNpcGVzKG5hdGl2ZV9zb3VyY2VfYXV0aG9yaXR5PU5vbmUsICosIHByb3RvY29sPScwMycpOgogICAgbT13b3JrZXJfbW9kZWwoUk9PVCxuYXRpdmVfc291cmNlX2F1dGhvcml0eSxwcm90b2NvbD1wcm90b2NvbCk7cmVzdWx0PXt9CiAgICBmb3Iga2luZCBpbiBTVEFHRVM6CiAgICAgICAgcj1Xb3JrZXJSZWNpcGUocHJvdG9jb2wpCiAgICAgICAgaWYga2luZD09J2hlbHBlcnMnOmhlbHBlcnMocixtKQogICAgICAgIGVsaWYga2luZD09J3JlcG9ydCc6cmVwb3J0KHIsbSkKICAgICAgICBlbGlmIGtpbmQ9PSdwcm9maWxlJzpwcm9maWxlKHIsbSkKICAgICAgICBlbGlmIGtpbmQ9PSdpZGVudGl0eSc6aWRlbnRpdHkocixtKQogICAgICAgIGVsaWYga2luZD09J2VudHJ5JzplbnRyeShyLG0pCiAgICAgICAgZWxpZiBraW5kPT0nc2VydmljZV9zbG90X2xlYXNlJzoKICAgICAgICAgICAgZnJvbSB0b29scy5nZW5lcmF0ZV9oaWFfd29ya2VyX2luc3RhbGxfc2VydmljZV9zbG90X2xlYXNlIGltcG9ydCBzZXJ2aWNlX3Nsb3RfbGVhc2UKICAgICAgICAgICAgc2VydmljZV9zbG90X2xlYXNlKHIsbSkKICAgICAgICBlbGlmIGtpbmQ9PSdjb25maWd1cmF0aW9uJzpjb250aW51ZQogICAgICAgIGVsaWYga2luZC5yZXBsYWNlKCdfJywnLScpIGluIEtJTkRTOmNhcHN1bGUocixraW5kLnJlcGxhY2UoJ18nLCctJykpCiAgICAgICAgZWxzZTpzY2hlZHVsZXIocixuZXh0KGYgZm9yIGYgaW4gbVsnZmFtaWxpZXMnXSBpZiBmWydtb2R1bGUnXT09a2luZCkpCiAgICAgICAgci5yZWxlYXNlX2RlYWRfdmlld3MoKQogICAgICAgIHJlc3VsdFtraW5kXT1yCiAgICByZXR1cm4gcmVzdWx0CgpkZWYgbWFpbigpOgogICAgcD1hcmdwYXJzZS5Bcmd1bWVudFBhcnNlcihkZXNjcmlwdGlvbj1fX2RvY19fKTtwLmFkZF9hcmd1bWVudCgnLS1jaGVjaycsYWN0aW9uPSdzdG9yZV90cnVlJyk7cC5hZGRfYXJndW1lbnQoJy0tbmF0aXZlLXNvdXJjZS1hdXRob3JpdHknLHR5cGU9UGF0aCk7cC5hZGRfYXJndW1lbnQoJy0tcHJvdG9jb2wnLGNob2ljZXM9UFJPVE9DT0xTLGRlZmF1bHQ9JzAzJyk7YT1wLnBhcnNlX2FyZ3MoKTtyZWNvcmRzPVtdCiAgICBmb3Iga2luZCxyIGluIHJlY2lwZXMoYS5uYXRpdmVfc291cmNlX2F1dGhvcml0eSxwcm90b2NvbD1hLnByb3RvY29sKS5pdGVtcygpOgogICAgICAgIHJhdz1yLmJpbmFyeSgpO3RhcmdldD1ST09UL3JlY2lwZV9wYXRoKGEucHJvdG9jb2wsa2luZCkKICAgICAgICBpZiBhLmNoZWNrOgogICAgICAgICAgICBpZiB0YXJnZXQucmVhZF9ieXRlcygpIT1yYXc6cmFpc2UgU3lzdGVtRXhpdChraW5kKycgZGlmZmVycycpCiAgICAgICAgZWxzZTp0YXJnZXQud3JpdGVfYnl0ZXMocmF3KQogICAgICAgIHJlY29yZHMuYXBwZW5kKHsna2luZCc6a2luZCwnbm9kZXMnOmxlbihyLm5vZGVzKSwnaGFuZGxlcyc6ci5uZXh0X2hhbmRsZS0xLCdwdWJsaXNoZWQnOmxlbihyLnB1Ymxpc2hlZCksJ2J5dGVzJzpsZW4ocmF3KSwnc2hhMjU2JzpzaGEyNTYocmF3KS5oZXhkaWdlc3QoKSwnb3V0cHV0cyc6ci5wdWJsaXNoZWR9KQogICAgcHJpbnQoanNvbi5kdW1wcyhyZWNvcmRzLGluZGVudD0yKSkKaWYgX19uYW1lX189PSdfX21haW5fXyc6bWFpbigpCg=="
  },
  "examples/hia_bootstrap/worker_install_entry.hiastd": {
    "bytes": 14311,
    "sha256": "ad448306b1c8f1b117948df5b8851bd1c5415b8b5bc08e2759325083fae608f3",
    "git_blob": "6dfcb22cca675305b506fd2b81399630a77390ed",
    "base64": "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AAAAAAAAAAAAAAAAAAAGAAAAAAAAABEAAAAAAAAAFgAAAAAAAAABAAAAAAAAAAAAAAAAAAAABgAAAAAAAAARAAAAAAAAABcAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAcAAAAAAAAAEQAAAAAAAAAYAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAIAAAAAAAAABEAAAAAAAAAGQAAAAAAAAABAAAAAAAAAAAAAAAAAAAACQAAAAAAAAARAAAAAAAAABoAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAoAAAAAAAAAEQAAAAAAAAAbAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAALAAAAAAAAABAAAAAAAAAAHAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAFgAAAAAAAAAGAAAAAAAAABcAAAAAAAAABwAAAAAAAAAYAAAAAAAAAAgAAAAAAAAAGQAAAAAAAAAJAAAAAAAAABoAAAAAAAAACgAAAAAAAAAbAAAAAAAAAAsAAAAAAAAAFgAAAAAAAAAAAAAAAAAAAAoAAAAAAAAAAAAAAAAAAAAaAAAAAAAAABkAAAAAAAAAGAAAAAAAAAAXAAAAAAAAABYAAAAAAAAACgAAAAAAAAAJAAAAAAAAAAgAAAAAAAAABwAAAAAAAAAGAAAAAAAAABAAAAAAAAAAHQAAAAAAAAACAAAAAAAAAAAAAAAAAAAAFQAAAAAAAAAcAAAAAAAAABYAAAAAAAAAAAAAAAAAAAACAAAAAAAAAAAAAAAAAAAAHAAAAAAAAAAVAAAAAAAAAAYAAAAAAAAAHgAAAAAAAAADAAAAAAAAAAAAAAAAAAAADQAAAAAAAAADAAAAAAAAAB0AAAAAAAAAFgAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAdAAAAAAAAAA0AAAAAAAAADAAAAAAAAAARAAAAAAAAAB8AAAAAAAAAAQAAAAAAAAAAAAAAAAAAAB4AAAAAAAAAEAAAAAAAAAAgAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAFAAAAAAAAAB4AAAAAAAAAHwAAAAAAAAAWAAAAAAAAAAAAAAAAAAAABQAAAAAAAAAAAAAAAAAAAB8AAAAAAAAAHgAAAAAAAAAFAAAAAAAAAAMAAAAAAAAAAgAAAAAAAAAMAAAAAAAAACEAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAEhJQVdFUDAxEQAAAAAAAAAiAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAgAAAAAAAAABAAAAAAAAAAIwAAAAAAAAADAAAAAAAAAAAAAAAAAAAAIQAAAAAAAAAiAAAAAAAAACAAAAAAAAAAFgAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAAAAAAAiAAAAAAAAACEAAAAAAAAACwAAAAAAAAAkAAAAAAAAAAAAAAAAAAAAHwAAAAAAAABoaWEtaW5zdGFsbGVkLXdvcmtlci1lbnRyeS1wYWNrBgAAAAAAAAAlAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAkAAAAAAAAAAAAAAAAAAAAIwAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAACQAAAAAAAAAIwAAAAAAAAABAAAAAAAAACYAAAAAAAAAAQAAAAAAAAB1AAAAAAAAAEhJQVJBVzAxAQAAAAAAAAAjAAAAAAAAADoAAAAAAAAAaW5zdGFsbGVkX3dvcmtlcl9lbnRyeV9wYWNrZXIuaGVwdGFleGFtcGxlcy9oaWFfYm9vdHN0cmFwL2luc3RhbGxlZF93b3JrZXJfZW50cnlfcGFja2VyLmhlcHRhBAAAAAAAAAAnAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAmAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAAAAAAAAACgAAAAAAAAAAQAAAAAAAABWAAAAAAAAAEhJQVJBVzAxAQAAAAAAAAAcAAAAAAAAACIAAAAAAAAAaGlhX2luc3RhbGxlZF93b3JrZXJfZW50cnkuU3Rvb2xzL2hpYV9pbnN0YWxsZWRfd29ya2VyX2VudHJ5LlMEAAAAAAAAACkAAAAAAAAAAwAAAAAAAAAAAAAAAAAAACgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAAKgAAAAAAAAAAAAAAAAAAABsAAAAAAAAAAQAAAAAAAADoAQAAAAAAAADoAQAAAAAAAADoDAAAAAAAAAArAAAAAAAAAAAAAAAAAAAAGAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKAAAAAAAAAAAAAAAAAAAACAAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAwAAAAAAAAAlAAAAAAAAACAAAAAAAAAAJwAAAAAAAAApAAAAAAAAACsAAAAAAAAAKgAAAAAAAAAWAAAAAAAAAAAAAAAAAAAABwAAAAAAAAAAAAAAAAAAACsAAAAAAAAAKgAAAAAAAAApAAAAAAAAACgAAAAAAAAAJwAAAAAAAAAmAAAAAAAAACAAAAAAAAAACwAAAAAAAAAsAAAAAAAAAAAAAAAAAAAAEgAAAAAAAABoaWEtbWNwLWpvYi1icmlkZ2UNAAAAAAAAAC0AAAAAAAAAAQAAAAAAAAAAAAAAAAAAACwAAAAAAAAAFAAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAHQAAAAAAAAAsAAAAAAAAAEABAAAAAAAALQAAAAAAAABjb250cm9sbGVyL2hpYS1tY3Atam9iLWJyaWRnZRYAAAAAAAAAAAAAAAAAAAACAAAAAAAAAAAAAAAAAAAALQAAAAAAAAAsAAAAAAAAABQAAAAAAAAAAAAAAAAAAAADAAAAAAAAABAAAAAAAAAAJQAAAAAAAABAAQAAAAAAAAAAAAAAAAAAaGlhLWFnZW50LXdvcmtlchYAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAJQAAAAAAAAALAAAAAAAAAC4AAAAAAAAAAAAAAAAAAAAXAAAAAAAAAGhpYS1tY3Atc2VydmljZS1qb2JzLXYxDQAAAAAAAAAvAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAuAAAAAAAAABcAAAAAAAAAAAAAAAAAAAADAAAAAAAAACcAAAAAAAAALgAAAAAAAABAAQAAAAAAAC8AAAAAAAAAaGlhLW1jcC1zZXJ2aWNlLWpvYnMtdjEAaGlhLW1jcC1zZXJ2aWNlFgAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAuAAAAAAAAAAsAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAA8AAAAAAAAAaGlhLW1jcC1zZXJ2aWNlDQAAAAAAAAAxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAwAAAAAAAAABcAAAAAAAAAAAAAAAAAAAADAAAAAAAAACgAAAAAAAAAMAAAAAAAAABAAQAAAAAAADEAAAAAAAAAaGlhLW1jcC1zZXJ2aWNlAGhpYS1tY3Atc2VydmljZS1sZWdhY3kxNBYAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAALAAAAAAAAADIAAAAAAAAAAAAAAAAAAAAbAAAAAAAAAGhpYS1tY3Atam9iLWNvbnRyb2wtdjEuanNvbg0AAAAAAAAAMwAAAAAAAAABAAAAAAAAAAAAAAAAAAAAMgAAAAAAAAAXAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAA3AAAAAAAAADIAAAAAAAAAAAEAAAAAAAAzAAAAAAAAAGhpYS1tY3Atam9iLWNvbnRyb2wtdjEuanNvbgBoaWEtbWNwLWpvYi1jb250cm9sLXYxLmpzb24WAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAADIAAAAAAAAACwAAAAAAAAA0AAAAAAAAAAAAAAAAAAAAKQAAAAAAAABISUFfSk9CX0NPTlRST0xfVjFfQ0FUQUxPR19FWFRFTlNJT04uanNvbg0AAAAAAAAANQAAAAAAAAABAAAAAAAAAAAAAAAAAAAANAAAAAAAAAAXAAAAAAAAAAAAAAAAAAAAAwAAAAAAAABTAAAAAAAAADQAAAAAAAAAAAEAAAAAAAA1AAAAAAAAAEhJQV9KT0JfQ09OVFJPTF9WMV9DQVRBTE9HX0VYVEVOU0lPTi5qc29uAEhJQV9KT0JfQ09OVFJPTF9WMV9DQVRBTE9HX0VYVEVOU0lPTi5qc29uFgAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAwAAAAAAAAANgAAAAAAAAAAAAAAAAAAAOcCAAAAAAAAeyJjYXRhbG9nX2V4dGVuc2lvbiI6IkhJQV9KT0JfQ09OVFJPTF9WMV9DQVRBTE9HX0VYVEVOU0lPTi5qc29uIiwiY29tcGF0aWJpbGl0eV9leGVjdXRhYmxlIjoiaGlhLW1jcC1zZXJ2aWNlLWxlZ2FjeTE0IiwiY29tcGF0aWJpbGl0eV9wdWJsaWNfdG9vbF9jb3VudCI6MTQsImNvbXBhdGliaWxpdHlfcmVsZWFzZV9tZW1iZXIiOiJoaWEtbWNwLXNlcnZpY2UiLCJjb250cm9sbGVyX3NjaGVtYSI6ImhlcHRhLmhpYS5tY3AuY29udHJvbGxlci52MjYiLCJkZWZhdWx0X2V4ZWN1dGFibGUiOiJoaWEtbWNwLXNlcnZpY2UiLCJkZWZhdWx0X3Byb2ZpbGUiOiJoZXB0YS5oaWEuam9iLWNvbnRyb2wudjEiLCJkZWZhdWx0X3B1YmxpY190b29sX2NvdW50IjoxNiwiZGVmYXVsdF9yZWxlYXNlX21lbWJlciI6ImhpYS1tY3Atc2VydmljZS1qb2JzLXYxIiwib3JpZ2luYWxfY2F0YWxvZ19yZXBsYWNlZCI6ZmFsc2UsInJ1bnRpbWVfYXJndW1lbnRzIjpbInJ1bnRpbWVfY29uZmlnIiwicnVudGltZV9jb25maWdfc2hhMjU2IiwiY29udHJvbGxlcl9tYW5pZmVzdCIsImNvbnRyb2xsZXJfbWFuaWZlc3Rfc2hhMjU2Il0sInJ1bnRpbWVfY29uZmlnIjoicnVudGltZS1jb25maWcuanNvbiIsInNjaGVtYSI6ImhlcHRhLmhpYS5pbnN0YWxsZWQtbmF0aXZlLW1jcC1zZWxlY3Rpb24udjEiLCJzb3VyY2VfcHJvZmlsZSI6ImhpYS1tY3Atam9iLWNvbnRyb2wtdjEuanNvbiIsIndvcmtlcl9wcm90b2NvbCI6IjAzIiwiZmlsZXMiOnsMAAAAAAAAADcAAAAAAAAAAAAAAAAAAAAtAAAAAAAAACJISUFfSk9CX0NPTlRST0xfVjFfQ0FUQUxPR19FWFRFTlNJT04uanNvbiI6IgEAAAAAAAAAOAAAAAAAAAABAAAAAAAAAAgBAAAAAAAASElBS09CSjEDAAAAAAAAABkAAAAAAAAAOwAAAAAAAABzb3VyY2VfYnVpbGRfcG9saWN5LmhlcHRhZXhhbXBsZXMvaGlhX2Jvb3RzdHJhcC9zb3VyY2Vfd29ya2VyX2luc3RhbGxfaWRlbnRpdHkuaGVwdGEOAAAAAAAAACUAAAAAAAAAc2VsZmhvc3QuaGVwdGFleGFtcGxlcy9oaWFfYm9vdHN0cmFwL3NlbGZob3N0LmhlcHRhGQAAAAAAAAAwAAAAAAAAAHNvdXJjZV9idWlsZF9wYWNrZXIuaGVwdGFleGFtcGxlcy9oaWFfYm9vdHN0cmFwL3NvdXJjZV9idWlsZF9wYWNrZXIuaGVwdGEDAAAAAAAAADkAAAAAAAAAAQAAAAAAAAAAAAAAAAAAADgAAAAAAAAABAAAAAAAAAA6AAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAADoAAAAAAAAABAAAAAAAAAA7AAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA4AAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAADsAAAAAAAAABAAAAAAAAAA8AAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA4AAAAAAAAAAIAAAAAAAAAAAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAADwAAAAAAAAABAAAAAAAAAA9AAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA5AAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAD0AAAAAAAAABAAAAAAAAAA+AAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA5AAAAAAAAAAEAAAAAAAAAAQAAAAAAAAAEAAAAAAAAAD8AAAAAAAAAAwAAAAAAAAAAAAAAAAAAADkAAAAAAAAAAgAAAAAAAAABAAAAAAAAABYAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAPwAAAAAAAAAIAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAD4AAAAAAAAAFAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAD4AAAAAAAAAFAAAAAAAAAAMAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAYAAAAAAAAAEhJQVdJRDAxAgAAAAAAAAABAAAAAAAAABEAAAAAAAAAQQAAAAAAAAABAAAAAAAAAAAAAAAAAAAANQAAAAAAAAAQAAAAAAAAAEIAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAEEAAAAAAAAANQAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAEEAAAAAAAAANQAAAAAAAAAQAAAAAAAAAEMAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAQgAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAEIAAAAAAAAABgAAAAAAAABEAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAA5AAAAAAAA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"
  }
}


def retained_workspace_input(name):
    domains = {ENTRY_AUTHOR: "workspace_author", ENTRY_RECIPE: "workspace_recipe"}
    if set(RETAINED_WORKSPACE_INPUTS) != set(domains) or name not in domains:
        raise ValueError("retained workspace input inventory differs")
    row = RETAINED_WORKSPACE_INPUTS[name]
    if set(row) != {"bytes", "sha256", "git_blob", "base64"}:
        raise ValueError("retained workspace input record differs")
    if (row["bytes"], row["sha256"], row["git_blob"]) != ENTRY_DOMAINS[domains[name]]:
        raise ValueError("retained workspace complete input pin differs")
    raw = base64.b64decode(row["base64"], validate=True)
    return entry_bytes(raw, domains[name])


@contextmanager
def retained_workspace_entry_scope():
    """Execute old methods in their full fixed source/catalog/recipe domain."""
    from tools import generate_hia_worker_install_recipes as current
    author_raw = retained_workspace_input(ENTRY_AUTHOR)
    recipe_raw = retained_workspace_input(ENTRY_RECIPE)
    # Capture the real catalog before ROOT is redirected. Its complete old
    # bytes are checked by the existing retained-catalog guard.
    with retained_public_catalog_scope(), tempfile.TemporaryDirectory(
            prefix="hia-entry-retained-workspace-") as folder:
        root = Path(folder)
        for name, raw in ((ENTRY_AUTHOR, author_raw), (ENTRY_RECIPE, recipe_raw)):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        module = types.ModuleType("_complete_retained_workspace_entry_fixture")
        module.__file__ = str(root / ENTRY_AUTHOR)
        exec(compile(author_raw, module.__file__, "exec", dont_inherit=True),
             module.__dict__)
        with patch.object(current, "WorkerRecipe", module.WorkerRecipe), \
             patch.object(current, "entry", module.entry), \
             patch.dict(globals(), {"ROOT": root}):
            yield


RETAINED_COMPATIBILITY_PROTOCOL = {
  "bytes": 3399,
  "sha256": "4c54be46a0ec54d030b7497cc30f80a68b7475549fe4c57e9b65f3c00916045b",
  "git_blob": "679052f981695580c6a8727fba94822cfff549b6",
  "base64": "IiIiRXhwbGljaXQgZGV2ZWxvcG1lbnQgZGVzY3JpcHRpb25zIG9mIHRoZSB0aHJlZSBuYXRpdmUgV29ya2VyIHByb3RvY29scy4KCk9ubHkgcHJvdG9jb2wgMDMgaXMgdGhlIG9yZGluYXJ5IHJlbGVhc2UgZW50cnkuIFByb3RvY29scyAwMSBhbmQgMDIgaGF2ZQpzZXBhcmF0ZSByZWFsIGluc3RhbGxhdGlvbiBvd25lcnMgYW5kIGFyZSByZXRhaW5lZCBmb3IgY29tcGxldGUgY29tcGF0aWJpbGl0eQpxdWFsaWZpY2F0aW9uLiBObyBydW50aW1lIGhvc3QtbGFuZ3VhZ2Ugc2VsZWN0b3IgaXMgaW5zdGFsbGVkLgoiIiIKZnJvbSBkYXRhY2xhc3NlcyBpbXBvcnQgZGF0YWNsYXNzCgpERUZBVUxUX1BST1RPQ09MID0gIjAzIgpQUk9UT0NPTFMgPSAoIjAxIiwgIjAyIiwgIjAzIikKCgpAZGF0YWNsYXNzKGZyb3plbj1UcnVlKQpjbGFzcyBXb3JrZXJQcm90b2NvbDoKICAgIG51bWJlcjogc3RyCiAgICBvcHRpb25zX21hZ2ljOiBieXRlcwogICAgcmVxdWVzdF9tYWdpYzogYnl0ZXMKICAgIHRhYmxlX21hZ2ljOiBieXRlcwogICAgbWFuaWZlc3Rfc291cmNlOiBzdHIKICAgIG1hbmlmZXN0X3RhYmxlOiBzdHIKICAgIG1hbmlmZXN0X3NwZWM6IHN0cgogICAgaW5zdGFsbF9zdGVtOiBzdHIKICAgIG93bmVyX2V4ZWN1dGFibGU6IHN0cgogICAgZW50cnlfZXhlY3V0YWJsZTogc3RyCiAgICBoZWxwZXJfY291bnQ6IGludAogICAgcmVjb3JkX2NvdW50OiBpbnQKICAgIGNvcmVfcHJvZmlsZTogc3RyCgoKZGVmIHByb3RvY29sKG51bWJlcjogc3RyID0gREVGQVVMVF9QUk9UT0NPTCkgLT4gV29ya2VyUHJvdG9jb2w6CiAgICBpZiB0eXBlKG51bWJlcikgaXMgbm90IHN0ciBvciBudW1iZXIgbm90IGluIFBST1RPQ09MUzoKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCJXb3JrZXIgcHJvdG9jb2wgbXVzdCBiZSBleHBsaWNpdGx5IDAxLCAwMiwgb3IgMDMiKQogICAgbWFuaWZlc3QgPSB7CiAgICAgICAgIjAxIjogKCJzb3VyY2Vfd29ya2VyX21hbmlmZXN0X2NvbXBhdF92MSIsICJ3b3JrZXJfbWFuaWZlc3RfY29tcGF0X3YxX3RhYmxlcyIsCiAgICAgICAgICAgICAgICJISUFfV09SS0VSX01BTklGRVNUX0NPTVBBVF9WMV9SRUNPUkRTIiksCiAgICAgICAgIjAyIjogKCJzb3VyY2Vfd29ya2VyX21hbmlmZXN0X2N1cnJlbnQiLCAid29ya2VyX21hbmlmZXN0X2N1cnJlbnRfdGFibGVzIiwKICAgICAgICAgICAgICAgIkhJQV9XT1JLRVJfTUFOSUZFU1RfQ1VSUkVOVF9SRUNPUkRTIiksCiAgICAgICAgIjAzIjogKCJzb3VyY2Vfd29ya2VyX21hbmlmZXN0X2RlZmF1bHQiLCAid29ya2VyX21hbmlmZXN0X2RlZmF1bHRfdGFibGVzIiwKICAgICAgICAgICAgICAgIkhJQV9XT1JLRVJfTUFOSUZFU1RfREVGQVVMVF9SRUNPUkRTIiksCiAgICB9W251bWJlcl0KICAgIHN1ZmZpeCA9ICIiIGlmIG51bWJlciA9PSBERUZBVUxUX1BST1RPQ09MIGVsc2UgIl92IiArIHN0cihpbnQobnVtYmVyKSkKICAgIHJldHVybiBXb3JrZXJQcm90b2NvbCgKICAgICAgICBudW1iZXI9bnVtYmVyLAogICAgICAgIG9wdGlvbnNfbWFnaWM9KCJISUFXT1AiICsgbnVtYmVyKS5lbmNvZGUoImFzY2lpIiksCiAgICAgICAgcmVxdWVzdF9tYWdpYz0oIkhJQVdNRiIgKyBudW1iZXIpLmVuY29kZSgiYXNjaWkiKSwKICAgICAgICB0YWJsZV9tYWdpYz0oIkhJQVdNVCIgKyBudW1iZXIpLmVuY29kZSgiYXNjaWkiKSwKICAgICAgICBtYW5pZmVzdF9zb3VyY2U9ImV4YW1wbGVzL2hpYV9ib290c3RyYXAvIiArIG1hbmlmZXN0WzBdICsgIi5oZXB0YSIsCiAgICAgICAgbWFuaWZlc3RfdGFibGU9ImV4YW1wbGVzL2hpYV9ib290c3RyYXAvIiArIG1hbmlmZXN0WzFdICsgIi5oaWFzdGQiLAogICAgICAgIG1hbmlmZXN0X3NwZWM9ImRvY3MvIiArIG1hbmlmZXN0WzJdICsgIi5qc29uIiwKICAgICAgICBpbnN0YWxsX3N0ZW09Indvcmtlcl9pbnN0YWxsIiArIHN1ZmZpeCwKICAgICAgICBvd25lcl9leGVjdXRhYmxlPSJoaWEtd29ya2VyLWluc3RhbGwtb3duZXIiLAogICAgICAgIGVudHJ5X2V4ZWN1dGFibGU9ImhpYS13b3JrZXItaW5zdGFsbCIsCiAgICAgICAgaGVscGVyX2NvdW50PXsiMDEiOiAzNywgIjAyIjogNDEsICIwMyI6IDQ1fVtudW1iZXJdLAogICAgICAgIHJlY29yZF9jb3VudD17IjAxIjogMTMwLCAiMDIiOiAxMzQsICIwMyI6IDE0NX1bbnVtYmVyXSwKICAgICAgICBjb3JlX3Byb2ZpbGU9InYyIiBpZiBudW1iZXIgPT0gIjAzIiBlbHNlICJ2MSIsCiAgICApCgoKZGVmIHJlY2lwZV9wYXRoKG51bWJlcjogc3RyLCBraW5kOiBzdHIpIC0+IHN0cjoKICAgIGZyb20gdG9vbHMuZ2VuZXJhdGVfaGlhX3dvcmtlcl9pbnN0YWxsX293bmVyIGltcG9ydCBTVEFHRVMKICAgIHNlbGVjdGVkID0gcHJvdG9jb2wobnVtYmVyKQogICAgaWYgdHlwZShraW5kKSBpcyBub3Qgc3RyIG9yIGtpbmQgbm90IGluIFNUQUdFUzoKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCJ1bmtub3duIFdvcmtlciBpbnN0YWxsYXRpb24gc3RhZ2UiKQogICAgcmV0dXJuICJleGFtcGxlcy9oaWFfYm9vdHN0cmFwLyIgKyBzZWxlY3RlZC5pbnN0YWxsX3N0ZW0gKyAiXyIgKyBraW5kICsgIi5oaWFzdGQiCgoKIyBTb3VyY2UgZmlsdGVyIHJvbGVzIGhhdmUgZml4ZWQgY2Fub25pY2FsIG1vZHVsZSBhbmQgbmFtZWQtc291cmNlIGlkZW50aXRpZXMuCiMgUHJvdG9jb2wtc3BlY2lmaWMgYnl0ZXMgYW5kIHBhdGhzIHJlbWFpbiBzZXBhcmF0ZTsgbm8gY2FwdHVyZWQgc291cmNlIGlzIHJld3JpdHRlbi4KZGVmIGNhbm9uaWNhbF9tb2R1bGUobnVtYmVyOiBzdHIsIHBoeXNpY2FsX21vZHVsZTogc3RyKSAtPiBzdHI6CiAgICBzZWxlY3RlZCA9IHByb3RvY29sKG51bWJlcikKICAgIGtpbmRzID0gKCJvd25lciIsICJkYWciLCAib3duZXJfcGFja2VyIiwgImVudHJ5IiwgImVudHJ5X3BhY2tlciIsICJlbnRyeV9iaW5kIikKICAgIGZvciBraW5kIGluIGtpbmRzOgogICAgICAgIGlmIHR5cGUocGh5c2ljYWxfbW9kdWxlKSBpcyBzdHIgYW5kIHBoeXNpY2FsX21vZHVsZSA9PSBzZWxlY3RlZC5pbnN0YWxsX3N0ZW0gKyAiXyIgKyBraW5kOgogICAgICAgICAgICByZXR1cm4gIndvcmtlcl9pbnN0YWxsXyIgKyBraW5kCiAgICByYWlzZSBWYWx1ZUVycm9yKCJ1bmtub3duIHBoeXNpY2FsIFdvcmtlciBtb2R1bGUgZm9yIHRoaXMgcHJvdG9jb2wiKQoKCmRlZiBtZW1iZXJfc291cmNlX21hcChudW1iZXI6IHN0cikgLT4gZGljdFtzdHIsIHN0cl06CiAgICBzZWxlY3RlZCA9IHByb3RvY29sKG51bWJlcikKICAgIHJldHVybiB7Indvcmtlcl9pbnN0YWxsXyIgKyBraW5kICsgIi5oZXB0YSI6IHNlbGVjdGVkLmluc3RhbGxfc3RlbSArICJfIiArIGtpbmQgKyAiLmhlcHRhIgogICAgICAgICAgICBmb3Iga2luZCBpbiAoIm93bmVyIiwgImRhZyIsICJvd25lcl9wYWNrZXIiKX0K"
}


def retained_protocol_input():
    row = RETAINED_COMPATIBILITY_PROTOCOL
    if set(row) != {"bytes", "sha256", "git_blob", "base64"}:
        raise ValueError("retained Worker protocol record differs")
    raw = base64.b64decode(row["base64"], validate=True)
    actual = (len(raw), sha256(raw).hexdigest(),
              sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest())
    if actual != (3399, "4c54be46a0ec54d030b7497cc30f80a68b7475549fe4c57e9b65f3c00916045b",
                  "679052f981695580c6a8727fba94822cfff549b6"):
        raise ValueError("retained complete Worker protocol module differs")
    if actual != (row["bytes"], row["sha256"], row["git_blob"]):
        raise ValueError("retained Worker protocol metadata differs")
    return raw


@contextmanager
def retained_compatibility_entry_scope():
    """Keep the complete ce9 01/02 controls outside the current 03 product."""
    import tools as package
    from tools import generate_hia_worker_install_recipes as current
    protocol_path = "tools/hia_worker_protocols.py"
    protocol_raw = retained_protocol_input()
    author_raw = original_entry_input(ENTRY_AUTHOR)
    with retained_public_catalog_scope(), tempfile.TemporaryDirectory(
            prefix="hia-entry-retained-compatibility-") as folder:
        root = Path(folder)
        inputs = {protocol_path: protocol_raw, ENTRY_AUTHOR: author_raw}
        for name in ("examples/hia_bootstrap/worker_install_v1_entry.hiastd",
                     "examples/hia_bootstrap/worker_install_v2_entry.hiastd"):
            inputs[name] = original_entry_input(name)
        for name, raw in inputs.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        protocols = types.ModuleType("tools.hia_worker_protocols")
        protocols.__file__ = str(root / protocol_path)
        # Register the exact private module for dataclass identity and for the
        # original method's normal import. Restore both bindings on every exit.
        with patch.dict(sys.modules, {"tools.hia_worker_protocols": protocols}), \
             patch.object(package, "hia_worker_protocols", protocols):
            exec(compile(protocol_raw, protocols.__file__, "exec", dont_inherit=True),
                 protocols.__dict__)
            module = types.ModuleType("_complete_ce9_worker_entry_fixture")
            module.__file__ = str(root / ENTRY_AUTHOR)
            exec(compile(author_raw, module.__file__, "exec", dont_inherit=True),
                 module.__dict__)
            with patch.object(current, "WorkerRecipe", module.WorkerRecipe), \
                 patch.object(current, "entry", module.entry), \
                 patch.dict(globals(), {"ROOT": root}):
                yield


CURRENT_ENTRY_DOMAINS = {
    "protocol": (2919, "86dafda62e6494df5c456c05d67256e1c888fd98b5733ae23a410db60f3388b8",
                 "fc99d21c375bc49ad887b79d62735cb49fb95507"),
    "author": (17188, "e42056f9613d08c9fde4435c5e6a866dae79fc64b1f4a4beb75aa53437d90d49",
               "bfeb2ceba8052e20fd8eec86e16997c0c43fa1d7"),
    "workspace": (5320, "a432fd2d754f4a504d78a18d7d70606e333b969097d5e692e4f6a8b56aba6264",
                  "0f26d0eaf5a43f51333617c2c030956373c7937e"),
    # The complete 1900 entry including its scalar tail, with exactly the two
    # admitted 12-tool count literals. Ordinary generation must reproduce it.
    "recipe": (20753, "88577b148cc0f3adb1d30d4717581482def4d81fce44605c92a429b95b9b4c38",
               "e37f3a15ce9d29155467cd44a5a74de5d0bffee9"),
}


def current_entry_bytes(raw, domain):
    actual = (len(raw), sha256(raw).hexdigest(),
              sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest())
    if actual != CURRENT_ENTRY_DOMAINS[domain]:
        raise ValueError("entry bytes are outside the complete current " + domain + " domain")
    return raw


def current_entry_module():
    from tools import generate_hia_worker_install_recipes as current
    path = ROOT / ENTRY_AUTHOR
    if Path(current.__file__).resolve() != path.resolve():
        raise ValueError("current entry author module path differs")
    current_entry_bytes(path.read_bytes(), "author")
    current_entry_bytes((ROOT / "tools/hia_worker_protocols.py").read_bytes(), "protocol")
    current_entry_bytes((ROOT / "tools/generate_hia_worker_install_workspace.py").read_bytes(),
                        "workspace")
    return current


class ProfileProjection(author.JobControlRecipe):
    """Project only the exact profile-concatenation graph onto supplied bytes.

    SHA and hexadecimal operations are a data oracle, not a native execution
    claim. Complete release/installed tests must still execute the real graph.
    """
    def __init__(self, original):
        self.original = original

    def literal(self, value):
        return value

    def concat(self, *values):
        return b"".join(values)

    def import_product(self, name):
        return self.original[name]

    def hex_digest(self, value):
        return sha256(value).hexdigest().encode()

    hexdigest = hex_digest


class JobControlReleaseTests(unittest.TestCase):
    def setUp(self):
        if self._testMethodName == "test_compatibility_worker_entry_recipes_are_complete_original_bytes":
            self.enterContext(retained_compatibility_entry_scope())
        elif self._testMethodName == "test_default_worker_construction_prefix_and_original_roles_are_preserved":
            self.enterContext(retained_workspace_entry_scope())
            self.enterContext(predecessor_entry_scope())

    @classmethod
    def setUpClass(cls):
        cls.recipe, cls.report = author.build_recipe(ROOT)
        cls.rows = author.selected_specifications()
        cls.original = {name: ("original/" + name).encode() for name in author.PRODUCTS}
        cls.products = {name: ("versioned/" + name).encode() for name in author.PRODUCTS.values()}
        cls.products[author.EXTENSION] = (ROOT / "docs" / author.EXTENSION).read_bytes()
        cls.sources = {name: (ROOT / name).read_bytes() for name in cls.report["source_files"]}
        cls.profile_raw = ProfileProjection(cls.original).profile(cls.products, cls.sources)
        cls.profile = json.loads(cls.profile_raw)

    def test_actual_recipe_is_reproducible_and_within_original_bounds(self):
        self.assertEqual((ROOT / author.RECIPE).read_bytes(), self.recipe)
        decoded = read_recipe(self.recipe)
        self.assertEqual(decoded["publications"], [*author.PRODUCTS.values(), author.EXTENSION, author.PROFILE])
        self.assertEqual(set(decoded["sources"]), set(self.sources))
        self.assertLessEqual(self.report["nodes"], 8192)
        self.assertLessEqual(self.report["handles"], 2048)
        self.assertLessEqual(len(self.recipe), 1048576)

    def test_original_delivery_modes_and_exact_ten_replacements(self):
        old = {row["name"]: row for row in author.original_specifications()}
        self.assertEqual([row["mode"] for row in self.rows], [1, 2, 4])
        changed = {}
        for row in self.rows:
            original = old[row["original_name"]]
            for key in ("mode", "magic", "roles", "packer", "adapter", "prefix", "holes", "cap"):
                self.assertEqual(row[key], original[key], key)
            self.assertEqual(set(row["parts"]), set(original["parts"]))
            for role, path in row["parts"].items():
                previous = original["parts"][role]
                if path != previous:
                    changed[previous] = path
        self.assertEqual(changed, author.REPLACEMENTS)
        self.assertEqual(len(changed), 10)

    def test_original_twenty_eight_dag_domain_is_still_admitted(self):
        _, stages, name = catalog.catalog_layout(catalog.NATIVE_WHEEL_DAGS)
        self.assertEqual(name, "current-native-wheel-thirty-four")
        self.assertEqual(stages["native_wheel"], 34)
        self.assertNotIn("job_control_v1", stages)

    def test_new_domain_keeps_the_complete_original_order(self):
        self.assertEqual(catalog.JOB_CONTROL_V1_DAGS[:-1], catalog.NATIVE_WHEEL_DAGS)
        _, stages, name = catalog.catalog_layout(catalog.JOB_CONTROL_V1_DAGS)
        self.assertEqual(stages["job_control_v1"], 35)
        self.assertEqual(name, "current-native-job-control-thirty-five")

    def test_new_registration_cannot_mix_or_omit_old_stages(self):
        bad = [catalog.JOB_CONTROL_V1_DAGS[:-2] + ("job_control_v1", "native_wheel"),
               catalog.JOB_CONTROL_V1_DAGS[1:],
               catalog.JOB_CONTROL_V1_DAGS + ("job_control_v1",),
               ("job_control_v1",)]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                catalog.catalog_layout(value)

    def test_original_stage_eleven_graph_is_byte_identical(self):
        from tools.generate_hia_native_controller_release import build_recipe
        name = "examples/hia_bootstrap/release_stage_controller.hiastd"
        original = (ROOT / name).read_bytes()
        self.assertEqual(sha256(original).hexdigest(),
                         "ca322eb6b99d8cb39c3cf2c4b99aaa5bed11e221b32539681951d5fecbcb4aea")
        generated, _ = build_recipe(author.original_specifications())
        self.assertEqual(generated.binary(), original)
        path = ROOT / name
        if path.exists():
            self.assertEqual(path.read_bytes(), original)
        # Its actual publications, not a manually invented alias table, remain
        # the original names and have no versioned endpoint mixed into them.
        publications = read_recipe(original)["publications"]
        self.assertTrue(set(author.PRODUCTS) <= set(publications))
        self.assertFalse(set(author.PRODUCTS.values()) & set(publications))

    def test_generated_profile_is_accepted_with_distinct_product_families(self):
        admitted = admit_profile(self.profile_raw)
        self.assertEqual(admitted["public_tool_count"], len(author.controls.tool_names()) + 5)
        self.assertEqual(admitted["original_public_tool_count"], len(author.controls.tool_names()) + 3)
        self.assertEqual(set(admitted["files"]), {*author.PRODUCTS.values(), author.EXTENSION})
        self.assertEqual(set(admitted["original_products"]), set(author.PRODUCTS))
        self.assertEqual(admitted["files"][author.EXTENSION],
                         admitted["source_files"]["docs/" + author.EXTENSION])

    def test_profile_cannot_claim_old_name_or_catalog_replacement(self):
        for key, value in (("selected_executable", "hia-mcp-service"),
                           ("original_catalog_replaced", True),
                           ("public_tool_count", 14), ("original_public_tool_count", 16),
                           ("controller_role_names", self.profile["controller_role_names"][:-1]),
                           ("runtime_arguments", self.profile["runtime_arguments"][:-1])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                altered = copy.deepcopy(self.profile)
                altered[key] = value
                admit_profile(encoded(altered))

    def test_duplicate_complete_profile_field_is_refused(self):
        raw = b'{"public_tool_count":16,' + self.profile_raw[1:]
        with self.assertRaises(ValueError):
            admit_profile(raw)

    def test_missing_source_or_wrong_extension_is_refused(self):
        for name in (*author.REPLACEMENTS.values(), author.ORIGINAL_CATALOG,
                     author.BOOT + "selfhost.hepta", author.IDENTITY):
            altered = copy.deepcopy(self.profile)
            del altered["source_files"][name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                admit_profile(encoded(altered))
        altered = copy.deepcopy(self.profile)
        altered["files"][author.EXTENSION] = "0" * 64
        with self.assertRaises(ValueError):
            admit_profile(encoded(altered))

    def test_extra_source_is_not_a_complete_profile(self):
        altered = copy.deepcopy(self.profile)
        altered["source_files"]["examples/hia_bootstrap/unrelated.hepta"] = "0" * 64
        with self.assertRaises(ValueError):
            admit_profile(encoded(altered))

    def test_only_state_directory_can_change_without_policy_type_coercion(self):
        original = {"worker": {"timeout_seconds": 120, "allow_execute": True,
                               "artifact_roots": ["/owned/artifacts"]}}
        self.assertTrue(exact_value(original, copy.deepcopy(original)))
        for field, value in (("timeout_seconds", 120.0), ("allow_execute", 1),
                             ("artifact_roots", ["/other/artifacts"])):
            altered = copy.deepcopy(original)
            altered["worker"][field] = value
            self.assertFalse(exact_value(original, altered), field)

    def test_complete_profile_bytes_with_changed_install_mode_are_refused(self):
        with tempfile.TemporaryDirectory(prefix="hia-profile-mode-") as directory:
            path = Path(directory).resolve() / "worker.json"
            raw = b'{"controlled_reader_fixture":true}\n'
            path.write_bytes(raw)
            expected = sha256(raw).hexdigest()
            path.chmod(0o400)
            self.assertEqual(bound_file(path, mode=0o400, expected=expected)[0], raw)
            for mode in (0o600, 0o644):
                path.chmod(mode)
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    bound_file(path, mode=0o400, expected=expected)

    def test_original_native_install_result_binds_the_worker_image(self):
        # This only exercises the real native result's admission fields. It is
        # deliberately not an installation or native execution receipt.
        installation = Path("/controlled/native-installation")
        controller = installation / "controller" / ("c" * 64) / "hia-controller.json"
        pins = {"manifest_sha256": "1" * 64, "config_sha256": "2" * 64,
                "helper_sha256": "3" * 64, "package_sha256": "4" * 64,
                "worker_entry_sha256": "5" * 64}
        value = {"schema": "hepta.hia.native-worker-install.v1",
                 "installed": True, "source_attested": True,
                 "native_helpers_manifest": str(installation / "worker.json"),
                 "native_helpers_sha256": pins["helper_sha256"],
                 "package_sha256": pins["package_sha256"], "production_activated": False,
                 "python_executable": str(installation / "hia-agent-worker"),
                 "native_worker_executable_sha256": pins["worker_entry_sha256"],
                 "runtime_config": str(installation / "runtime-config.json"),
                 "hia_controller_manifest": str(controller),
                 "hia_controller_sha256": pins["manifest_sha256"]}
        for kind in WORKER_KINDS:
            label = kind.replace("-", "_")
            value["native_" + label + "_worker_manifest"] = str(installation / (kind + "-worker.json"))
            value["native_" + label + "_worker_sha256"] = "6" * 64
        args = {"installation": installation, "controller_manifest": controller, **pins}
        self.assertEqual(validate_worker_install_record(value, **args), value)
        for field, changed in (("native_worker_executable_sha256", "a" * 64),
                               ("native_helpers_sha256", "a" * 64),
                               ("hia_controller_sha256", "a" * 64),
                               ("package_sha256", "a" * 64),
                               ("production_activated", 0),
                               ("python_executable", "/other/hia-agent-worker"),
                               ("schema", "hepta.hia.native-worker-install.v2"),
                               ("schema", None),
                               ("installed", False), ("installed", 1),
                               ("installed", 1.0), ("installed", "true"),
                               ("source_attested", False), ("source_attested", 1),
                               ("source_attested", 1.0), ("source_attested", "true")):
            altered = copy.deepcopy(value)
            altered[field] = changed
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_worker_install_record(altered, **args)
        for field in value:
            altered = copy.deepcopy(value)
            del altered[field]
            with self.subTest(missing=field), self.assertRaises(ValueError):
                validate_worker_install_record(altered, **args)
        altered = {**value, "qualification_passed": True}
        with self.assertRaises(ValueError):
            validate_worker_install_record(altered, **args)

    def test_current_result_formatter_fixture_is_admitted(self):
        # Use the existing result formatter's independent wire fixture. Its
        # native gate separately executes the producer; this is a reader check.
        from tests.test_hia_worker_install_result import expected, fixture
        parts = fixture()
        value = expected(parts)
        installation = Path(parts[0].decode())
        self.assertEqual(validate_worker_install_record(value,
            installation=installation,
            controller_manifest=Path(value["hia_controller_manifest"]),
            manifest_sha256=value["hia_controller_sha256"], config_sha256="2" * 64,
            helper_sha256=value["native_helpers_sha256"],
            package_sha256=value["package_sha256"],
            worker_entry_sha256=value["native_worker_executable_sha256"]), value)

    def test_native_default_selection_has_separate_compatibility_bytes(self):
        products = {installed.DEFAULT_ENTRY: self.products[author.PRODUCTS["hia-mcp-service"]],
                    installed.COMPATIBILITY_ENTRY: self.original["hia-mcp-service"],
                    author.PROFILE: self.profile_raw, author.EXTENSION: self.products[author.EXTENSION]}
        raw = installed.selection_document(ProfileProjection({}), products)
        admitted = admit_installed_selection(raw, self.profile, sha256(self.profile_raw).hexdigest())
        self.assertEqual(admitted["default_public_tool_count"], len(author.controls.tool_names()) + 5)
        self.assertEqual(admitted["compatibility_public_tool_count"], len(author.controls.tool_names()) + 3)
        for key, value in (("default_executable", installed.COMPATIBILITY_ENTRY),
                           ("default_public_tool_count", 14), ("worker_protocol", "02")):
            altered = copy.deepcopy(admitted)
            altered[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                admit_installed_selection(encoded(altered), self.profile, sha256(self.profile_raw).hexdigest())
        altered = copy.deepcopy(admitted)
        altered["files"][installed.DEFAULT_ENTRY] = admitted["files"][installed.COMPATIBILITY_ENTRY]
        with self.assertRaises(ValueError):
            admit_installed_selection(encoded(altered), self.profile, sha256(self.profile_raw).hexdigest())

    def test_compatibility_worker_entry_recipes_are_complete_original_bytes(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, entry
        from tools.hia_worker_protocols import recipe_path
        for protocol in ("01", "02"):
            r = WorkerRecipe(protocol)
            entry(r, None)
            r.release_dead_views()
            expected = original_entry_input(recipe_path(protocol, "entry"))
            self.assertEqual(r.binary(), expected)
            with self.assertRaises(ValueError):
                installed.publish_default_mcp(r)

    def test_default_worker_construction_prefix_and_original_roles_are_preserved(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, entry
        from tools.hia_worker_protocols import recipe_path
        path = "tools/generate_hia_worker_install_recipes.py"
        original = original_entry_input(path)
        scope = {"__name__": "_original_worker_entry_review", "__file__": str(ROOT / path)}
        exec(compile(original, "<original-worker-entry-author>", "exec"), scope)
        old = scope["WorkerRecipe"]("03")
        scope["entry"](old, None)
        new = WorkerRecipe("03")
        entry(new, None)
        self.assertEqual(new.nodes[:len(old.nodes)], old.nodes)
        self.assertEqual(new.published[:len(old.published)], old.published)
        self.assertEqual(new.published[len(old.published):], [installed.DEFAULT_ENTRY,
            installed.COMPATIBILITY_ENTRY, author.PROFILE, author.EXTENSION, installed.INSTALLED_SELECTION])
        old.release_dead_views()
        original_recipe = original_entry_input(recipe_path("03", "entry"))
        self.assertEqual(old.binary(), original_recipe)
        new.release_dead_views()
        self.assertEqual(new.binary(), (ROOT / recipe_path("03", "entry")).read_bytes())
        self.assertLessEqual(len(new.nodes), 8192)
        self.assertLessEqual(new.next_handle - 1, 2048)

    def test_invalid_or_redirected_source_name_is_refused(self):
        for name in ("/absolute.hepta", "../outside.hepta", "a/../outside.hepta",
                     "a//b.hepta", "a\\b.hepta", "a/./b.hepta"):
            altered = copy.deepcopy(self.profile)
            altered["source_files"][name] = "0" * 64
            with self.subTest(name=name), self.assertRaises(ValueError):
                admit_profile(encoded(altered))

    def test_foreign_product_and_unexpected_claim_are_refused(self):
        altered = copy.deepcopy(self.profile)
        altered["files"]["foreign-service"] = "0" * 64
        with self.assertRaises(ValueError):
            admit_profile(encoded(altered))
        altered = copy.deepcopy(self.profile)
        altered["whole_cold_qualified"] = True
        with self.assertRaises(ValueError):
            admit_profile(encoded(altered))


class WorkspaceEntrySuccessorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(retained_workspace_entry_scope())

    def test_complete_current_entry_preserves_original_state_and_exact_workspace_tail(self):
        recipe, legacy, observed = current_workspace_entry()
        self.assertEqual(observed, [vars(legacy)])
        self.assertEqual(recipe.nodes[:len(legacy.nodes)], legacy.nodes)
        self.assertEqual(recipe.published, legacy.published + WORKSPACE_PUBLICATIONS)
        validate_workspace_entry(recipe, legacy, observed, (ROOT / ENTRY_RECIPE).read_bytes())

    def test_missing_extra_reordered_duplicate_tail_and_changed_prefix_are_refused(self):
        recipe, legacy, observed = current_workspace_entry()
        raw = (ROOT / ENTRY_RECIPE).read_bytes()
        for label, change in (
            ("missing", lambda value: value.published.pop()),
            ("extra", lambda value: value.published.append("unregistered-entry")),
            ("reordered", lambda value: value.published.__setitem__(slice(-2, None), WORKSPACE_PUBLICATIONS[::-1])),
            ("duplicate", lambda value: value.published.append(WORKSPACE_PUBLICATIONS[0])),
            ("old-publication", lambda value: value.published.__setitem__(1, "other-worker")),
            ("original-node", lambda value: value.nodes.__setitem__(0, (0, 0, (), b"changed"))),
            ("extra-node", lambda value: value.nodes.append((0, 0, (), b"extra"))),
        ):
            altered = copy.deepcopy(recipe)
            change(altered)
            with self.subTest(case=label), self.assertRaises(ValueError):
                validate_workspace_entry(altered, legacy, observed, raw)
        altered_boundary = copy.deepcopy(observed)
        altered_boundary[0]["next_handle"] += 1
        with self.assertRaises(ValueError):
            validate_workspace_entry(recipe, legacy, altered_boundary, raw)

    def test_complete_predecessor_inverse_refuses_unregistered_source_and_recipe_changes(self):
        current = (ROOT / ENTRY_AUTHOR).read_bytes()
        previous = predecessor_entry_author(current)
        self.assertEqual(predecessor_entry_author(previous), previous)
        for new, _old in ENTRY_INVERSE:
            for altered in (current.replace(new, b"", 1), current + new):
                with self.subTest(fragment=new), self.assertRaises(ValueError):
                    predecessor_entry_author(altered)
        recipe, legacy, observed = current_workspace_entry()
        raw = (ROOT / ENTRY_RECIPE).read_bytes()
        for changed in (raw[:-1], raw + b"\0", bytes([raw[0] ^ 1]) + raw[1:]):
            with self.assertRaises(ValueError):
                validate_workspace_entry(recipe, legacy, observed, changed)

# Whole profile/selection byte oracles were produced by the complete original
# 1900c0 writers using the controlled inputs below. They are data fixtures, not
# native products or installation receipts.
PUBLIC_COUNT_ORACLES = {'profile.json': {'bytes': 10588, 'sha256': 'baaf82cc7883c81d9d761e06f131667a37e17c7adb4c2056b3a2810e46e250f2', 'git_blob': 'df6672cd3b8f82b2283155031a99326e1b46e5df', 'zlib_base85': 'c-p<1S#KN3wa4G{G4vdJYG3^38w`>O0vkw--~tyHL@lRmCKRcVlxGIPeE0l{T1ZJ=$d|yLk=5Po({+~rQq6x~wX!d(&BulOvX}L4xmjPmx%$&jZx?@l|38aAynpxMukZh|_`6>G;q8aFe|i7M#gG5{;m3D>`|16=*Z<gY?eDMJX1(8*w&!D?<Yr%9e_EE;|Jc-5hZCFC>(Bb(s?BO8+XX*lu`buLyL$6~hfr_-_~W||i+687{Pg!97a!ge@IKl@3~u?Ve3bS6)x7auw%5ybS-sjyljY6+$pzQ#=GFa@UL0SpZ*KRmcI}f~mlr43@^Q0Ymi_Ws#Ch&!yV;DdeQ+x`t6#rx^k28K+kfHs?q;*z$=B}ou(%f|Znw+(V~6CHb(7V}0WRDAdh+|K+^*ZFlLMQ&lkMlz_06MCQ#g<8ZtL~(>46(QxZG{F_XmI8Z2u`+k|H-{D_8&jq`LRZI&B7?{`K*S*Pl(`Mw{*O<6P(Bq5ozYOOt-}W|Y-VPOiAQt*d2Q>^B>(-rTNfHSJE$?_?!yFP#>acDpZiB{M!xI`cMHy=+3rFWo2n{%Xs=me;Z<+mE-`r18*}4+nYfv7DXs^uS{GsTd!gHuiN{FUMWYzi{;7Bc$sKIXW2_YO<0-htPFnxstm9I%|=$Ub|O^>*ps~$-gg{<u_Ns+2pde#hRMDNn-@lx(uu8uqK4swMjPl)SJm&<<dgS-CAe#h<>R12ANMZ7gV>){!!-hyty*22CGNWV$2x2*Vt3nWhl|zH8Xs6Qj?3Wa>v$3vDN1ovv%CKTYYlt`_Xz;Zu@e7cX#PknJC#SExK|$Ezb8)OVO!It3^uEF`FjJR$Yp5*7eX@6=#+6=H%|rQ~BnqXkUA6;-gVbXIJ=9TdlQmVt6gqwUj)kQ}?<Woy8?z#;Bdg$@S{D(`Mdo`fb}EO7k*TMC;DA7@I3zqVLtH<bzdRDMij)R;5QL+*ar6Rnm%ok;y34OHrZ6uO*6GXP=wV;&Uy&NDg(xL2`U>A*A7KG~8ABYQ$P)x{A3})3i%{3~xh!nI&%O9P7=ZN*!W#^VZnl;;=b~?2;NGhLE%LmRk-{xm1g$37YlJBt7!X&TezNZL)am*}iGJAI@L~qW95TApb6is$#2gLV9%Vwl!s)*q%Z(z2{y^5!-aNE$HN`Rvc+8=`q-UaZ2Qua(%;Me;}WWy4mb^aOlks2ee;2P{ci!zCNG?acQTaee>O$9zDYpvQfIE5{-_!1QS)3lyuECmDF<Os^ICPF-Ep2d_67=xOgC*#XTiFhNX-}MHxNNfKeG&VkB6uW`v=W7}_c)Lq2CG)M}|h9?ff&1BH%X4@)Bf|Le_q*~;oM9@7+=S)Wxh^q;DfuIZSviGhZv)yO$hY$PjfbgC`RfD#8iU0VBIygR!2dAXHi$mpWgR{0>28J1$Ab;Ak^*Oas6;f8C@<;Lm?weE2cvc%jX8Svi@d5|58zAPWto85ldj$yr{Y4u3Dl|iW76Kk(CZc<<v9ps$qposv4N%>f#Dt74LfyF+)9d;J=4pkNh0C)^*Qck+K);hDOXkl%PDXB6evwfN-6D6fNH8EE2tq-Zta)6AJbb#XX!nV!zO*zH|aWq38tr%r{E(LV6*;a6;Fr`I1;In&|y=ggB>x)w*lH^WX^Y`qyLl8%gVO7vojUh0N8$QJ-WN>6M8$fP=+9VY`b!ZHg4DYq2vr_S<Pz+_y4?E%O7}k=~+5ap|nzpw10sk9i7)9O4C(LG)iZO;p+%`sY9+I-!OIP*muoIOYqmEtx8fK&AoT;E!URj-j^E^xhrL7_JNySnVz~znT1ZLS(g7wVv*->vwLj*p?C4Ztp3A$B_fUw<!T+EPAQ+2s0lT4!Ep+VEyE2+wNr(7>RH<EEd+>a+o9#bz!j$;_6B&%+;_ehK20S)O%f*z)M4{0iLU`qucsC{WgNb>nD1#N#`_LBv-08X%)p0sIE4L=y%nv@NL<ABGgfUfmDkC>Bct<i1B0a48xkn!xu2VMN@W8ADYGYXTX;cGQMBR6a?!4+MiCY9ReLc(Ke^g#(8x~P>-Gs;Ch&Tp&TzU*(0nQqM?1e#46W-Zx}N^6{&^^HLih$XF+5}+G|RZs{xHIj0Q;FW)$9hYP49exs@auQvIR?GxwgDfhdT;b;3nrLJg9Uyu$tQR#*baQ|-J&++XW1FciT^9Xjvpu3#%has20Up$jdQr-I#}oyfa|irwstoY(&}8d9wd9-eqoXiKra!*F@ZI9GzC&m%Nc*(>EDL1Y_E_=~T%9!ALTRXIRG^I5eUFVPhY4ynb#^~&>xn<%i^+1?s_2Yy{*otv{5RWvOuRMJPBAh8OaVN#K*~;8{@<9O;etuAqA;qMiE|(ustfQ=gU56BlGr=h&HabR*qtIOq9bcrb%<TJz$&v6#;!6>2*1GyfanA@qoBch@yL67z|-?$-xvPz<VnvNbRF?&@Rn_d2i545+h~X+kl8TMmc5VArATEw02wA7{RdC`i^791jpaWEPvR=-Vj%57l-d}#E-C@qU8)7isPF*VOSX>gqcsN{7ea_BC>QKS!ME~p$;o5K>5xYTInv0mJ~qq_M+k@+YeuA0GfF8(dZOf*>r}rzl7WmFX(?V9eRsP$Q70gp<9;zR+{t?2t*F!-#kMmWv~_YCR{_MKK=FAPA^c-B$ifo)d9io>pNo5YbeyvhL&U0}+tGLsCsIBr)DXyqP(v7|;IU#=BoqV;b7yD@$bGiyNM}aAb57{N9pb2cIwpN!T`(?LXd;nfGf`YMC{i$1x|<|!Gg@UJPLUQaQGQLc)r#lUmxX^Y8OLc8+@>E6G$*;(7tD0_so0s0+=_$bG{Dc`<9#%0+-Fq7pau|)xNnEQ&-GKBJ35<b7ARos)Vzcy0jb+7eb0FHj#w3s4!1tKl-w|GG+j_SxK~=Gl}lpRCrL+3s}6s=$n7cws>8@B;jFkZh?erGkQ<s90aJ_9fI>v23GxPQkuHh+R3GL9Xe5=DGPB}^8V>XeP>R<d^AUP$J`9^O;-yv&gg~oNh=w1KOCo<_yf-KFJ!xaqj(w{mpxSVEkZSTa+9(yxU}lOl0AmzR5An}KfxZ#%hvAHu#9pqu{BraFZRj4X@op}o(9g`X$B8FFw$bX0w#{fsewfN?aeG!{2Vmh6a=th+j4sDUOK>*|rWB-ZB>$7MVylYP!PW3-NJBMRdNO!|PaDjGnbk<ln5A46evg|!;#%acrr=tqV+BxxOjl>1^G5N(S2F9xg&=w&KG2F{_vkrnBD&&|&`&Hui6}QFwqkS=S;X-r=KygWXA<ZFyJefh*!QZj)XIUty*s>N?CyI4=4oJ*>gM*i=0WQ~qS^ps6TGX<4!U-(6z4Q@K_#9B%=6Y(fIq0*2yP(t?qj+v^xQK&881Y5?sJX@+=U(n(qhnvgXF3B<Z2C-&Mk#LITdJ`8$%3*q6f0MB=oiHL8JX~r^cu0+q){X7a2|XEk<Wz7r&>Xr>3yh&U(PrinUM0T$ycGp)-3)@Xd`JYpq&n5&7pmOA(8;at%|9BCVWKOt)}*WDIU44qNp=N6R!%1zDXg0`X@KP(s4cmVs=csfN;10c-LKT%#W%`n=Kus?HsjOk-t45_*nNs0NR4N$9CkKc7luKsnj~C&r=XHWhP@<!re_WB4RwF_BmwxH>nWl}EZjAtTMb25m14{){<Msc;C5jiV;EM?;uUom83oHCX(LT#58F8L84SXmA|*wAhG=3F@-o6I4!BvUkX_Zi^0cCk|KE2kkqf8o(<K@rbw*5h~tiEw;m@h3jg<ocM4NmTx(C6bw1m!U8R(yW~6-A-+g8)Cf{NXccXNz0#O_N%$k}t1~S@qTMu@?vlW}R*oyqQ-~k9ScRO%+yJ)BdMu;RN*YC$(2luSkB&pE#TE?A##K!@N#T;fKW~@&6Z*ix>*;&3)Sa}?K?WodiSRUz%gNmHP=n>67jVm%5~EO!g^xM+9SnbvW~E;*pE@C&RGBXXruK`aM+`t$W9}_Gyidr;7Jefwv!J<QQgp_K1Sn2N`#n5)jC)w|7aXw4Wp0)mW2QW;s3N#n?4%}QF+tNQV7$<0=yiyWD{63|F!|Y>x$2h&%(ghi52&mWLg)~Q!OeXei$0{Mm5H$p8~7bHiV@*tn+^y!u7@q>#l3r>cSI6#gU&_{p+C{r4X_%CMoI_3axr%FvCfq;Xcv4MJm!3_<j^$sd(HI_^r;ja+INk@w9?z$xxmc8NTHh?=8G{!#6DlwbOUGPK3{JTv@^unWq)p4JrM=Aco)z;8I2!6Bn%9eHM45pI$|tm)JL)?lK`krFvWOTjXKW^p3CQjd`1!Q?-25YA~6a<MOeYUb}g!*u?IHVBuc8HPpW8IiT@ZcA<-R;dS1}O`}m{!;a1jT)PX^~ox)UgA_RxMM}ruEqtf3-(Eo0l3QhM=1g=4bhck0K-_-Qm)#-+4gX=poa{3qa9DRe8?F<psQ{K;=W#wFQSj?X7Y~z@R6+3rEl|QqOo^P3;?~q#_hlW_M+QyouIY)PusAMWw6ao6WmSJiQP^Fsc(7}a@Kjqx0``hD~>VneJxJ99wM!f0MN75~}H;t!2;l`*YO;FQ>7Q)ImunZYQX5`!q@5?C=&sTn_BkJa+pM&d6gxgHFZfdSzJv?j_yqFl~N&1=S7OL-w`loYaZlzowaS*#-lt))3gI;%ZsIxkdRFN@X2-8|T$CQ1LQli`H+)zk%7GKvhOZpOjF`%X)8_>o0mfUflF@gI%1co@cn#<_ki^Zn}uM=i9iK-)Gq9ERHY(%Zger`9Od|RQ*YWYN2IfNYZD5)1ZHrrZ|EpwL#v#L;W;u?A;2ujvXCtZ<U#^(&j(`8yN2@Wdm`SA=j!j!5ZfxwcH%#K-VNIJSq38HJnxzUYh#iPN>*}%SbAactj9~;7VpWw@38>%t8`FbJY6MIV7&oJE7(RzBQjEHJlp>dqg<OicMH)R=yIP>rgu-eILeA=9BJPAqklTc;8B!+Ad>1Ft)8!lN8m66s9wj!@;*N7M>0IcYGZp4K04FP%gos;K{JTN#|TWE8ZtBbe6>A9t-#COU$5hy#0!oiz?%pt`(w8OJji`x2za=U+#UvHPI{yd=t9br9xEiyR4sSTJz%j6Uaeym_N(as845$2|6p`sO48K#>_*tYLReOb;U^U#x~WB9NiQ;h{{4CW}z&Bg{c>Opxmt&TDsIpN3?&bufoGYVSyyRq-S6NTpor&g=QvQL%1KaNq--4u-`h2&~hL3)Z#7_3<a0~%))gPA*w7SahLRTm~SBQT0bV0`@n?jzrSFX;)%r^X-50QlZnctwztM-y_cy>`3`W?KbdETZB<#}F_>*r;H*Y^1rPIKM1)7xDS)p<mJDtJUuH-wq9|Gm=bN<jxFVWbP8wlaMuaFcXas2la2TKE7L=KH~+m&yCG!Uj%xl{!e46x%ZY(Df2DJG@V+<*-S#=!nB*#A(!HOx9flh1Tp9=ol9nX-(SRfMEfUEpfi#Y$VZ=68WTTo5^=s=nA;>4QRV}h*m7*pOc0N!TFlM-T8+K>?YH0k2kbaY`v'}, 'selection.json': {'bytes': 1132, 'sha256': '880bfee3ecd1b3cf3cdfc8303cf7cfc7642fa9c7a986a53db07ddcb67050526e', 'git_blob': '0f78a145325f884154f341d5dedd6598b90a816d', 'zlib_base85': 'c-oayT~FLF5Pa{?@H08ZpRw~s5o)OrC$*@mR8^6^ULU4Td`fcHBE)~Mfdj69sQMIXc6K~FySXM{XPfe>!{0LwQ_KTt$;Xq!?$h#pceFe^|GYfyzS8dK@ci&}`Jp@hc7A;J<z#ubxSR_2fI#loc8)HlIA0YNgw1SS!Xk4KZPmlNnsD4kz$)R&!W9)Sy4D+)B6M@kse`;3X3|peoHSxWJ7L#j?{Iu6f2TUkV@?UjZh{N!?JWz}vt1PKqHq^ajK!9z(&91LO`6{{zDHY+ImCO;qwZyP)lPS@rTgSp#!^q^e+^U>;i<Y)%wt@|!4{d_wnkhh3+PE3Y?|<Zj72{7*x7Nl>2a7R(tdvgi@Ok4<lq_5O&69)^>=W+9b&*~ejR;i`SDz<*xv!wJ@9ZJuPh=CQ<);6uZFVTE$)U+2y?l=`wXYN83Fh6-i5Q5cFE@9m0x-MS!@>ioFS*euX%xQdrK16|8dbRQG#n>D7TzBEtw8MF(^ypwF{gn<veAYYpFdj<7;C<f$^LRMnfY*UEY1mY)hQAK{J3xYYv)v;~Pb>R)KP=RAYIAw1LKYCxF#bIc}MzH424H)`9Ik@Nl6mu~a(m0A<5!phnp8ap0VTQV5bF7ofE)W$h((j2aYL+7O(tDH``u^yz<Xi4cWvu(mEBryx1wN;H8Rqm0mXP>oW?pa%m+HMP*rQi=??6vcWl<mTqxA9+=KMF'}}


def public_count_oracle(name):
    row = PUBLIC_COUNT_ORACLES[name]
    raw = zlib.decompress(base64.b85decode(row['zlib_base85']))
    if (len(raw), sha256(raw).hexdigest(),
            sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()) != (
                row['bytes'], row['sha256'], row['git_blob']):
        raise ValueError('complete retained public-count fixture differs')
    return raw


class PublicCatalogCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Normal specifications still run their original fixed-template
        # assembler/readers. No resulting native executable is invoked here.
        cls.original = {name: ('original/' + name).encode() for name in author.PRODUCTS}
        cls.products = {name: ('versioned/' + name).encode()
                        for name in author.PRODUCTS.values()}
        cls.products[author.EXTENSION] = b'complete controlled extension bytes\n'
        cls.sources = {name: ('controlled-source/' + name).encode()
                       for name in author.source_paths(author.selected_specifications())[1]}
        cls.sources['docs/' + author.EXTENSION] = cls.products[author.EXTENSION]
        cls.old_profile = public_count_oracle('profile.json')
        cls.old_selection = public_count_oracle('selection.json')

    def profile(self):
        return ProfileProjection(self.original).profile(self.products, self.sources)

    def selection(self, profile):
        products = {
            installed.DEFAULT_ENTRY: self.products[author.PRODUCTS['hia-mcp-service']],
            installed.COMPATIBILITY_ENTRY: self.original['hia-mcp-service'],
            author.PROFILE: profile,
            author.EXTENSION: self.products[author.EXTENSION],
        }
        return installed.selection_document(ProfileProjection({}), products)

    def test_two_complete_catalogs_select_actual_public_counts(self):
        for names, original_count, selected_count in (
                (LEGACY_HIA_TOOLS, 14, 16), (SLOT_HIA_TOOLS, 15, 17)):
            with self.subTest(names=names), public_catalog_scope(names):
                self.assertEqual(author.controls.tool_names(), names)
                self.assertEqual(tuple(row['name'] for row in author.controls.catalog()),
                                 ('hia_job_status_v1', 'hia_job_cancel_v1'))
                self.assertEqual(author.public_tool_counts(), (original_count, selected_count))
                raw = self.profile()
                profile = admit_profile(raw)
                self.assertEqual(profile['public_tool_count'], selected_count)
                self.assertEqual(profile['original_public_tool_count'], original_count)
                selected = admit_installed_selection(self.selection(raw), profile,
                                                     sha256(raw).hexdigest())
                self.assertEqual(selected['default_public_tool_count'], selected_count)
                self.assertEqual(selected['compatibility_public_tool_count'], original_count)

    def test_legacy_complete_profile_and_selection_bytes_are_retained(self):
        with retained_public_catalog_scope():
            raw = self.profile()
            self.assertEqual(raw, self.old_profile)
            self.assertEqual(self.selection(raw), self.old_selection)
            self.assertEqual(admit_profile(raw), json.loads(self.old_profile))
            self.assertEqual(admit_installed_selection(self.old_selection, json.loads(raw),
                                                      sha256(raw).hexdigest()),
                             json.loads(self.old_selection))

    def test_new_complete_profile_changes_only_counts_and_profile_pin(self):
        with public_catalog_scope(SLOT_HIA_TOOLS):
            current = self.profile()
            self.assertEqual(current, self.old_profile.replace(
                b'"original_public_tool_count":14', b'"original_public_tool_count":15', 1).replace(
                b'"public_tool_count":16', b'"public_tool_count":17', 1))
            selection = self.selection(current)
            expected = self.old_selection.replace(
                b'"compatibility_public_tool_count":14', b'"compatibility_public_tool_count":15', 1).replace(
                b'"default_public_tool_count":16', b'"default_public_tool_count":17', 1).replace(
                sha256(self.old_profile).hexdigest().encode(), sha256(current).hexdigest().encode(), 1)
            self.assertEqual(selection, expected)
            self.assertEqual(installed.DEFAULT_ENTRY, 'hia-mcp-service')
            self.assertEqual(installed.COMPATIBILITY_ENTRY, 'hia-mcp-service-legacy14')
            self.assertEqual(installed.RELEASE_ALIASES, (
                ('hia-mcp-service-jobs-v1', 'hia-mcp-service', 0o500),
                ('hia-mcp-service', 'hia-mcp-service-legacy14', 0o500),
                (author.PROFILE, author.PROFILE, 0o400),
                (author.EXTENSION, author.EXTENSION, 0o400)))

    def test_old_counts_and_mixed_counts_are_refused_under_new_catalog(self):
        with public_catalog_scope(SLOT_HIA_TOOLS):
            raw = self.profile()
            profile = json.loads(raw)
            selected = json.loads(self.selection(raw))
            with self.assertRaises(ValueError):
                admit_profile(self.old_profile)
            with self.assertRaises(ValueError):
                admit_installed_selection(self.old_selection, profile, sha256(raw).hexdigest())
            for key, count in (('public_tool_count', 16), ('original_public_tool_count', 14)):
                bad = copy.deepcopy(profile)
                bad[key] = count
                with self.subTest(field=key), self.assertRaises(ValueError):
                    admit_profile(encoded(bad))
            for key, count in (('default_public_tool_count', 16), ('compatibility_public_tool_count', 14)):
                bad = copy.deepcopy(selected)
                bad[key] = count
                with self.subTest(field=key), self.assertRaises(ValueError):
                    admit_installed_selection(encoded(bad), profile, sha256(raw).hexdigest())

    def test_duplicate_missing_reordered_and_foreign_catalogs_are_refused(self):
        bad_catalogs = ((), LEGACY_HIA_TOOLS[:-1], SLOT_HIA_TOOLS[1:],
            (*SLOT_HIA_TOOLS, 'hia_foreign'), (*SLOT_HIA_TOOLS, 'hia_slot_status'),
            tuple(reversed(LEGACY_HIA_TOOLS)),
            (SLOT_HIA_TOOLS[-1], *SLOT_HIA_TOOLS[:-1]),
            (*LEGACY_HIA_TOOLS[:-1], 'hia_foreign'))
        for names in bad_catalogs:
            with self.subTest(names=names), public_catalog_scope(names):
                for action in (author.public_tool_counts, installed.selection_fields,
                               self.profile, lambda: admit_profile(self.old_profile)):
                    with self.assertRaises(ValueError):
                        action()

    def test_unknown_job_extension_is_refused_before_profile_publication(self):
        for names in ((), ('hia_job_status_v1',),
                      ('hia_job_cancel_v1', 'hia_job_status_v1'),
                      ('hia_job_status_v1', 'hia_job_status_v1'),
                      ('hia_job_status_v1', 'hia_job_cancel_v1', 'extra'),
                      ['hia_job_status_v1', 'hia_job_cancel_v1']):
            with self.subTest(names=names), patch.object(author.controls, 'NAMES', names):
                for action in (author.public_tool_counts, installed.selection_fields,
                               self.profile, lambda: admit_profile(self.old_profile)):
                    with self.assertRaises(ValueError):
                        action()

    def test_boolean_float_and_missing_count_fields_are_refused(self):
        for names in (LEGACY_HIA_TOOLS, SLOT_HIA_TOOLS):
            with public_catalog_scope(names):
                raw = self.profile()
                profile = json.loads(raw)
                selection = json.loads(self.selection(raw))
                for target, keys, reader in (
                    (profile, ('public_tool_count', 'original_public_tool_count'), admit_profile),
                    (selection, ('default_public_tool_count', 'compatibility_public_tool_count'),
                     lambda body: admit_installed_selection(body, profile, sha256(raw).hexdigest())),
                ):
                    for key in keys:
                        for replacement in (True, float(target[key]), str(target[key]), None):
                            bad = copy.deepcopy(target)
                            bad[key] = replacement
                            with self.subTest(names=names, field=key, value=replacement), self.assertRaises(ValueError):
                                reader(encoded(bad))
                        bad = copy.deepcopy(target)
                        del bad[key]
                        with self.subTest(names=names, missing=key), self.assertRaises(ValueError):
                            reader(encoded(bad))

    def test_current_entry_preserves_complete_old_dag_except_two_count_literals(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, entry
        def generated():
            recipe = WorkerRecipe('03')
            entry(recipe, None)
            recipe.release_dead_views()
            return recipe, recipe.binary()
        with retained_public_catalog_scope():
            old_recipe, old = generated()
            # Complete current 1900c0 entry with its already-present scalar
            # workspace tail. Do not substitute the older workspace-only pin.
            self.assertEqual(len(old), 20753)
            self.assertEqual(sha256(old).hexdigest(),
                             'b1d718129b35732a4ca6ba09cbe9decaedb197126dcf3ee7c28d0527060a2e60')
        with public_catalog_scope(SLOT_HIA_TOOLS):
            new_recipe, new = generated()
        expected = old
        for before, after in ((b'"default_public_tool_count":16', b'"default_public_tool_count":17'),
                              (b'"compatibility_public_tool_count":14', b'"compatibility_public_tool_count":15')):
            self.assertEqual(expected.count(before), 1)
            expected = expected.replace(before, after, 1)
        self.assertEqual(new, expected)
        self.assertEqual(new_recipe.published, old_recipe.published)
        self.assertEqual(new_recipe.next_handle, old_recipe.next_handle)
        self.assertEqual(len(new_recipe.nodes), len(old_recipe.nodes))
        self.assertLessEqual(len(new_recipe.nodes), 8192)
        self.assertLessEqual(new_recipe.next_handle - 1, 2048)
        self.assertLessEqual(len(new), 1048576)



class CurrentNativeEntryDomainTests(unittest.TestCase):
    def test_complete_current_entry_keeps_native_mcp_scalar_and_workspace_boundaries(self):
        current = current_entry_module()
        from tools import generate_hia_worker_install_workspace as workspace
        source = original_entry_input(ENTRY_AUTHOR)
        scope = {"__name__": "_original_native_entry_prefix",
                 "__file__": str(ROOT / ENTRY_AUTHOR)}
        exec(compile(source, "<complete-original-native-entry>", "exec"), scope)
        prefix = scope["WorkerRecipe"]("03")
        scope["entry"](prefix, None)
        observed = []

        def observe(label, publish):
            def call(recipe):
                before = copy.deepcopy(vars(recipe))
                result = publish(recipe)
                observed.append((label, before, copy.deepcopy(vars(recipe))))
                return result
            return call

        with public_catalog_scope(SLOT_HIA_TOOLS), \
             patch.object(installed, "publish_default_mcp",
                          observe("mcp", installed.publish_default_mcp)), \
             patch.object(workspace, "publish_scalar_workspace",
                          observe("scalar", workspace.publish_scalar_workspace)), \
             patch.object(workspace, "publish_workspace",
                          observe("workspace", workspace.publish_workspace)):
            recipe = current.WorkerRecipe("03")
            current.entry(recipe, None)
        self.assertEqual([row[0] for row in observed], ["mcp", "scalar", "workspace"])
        self.assertEqual(observed[0][1], vars(prefix))
        expected = list(prefix.published)
        extensions = (
            [installed.DEFAULT_ENTRY, installed.COMPATIBILITY_ENTRY,
             author.PROFILE, author.EXTENSION, installed.INSTALLED_SELECTION],
            ["hia-workspace-scalar-link", "scalar-workspace-toolchain.json"],
            ["hia-workspace-compile", "workspace-toolchain.json"],
        )
        for index, (_label, before, after) in enumerate(observed):
            if index:
                self.assertEqual(before, observed[index - 1][2])
            self.assertEqual(after["nodes"][:len(before["nodes"])], before["nodes"])
            expected.extend(extensions[index])
            self.assertEqual(after["published"], expected)
        self.assertEqual(vars(recipe), observed[-1][2])
        self.assertEqual(recipe.published, expected)
        recipe.release_dead_views()
        raw = current_entry_bytes(recipe.binary(), "recipe")
        self.assertEqual((ROOT / ENTRY_RECIPE).read_bytes(), raw)
        self.assertLessEqual(len(recipe.nodes), 8192)
        self.assertLessEqual(recipe.next_handle - 1, 2048)
        self.assertLessEqual(len(raw), 1048576)

    def test_current_source_stays_outside_old_inverse_and_requires_native_authority(self):
        current = current_entry_module()
        raw = (ROOT / ENTRY_AUTHOR).read_bytes()
        with self.assertRaises(ValueError):
            predecessor_entry_author(raw)
        from tools import hia_worker_protocols as protocols
        self.assertEqual(protocols.PROTOCOLS, ("03",))
        for retired in ("01", "02"):
            for action in (lambda: current.WorkerRecipe(retired),
                           lambda: protocols.protocol(retired),
                           lambda: protocols.recipe_path(retired, "entry")):
                with self.subTest(protocol=retired), self.assertRaises(ValueError):
                    action()
        with self.assertRaisesRegex(ValueError, "complete source authority"):
            current.recipes()
        # This is the real profile writer's absent-authority rejection.
        # It does not fabricate a complete authority model or install a Worker.
        with self.assertRaisesRegex(ValueError, "complete physical source authority"):
            current.profile(current.WorkerRecipe("03"), {"families": []})
        for domain, body in (
                ("protocol", (ROOT / "tools/hia_worker_protocols.py").read_bytes()),
                ("author", raw),
                ("workspace", (ROOT / "tools/generate_hia_worker_install_workspace.py").read_bytes()),
                ("recipe", (ROOT / ENTRY_RECIPE).read_bytes())):
            current_entry_bytes(body, domain)
            for altered in (body[:-1], body + b"\0", bytes([body[0] ^ 1]) + body[1:]):
                with self.subTest(domain=domain), self.assertRaises(ValueError):
                    current_entry_bytes(altered, domain)

    def test_retained_scopes_restore_current_bindings_on_success_and_error(self):
        current = current_entry_module()
        import tools as package
        from tools import hia_worker_protocols as protocols

        def bindings():
            return (ROOT, current.WorkerRecipe, current.entry,
                    package.hia_worker_protocols, sys.modules["tools.hia_worker_protocols"])

        original = bindings()
        for name, factory in (("workspace", retained_workspace_entry_scope),
                              ("compatibility", retained_compatibility_entry_scope)):
            for fail in (False, True):
                with self.subTest(domain=name, fail=fail):
                    try:
                        with factory():
                            self.assertNotEqual(ROOT, original[0])
                            self.assertIsNot(current.WorkerRecipe, original[1])
                            self.assertIsNot(current.entry, original[2])
                            if name == "workspace":
                                self.assertEqual((ROOT / ENTRY_AUTHOR).read_bytes(),
                                                 retained_workspace_input(ENTRY_AUTHOR))
                                self.assertEqual((ROOT / ENTRY_RECIPE).read_bytes(),
                                                 retained_workspace_input(ENTRY_RECIPE))
                            else:
                                self.assertEqual((ROOT / ENTRY_AUTHOR).read_bytes(),
                                                 original_entry_input(ENTRY_AUTHOR))
                                self.assertEqual((ROOT / "tools/hia_worker_protocols.py").read_bytes(),
                                                 retained_protocol_input())
                                self.assertEqual(package.hia_worker_protocols.PROTOCOLS,
                                                 ("01", "02", "03"))
                            if fail:
                                raise RuntimeError("controlled retained-scope unwind")
                    except RuntimeError as error:
                        self.assertTrue(fail)
                        self.assertEqual(str(error), "controlled retained-scope unwind")
                    else:
                        self.assertFalse(fail)
                    self.assertEqual(bindings(), original)
                    self.assertIs(package.hia_worker_protocols, protocols)
                    self.assertEqual(protocols.PROTOCOLS, ("03",))


if __name__ == "__main__":
    unittest.main()
