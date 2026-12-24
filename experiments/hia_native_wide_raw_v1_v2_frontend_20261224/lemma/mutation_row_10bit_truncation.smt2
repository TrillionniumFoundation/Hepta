; benchmark generated from python API
(set-info :status unknown)
(declare-fun mutated_row () (_ BitVec 64))
(assert
 (and (bvugt mutated_row (_ bv1023 64)) (bvule mutated_row (_ bv2047 64)) (and (distinct (bvand mutated_row (_ bv1023 64)) mutated_row) true)))
(check-sat)
