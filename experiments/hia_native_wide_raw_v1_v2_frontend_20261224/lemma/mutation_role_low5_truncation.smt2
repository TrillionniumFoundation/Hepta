; benchmark generated from python API
(set-info :status unknown)
(declare-fun role () (_ BitVec 64))
(declare-fun opcode () (_ BitVec 64))
(declare-fun end () (_ BitVec 64))
(declare-fun start () (_ BitVec 64))
(declare-fun kind () (_ BitVec 64))
(assert
 (let ((?x57 (bvor (bvor (bvor role (bvshl kind (_ bv8 64))) (bvshl start (_ bv16 64))) (bvshl end (_ bv32 64)))))
(let ((?x60 (bvor ?x57 (bvshl opcode (_ bv48 64)))))
(let (($x45 (or (= kind (_ bv1 64)) (= kind (_ bv2 64)))))
(let (($x50 (and (bvuge role (_ bv1 64)) (bvule role (_ bv34 64)) $x45 (bvult start end) (bvule end (_ bv8192 64)) (bvule opcode (_ bv6 64)))))
(and $x50 (bvsgt role (_ bv31 64)) (and (distinct (bvand ?x60 (_ bv31 64)) role) true)))))))
(check-sat)
