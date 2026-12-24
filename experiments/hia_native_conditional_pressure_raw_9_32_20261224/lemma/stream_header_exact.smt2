; benchmark generated from python API
(set-info :status unknown)
(declare-fun return_slot () (_ BitVec 64))
(declare-fun num_rows () (_ BitVec 64))
(assert
 (let (($x246 (and (distinct (bvlshr (bvor num_rows (bvshl return_slot (_ bv6 64))) (_ bv6 64)) return_slot) true)))
(let (($x244 (and (distinct (bvand (bvlshr (bvor num_rows (bvshl return_slot (_ bv6 64))) (_ bv0 64)) (_ bv63 64)) num_rows) true)))
(let (($x90 (and (bvuge num_rows (_ bv9 64)) (bvule num_rows (_ bv32 64)) (bvult return_slot (bvadd num_rows (_ bv4 64))))))
(and $x90 (or $x244 $x246))))))
(check-sat)
