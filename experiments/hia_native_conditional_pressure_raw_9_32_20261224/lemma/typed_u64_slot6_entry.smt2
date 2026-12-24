; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun row () (_ BitVec 64))
(declare-fun d () (_ BitVec 64))
(declare-fun c () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let (($x171 (and (distinct (bvand (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv3 64)) (_ bv63 64)) a) true)))
(let (($x168 (and (distinct (bvand (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv0 64)) (_ bv7 64)) (_ bv1 64)) true)))
(let (($x174 (or $x168 $x171 (and (distinct (bvlshr (bvor (_ bv1 64) (bvshl a (_ bv3 64))) (_ bv9 64)) (_ bv0 64)) true))))
(let (($x48 (and (bvule row (_ bv31 64)) (bvult a (bvadd row (_ bv4 64))) (bvult b (bvadd row (_ bv4 64))) (bvult c (bvadd row (_ bv4 64))) (bvult d (bvadd row (_ bv4 64))))))
(and $x48 $x174))))))
(check-sat)
