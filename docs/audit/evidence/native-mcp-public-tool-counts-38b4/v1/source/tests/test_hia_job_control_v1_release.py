"""Source/recipe admission controls; these do not execute a native release."""
from __future__ import annotations

import base64
from contextlib import contextmanager
import copy
from hashlib import sha1, sha256
import json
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
        if self._testMethodName == "test_default_worker_construction_prefix_and_original_roles_are_preserved":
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



if __name__ == "__main__":
    unittest.main()
