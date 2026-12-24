; benchmark generated from python API
(set-info :status unknown)
(declare-fun digits () Int)
(assert
 (let (($x325 (or (< (+ 446 digits) (+ 419 digits)) (> (+ 467 digits) (+ 467 digits)))))
(let (($x322 (or (< (+ 395 digits) (+ 373 digits)) (> (+ 416 digits) (+ 416 digits)))))
(let (($x326 (or (or false (> (+ 187 digits) (+ 187 digits))) $x322 $x325)))
(let (($x140 (and (>= digits 1) (<= digits 10))))
(and $x140 $x326))))))
(check-sat)
