; benchmark generated from python API
(set-info :status unknown)
(declare-fun count () (_ BitVec 64))
(declare-fun value () (_ BitVec 64))
(declare-fun progress () (_ BitVec 64))
(assert
 (let ((?x20 (bvor (bvor progress (bvshl value (_ bv16 64))) (bvshl count (_ bv47 64)))))
(let ((?x61 (bvlshr ?x20 (_ bv47 64))))
(let (($x114 (= count (_ bv4096 64))))
(and $x114 (and (distinct (bvand ?x61 (_ bv4095 64)) count) true))))))
(check-sat)
