; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(declare-fun selector () Int)
(assert
 (let ((?x8 (- selector 1)))
(let ((?x33 (- ?x8 digits)))
(let (($x35 (>= ?x33 486)))
(let (($x20 (<= digits 10)))
(let (($x18 (>= digits 1)))
(and $x18 $x20 (= selector (+ (+ 486 digits) 1)) $x35)))))))
(check-sat)
