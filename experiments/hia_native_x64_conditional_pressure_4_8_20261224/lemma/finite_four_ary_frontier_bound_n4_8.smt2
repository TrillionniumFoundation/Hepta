; benchmark generated from python API
(set-info :status unknown)
(declare-fun live_cardinality () Int)
(declare-fun prefix () Int)
(declare-fun operations () Int)
(assert
 (let (($x146 (>= live_cardinality 0)))
(let (($x144 (>= prefix 0)))
(let (($x142 (<= operations 8)))
(let (($x140 (>= operations 4)))
(let (($x155 (and $x140 $x142 $x144 (<= prefix operations) $x146 (<= live_cardinality (+ 4 prefix)) (<= live_cardinality (+ 1 (* 3 (- operations prefix)))))))
(and $x155 (> live_cardinality 9))))))))
(check-sat)
