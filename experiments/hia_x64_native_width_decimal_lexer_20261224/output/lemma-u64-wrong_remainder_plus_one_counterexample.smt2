; benchmark generated from python API
(set-info :status unknown)
(declare-fun d () Int)
(declare-fun a () Int)
(assert
 (let (($x62 (= d 6)))
(let (($x17 (= a 1844674407370955161)))
(let (($x13 (<= d 9)))
(let (($x11 (>= d 0)))
(let (($x10 (<= a 18446744073709551615)))
(let (($x8 (>= a 0)))
(let (($x14 (and $x8 $x10 $x11 $x13)))
(and $x14 $x17 $x62 (or (< a 1844674407370955161) (and $x17 (<= d 6))) (> (+ (* 10 a) d) 18446744073709551615))))))))))
(check-sat)
