; benchmark generated from python API
(set-info :status unknown)
(declare-fun row () (_ BitVec 64))
(declare-fun side () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(declare-fun d () (_ BitVec 64))
(declare-fun c () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x58 (bvor (bvor (bvor (_ bv2 64) (bvshl a (_ bv3 64))) (bvshl row (_ bv9 64))) (bvshl side (_ bv14 64)))))
(let ((?x183 (bvlshr ?x58 (_ bv9 64))))
(let (($x48 (and (bvule row (_ bv31 64)) (bvult a (bvadd row (_ bv4 64))) (bvult b (bvadd row (_ bv4 64))) (bvult c (bvadd row (_ bv4 64))) (bvult d (bvadd row (_ bv4 64))))))
(and $x48 (bvuge row (_ bv8 64)) (and (distinct (bvand ?x183 (_ bv7 64)) row) true))))))
(check-sat)
