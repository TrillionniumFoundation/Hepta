; benchmark generated from python API
(set-info :status unknown)
(declare-fun left_count () Int)
(declare-fun left_byte () Int)
(assert
 (let (($x120 (> (+ left_count 1) 128)))
(let (($x44 (= left_byte 95)))
(let (($x42 (and (>= left_byte 97) (<= left_byte 122))))
(let (($x37 (and (>= left_byte 65) (<= left_byte 90))))
(let (($x129 (or $x37 $x42 $x44 (and (not false) (>= left_byte 48) (<= left_byte 57)))))
(let (($x126 (= left_count 128)))
(and $x126 $x129 $x120))))))))
(check-sat)
