; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(declare-fun selector () Int)
(assert
 (let ((?x8 (- selector 1)))
(let (($x13 (>= ?x8 186)))
(let (($x16 (and $x13 (< ?x8 (+ 186 digits)))))
(let (($x21 (>= selector 1)))
(let (($x20 (<= digits 10)))
(let (($x18 (>= digits 1)))
(let (($x23 (and $x18 $x20 $x21 (<= selector (+ 486 digits)))))
(and $x23 (<= ?x8 186) $x16)))))))))
(check-sat)
