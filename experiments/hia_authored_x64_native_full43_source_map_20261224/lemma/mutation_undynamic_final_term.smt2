; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x139 (<= digits 10)))
(let (($x137 (>= digits 1)))
(let (($x140 (and $x137 $x139)))
(and $x140 (and (distinct digits 2) true) (and (distinct (+ 470 digits) 472) true))))))
(check-sat)
