; benchmark generated from python API
(set-info :status unknown)
(declare-fun live_cardinality () Int)
(declare-fun prefix () Int)
(declare-fun operations () Int)
(assert
 (let (($x182 (>= live_cardinality 0)))
(let (($x180 (>= prefix 0)))
(let (($x178 (<= operations 32)))
(let (($x176 (>= operations 9)))
(let (($x192 (and $x176 $x178 $x180 (<= prefix operations) $x182 (<= live_cardinality (+ 4 prefix)) (<= live_cardinality (+ 1 (* 3 (- operations prefix)))))))
(and $x192 (> live_cardinality 27))))))))
(check-sat)
