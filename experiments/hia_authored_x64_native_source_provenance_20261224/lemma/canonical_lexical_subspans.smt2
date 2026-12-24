; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x170 (or (< (+ 459 digits) (+ 446 digits)) (> (+ 465 digits) (+ 467 digits)))))
(let (($x167 (or (< (+ 408 digits) (+ 395 digits)) (> (+ 414 digits) (+ 416 digits)))))
(let (($x171 (or (and (distinct (- (+ 186 digits) 186) digits) true) (and (distinct (- (+ 414 digits) (+ 408 digits)) 6) true) (and (distinct (- (+ 465 digits) (+ 459 digits)) 6) true) (or false (> (+ 186 digits) (+ 187 digits))) $x167 $x170)))
(let (($x101 (<= digits 10)))
(let (($x99 (>= digits 1)))
(and $x99 $x101 $x171)))))))
(check-sat)
