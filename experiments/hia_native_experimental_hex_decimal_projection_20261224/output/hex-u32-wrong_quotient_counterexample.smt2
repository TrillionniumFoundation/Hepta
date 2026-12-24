; benchmark generated from python API
(set-info :status unknown)
(declare-fun d () Int)
(declare-fun a () Int)
(assert
 (let (($x102 (= d 0)))
(let (($x69 (= a 268435456)))
(let (($x13 (<= d 15)))
(let (($x11 (>= d 0)))
(let (($x10 (<= a 4294967295)))
(let (($x8 (>= a 0)))
(let (($x14 (and $x8 $x10 $x11 $x13)))
(and $x14 $x69 $x102 (or (< a 268435456) (and $x69 $x13)) (> (+ (* a 16) d) 4294967295))))))))))
(check-sat)
