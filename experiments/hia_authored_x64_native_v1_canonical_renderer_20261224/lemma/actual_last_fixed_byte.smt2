; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(declare-fun selector () Int)
(assert
 (let (($x20 (<= digits 10)))
(let (($x18 (>= digits 1)))
(and $x18 $x20 (= selector (+ 486 digits)) (and (distinct (- (- selector 1) digits) 485) true)))))
(check-sat)
