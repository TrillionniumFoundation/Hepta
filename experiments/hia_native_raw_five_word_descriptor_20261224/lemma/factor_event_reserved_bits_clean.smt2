; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(assert
 (let ((?x9 (bvor (_ bv2 64) (bvshl offset (_ bv2 64)))))
(let ((?x12 (bvor ?x9 (bvshl value (_ bv16 64)))))
(let (($x113 (or (and (distinct (bvlshr ?x12 (_ bv47 64)) (_ bv0 64)) true) (and (distinct (bvand ?x12 (_ bv32768 64)) (_ bv0 64)) true) (= ?x12 (_ bv18446744073709551615 64)))))
(let (($x17 (and (bvule offset (_ bv4095 64)) (bvule value (_ bv2147483647 64)))))
(and $x17 $x113))))))
(check-sat)
