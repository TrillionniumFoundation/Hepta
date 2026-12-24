; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x154 (or false false (and (distinct (- (+ 353 digits) (+ 352 digits)) 1) true) (and (distinct (- (+ 359 digits) (+ 358 digits)) 1) true) (and (distinct (- (+ 365 digits) (+ 364 digits)) 1) true))))
(let (($x101 (<= digits 10)))
(let (($x99 (>= digits 1)))
(and $x99 $x101 $x154)))))
(check-sat)
