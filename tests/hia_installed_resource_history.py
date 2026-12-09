"""Exact resource history and independent current hosted-reference inventory.

The old 261+29 domain is immutable historical evidence. Current source-owned
NDU products have their own fixed contracts; no old scalar implementation is
restored, and an archive never supplies its own expected resource inventory.
"""
from hashlib import sha256
import ast
import json
from pathlib import Path
import stat

PATH = 'tests/test_hia_agent_installed_resources.py'
FIXTURE = 'tests/fixtures/hia_installed_resource_successors.json'
FIXTURE_SHA256 = '1e67761e9fe72cdb4dba0c725de8b40ca980712406170d07a44358cf24b0319a'
CURRENT_FIXTURE = 'tests/fixtures/hia_installed_resource_successors_v2.json'
CURRENT_FIXTURE_SHA256 = '12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da'

# Explicit current NDU input relation. The complete v2 fixture remains immutable;
# these declarations grant no native-build, wheel, cold or behavioral evidence.
NDU_COMPILER_SUCCESSOR = {
    'schema': 'hepta.hia.installed-resource-ndu-compiler-successor.v1',
    'predecessor_fixture_sha256': CURRENT_FIXTURE_SHA256,
    'rank_contract': 'docs/HIA_NATIVE_NDU_RANK_BUILD.json',
    'predecessor': {
        'bytes': 17798,
        'sha256': 'd0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd',
    },
    'current': {
        'bytes': 18096,
        'sha256': 'd8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76',
    },
    'compiler_source': 'examples/hia_bootstrap/selfhost.hepta',
    'previous_source_sha256': '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359',
    'current_source': {
        'bytes': 474309,
        'sha256': '658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e',
    },
    'compiler_image': {
        'bytes': 645560,
        'sha256': '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2',
    },
    'resource_inventory_unchanged': True,
    'historical_evidence_requalified': False,
    'native_or_whole_wheel_qualification_claimed': False,
}
# Full predecessor bytes, retained so a clean checkout can independently replay
# the declared relation. This is source evidence, never an executable artifact.
_NDU_RANK_PREDECESSOR = (
    'c-qCATW_Psk%sU6D}=fBO!|D-y)v>6Vr<}e6DK!|1<}V5V~JEq%FZOnf8VDljYLVbNeS4EZOm9C#j5VEdJo<G{o{*^i+63k+Ks>M'
    '7W}>4ZEo9cxn8~dw~K%9-s8IuFYr?Rv>RJqu*SyVzx@32_Ocisc>P_D-KJbyS4wxMtnD?KWNfH@rV^A7KGqR(vo`A7o%Y@4+@qhP'
    'I3LZs{a60;?wj8&udi=+rCyE2X0-LDZ;$1ovpJGT(yjYCtsW|?oRm?GcZ`p&`Jqc2Q$CO!VW*lZk7-*=NoA8#RB=8{<fgPA#^&fu'
    'D3$Gz_&&Fhdh0ngXPm1#`mEBlzVo_mx>Zwcjmc`SYH%jyIYV(WA=4P!p2z=mwJ!Zw0?8|<jwH}akFk{zY%ku-n4Oy@*`lUP(MMmk'
    'HjU8_uV)&mjA^3MgNe{KdefgJu)bQhPe-SpC3Wsd0@LM?N_5VX!0e4Fug+@<U|3cA)KOP6RGqQ-5MAhAmk>rQ*0iaLeVV}Tr}bj|'
    't+c1bDhcra<BR(bzH7Ie%~<_>MPJ`6uZ}Nd(pH;%WE?KLWGT`-j4v%xF`;zbhttOTrgWV}*^rq=qfKBjOlUPx<SDe6%Ck!9>+7<V'
    'l-}(}bMcVqdUH`${o-?q7yG>SZ{J>z&W{(n%jNds$-wTvb5(ZBAICz9bkWMyl?=yxes8_GE?3LHA0M=*Gg3TOzsUuiYo{EOqi(%v'
    'ip9%iY8`@W%}uJRm1ezR$$AKhGVau($;?X&&&p@B{ITrDg6}^*_evitq2fo%$<H{3D!LBcvMshJnt14%6=jvv969Dh0;Sd#6g`xz'
    'FGjI!_enfd$LERKtat0SzS_RPy8RqV<llbt)wloooid-N`1AXl@z>k2-93Ed*N-0=tB=doc=8QjAAAEr+t_YDzxCZ8l|6WCJ)ivI'
    'Z@yFd>ARcq)5EX+;rW}pPdB4Ky!}0IKMeV1Gy0Ig>y0$UZX+%9IK$S&8cT7y_^7=t)hOfI40E{NJ^0YuwEQ$vqetbHTtf3EyP1^E'
    '?%jQmb*Ch^Z{d#3*sgCkZAdnY%Vk-t`Yoef{jj+Ijt_PDxzhg+spf9=j^*oo02|Ip`0hJ?E?+xTD7o6Cd~<-jZg#XtnU>yxWUT_3'
    '+8(W*RheOww{wI#eXw(?7@y|*y1qV|^W#^17+3S%{{sk6t4AqBX>e1UUrzVtw!%S+{kQyF!eGRVDK%XROgAiv>ImBysp4z`CGL}H'
    '4PYK-xY}#)I`$G<Zq=LmjB_qY<Z^x0e<o?AQr5qm^ut$t;FVr>$C8fLPwlhKqoi3UQ<tpLwm^_MM%xLbQ%H8`*{jpBF|5>vG1EYz'
    'Dm+KIzuvN{bJ>b;#A4glH~XBv7y9Vy2A!;S7l6W5A-9WXG{mo5EIXfA?v`Ww?-$EeA2(wquUw$OmaDS)^nNq0M%j)pd3U>ma7O2)'
    'db_;pdk(uUyLP!;eS8nb_6wxjSl;Zm7awVo-NlpaKHTBQzI!(7tNq0O_kK7p+b|?^Aavx@GO9hB9+^}WjfFRqXezMG=P~ju#wOO>'
    '4Wvj$bx_f!253CxQr&E^H(#48RM3-3c)9pCT4P=$vn$&lw#Tw*LF=g<MOHGwMsya@S)=M57889|?JNk;mP{A`Fs}upI}p~a8Tmvu'
    'F6rQ2WV6x7QZXZV8%wK76OQk;EzSsa7TP&?Rq~`Yv`RK~CMa|lbIV?Z>8#Vv{c<WsLlfy`D&}Y^HP_(N><UKFx+BtSP^^)Q{Fo7<'
    'K_OHvB47raCTgAhI-=Q6phx|3D%ranUuI&DuTQC=7CmF5r8UzNQVhXYK|G=xl(cuzsot_uaE|dxPlpD{bZj^=DH_$QkF1Y7mI_}S'
    '-~_9|qtR6Mc$gAcG==;r8ZpF+IpZM42!_OGs{?u{$s#uU_~leA2FJeaqK!Y6%Cx3Vx<N~U6<bSDDrP`QE9SNUp_Y`2ZPmHEM0CPl'
    'G;LfrTJ;m9lEAW;J+ui&fjvQ$7`2*ROA6u-G>jiezEH$jxSTSeP9{`F3^m(oB6571f~Fbzms1HbxcoAccvN=i#9-58?1c=RDbNc7'
    'Do3Td3IKN|%{s6RRC45>p49MuDs8;a<(D&w)ZLMyO~*0;viR_@$hP2%O%~j+8h}%#blfaGu0zAs<uWQ06(H_7x~-_AL1mw)6h|Sx'
    '%p@NzlmKWJTs2G7hsSb9jcn@hty7G@he$WlVS{c*qvzpUuOm+UZa2A}C=^7<5lGSMc+K{StYZC@M`?8`p_uBb8aQBsTho@M;q~Ga'
    '<}@psyCTMPto&e3v=6WdU>(WjDAd}dv#f<1*_af|G%o8Q=#ov1wY2?|S?uH}h2}-asxj$)$~=WrrDE`$=@{xC#oC_mq{i4v*nxy2'
    'BXr$hO|(}{4-<<5$h-xr2A$mprYmE^ZB(Y!6TJ)>A{CG1aujVLIC|3~!-4_dr~?$aPHCzfil>-SM8FhQBS|-_7Mn|^V!6Ght4~23'
    'D)eYBN8z@BoFk$>U8~lk3zBN6Zt#Sv6`O;d2&tFqJKb%nf{jd>gBk0B$R~2K<|r{Ah1(8#($BGIJCT-17E}W)EgLpv_?SDzVQ>z}'
    'mc$rC2WKquVF(<~6R8-*?;Oh|9ABayMhezd4VG1B0-8DGNQR19wW>prM&k=HhAl%@%w54qlC`V;1R>(q>5L<}97SCGA_Qs+Z9Q|C'
    'bRa+GINQWYb+P`=DPfb07fikSn1C5GNUfCCPmyz=@{Z+l6zLRGVF_R86<)(-AWJ8!G;2w;HCkp?Y;rUR6e^L4!F1BoB>~B&;KgX8'
    '>=7a|N1-kl%3&Z&iglp{E0a=Oqkg-!$(LCpHCzH}s%Sl0>C8#<*c~;oaP!eO{Lfy6Z`<X#mi?J`m*Zwv#Ibz9!@L)D{{C+3<o%&f'
    'cz?es`{Bp?ZGb!fvzW^}A^(rhJ6>)3tKWX})#BT)zW?UWUoXD>k3TKG{_|JA`_ot7|Nak)|N7Hczx(Dl-~5{Qe*f)<zijv0b?+=#'
    'T;cWFMntJ%(_C^0t?AIiy<w3vq^9tiBl|seF;3vaIcK1_{_e|jV*lamUw`x6*AGEU*9`<jb_0)j0+YZ^@5aIyN@t@}m(9HdOlMTN'
    's-yGoD1f&Gx%0zD(BI1S4O8$dF@bfx-Z5k4=2zvTY)sa@g9`4$evbF8raBbuMasC`J3_$;N~anCU{DWb=X62a(B~}q47dedRfEo8'
    '_)uOIb}_~D?;fM0cF{{hisCkF)|0XU-%2KMZ!sdsne0r{cjssG0?jj9jq0Hn^oi)O%?}?p>)TadtZ#P9YuRmB%*_~oACEb7&<$BR'
    '#%R!F57cd7O7iq`4w@~^nXqg@c3%-+NDY)Ps>cQ6Fm&TBImn_fTDjTXZVoaD7VJQ~qP|m3@QqJMrD%{#*_&QUSJ4(vH7Y}q%#5)^'
    'V6cS7yE*M!GP&!gr)dE5RpED_1m<2uRD^xJ;9P6688C(|*{We$*9!Rx43;jqSRx>ODh<hC^u_H8gt=NQSG%#neI6vB2HFudiC##s'
    'GxXj&z>3<hNc&PkF)UTfc;^uzDF+lWEwN!8y>j7o3Eb}xJcbAAF{v3YK_7LBuMgSTD^(?wQLE8=UrHn+2#_MtjhV0*6gVi4W?vV6'
    'yT1ByY#yVFDr&w>Otlg6ExkzF4KN*AAsyRY?-<2sn1L}=wV(#7-(n3RsMkg3wbfR-@-YFdr;g1y_(aihg~4}cN7cG%WoJ%CqhLWG'
    '^g&B=P$f14l@$dALBDeOe_C&Tm{;qc9^=nE66=kqpscC=5M=kPhA6HFcxc$3YzMxErtlu$(X^MOLbKJUQ<%_J^D&n7&Zmk+gDTOd'
    'Xo?7~1O$4dy70Zdq^L`s_$sX;1Qr->)3X=SjO|pc^=2$ezg}*)vfcC$7BkWie87qEv^9TQ9A@Baokp?arXYb{HOi($*_?n_;hTt)'
    'tKy(egdIPYt6Mqn*o-+gV+AYzv^?x^?`f?VW`wF|uo;FHbnl@t#UPHfns_)T)<h3HRSJft3wb6$@D$g8`D0VA_NPIMC-co<tgpr^'
    '>mwkF{V;?W8PAN))-!=}K7<6HvYHB;rcr|Y9a}=|jB^7Y#%#0TYZ?MSV7t1B6IBGpH!Ze|Wr#*G;N+*%;5{aJLPfyvK;t^)PQ<*2'
    '^3{5^WV{DqF(pI!>ZfR)L3Q?+kO(#vk3*dzoi(0tV3pDJz9KKih{>QKoC>GHUf*7cB-%(}Ee??V{;c+3ty9&58E82|6dq%hl15C-'
    '9%fan0-n9)J|j+0L%k_wh&|=5wTBnyYx20+jGMCAA92Z{&mqTR0C05{)i7k&APCCY2*@<oW7I*8p;Kl>w3|bS6)>}=!GMzb>ynT|'
    'sgJyV`Ivy#SO%K`Yw!Y{fyb%Yv_dNQ8dklIOj)#mteTpI(MTVWUn4Ss`P3}jAMM>0{MC93pFYnZQ0y@bDjCn`MbssOJ;zD46f;YM'
    'vCGwf?p69wPvet9fD{kv=A2%U!9MchYPtI1kXT~NtZp|#n>~Z7Xc<2m3lFGH3Y0F$E?PkwoEGylN1)wN^GsLmuSnqWNbxX%eHWt-'
    'Fpfob$RJpVHh1|8t|fMGpv{DAKqiKcq{uCnHd_>x@%jYz*9IOFFho%WEE~yEVL3*~6CVwI5e}MD#?NYHSAYqcb|A=bmU3l)hN$Me'
    '1TY{dnir!Fa^8ljOjS&RO1T+8t~S`a$=2#Xc`9R?HUod>>m1ZU_O|mO*UXvIe^Yjs3pooyR2;-s#ZXRN+#@B(aKuMD&<Ul5)sX`r'
    'Ll-7&2jgzY3k&k6#5#4W+nKTNj>rxc;H9*prR4sJQF6Eo(L;i>(|+PF5Hz~eb%?oy^1?=YXi#=jEhOBAJ+}l7&+7J4`yhb^y61q$'
    '$;=5hBWO%Jpo=?>ke>;bc2qPUlFNu~b+(kLaJf@yH{OuIi%F0Pz?)}ma|QUcDj?!WMMr=DPnGh(WI0yKYTPrkgt|AZOQ{{bb><{&'
    'S%<Q@&*8Fc51_~w8!hE$r}fy*SVe-!QAlzzYivfND<>dq&6wSgQTHM7Uzi&CQ{Irk^KP)pjFud@=H-aApx^8qx{lFlcRfWAjaud0'
    'hfWEZZgFr#Y%16~PAZV2DLg|1%oF1a14#hz`Jj*l0niz8rtET4vM;EL%A?~sSsFYiKG`R_lPpd)MZaC#3$gX#z_lFdB>FmQgbmWG'
    'BJmN^u_#qs!CTebe1)qD?CY`_ri&QG4i0AjHBlFR)Z32->s}3FHyIJ@atSNIy>?E(2fIzNn@Kl%;6^S?(ICh#2N71Ms7fs1t75Ni'
    'uj>=~@pzT&Y8u*GV8Bj~xn%J(!}3;8#}<O2NAcFAgG`xnFy3>e`}3=UKQA|GXrQt1RtV0hmBQ`E4*y}L5kxVv2#%jK&Vpvk_&k*V'
    'RED;Io?bWdy{EcaZw^{sqcXf4DAH}k4AdSLn!aYN2^W)eNAcsY6~d3n2dZnuXM}1%0JOoY;@_e~*L{3G^OsVW+cFqb799E0HS~gI'
    'O#*$Y)ZizY7sxHR@I)D+ICAR_U1~Z6RmK_N_lM|5td78n+>)x%A&0@X3Eb_kP_=>Sz+WSKtE1j?@dVbU(~L;3)T~&8b3@nVsxMau'
    '#ZJ$*7AYxw#FT!Hkr$ZdVh}j4fIiJ5dlFn|1%jza1LGO-DDC7X!s9)mm(st=Sr=Gk(GLZa69i9fh$5t_93H2MvJBmqriTv9MN*`O'
    '_E41EoM(r=S~o_1+dqzjS_@!?pA$*PeAWTwo7Pa$V2e{7(<w6%lw%SiET_Cu6OQ*jI*sW&d&VCxt?eDhi=OLzH58{2zCC3sdsfl>'
    'K@45RTmY%bLF*wqoF&v|ixHBc?@-6Kyf%-|`@xSco8m>z!tn-QPrtLQa@k_48Ie9#u^3hZHiapoIYeb4MFei^fb`#(z>A5{v~*$R'
    'dr^oToK_CeIG-b4v{|5!>Zksj?B2_ME8r8MVmilEj~6;WkL^Jjpyuq96IgBZtWL<aqxw|oli~=NE+QvQZOq&(=mgO)^B8VKx=UwI'
    '|G~w>!$C7v{I6GF4sAXGw>quRO7qArM7_peAUp>Q&|PdJT2{e1iUq`}XIJ4<c?Zr+IRQaJ=2T+IC`b$)+Rnu(7k-^Z;=0J_v3oho'
    'Wn_o}<_omJ`AaVMeh#84?1Ocsx~O{Lt0G8>x<b~Df^H~#B;^mRo^Md9%63#^z{Q}f>E}khS2gROR);fPk#Mv&dQHwx<rYE&&1yFV'
    '#h8q^>CCjKgs_Wlgj%}-8StN=ls~`E4x=x|W^<@&1Wf>T02j?*(a$JL<kZYY0rl2}!FwuZ;k;f#mkoco04zWTp*`Q8!^>_9UN*{+'
    '`IxsXylxzR(<Rx>2H@?GCDMwP2X0u9u-`ci=n^^R)Ne}V{?6Kgy7Y1w)}w4_A=-Pv(xMzQ2&;94-)gHRrO-=mMeeB^*Qpmd7z?b`'
    'h;K^cSu+Ht!eg7n*~lIL;pGA|u}7JvI~T-cCM!GVq&W+HUy`7c>q(in6~^=B@HIvQjwQk~E){{AXe3~&TA^`4Mvvi?BPc`7>S?nL'
    'uFEc5f~($^#O?LXK}Dcmo7^QB-9R@5OO3M6@PZ(~5K~^Og&2Lu?^rivQ`Te{Nx>f8pPRz{uGixJDS$)2m7?rpuo@*PgcZVGq)+Lg'
    'M8ltY%&d}z762pKmM*qpzdWLN=KhKV@HrE>>Ep?91~Le51L;{^0|ln!N@osoy$htM2I#|$CiF+e0I@Jds&SN@t@3Y){;~{4!tTud'
    'a|;LoovMjJVF7}}bwuM)KBYuW#OP{kRHCANZIX>|>f_ubHsh)A9+`47rmN7kvw`tYjjV+OkVY1yu8B7oxEVzy!=LgSHDO6zbm`o<'
    '+i^Aa$I=IwD96Q4t_kF5RF&I=5CyJ^BKLbU>wSR)EZv4W&=3Rt@0|EN8~fR`zr8GSiZ{yj;{HL01K(rD$f&Q83Epy%J&z=F0n1yt'
    '7o`+lr|Aw9r!tB+l%TJgv=Arf^Wk<?Znl@}gNb)`1VaT=S5^*=v>c;o6|lUWcDFInf5pf#n`IqX02~iybP8hW^Q-Ru)c=R&?nTYj'
    'iLP`=8I!Y-M+{~Xcc0~IUMV)+-KKHfi3ty-B#$cWDVZj_Kke+n@9*8d?0Udn)6M8BGn%Ej(Q}GPDONU{3T2Shq#HaAQv*Su9yXyV'
    'jDDK2oejSam%JBB9eBQ}8h)~Mw25-CiqFQ(5<&rF<=#%0LxCVSPkqzT%OgcBL=|hE9ggV@;q^iINI9W(hg>R4HL=KYw;}jJb%#6w'
    'JwI^U@(fzZ;`*EHMO8e5B#_)2!kfd<qXT16@~{UC-*H4th1DI?ue-CYXob?0OSS>>*Rc;dSq)?QY31DY4dLxUc-cFT`0OHQO;Ynt'
    'Te-iWTtWy$-FPWh-(<UAu5;m&2F#RglOyf)mbG^W;rBOzkQ-`XcEgmXQX*sz^@6J|C9g-L8EURb#t_5~##$&!F~`2uH-z^G;VoKQ'
    '>Z$nNBDObFQ~)wKSYr$No-~w7Hje?^lqhFo+V1xO&|)U#H-rxd;k!^RQvi+9&`l}1wPzu9ujN8Fe}gnZ9&AY6K?@MX*k7}w@X8ry'
    'Jx9XFgYY54oVLorNw>Cu<Z1wbk$ymh3^!zxTgx6$Ml8#zhf2z!i{w_>=ZBhJ7d{<?_k3Z9tunbix0>WQMT-cB`APtRF#U3A0l_63'
    'tOoM{+W-q5q^c>tA$&fZeDJeqhmK45{DjF!Xj&8|q}nKR2hya`17(l?kV~%~5Cm_+Oik7F`tbS?^?>!bKRipgjD+)5)21FUyxuz}'
    '50iCVF9uXL-o3-{%JVPLH@VM|&fj{uUA4=y`Zx{_TJh8r*<d(~7wc78vMT5_GQu0y#fr$8macl-J>XX5@IiY6E!1L9?J+(%Q`kRp'
    'ceuC8YSL0D_?l%mH%-~kF8KYF<Ss#`1jUHQSp!fwe9#zTg*)rbY4@7YvduUSc3Dz#@EbnYLnK(ODO=eH4IQc+?WG9o*ZqMHYLmr~'
    '<Mx^$B?u33a7x+TZ{a`OWH?Y5=%zYS@NU-q<8=;YDaWYOCB3&7`$q_;ZoqJmTY5Uk4I;Cz#(WB8P;~S1$&LyZO5vs(E9k}$Kpz>h'
    '@^W@2+j_m3hV6$zTrYA}3PmC3X!2w+Cg)_p{ng5QDR(fx5V*x7Q#y@lON^k=(i9T>s;g5zilCCaYDFI63s%k!<(_v0bN#8cz1L6s'
    '$ERK>s5s=5Km(_8)hYy2Wx8=js9LmDlqcK}PepDbR@wE8*13wT*Fod$^Leo!9R%SI<eTeNQ$^sCoRFYLW1duVq->gOTX)-{To8)#'
    'aNvMuGHWsEs+19X{guJ*pDGh2d3aGqHk6Pk_;=Ssi_)$M6e&{jOg`u~y9>zanBxdoY7`wS6K$un(s?-?4c%a6>p<<`<vPSn6H_)A'
    'Ay^HkLto4aEQ7!HCcw6Gh+X8oPRq@>2M*t@*H?FOpPmx@WxZT|_~YH9tmuT;<zm-lbsgeB^(yx+!E5Mbum*BVKk~0^7At5aYTaV&'
    'a+YFGMcRJa?w<?4i`M1T(V+>IY`S$P7yJ@cQ;M@Ju>+nB6NpOU5AlQ<O~ME8EOH>(9v?0~kp2%xE-#<9Uo5Z7M+*Gm847%U3|~I`'
    'kX%Fina|8kxqke8EDc0r&C`e9m#drG-HFevZ+C|u!Vtu0K0oC0ZoOH4T&~L1Vt<DTw0#y9nSxjOxeq_k(c!bA|H6*{mzMlPDc)TN'
    '+l~G6u!qC`aPw*J&{cyADMdy{p~)2#{F2-Vv~;u#jW<TW+n<KX0|b`DyU0=2RO)%W=V6{zzCn*x16XO1Xf-x;c%O2~c{Ug#O_XB+'
    '@o2-Id_lKEZS-4>Gfu+3c%E6Vy1%?If0w~~X7>H(I=Q<<zrT68{qW=6^Z8%=^Narl>IYl#'
)
COMPONENT_PATH = 'tests/hia_component_authoring_history.py'
COMPONENT_FIXTURE = 'tests/fixtures/hia_installed_resource_component_history_v1.json'
COMPONENT_FIXTURE_SHA256 = 'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'
ROOT = Path(__file__).resolve().parents[1]
_EXECUTED_SOURCE = Path(__file__).read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('resource history requires immutable complete bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class _Capture:
    def __init__(self, root, take):
        self.root, self.take, self.files = Path(root), take, {}

    def read(self, name):
        path = self.root / name
        raw = self.take(path)
        pin(raw)
        if path in self.files and self.files[path] != raw:
            raise ValueError('installed resource source changed between captures')
        self.files[path] = raw
        return raw

    def verify(self):
        if any(self.take(path) != raw for path, raw in self.files.items()):
            raise ValueError('installed resource source changed at terminal readback')


def _parse(raw):
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('complete original installed-resource history differs')
    value = json.loads(raw)
    names = value['legacy_domain']['names']
    added = value['reviewed_additional']['names']
    if (value['path'] != PATH
            or value['schema'] != 'hepta.hia.installed-resource-successors.v1'
            or len(names) != 261 or names != sorted(set(names))
            or len(added) != 29 or added != sorted(set(added))
            or set(names) & set(added)):
        raise ValueError('the original complete 261+29 domain differs')
    return value


def _current(raw):
    if sha256(raw).hexdigest() != CURRENT_FIXTURE_SHA256:
        raise ValueError('complete current installed-resource history differs')
    value = json.loads(raw)
    if (value['schema'] != 'hepta.hia.installed-resource-successors.v2'
            or value['path'] != PATH
            or value['original_fixture_sha256'] != FIXTURE_SHA256
            or value['archive_used_to_derive_inventory'] is not False
            or value['historical_identity_is_current_identity'] is not False):
        raise ValueError('current installed-resource history scope differs')
    for key in ('baseline', 'complete'):
        names = value['inventory'][key]['names']
        if (len(names) != value['inventory'][key]['count']
                or names != sorted(set(names))):
            raise ValueError('current explicit installed-resource domain differs')
    return value



def ndu_rank_predecessor_bytes():
    """Recover the complete original contract with strict extent and identity."""
    from base64 import b85decode
    from zlib import decompressobj, error

    expected = NDU_COMPILER_SUCCESSOR['predecessor']
    try:
        decoder = decompressobj()
        raw = decoder.decompress(b85decode(_NDU_RANK_PREDECESSOR), expected['bytes'] + 1)
    except (ValueError, error) as exc:
        raise ValueError('complete NDU predecessor encoding differs') from exc
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or pin(raw) != expected):
        raise ValueError('complete NDU predecessor contract differs')
    return raw


def _ndu_current(capture, value):
    """Apply only the reviewed compiler/contract relation to the fixed inventory."""
    relation = NDU_COMPILER_SUCCESSOR
    if (relation['predecessor_fixture_sha256'] != CURRENT_FIXTURE_SHA256
            or relation['resource_inventory_unchanged'] is not True
            or relation['historical_evidence_requalified'] is not False
            or relation['native_or_whole_wheel_qualification_claimed'] is not False):
        raise ValueError('current NDU inventory successor scope differs')
    prior = json.loads(ndu_rank_predecessor_bytes())
    name, source = relation['rank_contract'], relation['compiler_source']
    domain = value['inventory']
    contracts = domain['ndu_contracts']
    if (len(contracts) != 2 or contracts[1] != {
            'path': name, 'sha256': relation['predecessor']['sha256']}
            or domain['ndu_fixed_sources'].get(name) != relation['predecessor']['sha256']
            or domain['ndu_fixed_sources'].get(source) != relation['previous_source_sha256']):
        raise ValueError('complete predecessor NDU inventory differs')
    previous_sources = {key: digest for key, digest in domain['ndu_fixed_sources'].items()
                        if key not in {row['path'] for row in contracts}}
    if (len(previous_sources) != 89 or previous_sources != prior['source_files']
            or len(domain['ndu_fixed_sources']) != 91
            or len(domain['ndu_native_members']) != 8):
        raise ValueError('complete predecessor NDU source domain differs')
    raw = capture.read(name)
    if pin(raw) != relation['current']:
        raise ValueError('current NDU compiler-successor contract differs')
    current = json.loads(raw)
    expected_sources = dict(previous_sources)
    expected_sources[source] = relation['current_source']['sha256']
    if (current['predecessor_contract_sha256'] != relation['predecessor']['sha256']
            or current['source_files'] != expected_sources
            or current['products'] != prior['products']
            or current['rank_roles'] != prior['rank_roles']
            or current['native_protocols'] != prior['native_protocols']
            or current['source_kit_transport'] != prior['source_kit_transport']
            or current['current_construction']['compiler'] != relation['compiler_image']
            or pin(capture.read(source)) != relation['current_source']):
        raise ValueError('current NDU compiler successor changed its reviewed domain')
    # Leave all original declaration and caller-history objects intact. Only the
    # two independently declared digest entries and their contract row advance.
    current_domain = dict(domain)
    current_domain['ndu_contracts'] = [dict(contracts[0]), {
        'path': name, 'sha256': relation['current']['sha256']}]
    current_domain['ndu_fixed_sources'] = dict(domain['ndu_fixed_sources'])
    current_domain['ndu_fixed_sources'][name] = relation['current']['sha256']
    current_domain['ndu_fixed_sources'][source] = relation['current_source']['sha256']
    return {**value, 'inventory': current_domain,
            'ndu_compiler_successor': json.loads(json.dumps(relation))}



class _NduPredecessorData:
    """Explicit prior data; the outer capture retains every current input."""
    def __init__(self, captured, previous):
        self.captured, self.previous = captured, previous

    def read(self, name):
        return self.previous[name] if name in self.previous else self.captured.read(name)


def _ndu_selected(capture, value):
    from tools import hia_borrowed_u64_ndu as successor
    if capture.read('tests/hia_installed_resource_history.py') != _EXECUTED_SOURCE:
        raise ValueError('executing installed resource history source differs')
    previous, selected = successor.predecessors(capture.read)
    retained = _ndu_current(_NduPredecessorData(capture, previous), value)
    return successor.inventory_successor(retained, selected)


def ndu_compiler_predecessor_inputs(root=None, *, take=Path.read_bytes):
    """Retained compiler-only test data, never the physical current inventory."""
    from tools import hia_borrowed_u64_ndu as successor
    capture = _Capture(ROOT if root is None else root, take)
    try:
        if capture.read('tests/hia_installed_resource_history.py') != _EXECUTED_SOURCE:
            raise ValueError('executing installed resource history source differs')
        previous, _ = successor.predecessors(capture.read)
        value = _current(capture.read(CURRENT_FIXTURE))
        retained = _ndu_current(_NduPredecessorData(capture, previous), value)
        return dict(previous), retained
    finally:
        capture.verify()


def records(root=None, *, take=Path.read_bytes):
    capture = _Capture(ROOT if root is None else root, take)
    try:
        return _parse(capture.read(FIXTURE))
    finally:
        capture.verify()


def current_records(root=None, *, take=Path.read_bytes):
    capture = _Capture(ROOT if root is None else root, take)
    try:
        return _ndu_selected(capture, _current(capture.read(CURRENT_FIXTURE)))
    finally:
        capture.verify()


def _reverse(data, record):
    if pin(data) != record['current']:
        raise ValueError('installed-resource successor is not the complete reviewed file')
    original = bytearray()
    end = 0
    for change in record['splices']:
        start = change['offset']
        before, after = change['before'].encode(), change['after'].encode()
        current = end + start - len(original) if type(start) is int else -1
        if (type(start) is not int or start < len(original)
                or current < end or before == after
                or data[current:current + len(after)] != after):
            raise ValueError('installed-resource successor differs at its reviewed splice')
        original.extend(data[end:current])
        original.extend(before)
        end = current + len(after)
    original.extend(data[end:])
    original = bytes(original)
    if pin(original) != record['original']:
        raise ValueError('complete prior installed-resource test differs')
    forward = original
    for change in reversed(record['splices']):
        at = change['offset']
        before, after = change['before'].encode(), change['after'].encode()
        if forward[at:at + len(before)] != before:
            raise ValueError('installed-resource forward splice differs')
        forward = forward[:at] + after + forward[at + len(before):]
    if forward != data:
        raise ValueError('complete installed-resource forward replay differs')
    return original


def current_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Return only the exact new caller to its existing current history chain."""
    if name != PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        value = _current(capture.read(CURRENT_FIXTURE))
        relation = value['current_caller_relation']
        if pin(data) != relation['current']:
            return data
        if capture.read(PATH) != data:
            raise ValueError('installed caller argument differs from its physical source')
        return _reverse(data, relation)
    finally:
        capture.verify()


def binding_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Replay the exact prior observation; retain and reread all physical inputs."""
    if name != PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        value = _current(capture.read(CURRENT_FIXTURE))
        relation, review = value['binding_caller_relation'], value['binding_review']
        if (review['schema'] != 'hepta.hia.installed-resource-binding-successor.v1'
                or review['historical_projection_is_physical_source'] is not False
                or relation['original'] != {
                    'bytes': 100284,
                    'sha256': 'dc2e2675f879617d927fcd62fa9ec7231213ae9fe9220f1d2df609a9c68d94a3'}
                or review['helper']['path'] != 'tests/hia_native_resource_bindings.py'):
            raise ValueError('installed resource binding history scope differs')
        if pin(data) != relation['current']:
            return data
        if capture.read(PATH) != data:
            raise ValueError('binding caller argument differs from its physical source')
        if pin(capture.read(review['helper']['path'])) != review['helper']['pin']:
            raise ValueError('complete native resource observation helper differs')
        return _reverse(data, relation)
    finally:
        capture.verify()


def component_authoring_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Project only the exact extended component reader for its older QA domain."""
    if name != COMPONENT_PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        frozen = capture.read(COMPONENT_FIXTURE)
        if sha256(frozen).hexdigest() != COMPONENT_FIXTURE_SHA256:
            raise ValueError('complete component reader source history differs')
        value = json.loads(frozen)
        if (value['schema'] != 'hepta.hia.installed-resource-component-history.v1'
                or value['path'] != COMPONENT_PATH
                or value['original_fixed_fixtures_modified'] is not False
                or value['historical_projection_is_physical_source'] is not False
                or value['relation']['original'] != {
                    'bytes': 8216,
                    'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}):
            raise ValueError('component reader source-history scope differs')
        if pin(data) != value['relation']['current']:
            return data
        if capture.read(COMPONENT_PATH) != data:
            raise ValueError('component reader differs from its physical captured source')
        return _reverse(data, value['relation'])
    finally:
        capture.verify()


def reference_source(name, data, *, root=None, take=Path.read_bytes):
    """Replay the immutable v1 history for historical observations only."""
    if name != PATH:
        return data
    fixture = records(root, take=take)
    if pin(data) not in [row['current'] for row in fixture['relations']]:
        return data
    for row in reversed(fixture['relations']):
        if pin(data) == row['current']:
            data = _reverse(data, row)
    if pin(data) != fixture['reference_current']:
        raise ValueError('historical installed resource source did not reach its predecessor')
    return data


def historical_source(data, *, root=None, take=Path.read_bytes):
    """Reconstruct the complete reviewed 494 source without executing it."""
    value = current_records(root, take=take)
    baseline = _reverse(data, value['current_caller_relation'])
    return _reverse(baseline, value['historical_to_baseline_relation'])


def _literal(capture, name, symbol):
    tree = ast.parse(capture.read(name))
    nodes = [node for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == symbol
                     for target in node.targets)]
    if len(nodes) != 1:
        raise ValueError('one reviewed resource declaration is required: ' + symbol)
    return ast.literal_eval(nodes[0].value)


def _function(capture, name, symbol, namespace):
    tree = ast.parse(capture.read(name))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == symbol]
    if len(nodes) != 1:
        raise ValueError('one explicit source packaging hook is required: ' + symbol)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), name, 'exec'), namespace)
    return namespace[symbol]


def _word_inventory_successor(capture, value):
    review = value['word_inventory_successor']
    resource = 'examples/hia_bootstrap/service_bootstrap_word.hepta'
    if (review['schema'] != 'hepta.hia.installed-word-resource-successor.v1'
            or review['path'] != 'hepta/hia_agent_contract.py'
            or review['resource'] != resource
            or review['archive_used_to_derive_inventory'] is not False):
        raise ValueError('Word resource source successor differs')
    current = capture.read(review['path'])
    if pin(current) != review['producer_relation']['current']:
        from tests import hia_retained_solver_contract_data as solver
        if (capture.read(solver.SOURCE) != solver._OWN_SOURCE[0]
                or Path(solver.__file__).absolute() != capture.root.absolute() / solver.SOURCE):
            raise ValueError('executing resource producer predecessor reader differs')
        current = solver.predecessor(current, review['producer_relation']['current'])
    previous = _reverse(current, review['producer_relation'])
    if pin(previous) != {
            'bytes': 36639,
            'sha256': 'dc57d5fd034cc8e76dbb63078f6e4ebfa1180ca6ba751cc56bdce30b9465e20c'}:
        raise ValueError('complete previous Agent resource producer differs')
    native = _literal(capture, review['path'], 'NATIVE_SOURCE_FILES')
    if (len(native) != 246 or len(set(native)) != 246 or resource not in native
            or 'examples/hia_bootstrap/service_bootstrap.hepta' not in native):
        raise ValueError('complete native resource successor domain differs')
    for key, size in (('baseline', 406), ('complete', 493)):
        prior = review['previous_inventory'][key]
        names = prior['names']
        if (prior['count'] != size or len(names) != size or names != sorted(set(names))
                or resource in names
                or value['inventory'][key]['names'] != sorted([*names, resource])
                or value['inventory'][key]['count'] != size + 1):
            raise ValueError('complete prior and current Word resource inventory differs')


def reviewed_inventory(root, current_expected, *, take=Path.read_bytes):
    """Verify retained inventory while binding an exact current nominal successor."""
    capture = _Capture(root, take)
    try:
        original = _parse(capture.read(FIXTURE))
        value = _ndu_selected(capture, _current(capture.read(CURRENT_FIXTURE)))
        _word_inventory_successor(capture, value)
        domain = value['inventory']
        baseline = set(domain['baseline']['names'])
        if set(current_expected) != baseline:
            raise ValueError('the complete current baseline resource domain differs')
        if not set(original['legacy_domain']['names']) <= baseline:
            raise ValueError('the complete original 261-resource domain was not retained')
        nominal = tuple(domain['nominal_sources'])
        from tools.hia_darwin_authoring_templates import nominal_resource_views
        retained_nominal, current_nominal = nominal_resource_views(
            capture.read('hepta/hia_nominal_program_native.py'))
        if (retained_nominal != nominal or len(nominal) != 10
                or list(nominal) != original['reviewed_additional']['nominal']):
            raise ValueError('the complete original ten nominal resources differ')
        namespace = {'ast': ast, 'Path': Path, 'ROOT': Path(root)}
        nominal_hook = _function(capture, 'setup.py', 'nominal_program_resources', namespace)
        if nominal_hook(()) != current_nominal:
            raise ValueError('actual nominal packaging source hook changed its domain')
        boundary = tuple(domain['nominal_byte_sources'])
        if (_literal(capture, 'setup.py', 'NOMINAL_BYTE_BOUNDARY_RESOURCES') != boundary
                or _literal(capture, 'setup.py', 'CARRIER_POLICY_RESOURCES')
                    != tuple(domain['carrier_sources'])
                or not set(domain['carrier_sources']) <= baseline):
            raise ValueError('current nominal byte or carrier source declaration differs')
        contracts = tuple((row['path'], row['sha256']) for row in domain['ndu_contracts'])
        if _literal(capture, 'tools/hia_ndu_package.py', 'CONTRACTS') != contracts:
            raise ValueError('fixed NDU package contract declarations differ')
        pins = {}
        captured_ndu = {}
        for name, expected in contracts:
            raw = capture.read(name)
            if sha256(raw).hexdigest() != expected:
                raise ValueError('fixed NDU package contract bytes differ')
            captured_ndu[name] = raw
            for source, digest in json.loads(raw)['source_files'].items():
                if source in pins and pins[source] != digest:
                    raise ValueError('fixed NDU contracts disagree on a source')
                pins[source] = digest
        if len(pins) != 89:
            raise ValueError('the complete fixed 89-file NDU implementation domain differs')
        pins.update(contracts)
        if len(pins) != 91 or pins != domain['ndu_fixed_sources']:
            raise ValueError('the independently reviewed 91-file NDU custody domain differs')
        for name, expected in pins.items():
            raw = capture.read(name)
            if sha256(raw).hexdigest() != expected:
                raise ValueError('native NDU package source differs: ' + name)
            captured_ndu[name] = raw
        existing = {'hepta/_data/' + name: raw for name, raw in captured_ndu.items()
                    if name in baseline}
        namespace = {'sha256': sha256, 'json': json, 'CONTRACTS': contracts}
        source_hook = _function(capture, 'tools/hia_ndu_package.py', 'source_members', namespace)
        staged = source_hook(captured_ndu, existing)
        expected_staged = {'hepta/_data/' + name: raw for name, raw in captured_ndu.items()
                           if name not in baseline}
        if staged != expected_staged:
            raise ValueError('actual NDU source hook changed the independently declared domain')
        policy = domain['ndu_host_source']
        policy_raw = capture.read(policy)
        host_hook = _function(capture, 'tools/hia_ndu_package.py', 'host_source_members', {})
        if host_hook({policy: policy_raw}, {policy: policy_raw}) != {
                'hepta/_data/' + policy: policy_raw}:
            raise ValueError('actual NDU policy self-source hook differs')
        sources = tuple(dict.fromkeys((*nominal, *boundary, *sorted(pins), policy)))
        manifest = json.loads(capture.read('docs/HIA_SELFHOST_CORE_SUPPORT.json'))['source_identity']['files']
        for name in sources:
            raw = capture.read(name)
            if name != policy and sha256(raw).hexdigest() != manifest.get(name):
                raise ValueError('reviewed source is outside the exact native closure: ' + name)
        images = tuple(domain['assembly_resources'])
        symbols = ('ASSEMBLY_RENDER_RESOURCE', 'ASSEMBLY_SYNTAX_RESOURCE',
                   'ASSEMBLY_DIAGNOSTIC_RESOURCE', 'ASSEMBLY_CANONICAL_RESOURCE',
                   'ASSEMBLY_CORE_JSON_RESOURCE')
        if (len(images) != 5 or list(images[:3]) != original['reviewed_additional']['assembly']
                or any(_literal(capture, 'hepta/hia_default_native.py', symbol) != '_data/' + resource
                       for symbol, resource in zip(symbols, images))):
            raise ValueError('original and extended assembly declarations differ')
        if _literal(capture, 'tools/hia_ndu_package.py', 'MEMBERS') != tuple(
                tuple(row) for row in domain['ndu_native_members']):
            raise ValueError('the exact eight native NDU product declarations differ')
        expected = baseline | set(sources) | set(images)
        if expected != set(domain['complete']['names']):
            raise ValueError('the complete independently declared resource inventory differs')
        return sources, images, expected
    finally:
        capture.verify()


def assembly_identity(archive, root=None):
    """Keep original slots 15..17 and require both current slots 18..19."""
    resources = current_records(root)['inventory']['assembly_resources']
    values = json.loads(archive.read('hepta/_data/native/default/full_cost/pin.json'))
    if type(values) is not list or len(values) != 20:
        raise ValueError('complete current cold reference pin domain differs')
    for index, resource in enumerate(resources, 15):
        raw = archive.read('hepta/_data/' + resource)
        if not raw or sha256(raw).hexdigest() != values[index]:
            raise ValueError('installed assembly resource differs from its exact native pin')


def _ndu_member_metadata(info, mode):
    if info.create_system != 3 or info.external_attr != (stat.S_IFREG | mode) << 16:
        raise ValueError('native NDU member is not the exact regular-file mode')


def ndu_identity(archive, installed, root=None):
    """Read every current NDU product and its installed copy in full."""
    root = ROOT if root is None else Path(root)
    capture = _Capture(root, Path.read_bytes)
    try:
        domain = _ndu_selected(capture, _current(capture.read(CURRENT_FIXTURE)))['inventory']
        contracts = []
        for row in domain['ndu_contracts']:
            raw = capture.read(row['path'])
            if sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('NDU product identity contract differs')
            contracts.append((raw, json.loads(raw)))
        evaluator, rank = contracts[0][1], contracts[1][1]
        expected = {
            'evaluator': {'bytes': evaluator['binary_bytes'], 'sha256': evaluator['binary_sha256']},
            'evaluator-contract': pin(contracts[0][0]),
            'rank-contract': pin(contracts[1][0]),
            **{role: {'bytes': row['bytes'], 'sha256': row['sha256']}
               for role, row in rank['products'].items()},
        }
        members = domain['ndu_native_members']
        names = archive.namelist()
        required = {'hepta/' + row[2] for row in members}
        if (len(names) != len(set(names))
                or {name for name in names if name.startswith('hepta/_hia_ndu_')} != required):
            raise ValueError('complete native NDU product inventory differs')
        for role, product, resource, mode in members:
            name = 'hepta/' + resource
            raw = archive.read(name)
            _ndu_member_metadata(archive.getinfo(name), mode)
            if (pin(raw) != expected[role]
                    or (Path(installed) / name).read_bytes() != raw):
                raise ValueError('native NDU product, mode or installed identity differs: ' + role)
            if role in rank['products'] and rank['products'][role]['resource'] != resource:
                raise ValueError('native NDU rank product resource differs')
    finally:
        capture.verify()
