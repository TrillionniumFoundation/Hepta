; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2 () (_ BitVec 64))
(assert
 (not (or (= ((_ extract 0 0) r2) (_ bv0 1)) (= ((_ extract 0 0) r2) (_ bv1 1)))))
(check-sat)
