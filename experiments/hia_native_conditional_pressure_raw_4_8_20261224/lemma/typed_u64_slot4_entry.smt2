; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun row () (_ BitVec 64))
(declare-fun d () (_ BitVec 64))
(declare-fun c () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let (($x170 (and (distinct (bvand (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv3 64)) (_ bv15 64)) a) true)))
(let (($x166 (and (distinct (bvand (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv0 64)) (_ bv7 64)) (_ bv1 64)) true)))
(let (($x173 (or $x166 $x170 (and (distinct (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv7 64)) (_ bv0 64)) true))))
(let (($x47 (and (bvule row (_ bv7 64)) (bvult a (bvadd row (_ bv4 64))) (bvult b (bvadd row (_ bv4 64))) (bvult c (bvadd row (_ bv4 64))) (bvult d (bvadd row (_ bv4 64))))))
(and $x47 $x173))))))
(check-sat)
