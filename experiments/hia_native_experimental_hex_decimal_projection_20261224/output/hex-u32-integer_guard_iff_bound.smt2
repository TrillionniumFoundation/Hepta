; benchmark generated from python API
(set-info :status unknown)
(declare-fun d () Int)
(declare-fun a () Int)
(assert
 (let (($x13 (<= d 15)))
(let (($x18 (and (= a 268435455) $x13)))
(let (($x19 (or (< a 268435455) $x18)))
(let (($x11 (>= d 0)))
(let (($x10 (<= a 4294967295)))
(let (($x8 (>= a 0)))
(let (($x14 (and $x8 $x10 $x11 $x13)))
(and $x14 (xor $x19 (<= (+ (* a 16) d) 4294967295)))))))))))
(check-sat)
