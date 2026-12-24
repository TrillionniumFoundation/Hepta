; benchmark generated from python API
(set-info :status unknown)
(declare-fun d () Int)
(declare-fun a () Int)
(assert
 (let (($x99 (= d 0)))
(let (($x65 (= a 1152921504606846976)))
(let (($x13 (<= d 15)))
(let (($x11 (>= d 0)))
(let (($x10 (<= a 18446744073709551615)))
(let (($x8 (>= a 0)))
(let (($x14 (and $x8 $x10 $x11 $x13)))
(and $x14 $x65 $x99 (or (< a 1152921504606846976) (and $x65 $x13)) (> (+ (* a 16) d) 18446744073709551615))))))))))
(check-sat)
