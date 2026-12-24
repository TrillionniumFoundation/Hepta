; benchmark generated from python API
(set-info :status unknown)
(declare-fun identifier_length () Int)
(assert
 (let (($x105 (or (> (+ identifier_length 1) 128) (<= (+ identifier_length 1) 0))))
(let (($x98 (>= identifier_length 0)))
(and $x98 (< identifier_length 128) $x105))))
(check-sat)
