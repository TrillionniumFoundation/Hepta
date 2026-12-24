; benchmark generated from python API
(set-info :status unknown)
(declare-fun char1 () Int)
(declare-fun payload () Int)
(declare-fun len () Int)
(assert
 (let (($x163 (or (< (+ (* payload 128) char1) 0) (>= (+ (* payload 128) char1) 562949953421312))))
(let (($x24 (< char1 128)))
(let (($x22 (>= char1 0)))
(let (($x29 (>= payload 0)))
(let (($x57 (= len 6)))
(let (($x61 (or (and (= len 0) $x29 (< payload 1) $x22 $x24) (and (= len 1) $x29 (< payload 128) $x22 $x24) (and (= len 2) $x29 (< payload 16384) $x22 $x24) (and (= len 3) $x29 (< payload 2097152) $x22 $x24) (and (= len 4) $x29 (< payload 268435456) $x22 $x24) (and (= len 5) $x29 (< payload 34359738368) $x22 $x24) (and $x57 $x29 (< payload 4398046511104) $x22 $x24))))
(and $x61 $x163))))))))
(check-sat)
