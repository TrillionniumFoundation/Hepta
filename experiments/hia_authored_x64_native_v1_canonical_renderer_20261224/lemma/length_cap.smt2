; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x20 (<= digits 10)))
(let (($x18 (>= digits 1)))
(and $x18 $x20 (or (< (+ 486 digits) 487) (> (+ 486 digits) 496))))))
(check-sat)
