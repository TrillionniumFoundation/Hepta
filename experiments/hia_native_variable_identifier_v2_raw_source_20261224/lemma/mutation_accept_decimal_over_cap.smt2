; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit () Int)
(declare-fun decimal () Int)
(assert
 (let (($x52 (<= digit 9)))
(let (($x50 (>= digit 0)))
(let (($x49 (<= decimal 2147483647)))
(let (($x47 (>= decimal 0)))
(let (($x53 (and $x47 $x49 $x50 $x52)))
(and $x53 (> (+ (* decimal 10) digit) 2147483647) (< (* (+ (* decimal 10) digit) 65536) 18446744073709551616))))))))
(check-sat)
