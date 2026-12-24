; benchmark generated from python API
(set-info :status unknown)
(declare-fun return_slot () (_ BitVec 64))
(declare-fun num_rows () (_ BitVec 64))
(assert
 (let (($x243 (and (distinct (bvlshr (bvor num_rows (bvshl return_slot (_ bv4 64))) (_ bv4 64)) return_slot) true)))
(let (($x241 (and (distinct (bvand (bvlshr (bvor num_rows (bvshl return_slot (_ bv4 64))) (_ bv0 64)) (_ bv15 64)) num_rows) true)))
(let (($x86 (and (bvuge num_rows (_ bv4 64)) (bvule num_rows (_ bv8 64)) (bvult return_slot (bvadd num_rows (_ bv4 64))))))
(and $x86 (or $x241 $x243))))))
(check-sat)
