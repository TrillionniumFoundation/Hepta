; benchmark generated from python API
(set-info :status unknown)
(declare-fun selector () Int)
(declare-fun digits () Int)
(assert
 (let ((?x8 (- selector 1)))
(let (($x12 (< ?x8 186)))
(let (($x21 (>= selector 1)))
(let (($x20 (<= digits 10)))
(let (($x18 (>= digits 1)))
(let (($x23 (and $x18 $x20 $x21 (<= selector (+ 486 digits)))))
(and $x23 $x12 (or (< ?x8 0) (>= ?x8 186))))))))))
(check-sat)
