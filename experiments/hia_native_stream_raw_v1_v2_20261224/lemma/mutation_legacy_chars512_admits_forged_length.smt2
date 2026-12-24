; benchmark generated from python API
(set-info :status unknown)
(declare-fun scope_name_len () (_ BitVec 64))
(assert
 (let (($x265 (bvule scope_name_len (_ bv255 64))))
(let (($x264 (bvugt scope_name_len (_ bv128 64))))
(and $x264 $x265 (bvule scope_name_len (_ bv512 64))))))
(check-sat)
