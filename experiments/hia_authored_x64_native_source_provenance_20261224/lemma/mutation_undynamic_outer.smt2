; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x101 (<= digits 10)))
(let (($x99 (>= digits 1)))
(and $x99 $x101 (and (distinct digits 2) true) (and (distinct (+ 352 digits) 354) true)))))
(check-sat)
