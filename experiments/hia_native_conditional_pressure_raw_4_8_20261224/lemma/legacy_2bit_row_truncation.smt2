; benchmark generated from python API
(set-info :status unknown)
(declare-fun row () (_ BitVec 64))
(declare-fun side () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(declare-fun d () (_ BitVec 64))
(declare-fun c () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x56 (bvor (bvor (bvor (_ bv2 64) (bvshl a (_ bv3 64))) (bvshl row (_ bv7 64))) (bvshl side (_ bv10 64)))))
(let ((?x182 (bvlshr ?x56 (_ bv7 64))))
(let (($x47 (and (bvule row (_ bv7 64)) (bvult a (bvadd row (_ bv4 64))) (bvult b (bvadd row (_ bv4 64))) (bvult c (bvadd row (_ bv4 64))) (bvult d (bvadd row (_ bv4 64))))))
(and $x47 (bvuge row (_ bv4 64)) (and (distinct (bvand ?x182 (_ bv3 64)) row) true))))))
(check-sat)
