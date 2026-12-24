; benchmark generated from python API
(set-info :status unknown)
(declare-fun wrong_round_mag () Int)
(declare-fun wrong_round_discount () Int)
(assert
 (>= wrong_round_mag 0))
(assert
 (<= wrong_round_mag 4294967296000000))
(assert
 (>= wrong_round_discount 0))
(assert
 (<= wrong_round_discount 4294967296))
(assert
 (let ((?x146 (ite (>= (mod (* wrong_round_mag wrong_round_discount) 4294967296) 2147483648) 1 0)))
(let ((?x208 (* wrong_round_mag wrong_round_discount)))
(let ((?x186 (div ?x208 4294967296)))
(let ((?x159 (+ ?x186 ?x146)))
(let (($x175 (and (= (mod ?x208 4294967296) 2147483648) (= (mod ?x186 2) 1))))
(let ((?x289 (+ ?x186 (ite (or (> (mod ?x208 4294967296) 2147483648) $x175) 1 0))))
(and (distinct ?x289 ?x159) true))))))))
(check-sat)
