; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x333 (or (< (+ 459 digits) (+ 446 digits)) (> (+ 465 digits) (+ 467 digits)))))
(let (($x330 (or (< (+ 408 digits) (+ 395 digits)) (> (+ 414 digits) (+ 416 digits)))))
(let (($x140 (and (>= digits 1) (<= digits 10))))
(and $x140 (or $x330 $x333))))))
(check-sat)
