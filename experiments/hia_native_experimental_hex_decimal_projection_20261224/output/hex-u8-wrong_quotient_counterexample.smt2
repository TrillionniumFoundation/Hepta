; benchmark generated from python API
(set-info :status unknown)
(declare-fun d () Int)
(declare-fun a () Int)
(assert
 (let (($x63 (= d 0)))
(let (($x67 (= a 16)))
(let (($x13 (<= d 15)))
(let (($x11 (>= d 0)))
(let (($x10 (<= a 255)))
(let (($x8 (>= a 0)))
(let (($x14 (and $x8 $x10 $x11 $x13)))
(and $x14 $x67 $x63 (or (< a 16) (and $x67 $x13)) (> (+ (* a 16) d) 255))))))))))
(check-sat)
