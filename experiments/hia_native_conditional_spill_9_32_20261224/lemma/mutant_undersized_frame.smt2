; benchmark generated from python API
(set-info :status unknown)
(declare-fun n () (_ BitVec 64))
(declare-fun v () (_ BitVec 64))
(assert
 (let ((?x148 (bvmul v (_ bv8 64))))
(let ((?x149 (bvadd ?x148 (_ bv8 64))))
(let (($x24 (bvule n (_ bv32 64))))
(let (($x22 (bvuge n (_ bv9 64))))
(let (($x138 (and $x22 $x24 (bvult v (bvadd n (_ bv4 64))))))
(and $x138 (= v (bvadd n (_ bv3 64))) (bvugt ?x149 (bvsub (bvmul (bvlshr (bvadd n (_ bv5 64)) (_ bv1 64)) (_ bv16 64)) (_ bv16 64))))))))))
(check-sat)
