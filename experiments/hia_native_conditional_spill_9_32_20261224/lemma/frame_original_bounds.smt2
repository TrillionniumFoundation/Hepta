; benchmark generated from python API
(set-info :status unknown)
(declare-fun n () (_ BitVec 64))
(assert
 (let ((?x119 (bvmul (bvlshr (bvadd n (_ bv5 64)) (_ bv1 64)) (_ bv16 64))))
(let (($x146 (or (and (distinct (bvsmod ?x119 (_ bv16 64)) (_ bv0 64)) true) (bvugt (bvmul (_ bv8 64) (bvadd n (_ bv4 64))) ?x119) (bvugt ?x119 (_ bv288 64)))))
(let (($x24 (bvule n (_ bv32 64))))
(let (($x22 (bvuge n (_ bv9 64))))
(and $x22 $x24 $x146))))))
(check-sat)
