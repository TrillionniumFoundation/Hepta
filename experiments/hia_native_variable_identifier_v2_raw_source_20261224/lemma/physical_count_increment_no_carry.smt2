; benchmark generated from python API
(set-info :status unknown)
(declare-fun count () (_ BitVec 64))
(declare-fun value () (_ BitVec 64))
(declare-fun progress () (_ BitVec 64))
(assert
 (let ((?x20 (bvor (bvor progress (bvshl value (_ bv16 64))) (bvshl count (_ bv47 64)))))
(let (($x72 (and (distinct (bvand (bvlshr (bvadd ?x20 (_ bv140737488355328 64)) (_ bv47 64)) (_ bv8191 64)) (bvadd count (_ bv1 64))) true)))
(let (($x14 (and (bvule progress (_ bv65535 64)) (bvule value (_ bv2147483647 64)) (bvule count (_ bv4096 64)))))
(and $x14 (bvult count (_ bv4096 64)) (or $x72 (and (distinct (bvand (bvadd ?x20 (_ bv140737488355328 64)) (_ bv140737488355327 64)) (bvand ?x20 (_ bv140737488355327 64))) true)))))))
(check-sat)
